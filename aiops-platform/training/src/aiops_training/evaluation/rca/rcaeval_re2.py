"""Kiểm adapter BARO trên RCAEval RE2-TT (evaluation-protocol-v1 mục 15.2.1; bước 1 của E6,
mục 15.7).

Hai đường trên cùng case:

- **loader gốc:** `main.py` của RCAEval (đúng tag của phiên bản đã ghim, kiểm sha256) chạy nguyên
  bản `--method baro --dataset re2-tt --length 20`, đọc `simple_metrics.csv` và `inject_time.txt`;
- **adapter:** chuyển `simple_metrics.csv` sang `metrics.parquet` theo schema export của testbed
  (`telemetry.v2`, mỗi giá trị một dòng gauge), rồi đi qua `passthrough_matrix` → `prepare_frame` →
  `run_baro` của `rca/baro.py`.

Hai đường phải cho cùng ranking metric (và do đó cùng ranking service). AC@1, AC@3, Avg@5 mức
service tính bằng `Evaluator` của RCAEval như `main.py`, để so với số đã công bố.

Dữ liệu: file zip RE2-TT trên Zenodo (2,8 GB) chỉ được đọc từng phần bằng HTTP Range (central
directory rồi từng file cần, khoảng 67 MB nén cho 90 case); `zipfile` kiểm CRC-32 của từng file. MD5
của cả zip (Zenodo công bố) không kiểm được khi không tải cả file; sha256 từng file đã giải nén ghi
vào `fetch-manifest.json`.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import resource
import shutil
import subprocess
import sys
import time
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pyarrow as pa
import pyarrow.parquet as pq

from ...rca.baro import BaroConfig, passthrough_matrix, prepare_frame, require_rcaeval, run_baro
from ...telemetry.schema import METRIC_SCHEMA, SCHEMA_VERSION

CHECK_VERSION = "baro-re2-check.v1"
CASE_FILES = ("simple_metrics.csv", "inject_time.txt")
RETRIES = 2
#: main.py cắt `length × 60 // 2` dòng mỗi phía với `length` nguyên (phút): đoạn trước phải là bội
#: của 30 s thì hai đường cắt cùng số dòng.
LENGTH_UNIT_SECONDS = 30


@dataclass(frozen=True)
class Suite:
    name: str
    dataset: str
    url: str
    size: int
    md5: str
    #: Số công bố của BARO trên suite (protocol mục 15.7 bước 1; README RCAEval cho Avg@5 theo lỗi).
    published: dict[str, float]
    published_avg5_by_fault: dict[str, float]


RE2_TT = Suite(
    name="RE2-TT",
    dataset="re2-tt",
    url="https://zenodo.org/records/14590730/files/RE2-TT.zip?download=1",
    size=2_801_345_134,
    md5="a7fbcd1ada406067dcc50771ae398408",
    published={"AC@1": 0.67, "AC@3": 0.82, "Avg@5": 0.80},
    published_avg5_by_fault={
        "cpu": 0.72,
        "mem": 0.99,
        "disk": 1.0,
        "socket": 0.83,
        "delay": 0.63,
        "loss": 0.64,
    },
)


class Re2CheckError(RuntimeError):
    pass


class HttpRangeReader(io.RawIOBase):
    """File chỉ đọc trên HTTP: mỗi lần đọc là một request `Range` (server phải trả 206)."""

    def __init__(self, client: httpx.Client, url: str, size: int) -> None:
        self._client = client
        self._url = url
        self._size = size
        self._pos = 0
        self.requests = 0
        self.bytes_read = 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._pos

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        if whence == io.SEEK_SET:
            self._pos = offset
        elif whence == io.SEEK_CUR:
            self._pos += offset
        else:
            self._pos = self._size + offset
        return self._pos

    def readinto(self, buffer: Any) -> int:
        wanted = len(buffer)
        if wanted == 0 or self._pos >= self._size:
            return 0
        end = min(self._pos + wanted, self._size) - 1
        for attempt in range(RETRIES + 1):
            try:
                response = self._client.get(
                    self._url, headers={"Range": f"bytes={self._pos}-{end}"}, follow_redirects=True
                )
                break
            except httpx.TransportError:
                # Lỗi mạng tạm thời: thử lại; hết lượt thì để lỗi gốc nổi lên.
                if attempt == RETRIES:
                    raise
                time.sleep(2.0 * (attempt + 1))
        if response.status_code != 206:
            raise Re2CheckError(f"{self._url}: cần HTTP 206 cho Range, nhận {response.status_code}")
        data = response.content
        if len(data) != end - self._pos + 1:
            raise Re2CheckError(f"{self._url}: Range {self._pos}-{end} trả {len(data)} byte")
        buffer[: len(data)] = data
        self._pos += len(data)
        self.requests += 1
        self.bytes_read += len(data)
        return len(data)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def case_key(member: str) -> str:
    """`RE2-TT/<service>_<fault>/<n>/<file>` → `<service>_<fault>_<n>` (tên file kết quả của
    main.py)."""
    parts = member.split("/")
    return f"{parts[1]}_{parts[2]}"


def fetch_suite(
    client: httpx.Client,
    suite: Suite,
    cache: Path,
    limit: int | None = None,
    expected: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Tải `CASE_FILES` của các case (sắp theo tên; `limit` case đầu) vào `cache/<suite>/...`.

    File đã có và khớp sha256 của lần tải trước thì không tải lại. `expected` (fetch manifest đã
    commit) là mốc: file nào có trong đó mà sha256 lệch thì báo lỗi (Zenodo đổi file, cache bị sửa).
    Manifest trong cache gộp các lần tải (chạy `--limit` không làm mất case đã có).
    """
    manifest_path = cache / suite.name / "fetch-manifest.json"
    previous = (
        json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    )
    known = previous.get("files", {})
    reader = HttpRangeReader(client, suite.url, suite.size)
    with zipfile.ZipFile(io.BufferedReader(reader, buffer_size=1 << 20)) as archive:
        members = sorted(
            (
                info
                for info in archive.infolist()
                if info.filename.count("/") == 3 and info.filename.rsplit("/", 1)[1] in CASE_FILES
            ),
            key=lambda info: info.filename,
        )
        cases = sorted({case_key(info.filename) for info in members})
        if limit is not None:
            cases = cases[:limit]
        selected = [info for info in members if case_key(info.filename) in set(cases)]
        files: dict[str, dict[str, Any]] = {}
        for info in sorted(selected, key=lambda item: item.filename):
            target = cache / info.filename
            entry = known.get(info.filename)
            if not (entry and target.is_file() and _sha256(target) == entry["sha256"]):
                target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    # ZipFile.read kiểm CRC-32 của file và báo lỗi nếu lệch.
                    target.write_bytes(archive.read(info))
                except zipfile.BadZipFile as error:
                    raise Re2CheckError(f"{info.filename}: {error}") from error
            files[info.filename] = {
                "sha256": _sha256(target),
                "size": info.file_size,
                "crc32": f"{info.CRC:08x}",
            }
    reference = (expected or {}).get("files", {})
    changed = sorted(
        name
        for name, entry in files.items()
        if name in reference and reference[name]["sha256"] != entry["sha256"]
    )
    if changed:
        raise Re2CheckError(f"sha256 lệch fetch manifest đã commit: {changed[:5]}")
    merged = {name: entry for name, entry in known.items() if (cache / name).is_file()} | files
    common = {
        "suite": suite.name,
        "url": suite.url,
        "zip_size": suite.size,
        "zip_md5_published": suite.md5,
        "zip_md5_verified": False,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(
            {
                **common,
                "cases": sorted({case_key(name) for name in merged}),
                "files": dict(sorted(merged.items())),
                "unpacked_bytes": sum(entry["size"] for entry in merged.values()),
                "compressed_bytes": sum(
                    info.compress_size for info in members if info.filename in merged
                ),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return {
        **common,
        "cases": cases,
        "files": files,
        "compressed_bytes": sum(info.compress_size for info in selected),
        "unpacked_bytes": sum(info.file_size for info in selected),
        "range_requests_this_run": reader.requests,
        "bytes_downloaded_this_run": reader.bytes_read,
    }


def case_dirs(cache: Path, suite: Suite, cases: list[str]) -> dict[str, Path]:
    found = {}
    for path in sorted((cache / suite.name).glob("*/*/simple_metrics.csv")):
        key = f"{path.parent.parent.name}_{path.parent.name}"
        if key in cases:
            found[key] = path.parent
    missing = sorted(set(cases) - set(found))
    if missing:
        raise Re2CheckError(f"Thiếu case trong cache: {missing[:5]}")
    return found


def convert_case(case_dir: Path, out_dir: Path, run_id: str) -> Path:
    """`simple_metrics.csv` → `metrics.parquet` (schema export `telemetry.v2`) + `manifest.json`.

    Mỗi ô là một dòng gauge: `service_name` = phần trước `_` của tên cột, `metric_name` = phần sau
    (như `to_service` của RCAEval), thứ tự dòng theo thứ tự cột của CSV rồi theo thời gian.

    Đọc bằng `pandas.read_csv` mặc định như `main.py`: bộ đọc số mặc định của pandas có thể lệch
    bit cuối so với bộ đọc khác (pyarrow), đủ làm một cột gần hằng thành không hằng; bước chuyển đổi
    phải giữ đúng số mà loader gốc thấy để phép so chỉ kiểm phần adapter.
    """
    import numpy as np
    import pandas as pd

    table = pd.read_csv(case_dir / "simple_metrics.csv")
    seconds = table["time"].to_numpy(dtype=float)
    data = table.drop(columns=[name for name in ("time", "time.1") if name in table.columns])
    names = list(data.columns)
    odd = [name for name in names if "_" not in name]
    if odd:
        raise Re2CheckError(f"{case_dir}: cột {odd[:3]} không có dạng <service>_<chỉ số>")
    rows = len(table)
    total = rows * len(names)
    # Thứ tự cột của CSV rồi thời gian: chuyển vị ma trận rồi trải phẳng.
    values = data.to_numpy(dtype=float).T.reshape(-1)
    fixed = {
        "run_id": pa.array([run_id] * total, pa.string()),
        "timestamp": pa.array(
            np.tile(np.round(seconds * 1e9).astype("int64"), len(names)),
            pa.timestamp("ns", tz="UTC"),
        ),
        "metric_name": pa.array(np.repeat([n.partition("_")[2] for n in names], rows)),
        "metric_kind": pa.array(["gauge"] * total, pa.string()),
        "service_name": pa.array(np.repeat([n.partition("_")[0] for n in names], rows)),
        # NaN (ô rỗng) thành null như export; inf giữ nguyên (main.py tự đổi inf → NaN).
        "value": pa.array(values, pa.float64(), from_pandas=True),
        "source": pa.array(["rcaeval-re2"] * total, pa.string()),
        "schema_version": pa.array([SCHEMA_VERSION] * total, pa.string()),
        "quality_flags": pa.array([[]] * total, pa.list_(pa.string())),
    }
    columns = {
        name: fixed.get(name, pa.nulls(total, METRIC_SCHEMA.field(name).type))
        for name in METRIC_SCHEMA.names
    }
    stamps = [
        datetime.fromtimestamp(seconds[0], tz=UTC),
        datetime.fromtimestamp(seconds[-1], tz=UTC),
    ]
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "metrics.parquet"
    pq.write_table(pa.table(columns, schema=METRIC_SCHEMA), path, compression="zstd")
    (out_dir / "manifest.json").write_text(
        json.dumps(
            {
                "run_id": run_id,
                "time_start": stamps[0].isoformat().replace("+00:00", "Z"),
                "time_end": stamps[-1].isoformat().replace("+00:00", "Z"),
                "source": f"RCAEval RE2 {case_dir.parent.name}/{case_dir.name}",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return path


def inject_time(case_dir: Path) -> int:
    """Như `main.py`: dòng đầu của `inject_time.txt` là giây unix."""
    return int((case_dir / "inject_time.txt").read_text(encoding="utf-8").splitlines()[0].strip())


def adapter_ranks(case_dir: Path, work: Path, suite: Suite, config: BaroConfig) -> list[str]:
    """Ranking metric của BARO qua đường adapter (định dạng export của testbed)."""
    key = f"{case_dir.parent.name}_{case_dir.name}"
    artifact = convert_case(case_dir, work / key, run_id=f"rcaeval-{suite.dataset}-{key}")
    matrix = passthrough_matrix(artifact.parent)
    inject = inject_time(case_dir)
    frame, _ = prepare_frame(matrix, inject, config.pre_seconds, config.post_seconds)
    return list(run_baro(frame, inject, dataset=suite.dataset)["ranks"])


def fetch_main(client: httpx.Client, url: str, sha256: str, target: Path) -> Path:
    if not (target.is_file() and _sha256(target) == sha256):
        response = client.get(url, follow_redirects=True)
        if response.status_code != 200:
            raise Re2CheckError(f"{url}: HTTP {response.status_code}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(response.content)
    actual = _sha256(target)
    if actual != sha256:
        raise Re2CheckError(f"{target}: sha256 {actual}, config ghi {sha256}")
    return target


def reference_ranks(
    main_py: Path,
    cases: dict[str, Path],
    suite: Suite,
    workdir: Path,
    length_minutes: int,
) -> tuple[dict[str, list[str]], list[str], float]:
    """Chạy `main.py` gốc trong `workdir`: `data/RE2/<suite>/<service>_<lỗi>/<n>/` chỉ chứa (link
    tới) file của các case được chọn, nên `main.py` chạy đúng tập case của lần kiểm.

    Trả ranking theo case (`output/results/<case>.json`), các dòng `Avg@5-*` của stdout và thời gian
    chạy (gồm khởi động Python và import).
    """
    if workdir.exists():
        shutil.rmtree(workdir)
    root = workdir / "data" / "RE2" / suite.name
    for case_dir in cases.values():
        target = root / case_dir.parent.name / case_dir.name
        target.mkdir(parents=True)
        for name in CASE_FILES:
            os.symlink((case_dir / name).resolve(), target / name)
    shutil.copy(main_py, workdir / "main.py")
    started = time.perf_counter()
    completed = subprocess.run(
        [
            sys.executable,
            "main.py",
            "--method",
            "baro",
            "--dataset",
            suite.dataset,
            "--length",
            str(length_minutes),
        ],
        cwd=workdir,
        capture_output=True,
        text=True,
        check=False,
    )
    seconds = time.perf_counter() - started
    if completed.returncode != 0:
        raise Re2CheckError(
            f"main.py thoát mã {completed.returncode}: {completed.stderr.strip()[-2000:]}"
        )
    ranks = {
        path.stem: list(json.loads(path.read_text(encoding="utf-8"))["0"])
        for path in sorted((workdir / "output" / "results").glob("*.json"))
        if not path.stem.endswith("_failed")
    }
    summary = [line for line in completed.stdout.splitlines() if line.startswith("Avg@5-")]
    return ranks, summary, seconds


def service_metrics(ranks: dict[str, list[str]]) -> dict[str, Any]:
    """AC@1, AC@3, Avg@5 mức service (tổng và theo lỗi) bằng `Evaluator` của RCAEval."""
    from RCAEval.benchmark.evaluation import Evaluator
    from RCAEval.benchmark.scoring import service_ranks
    from RCAEval.classes.graph import Node

    overall = Evaluator(max_k=5)
    by_fault: dict[str, Any] = {}
    for key, metric_ranks in sorted(ranks.items()):
        service, fault = key.split("_")[:2]
        answer = Node(service, "unknown")
        s_ranks = service_ranks(metric_ranks)
        overall.add_case(ranks=s_ranks, answer=answer)
        by_fault.setdefault(fault, Evaluator(max_k=5)).add_case(ranks=s_ranks, answer=answer)
    return {
        "cases": overall.num,
        "AC@1": overall.accuracy_service(1),
        "AC@3": overall.accuracy_service(3),
        "Avg@5": overall.average_service(5),
        "Avg@5_by_fault": {
            fault: evaluator.average_service(5) for fault, evaluator in sorted(by_fault.items())
        },
    }


def _max_rss_mb(who: int) -> float:
    # Linux: ru_maxrss tính bằng KiB.
    return round(resource.getrusage(who).ru_maxrss / 1024, 1)


def run_check(
    client: httpx.Client,
    suite: Suite,
    config: BaroConfig,
    main_url: str,
    main_sha256: str,
    cache: Path,
    limit: int | None = None,
    expected: dict[str, Any] | None = None,
) -> dict[str, Any]:
    require_rcaeval()
    # main.py lấy length phút tổng, chia đôi mỗi phía (length * 60 // 2 dòng 1 giây).
    if config.pre_seconds != config.post_seconds:
        raise Re2CheckError("main.py chỉ hỗ trợ đoạn trước = đoạn sau")
    if config.pre_seconds % LENGTH_UNIT_SECONDS:
        raise Re2CheckError(
            f"pre_seconds phải là bội của {LENGTH_UNIT_SECONDS} s để main.py cắt cùng số dòng"
        )
    length_minutes = int(2 * config.pre_seconds // 60)
    fetched = fetch_suite(client, suite, cache, limit, expected)
    cases = fetched["cases"]
    dirs = case_dirs(cache, suite, cases)
    main_py = fetch_main(client, main_url, main_sha256, cache / "rcaeval-main" / "main.py")
    reference, stdout_summary, reference_seconds = reference_ranks(
        main_py, dirs, suite, cache / "reference-run", length_minutes
    )
    reference_rss = _max_rss_mb(resource.RUSAGE_CHILDREN)
    started = time.perf_counter()
    work = cache / "adapter-run"
    if work.exists():
        shutil.rmtree(work)
    adapter = {key: adapter_ranks(dirs[key], work, suite, config) for key in cases}
    adapter_seconds = time.perf_counter() - started
    # Đỉnh RSS của cả tiến trình kiểm (gồm đọc zip, HTTP), không riêng adapter.
    process_rss = _max_rss_mb(resource.RUSAGE_SELF)
    from RCAEval.benchmark.scoring import service_ranks

    mismatches = []
    per_case = []
    for key in cases:
        ref = reference.get(key)
        got = adapter[key]
        ref_services = [node.entity for node in service_ranks(ref or [])]
        got_services = [node.entity for node in service_ranks(got)]
        answer = key.split("_")[0]
        if ref != got:
            first = next(
                (i for i, (a, b) in enumerate(zip(ref or [], got, strict=False)) if a != b),
                min(len(ref or []), len(got)),
            )
            mismatches.append(
                {
                    "case": key,
                    "reference_missing": ref is None,
                    "first_difference": first,
                    "same_service_ranking": ref_services == got_services,
                }
            )
        per_case.append(
            {
                "case": key,
                "answer": answer,
                "service_rank": got_services.index(answer) + 1 if answer in got_services else None,
                "top5_services": got_services[:5],
                "top3_metrics": got[:3],
                "metric_count": len(got),
            }
        )
    reference_metrics = service_metrics({key: reference[key] for key in cases if key in reference})
    adapter_metrics = service_metrics(adapter)
    complete = len(cases) == 90
    return {
        "check_version": CHECK_VERSION,
        "suite": suite.name,
        "config_ref": config.config_ref(),
        "rcaeval_version": config.rcaeval_version,
        "reference_main": {"url": main_url, "sha256": main_sha256},
        "reference_command": f"python main.py --method baro --dataset {suite.dataset} "
        f"--length {length_minutes}",
        "data": {k: v for k, v in fetched.items() if k != "files"},
        "equality": {
            "cases": len(cases),
            "identical_metric_ranking": len(cases) - len(mismatches),
            "mismatches": mismatches,
        },
        "metrics": {
            "reference": reference_metrics,
            "adapter": adapter_metrics,
            "published": suite.published,
            "published_avg5_by_fault": suite.published_avg5_by_fault,
            "reference_stdout": stdout_summary,
            "comparable_to_published": complete,
            "note": "Số công bố chỉ so được khi đủ 90 case"
            if not complete
            else "Đủ 90 case RE2-TT",
        },
        "cost": {
            "reference_seconds": round(reference_seconds, 2),
            "reference_max_rss_mb": reference_rss,
            "adapter_seconds": round(adapter_seconds, 2),
            "process_max_rss_mb": process_rss,
            "adapter_seconds_per_case": round(adapter_seconds / max(1, len(cases)), 3),
        },
        "per_case": per_case,
    }

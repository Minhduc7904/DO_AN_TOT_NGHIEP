"""`uv run python -m incident_viewer --data-root <thư mục kết quả>`"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import uvicorn

from .app import create_app
from .errors import ViewerError
from .store import Store

HOST = "127.0.0.1"
SAMPLE = Path(__file__).resolve().parent.parent / "sample-data"


def main() -> None:
    parser = argparse.ArgumentParser(prog="incident_viewer", description=__doc__)
    parser.add_argument(
        "--data-root", type=Path, default=SAMPLE, help="Thư mục có dạng <run_id>/<analysis_id>/"
    )
    parser.add_argument(
        "--analysis", default="*", help="Chỉ hiện lần phân tích có tên khớp, ví dụ rq4-full"
    )
    parser.add_argument("--port", type=int, default=8088)
    parser.add_argument(
        "--evaluation", type=Path, help="Artifact evaluate-rca, để hiện đối chiếu đáp án"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    data_root = args.data_root.expanduser().resolve()
    if not data_root.is_dir():
        parser.error(f"không có thư mục {data_root}")
    try:
        store = Store(data_root, args.analysis, args.evaluation)
    except ViewerError as error:
        parser.error(error.message)
    found = store.scan()
    print(f"Đọc {len(found.analyses)} lần phân tích trong {data_root}")
    print(f"Mở trang: http://{HOST}:{args.port}")
    uvicorn.run(create_app(store), host=HOST, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()

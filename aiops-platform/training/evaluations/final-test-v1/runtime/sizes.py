"""Kích thước artifact (protocol mục 19.3) của một run: đầu vào và output `rq4-full` theo phần.

    python3 sizes.py <work/runs/<run>/telemetry> <out/<lần>/<run>/rq4-full>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def total(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def main() -> int:
    source, output = Path(sys.argv[1]), Path(sys.argv[2])
    telemetry = output / "telemetry"
    features = telemetry / "features-w30"
    anomalies = features / "anomalies"
    parts = {
        "input_telemetry": total(source),
        "output_total": total(output),
        "output_telemetry_copy": total(telemetry) - total(features),
        "output_features": total(features) - total(anomalies),
        "output_anomalies_and_incidents": total(anomalies),
        # Run khỏe không có incident thì analyze không tạo results/.
        "output_results": {
            item.name: total(item) for item in sorted((output / "results").glob("*"))
        },
    }
    print(json.dumps(parts, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

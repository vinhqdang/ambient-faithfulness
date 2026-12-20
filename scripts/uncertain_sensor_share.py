"""Count evaluation windows that contain at least one sensor whose room mapping is flagged uncertain.

Writes results/tables/uncertain_sensors.md.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    cfg = yaml.safe_load(open(ROOT / "configs" / "aruba_sensors.yaml", encoding="utf-8"))
    sensors = cfg.get("sensors", cfg)
    uncertain = sorted(k for k, v in sensors.items() if isinstance(v, dict) and v.get("uncertain"))
    total = hit = 0
    for line in open(ROOT / "data" / "processed" / "aruba_windows.jsonl", encoding="utf-8"):
        w = json.loads(line)
        if w["split"] != "eval":
            continue
        total += 1
        hit += any(e["sensor"] in uncertain for e in w["events"])
    text = (
        "# Evaluation windows touching uncertain sensor locations\n\n"
        f"Sensors flagged uncertain in configs/aruba_sensors.yaml: {', '.join(uncertain)}.\n\n"
        f"Evaluation windows containing at least one of them: {hit} of {total} ({hit / total:.2f}).\n"
    )
    (ROOT / "results" / "tables" / "uncertain_sensors.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()

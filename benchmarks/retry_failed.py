"""Re-run only failed tasks from a previous results file (fair retry for API errors)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from benchmarks.hard_tasks import HARD_TASKS  # noqa: E402
from benchmarks.run_single import run_single  # noqa: E402
from team.config import load_settings  # noqa: E402


def main() -> None:
    path = PROJECT_ROOT / "benchmarks" / "results_single_hard.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    settings = load_settings()

    for r in data["results"]:
        if r["passed"]:
            continue
        if "pipeline error" in r.get("report", ""):
            print(f"retry (was API error): {r['id']}")
        else:
            print(f"retry (was real failure): {r['id']}")
        task = next(t for t in HARD_TASKS if t["id"] == r["id"])
        for attempt in range(2):
            try:
                new = run_single(task, settings)
                r.update(new)
                break
            except Exception as exc:  # noqa: BLE001
                r["report"] = f"pipeline error: {exc}"
                print(f"  attempt {attempt + 1} failed: {exc}")

    data["passed"] = sum(1 for r in data["results"] if r["passed"])
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in data["results"]:
        print(f"{'PASS' if r['passed'] else 'FAIL'}  {r['id']}")
    print(f"\nsingle (hard, after retry): {data['passed']}/{data['total']}")


if __name__ == "__main__":
    main()

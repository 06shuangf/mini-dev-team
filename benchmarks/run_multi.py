"""Multi-agent run over the benchmark tasks, judged by the same hidden tests.

Usage:
    python -m benchmarks.run_multi --limit 5
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from team.config import load_settings  # noqa: E402
from team.graph import build_graph  # noqa: E402
from team.sandbox import run_tests  # noqa: E402

from .hard_tasks import HARD_TASKS  # noqa: E402
from .tasks import TASKS  # noqa: E402


def run_multi(task: dict, settings) -> dict:
    graph = build_graph(settings)
    state = graph.invoke(
        {"task": task["task"], "language": "python"},
        config={"recursion_limit": 4 + settings.max_rounds * 3},
    )

    code = state.get("code", "")
    hidden = run_tests(code, task["hidden_tests"].strip())
    return {
        "id": task["id"],
        "passed": hidden.passed,
        "hidden_report": hidden.report[:800],
        "final_status": state.get("final_status", "unknown"),
        "rounds": state.get("rounds", 0),
        "code": code,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--hard", action="store_true", help="跑难题集（hard_tasks）而非简单题集")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    settings = load_settings()
    pool = HARD_TASKS if args.hard else TASKS
    tasks = pool[: args.limit] if args.limit else pool
    default_out = str(
        PROJECT_ROOT / "benchmarks" / ("results_multi_hard.json" if args.hard else "results_multi.json")
    )
    out = args.out or default_out

    results = []
    for task in tasks:
        try:
            r = run_multi(task, settings)
        except Exception as exc:  # noqa: BLE001
            r = {"id": task["id"], "passed": False, "hidden_report": f"pipeline error: {exc}", "code": ""}
        results.append(r)
        print(f"{'PASS' if r['passed'] else 'FAIL'}  {r['id']}  rounds={r.get('rounds', '?')}")

    passed = sum(1 for r in results if r["passed"])
    summary = {"mode": "multi", "hard": args.hard, "passed": passed, "total": len(results), "results": results}
    Path(out).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n多 agent 通过率: {passed}/{len(results)}  → {out}")


if __name__ == "__main__":
    main()

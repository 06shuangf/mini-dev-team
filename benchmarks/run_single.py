"""Single-agent baseline: one GLM call generates code, then hidden tests judge it.

Usage:
    python -m benchmarks.run_single --limit 5
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from team.config import load_settings  # noqa: E402
from team.llm import make_llm  # noqa: E402
from team.parsing import parse_json_object  # noqa: E402
from team.sandbox import run_tests  # noqa: E402

from .hard_tasks import HARD_TASKS  # noqa: E402
from .tasks import TASKS  # noqa: E402

SINGLE_AGENT_PROMPT = """\
你是一个资深 Python 工程师。完成任务并输出 STRICT JSON（无 markdown 围栏、无注释）:
{"code": "<solution.py 源码>", "test_code": "<test_solution.py 源码>"}

要求:
- 单个模块 solution.py，只用标准库
- 测试用 pytest，从 solution 模块导入
- 覆盖正常情况和边界情况
"""


def run_single(task: dict, settings) -> dict:
    llm = make_llm(settings, temperature=0.2)
    raw = llm.invoke([
        ("system", SINGLE_AGENT_PROMPT),
        ("human", f"任务:\n{task['task']}"),
    ]).content
    data = parse_json_object(raw)

    result = run_tests(data["code"], task["hidden_tests"].strip())
    return {
        "id": task["id"],
        "passed": result.passed,
        "report": result.report[:800],
        "code": data["code"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None, help="只跑前 N 个任务")
    parser.add_argument("--hard", action="store_true", help="跑难题集（hard_tasks）而非简单题集")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    settings = load_settings()
    pool = HARD_TASKS if args.hard else TASKS
    tasks = pool[: args.limit] if args.limit else pool
    default_out = str(
        PROJECT_ROOT / "benchmarks" / ("results_single_hard.json" if args.hard else "results_single.json")
    )
    out = args.out or default_out

    results = []
    for task in tasks:
        try:
            r = run_single(task, settings)
        except Exception as exc:  # noqa: BLE001 - record failures, keep benchmark running
            r = {"id": task["id"], "passed": False, "report": f"pipeline error: {exc}", "code": ""}
        results.append(r)
        print(f"{'PASS' if r['passed'] else 'FAIL'}  {r['id']}")

    passed = sum(1 for r in results if r["passed"])
    summary = {"mode": "single", "hard": args.hard, "passed": passed, "total": len(results), "results": results}
    Path(out).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n单 agent 通过率: {passed}/{len(results)}  → {out}")


if __name__ == "__main__":
    main()

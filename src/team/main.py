"""Run the dev team on a task from the command line.

Usage:
    python -m team.main "实现一个函数 is_palindrome(s: str) -> bool ..."
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import load_settings
from .graph import build_graph

REPORTS_DIR = Path(__file__).resolve().parents[2] / "runs"


def run(task: str, settings, save_report: bool = True) -> dict:
    graph = build_graph(settings)
    final_state = graph.invoke(
        {"task": task, "language": "python"},
        config={"recursion_limit": 4 + settings.max_rounds * 3},
    )

    if save_report:
        REPORTS_DIR.mkdir(exist_ok=True)
        report_path = REPORTS_DIR / f"run_{len(list(REPORTS_DIR.glob('run_*.json'))) + 1:03d}.json"
        report_path.write_text(
            json.dumps(final_state, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        print(f"\n完整运行记录: {report_path}")

    return final_state


def _print_summary(state: dict) -> None:
    status = state.get("final_status", "unknown")
    icon = "✅" if status == "accepted" else "❌"
    print(f"\n{'=' * 60}")
    print(f"{icon} 最终状态: {status}（共 {state.get('rounds', 0)} 轮编码）")
    print(f"{'=' * 60}")
    if state.get("code"):
        print("\n--- solution.py ---")
        print(state["code"])
        print("\n--- test_solution.py ---")
        print(state["test_code"])
    if not state.get("test_passed", False) and state.get("test_report"):
        print("\n--- 最后的测试报告 ---")
        print(state["test_report"][:1500])


def main() -> None:
    parser = argparse.ArgumentParser(description="Mini Dev Team: 多 agent 开发团队")
    parser.add_argument("task", help="编程任务描述（中文或英文）")
    parser.add_argument("--max-rounds", type=int, default=None, help="最大编码轮数（默认取 .env 的 MAX_ROUNDS）")
    parser.add_argument("--no-report", action="store_true", help="不把运行记录写入 runs/ 目录")
    args = parser.parse_args()

    settings = load_settings()
    if args.max_rounds:
        from dataclasses import replace

        settings = replace(settings, max_rounds=args.max_rounds)

    try:
        state = run(args.task, settings, save_report=not args.no_report)
    except Exception as exc:  # noqa: BLE001 - CLI reports pipeline errors plainly
        print(f"[运行失败] {exc}", file=sys.stderr)
        sys.exit(1)

    _print_summary(state)
    sys.exit(0 if state.get("final_status") == "accepted" else 2)


if __name__ == "__main__":
    main()

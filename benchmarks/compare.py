"""Compare single vs multi agent benchmark results into a markdown table.

Usage:
    python -m benchmarks.compare             # 简单题集
    python -m benchmarks.compare --hard      # 难题集
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hard", action="store_true", help="对比难题集结果")
    args = parser.parse_args()

    suffix = "_hard" if args.hard else ""
    title = "难题集" if args.hard else "简单题集"
    single_path = PROJECT_ROOT / "benchmarks" / f"results_single{suffix}.json"
    multi_path = PROJECT_ROOT / "benchmarks" / f"results_multi{suffix}.json"
    if not single_path.exists() or not multi_path.exists():
        print(f"先运行 run_single{suffix and ' --hard'} 和 run_multi{suffix and ' --hard'} 生成结果文件。", file=sys.stderr)
        sys.exit(1)

    single = json.loads(single_path.read_text(encoding="utf-8"))
    multi = json.loads(multi_path.read_text(encoding="utf-8"))

    lines = [
        "| 任务 | 单 agent | 多 agent | 多 agent 轮数 |",
        "|---|---|---|---|",
    ]
    s_by_id = {r["id"]: r["passed"] for r in single["results"]}
    m_by_id = {r["id"]: (r["passed"], r.get("rounds", "?")) for r in multi["results"]}
    for tid in s_by_id:
        s_ok = "✅" if s_by_id.get(tid) else "❌"
        if tid in m_by_id:
            m_ok, rounds = m_by_id[tid]
            lines.append(f"| {tid} | {s_ok} | {'✅' if m_ok else '❌'} | {rounds} |")
        else:
            lines.append(f"| {tid} | {s_ok} | - | - |")

    lines.append(
        f"| **合计** | **{single['passed']}/{single['total']}** | "
        f"**{multi['passed']}/{multi['total']}** | |"
    )

    table = "\n".join(lines)
    out = PROJECT_ROOT / "benchmarks" / f"comparison{suffix}.md"
    out.write_text(f"# 单 agent vs 多 agent 对比（{title}）\n\n{table}\n", encoding="utf-8")
    print(table)
    print(f"\n→ {out}")


if __name__ == "__main__":
    main()

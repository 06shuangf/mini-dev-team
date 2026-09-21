"""The four agent nodes: planner, coder, tester, reviewer."""

from __future__ import annotations

from langchain_core.messages import HumanMessage

from . import prompts
from .llm import make_llm
from .parsing import parse_json_object, strip_code_fence
from .sandbox import run_tests
from .state import DevTeamState


def _chat(settings, system: str, user: str, temperature: float = 0.2) -> str:
    llm = make_llm(settings, temperature)
    response = llm.invoke([
        ("system", system),
        HumanMessage(content=user),
    ])
    return response.content


def planner_node(settings):
    def node(state: DevTeamState) -> dict:
        task = state["task"]
        plan = _chat(settings, prompts.PLANNER_SYSTEM, f"任务:\n{task}", temperature=0.1)
        return {
            "plan": plan,
            "rounds": 0,
            "history": {"step": "planner", "plan": plan},
        }

    return node


def coder_node(settings):
    def node(state: DevTeamState) -> dict:
        rounds = state.get("rounds", 0) + 1
        parts = [f"任务:\n{state['task']}", f"\n实现计划:\n{state['plan']}"]

        if state.get("review_comments") or state.get("test_report"):
            parts.append(
                f"\n上一轮测试报告:\n{state.get('test_report', '(未运行)')}\n\n"
                f"审查意见(必须逐条修复):\n{state.get('review_comments', '')}"
            )

        raw = _chat(settings, prompts.CODER_SYSTEM, "\n".join(parts), temperature=0.2)
        data = parse_json_object(raw)
        code = data.get("code", "")
        test_code = data.get("test_code", "")
        if not code or not test_code:
            raise ValueError("coder output missing 'code' or 'test_code'")

        return {
            "code": code,
            "test_code": test_code,
            "rounds": rounds,
            "history": {"step": "coder", "round": rounds, "code": code, "test_code": test_code},
        }

    return node


def tester_node(settings):
    def node(state: DevTeamState) -> dict:
        result = run_tests(state["code"], state["test_code"])

        summary = _chat(
            settings,
            prompts.TESTER_SYSTEM,
            f"pytest 报告:\n{result.report}",
            temperature=0.0,
        )

        return {
            "test_passed": result.passed,
            "test_report": summary if result.passed else f"{summary}\n\n--- 原始报告 ---\n{result.report}",
            "history": {"step": "tester", "passed": result.passed, "report": result.report[:2000]},
        }

    return node


def reviewer_node(settings):
    def node(state: DevTeamState) -> dict:
        user_msg = (
            f"实现计划:\n{state['plan']}\n\n"
            f"代码:\n```python\n{state['code']}\n```\n\n"
            f"测试:\n```python\n{state['test_code']}\n```\n\n"
            f"Tester 报告:\n{state.get('test_report', '(未运行)')}"
        )
        raw = _chat(settings, prompts.REVIEWER_SYSTEM, user_msg, temperature=0.1)
        data = parse_json_object(raw)
        verdict = data.get("verdict", "REJECT").upper()
        approved = verdict == "APPROVE"

        return {
            "review_passed": approved,
            "review_comments": data.get("comments", ""),
            "history": {"step": "reviewer", "verdict": verdict, "comments": data.get("comments", "")},
        }

    return node

"""Graph assembly: planner → coder → tester → reviewer with a reject loop.

Routing rules:
- reviewer APPROVE            → END (accepted)
- reviewer REJECT & rounds<max → coder (revise with comments)
- rounds == max               → END (gave up, report why)
- tests crashed the pipeline   → END (error)
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from .agents import coder_node, planner_node, reviewer_node, tester_node
from .state import DevTeamState


def _route_after_reviewer(state: DevTeamState) -> str:
    if state.get("review_passed"):
        return "end_accepted"
    if state.get("rounds", 0) >= _max_rounds_holder["max"]:
        return "end_review_rejected"
    return "coder"


_max_rounds_holder: dict = {"max": 3}


def _finish_accepted(state: DevTeamState) -> dict:
    return {"final_status": "accepted", "history": {"step": "end", "status": "accepted"}}


def _finish_review_rejected(state: DevTeamState) -> dict:
    return {
        "final_status": "review_rejected_max_rounds",
        "history": {"step": "end", "status": "review_rejected_max_rounds"},
    }


def build_graph(settings):
    """Compile the dev-team graph. `settings` needs glm_* and max_rounds."""
    _max_rounds_holder["max"] = settings.max_rounds

    builder = StateGraph(DevTeamState)
    builder.add_node("planner", planner_node(settings))
    builder.add_node("coder", coder_node(settings))
    builder.add_node("tester", tester_node(settings))
    builder.add_node("reviewer", reviewer_node(settings))
    builder.add_node("finish_accepted", _finish_accepted)
    builder.add_node("finish_review_rejected", _finish_review_rejected)

    builder.add_edge(START, "planner")
    builder.add_edge("planner", "coder")
    builder.add_edge("coder", "tester")
    builder.add_edge("tester", "reviewer")
    builder.add_conditional_edges(
        "reviewer",
        _route_after_reviewer,
        {
            "coder": "coder",
            "end_accepted": "finish_accepted",
            "end_review_rejected": "finish_review_rejected",
        },
    )
    builder.add_edge("finish_accepted", END)
    builder.add_edge("finish_review_rejected", END)

    return builder.compile()

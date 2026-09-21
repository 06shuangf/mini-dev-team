"""Shared state flowing through the dev-team graph."""

from __future__ import annotations

from typing import Annotated, Any, TypedDict


def append_history(history: list[dict[str, Any]], new_items: list[dict[str, Any]] | dict[str, Any]) -> list[dict[str, Any]]:
    """Reducer: append one item or a list of items to the run history."""
    if isinstance(new_items, list):
        return [*history, *new_items]
    return [*history, new_items]


class DevTeamState(TypedDict, total=False):
    """All fields the agents exchange. `history` records every step for the report."""

    task: str                    # the user's coding task
    language: str                # target language, default "python"

    plan: str                    # Planner output (markdown)
    code: str                    # Coder output (python source, no markdown fence)
    test_code: str               # tests written by Coder (pytest style)

    test_passed: bool            # Tester verdict
    test_report: str             # pytest output captured in the sandbox

    review_passed: bool          # Reviewer verdict
    review_comments: str         # Reviewer feedback (sent back to Coder on reject)

    rounds: int                  # current Coder iteration (1-based)
    final_status: str            # "accepted" | "tests_failed_max_rounds" | "review_rejected_max_rounds" | "error"
    history: Annotated[list[dict[str, Any]], append_history]

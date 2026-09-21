"""Offline unit tests: sandbox, parsing, state reducer, graph shape."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from team.parsing import parse_json_object, strip_code_fence  # noqa: E402
from team.sandbox import run_tests  # noqa: E402
from team.state import append_history  # noqa: E402


# ---------- sandbox ----------

GOOD_CODE = """
def add(a: int, b: int) -> int:
    return a + b
"""

GOOD_TESTS = """
from solution import add

def test_add():
    assert add(1, 2) == 3
"""


def test_sandbox_pass():
    r = run_tests(GOOD_CODE, GOOD_TESTS)
    assert r.passed is True
    assert "1 passed" in r.report


def test_sandbox_fail():
    bad = GOOD_TESTS.replace("== 3", "== 4")
    r = run_tests(GOOD_CODE, bad)
    assert r.passed is False


def test_sandbox_blocks_subprocess():
    evil = "import subprocess\ndef f():\n    return subprocess.run(['echo', 'hi'])\n"
    r = run_tests(evil, GOOD_TESTS)
    assert r.passed is False
    assert "SANDBOX REJECTED" in r.report


def test_sandbox_blocks_file_deletion():
    evil = "import os\ndef f():\n    os.remove('x.txt')\n"
    r = run_tests(evil, GOOD_TESTS)
    assert "SANDBOX REJECTED" in r.report


def test_sandbox_blocks_absolute_path():
    evil = "def f():\n    return open('C:/Windows/win.ini')\n"
    r = run_tests(evil, GOOD_TESTS)
    assert "SANDBOX REJECTED" in r.report


def test_sandbox_timeout_infinite_loop():
    loop = "def f():\n    while True:\n        pass\n"
    r = run_tests(loop, "from solution import f\ndef test_t():\n    f()", timeout=5)
    assert r.passed is False
    assert "TIMEOUT" in r.report


# ---------- parsing ----------

def test_parse_plain_json():
    assert parse_json_object('{"code": "x=1", "test_code": "y"}')["code"] == "x=1"


def test_parse_fenced_json():
    raw = '```json\n{"verdict": "APPROVE", "comments": "ok"}\n```'
    assert parse_json_object(raw)["verdict"] == "APPROVE"


def test_parse_json_with_surrounding_prose():
    raw = '好的，以下是结果：\n{"code": "a", "test_code": "b"}\n希望有帮助'
    assert parse_json_object(raw)["code"] == "a"


def test_parse_invalid_raises():
    with pytest.raises(ValueError):
        parse_json_object("not json at all")


def test_strip_fence():
    assert strip_code_fence("```python\nprint(1)\n```") == "print(1)"


# ---------- state reducer ----------

def test_append_history_single_and_list():
    h: list = []
    h = append_history(h, {"step": "planner"})
    h = append_history(h, [{"step": "coder"}, {"step": "tester"}])
    assert [x["step"] for x in h] == ["planner", "coder", "tester"]


# ---------- graph shape ----------

def test_graph_compiles_and_has_loop():
    from team.config import Settings
    from team.graph import build_graph

    settings = Settings(glm_api_key="dummy", glm_base_url="http://x", glm_model="m", max_rounds=3)
    graph = build_graph(settings)
    names = set(graph.get_graph().nodes)
    assert {"planner", "coder", "tester", "reviewer"} <= names
    # the reject loop must allow going back from reviewer to coder
    edges = {(e.source, e.target) for e in graph.get_graph().edges}
    assert ("reviewer", "coder") in edges or any(
        "reviewer" in s and "coder" in t for s, t in edges
    ), f"no reject loop found in edges: {edges}"

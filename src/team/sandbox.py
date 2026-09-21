"""Sandboxed code execution: temp dir + subprocess + timeout.

Runs generated pytest suites in isolation so the Tester agent gets an
objective pass/fail signal. Blocks obvious filesystem escapes; this is a
demo-grade sandbox, not a hardened one (documented in README).
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

FORBIDDEN_PATTERNS = [
    r"\bos\.\s*(remove|renames|rmdir|unlink|system|popen)",
    r"\bshutil\.\s*rmtree",
    r"\bsubprocess\b",
    r"\bsocket\b",
    r"\bopen\s*\(\s*['\"][A-Za-z]:",   # absolute windows paths
    r"\bopen\s*\(\s*['\"]/",            # absolute posix paths
    r"\b__import__\s*\(\s*['\"](os|sys|subprocess|shutil|socket)",
]

_TIMEOUT_SECONDS = 30


@dataclass
class TestResult:
    passed: bool
    report: str
    stdout_tail: str = ""


def _static_check(code: str) -> str | None:
    """Return a rejection reason if the code matches forbidden patterns."""
    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, code):
            return f"forbidden pattern detected: {pattern}"
    return None


def run_tests(solution_code: str, test_code: str, timeout: int = _TIMEOUT_SECONDS) -> TestResult:
    """Write solution + tests into a temp dir and run pytest in a subprocess."""
    reason = _static_check(solution_code) or _static_check(test_code)
    if reason:
        return TestResult(
            passed=False,
            report=f"SANDBOX REJECTED: {reason}",
        )

    with tempfile.TemporaryDirectory(prefix="mdt_sandbox_") as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "solution.py").write_text(solution_code, encoding="utf-8")
        (tmp_path / "test_solution.py").write_text(test_code, encoding="utf-8")

        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "test_solution.py", "-q", "--no-header", "--tb=short"],
                cwd=tmp_path,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return TestResult(passed=False, report=f"TIMEOUT after {timeout}s (possible infinite loop)")

        combined = (proc.stdout or "") + (proc.stderr or "")
        passed = proc.returncode == 0 and "passed" in combined
        return TestResult(passed=passed, report=combined.strip()[-4000:] or "(no output)")

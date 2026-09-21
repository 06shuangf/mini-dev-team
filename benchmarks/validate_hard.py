"""Validate hard-task hidden tests against handwritten reference solutions.

A hidden test suite is only usable if a correct implementation passes it.
This script is offline (no LLM) and exits nonzero if any suite fails.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from benchmarks.hard_tasks import HARD_TASKS  # noqa: E402
from team.sandbox import run_tests  # noqa: E402

REFERENCES: dict[str, str] = {
    "nth_weekday": '''
import datetime, calendar
def nth_weekday(year, month, weekday, n):
    first = datetime.date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    if n == -1:
        last_day = (datetime.date(year, 12, 31) if month == 12
                    else datetime.date(year, month + 1, 1) - datetime.timedelta(days=1))
        back = (last_day.weekday() - weekday) % 7
        return last_day - datetime.timedelta(days=back)
    day = 1 + offset + (n - 1) * 7
    if day > calendar.monthrange(year, month)[1]:
        raise ValueError("no such weekday")
    return datetime.date(year, month, day)
''',
    "phone_combinations": '''
from itertools import product
M = {"2": "abc", "3": "def", "4": "ghi", "5": "jkl",
     "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz"}
def phone_combinations(digits):
    if not digits or any(d not in M for d in digits):
        return []
    return sorted("".join(p) for p in product(*(M[d] for d in digits)))
''',
    "interval_merge": '''
def merge_intervals(intervals):
    if not intervals:
        return []
    xs = sorted(intervals)
    out = [list(xs[0])]
    for s, e in xs[1:]:
        if s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
''',
    "run_length_variants": '''
def look_andsay(seq):
    cur = "1"
    for i in range(len(seq)):
        if i > 0:
            nxt = ""
            j = 0
            while j < len(cur):
                k = j
                while k < len(cur) and cur[k] == cur[j]:
                    k += 1
                nxt += str(k - j) + cur[j]
                j = k
            cur = nxt
        if seq[i] != cur:
            return (False, i)
    return (True, 0)
''',
    "spiral_order": '''
def spiral_order(matrix):
    if not matrix:
        return []
    res = []
    top, bottom = 0, len(matrix) - 1
    left, right = 0, len(matrix[0]) - 1
    while top <= bottom and left <= right:
        for c in range(left, right + 1):
            res.append(matrix[top][c])
        top += 1
        for r in range(top, bottom + 1):
            res.append(matrix[r][right])
        right -= 1
        if top <= bottom:
            for c in range(right, left - 1, -1):
                res.append(matrix[bottom][c])
            bottom -= 1
        if left <= right:
            for r in range(bottom, top - 1, -1):
                res.append(matrix[r][left])
            left += 1
    return res
''',
    "title_case": '''
import re
# well-known acronym list; unknown short tokens (<=4 chars) stay upper too
ACRONYMS = {"http", "https", "id", "url", "api", "sql", "html", "css", "json", "xml", "cpu", "os"}
def smart_title(s):
    s = s.strip("_-")
    words = []
    for p in re.split(r"[-_]+", s):
        if not p:
            continue
        if p.isupper():
            words.append(p)
            continue
        for tok in re.findall(r"[A-Z]+(?![a-z])|[A-Z][a-z]*|[a-z]+|[0-9]+", p):
            if tok.isdigit():
                words.append(tok)
            elif tok.isupper():
                words.append(tok)
            elif tok.lower() in ACRONYMS:
                words.append(tok.upper())
            else:
                words.append(tok.capitalize())
    return " ".join(words)
''',
    "csv_parser": '''
def parse_csv(text):
    if text == "":
        return []
    rows = []
    row, field, in_q, i = [], "", False, 0
    q = chr(34)
    while i < len(text):
        c = text[i]
        if in_q:
            if c == q:
                if i + 1 < len(text) and text[i + 1] == q:
                    field += q
                    i += 2
                    continue
                in_q = False
                i += 1
                continue
            field += c
            i += 1
            continue
        if c == q:
            in_q = True
            i += 1
            continue
        if c == ",":
            row.append(field)
            field = ""
            i += 1
            continue
        if c == "\\n":
            row.append(field)
            rows.append(row)
            row, field = [], ""
            i += 1
            continue
        field += c
        i += 1
    if field or row:
        row.append(field)
        rows.append(row)
    return rows
''',
    "modular_pow_matrix": '''
def fib_mod(n, m):
    def fib_pair(k):
        if k == 0:
            return (0 % m, 1 % m)
        a, b = fib_pair(k >> 1)
        c = a * ((2 * b - a) % m) % m
        d = (a * a + b * b) % m
        if k & 1:
            return (d, (c + d) % m)
        return (c, d)
    return fib_pair(n)[0]
''',
    "json_path": '''
import re
def query(data, path):
    if path == "":
        return data
    cur = data
    for m in re.finditer(r"([^.\\[\\]]+)|\\[(\\d+)\\]", path):
        key, idx = m.group(1), m.group(2)
        if key is not None:
            if isinstance(cur, dict) and key in cur:
                cur = cur[key]
            else:
                return None
        else:
            i = int(idx)
            if isinstance(cur, list) and 0 <= i < len(cur):
                cur = cur[i]
            else:
                return None
    return cur
''',
    "datetime_arithmetic": '''
import datetime
def business_days_between(start, end, holidays):
    d1 = datetime.date.fromisoformat(start)
    d2 = datetime.date.fromisoformat(end)
    if d1 > d2:
        d1, d2 = d2, d1
    hs = {datetime.date.fromisoformat(h) for h in holidays}
    days = 0
    cur = d1
    while cur <= d2:
        if cur.weekday() < 5 and cur not in hs:
            days += 1
        cur += datetime.timedelta(days=1)
    return days
''',
}


def main() -> None:
    ok = 0
    for task in HARD_TASKS:
        ref = REFERENCES[task["id"]]
        result = run_tests(ref, task["hidden_tests"].strip())
        mark = "OK " if result.passed else "BAD"
        if not result.passed:
            print(f"{mark} {task['id']}\n{result.report[:600]}\n")
        else:
            print(f"{mark} {task['id']}")
        ok += result.passed
    print(f"\n{ok}/{len(HARD_TASKS)} hidden-test suites validated")
    sys.exit(0 if ok == len(HARD_TASKS) else 1)


if __name__ == "__main__":
    main()

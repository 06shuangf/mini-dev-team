"""Benchmark tasks for the single-vs-multi agent comparison.

Each task is small (<= 100 lines), pure standard library, and has a hidden
verification test written by humans — the model never sees these. A run
counts as PASS only if the hidden tests pass in the sandbox.
"""

TASKS = [
    {
        "id": "palindrome",
        "task": "实现函数 is_palindrome(s: str) -> bool：忽略大小写和非字母数字字符后判断 s 是否回文。",
        "hidden_tests": """
from solution import is_palindrome

def test_simple():
    assert is_palindrome("racecar") is True

def test_mixed_case():
    assert is_palindrome("RaceCar") is True

def test_ignore_non_alnum():
    assert is_palindrome("A man, a plan, a canal: Panama") is True

def test_not_palindrome():
    assert is_palindrome("hello") is False

def test_empty():
    assert is_palindrome("") is True
""",
    },
    {
        "id": "fizzbuzz",
        "task": "实现函数 fizzbuzz(n: int) -> list[str]：返回 1..n 的 FizzBuzz 结果，3 的倍数为 Fizz，5 的倍数为 Buzz，15 的倍数为 FizzBuzz，其余为数字字符串。",
        "hidden_tests": """
from solution import fizzbuzz

def test_basic():
    assert fizzbuzz(15) == ["1","2","Fizz","4","Buzz","Fizz","7","8","Fizz","Buzz","11","Fizz","13","14","FizzBuzz"]

def test_one():
    assert fizzbuzz(1) == ["1"]
""",
    },
    {
        "id": "word_frequency",
        "task": "实现函数 top_words(text: str, k: int) -> list[str]：统计 text 中单词（按空白分割、忽略大小写）出现次数，返回出现次数最高的前 k 个单词，按 (次数降序, 单词字母序) 排列。",
        "hidden_tests": """
from solution import top_words

def test_basic():
    assert top_words("the quick the lazy the dog", 2) == ["the", "dog"]

def test_tie_alpha():
    assert top_words("b a b a c", 2) == ["a", "b"]

def test_k_larger_than_distinct():
    assert top_words("x y", 5) == ["x", "y"]
""",
    },
    {
        "id": "matrix_transpose",
        "task": "实现函数 transpose(matrix: list[list[int]]) -> list[list[int]]：返回矩阵的转置。保证输入非空且各行长度一致。",
        "hidden_tests": """
from solution import transpose

def test_square():
    assert transpose([[1, 2], [3, 4]]) == [[1, 3], [2, 4]]

def test_rect():
    assert transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]

def test_single():
    assert transpose([[7]]) == [[7]]
""",
    },
    {
        "id": "roman_numerals",
        "task": "实现函数 to_roman(n: int) -> str：把 1..3999 的整数转为罗马数字。",
        "hidden_tests": """
from solution import to_roman

def test_one():
    assert to_roman(1) == "I"

def test_nineteen():
    assert to_roman(19) == "XIX"

def test_1994():
    assert to_roman(1994) == "MCMXCIV"

def test_3999():
    assert to_roman(3999) == "MMMCMXCIX"
""",
    },
    {
        "id": "balanced_brackets",
        "task": "实现函数 is_balanced(s: str) -> bool：判断字符串中的圆括号、方括号、花括号是否正确配对嵌套（忽略其他字符）。",
        "hidden_tests": """
from solution import is_balanced

def test_ok():
    assert is_balanced("([{}])") is True

def test_wrong_order():
    assert is_balanced("([)]") is False

def test_unclosed():
    assert is_balanced("((") is False

def test_empty():
    assert is_balanced("") is True

def test_ignores_other_chars():
    assert is_balanced("a[b]{c}") is True
""",
    },
    {
        "id": "flatten",
        "task": "实现函数 flatten(nested) -> list：把任意深度嵌套的列表拍平成一维列表（不能用 recursion 之外的库）。",
        "hidden_tests": """
from solution import flatten

def test_nested():
    assert flatten([1, [2, [3, [4]]], 5]) == [1, 2, 3, 4, 5]

def test_empty():
    assert flatten([]) == []
    assert flatten([[], [[]]]) == []
""",
    },
    {
        "id": "date_days",
        "task": "实现函数 days_between(d1: str, d2: str) -> int：输入两个 'YYYY-MM-DD' 日期字符串，返回相差的天数（绝对值）。",
        "hidden_tests": """
from solution import days_between

def test_same():
    assert days_between("2026-01-01", "2026-01-01") == 0

def test_order_independent():
    assert days_between("2026-01-01", "2026-01-31") == 30
    assert days_between("2026-01-31", "2026-01-01") == 30

def test_across_month():
    assert days_between("2026-02-28", "2026-03-01") == 1
""",
    },
    {
        "id": "caesar_cipher",
        "task": "实现函数 caesar(text: str, shift: int) -> str：对英文字母做凯撒移位（保留大小写，非字母不变），shift 可为负数或超过 26。",
        "hidden_tests": """
from solution import caesar

def test_shift():
    assert caesar("abc", 2) == "cde"

def test_case_and_wrap():
    assert caesar("XyZ", 3) == "AbC"

def test_non_alpha():
    assert caesar("a b!", 1) == "b c!"

def test_negative():
    assert caesar("cde", -2) == "abc"
""",
    },
    {
        "id": "running_median",
        "task": "实现函数 running_median(nums: list[int]) -> list[float]：依次读入每个数后返回当前中位数列表（偶数个时取中间两数平均值）。",
        "hidden_tests": """
from solution import running_median

def test_odd():
    assert running_median([2, 1, 5]) == [2.0, 1.5, 2.0]

def test_even():
    assert running_median([1, 2, 3, 4]) == [1.0, 1.5, 2.0, 2.5]

def test_single():
    assert running_median([9]) == [9.0]
""",
    },
]

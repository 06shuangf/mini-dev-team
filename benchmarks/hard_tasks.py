"""Hard benchmark tasks designed to raise first-attempt failure rates.

Each task is a single-module standard-library problem with hidden tests.
Difficulty levers: tricky edge cases, exact-format output, stateful parsing,
math edge cases, and specification constraints models often miss.
"""

HARD_TASKS = [
    {
        "id": "nth_weekday",
        "task": (
            "实现函数 nth_weekday(year: int, month: int, weekday: int, n: int) -> datetime.date："
            "返回该年该月第 n 个 weekday（0=周一..6=周日）的日期。"
            "n=-1 表示该月最后一个 weekday。无解（如下个月不存在第 5 个周一）时抛出 ValueError。"
            "函数内不允许遍历整月日期，必须用公式计算。"
        ),
        "hidden_tests": """
import datetime
import pytest
from solution import nth_weekday

def test_second_tuesday():
    assert nth_weekday(2026, 9, 1, 2) == datetime.date(2026, 9, 8)

def test_last_friday():
    assert nth_weekday(2026, 9, 4, -1) == datetime.date(2026, 9, 25)

def test_fifth_tuesday_when_exists():
    # 2026-09 has Tuesdays on 1,8,15,22,29
    assert nth_weekday(2026, 9, 1, 5) == datetime.date(2026, 9, 29)

def test_fifth_missing_raises():
    with pytest.raises(ValueError):
        nth_weekday(2026, 9, 4, 5)  # Fridays: 4,11,18,25 only

def test_first():
    assert nth_weekday(2024, 2, 3, 1) == datetime.date(2024, 2, 1)  # Thu
""",
    },
    {
        "id": "phone_combinations",
        "task": (
            "实现函数 phone_combinations(digits: str) -> list[str]：电话九宫格键盘字母组合（2=abc,3=def,"
            "ghi=4,jkl=5,mno=6,pqrs=7,tuv=8,wxyz=9）。空串或含非数字字符时返回空列表。"
            "结果必须按字典序排列，且 0 和 1 视为非法输入。"
        ),
        "hidden_tests": """
from solution import phone_combinations

def test_order_is_lexicographic():
    assert phone_combinations("23") == ["ad","ae","af","bd","be","bf","cd","ce","cf"]

def test_single_digit():
    assert phone_combinations("2") == ["a","b","c"]

def test_empty():
    assert phone_combinations("") == []

def test_zero_invalid():
    assert phone_combinations("20") == []
    assert phone_combinations("1") == []
""",
    },
    {
        "id": "interval_merge",
        "task": (
            "实现函数 merge_intervals(intervals: list[list[int]]) -> list[list[int]]：合并重叠/相邻的闭区间"
            "（相邻指 [1,2] 与 [3,4] 不合并，但 [1,2] 与 [2,3] 必须合并为 [1,3]）。"
            "输入不保证有序、可能为空；结果按起点升序，且每个区间内 start<end。"
        ),
        "hidden_tests": """
from solution import merge_intervals

def test_touching_merges():
    assert merge_intervals([[1,2],[2,3]]) == [[1,3]]

def test_overlap():
    assert merge_intervals([[1,4],[2,3]]) == [[1,4]]

def test_unsorted_input():
    assert merge_intervals([[5,6],[1,3],[2,4]]) == [[1,4],[5,6]]

def test_empty():
    assert merge_intervals([]) == []

def test_gap_not_merged():
    assert merge_intervals([[1,2],[3,4]]) == [[1,2],[3,4]]
""",
    },
    {
        "id": "run_length_variants",
        "task": (
            "实现函数 look_andsay(seq: list[str]) -> tuple[int, int]：给定 '1' 的 look-and-say 序列前若干项"
            "（如 ['1','11','21','1211','111221']），判断该列表是否严格是这个序列的前缀，是则返回 (True, 0)，"
            "否则返回 (False, k)，k 为第一个不匹配项的下标。允许输入为空列表（返回 (True, 0)）。"
            "look-and-say：下一项 = 逐段读出上一项（'1211' -> 一个1一个2两个1 -> '111221'）。"
        ),
        "hidden_tests": """
from solution import look_andsay

def test_valid_prefix():
    assert look_andsay(['1','11','21','1211','111221','312211']) == (True, 0)

def test_first_item_wrong():
    assert look_andsay(['2']) == (False, 0)

def test_breaks_at_index():
    # '1113213211' is correct next term; feed wrong one
    assert look_andsay(['1','11','21','1211','111221','312212']) == (False, 5)

def test_empty():
    assert look_andsay([]) == (True, 0)
""",
    },
    {
        "id": "spiral_order",
        "task": (
            "实现函数 spiral_order(matrix: list[list[int]]) -> list[int]：按顺时针螺旋顺序返回矩阵所有元素。"
            "必须处理非空方阵、行数≠列数的矩形、单行、单列、以及空矩阵（返回 []）。"
            "不允许使用 numpy。"
        ),
        "hidden_tests": """
from solution import spiral_order

def test_rect():
    assert spiral_order([[1,2,3],[4,5,6],[7,8,9],[10,11,12]]) == [1,2,3,6,9,12,11,10,7,4,5,8]

def test_square():
    assert spiral_order([[1,2],[3,4]]) == [1,2,4,3]

def test_single_row():
    assert spiral_order([[1,2,3]]) == [1,2,3]

def test_single_col():
    assert spiral_order([[1],[2],[3]]) == [1,2,3]

def test_empty():
    assert spiral_order([]) == []
""",
    },
    {
        "id": "title_case",
        "task": (
            "实现函数 smart_title(s: str) -> str：把下划线/横线分隔的标识符转为 Title Case 并用空格连接。"
            "常见技术缩写词（HTTP、ID、URL、API、SQL、JSON、XML、HTML、CSS、CPU、OS，大小写不敏感）保持全大写"
            "（'http_server' -> 'HTTP Server'，'user_id' -> 'User ID'）；已是驼峰的部分拆成单词（'getUserID' -> "
            "'Get User ID'）；连续分隔符视为一个；首尾分隔符忽略；纯数字段保持原样。"
        ),
        "hidden_tests": """
from solution import smart_title

def test_snake():
    assert smart_title('http_server') == 'HTTP Server'

def test_multiple_seps():
    assert smart_title('a--b__c') == 'A B C'

def test_leading_trailing():
    assert smart_title('_hello_world_') == 'Hello World'

def test_camel():
    assert smart_title('getUserID') == 'Get User ID'

def test_mixed():
    assert smart_title('parseHTTPResponse_code') == 'Parse HTTP Response Code'
""",
    },
    {
        "id": "csv_parser",
        "task": (
            "实现函数 parse_csv(text: str) -> list[list[str]]：解析带引号字段的 CSV 文本，规则："
            "字段可用双引号包裹，包裹后的字段可含逗号；引号内出现两个连续双引号表示一个字面双引号；"
            "行分隔符是 \\n；最后一行可以没有换行符；空文本返回 []。不允许使用 csv 模块。"
        ),
        "hidden_tests": """
from solution import parse_csv

def test_basic():
    assert parse_csv('a,b,c') == [['a','b','c']]

def test_quoted_comma():
    assert parse_csv('"a,b",c') == [['a,b','c']]

def test_escaped_quote():
    q = chr(34)  # double quote
    src_line = q + 'say ' + q + q + 'hi' + q + q + q + ',x'
    expected = [['say ' + q + 'hi' + q, 'x']]
    assert parse_csv(src_line) == expected

def test_multiline_and_no_trailing_newline():
    assert parse_csv('a,b\\n"c,d",e') == [['a','b'],['c,d','e']]

def test_empty():
    assert parse_csv('') == []
""",
    },
    {
        "id": "modular_pow_matrix",
        "task": (
            "实现函数 fib_mod(n: int, m: int) -> int：计算斐波那契数 F(n) 除以 m 的余数，"
            "0<=n<=10**18，必须用快速倍增/矩阵幂（O(log n)），朴素迭代会超时（会被 10**18 量级的输入检验耗时）。"
            "约定 F(0)=0, F(1)=1，m>=1。"
        ),
        "hidden_tests": """
from solution import fib_mod

def test_small():
    assert [fib_mod(i, 1000) for i in range(10)] == [0,1,1,2,3,5,8,13,21,34]

def test_pisano():
    assert fib_mod(10, 2) == 1   # F(10)=55

def test_huge():
    # F(10**18) mod 998244353 — must return within seconds
    r = fib_mod(10**18, 998244353)
    assert isinstance(r, int) and 0 <= r < 998244353

def test_zero_mod():
    assert fib_mod(5, 1) == 0
""",
    },
    {
        "id": "json_path",
        "task": (
            "实现函数 query(data, path: str)：对嵌套 dict/list 数据支持点路径查询，规则："
            "'a.b' 逐层取 dict 键；'items[0].name' 支持列表下标（仅非负整数）；任何一层不存在或类型不符返回 None；"
            "路径空串返回 data 本身。不允许使用 jsonpath 库。"
        ),
        "hidden_tests": """
from solution import query

DATA = {'a': {'b': 1}, 'items': [{'name': 'x'}, {'name': 'y'}]}

def test_dict_chain():
    assert query(DATA, 'a.b') == 1

def test_index():
    assert query(DATA, 'items[1].name') == 'y'

def test_missing():
    assert query(DATA, 'a.z') is None
    assert query(DATA, 'items[9].name') is None

def test_empty_path():
    assert query(DATA, '') == DATA

def test_type_mismatch():
    assert query(DATA, 'a.b.c') is None  # 1 is not a dict
""",
    },
    {
        "id": "datetime_arithmetic",
        "task": (
            "实现函数 business_days_between(start: str, end: str, holidays: list[str]) -> int："
            "计算两个 'YYYY-MM-DD' 日期之间（含两端）的工作日天数（周一到周五），holidays 是假日字符串列表"
            "（假日即使落在周末也不减分、落在工作日则不计入）。start 可以晚于 end，此时取绝对值。"
            "必须使用 datetime 标准库，不允许硬编码年份表。"
        ),
        "hidden_tests": """
from solution import business_days_between

def test_mon_to_fri():
    # 2026-09-21(Mon) .. 2026-09-25(Fri) = 5 workdays
    assert business_days_between('2026-09-21', '2026-09-25', []) == 5

def test_weekend_only():
    assert business_days_between('2026-09-26', '2026-09-27', []) == 0

def test_reverse_order():
    assert business_days_between('2026-09-25', '2026-09-21', []) == 5

def test_holiday_on_workday():
    assert business_days_between('2026-09-21', '2026-09-25', ['2026-09-23']) == 4

def test_holiday_on_weekend_ignored():
    assert business_days_between('2026-09-21', '2026-09-25', ['2026-09-26']) == 5
""",
    },
]

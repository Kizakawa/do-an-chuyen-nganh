import json
import math

from app.judging.comparison import stdio_outputs_equal, values_equal
from app.problems.catalog import ALL_PROBLEMS, CORE_PROBLEMS


def p01(numbers: list[int]) -> int:
    return sum(numbers)


def p02(numbers: list[int]) -> int:
    return sum(number % 2 == 0 for number in numbers)


def p03(numbers: list[int]) -> int | None:
    return max(numbers) if numbers else None


def p04(text: str) -> str:
    return "".join(reversed(text))


def p05(text: str) -> bool:
    return all(text[index] == text[-index - 1] for index in range(len(text) // 2))


def p06(n: int) -> int:
    return math.prod(range(1, n + 1))


def p07(n: int) -> int:
    sequence = [0, 1]
    for _ in range(n):
        sequence.append(sequence[-1] + sequence[-2])
    return sequence[n]


def p08(n: int) -> bool:
    return n >= 2 and all(n % divisor for divisor in range(2, math.isqrt(n) + 1))


def p09(a: int, b: int) -> int:
    return math.gcd(a, b)


def p10(items: list[int]) -> list[int]:
    return list(dict.fromkeys(items))


def p11(numbers: list[int]) -> int | None:
    values = sorted(set(numbers))
    return values[-2] if len(values) >= 2 else None


def p12(left: list[int], right: list[int]) -> list[int]:
    return sorted(left + right)


def p13(items: list[int], target: int) -> int:
    return items.index(target) if target in items else -1


def p14(text: str) -> dict[str, int]:
    return {character: text.count(character) for character in dict.fromkeys(text)}


def p15(n: int) -> int:
    return sum(map(int, str(abs(n))))


def p16(text: str) -> str:
    return " ".join(text.split())


def p17(left: list[int], right: list[int]) -> list[int]:
    return list(dict.fromkeys(item for item in left if item in right))


def p18(matrix: list[list[int]]) -> int:
    return sum(row[index] for index, row in enumerate(matrix))


def p19(text: str) -> int:
    return sum(1 for part in text.split() if part)


def p20(text: str) -> bool:
    opening = "([{"
    closing = ")]}"
    stack: list[str] = []
    for character in text:
        if character in opening:
            stack.append(character)
        elif character in closing:
            if not stack or opening.index(stack.pop()) != closing.index(character):
                return False
    return not stack


def p21(numbers: list[int], k: int) -> int | None:
    if k <= 0 or k > len(numbers):
        return None
    return max(sum(numbers[i : i + k]) for i in range(len(numbers) - k + 1))


def p22(words: list[str]) -> list[list[str]]:
    grouped: dict[tuple[str, ...], list[str]] = {}
    for w in words:
        grouped.setdefault(tuple(sorted(w)), []).append(w)
    return list(grouped.values())


def p23(intervals: list[list[int]]) -> list[list[int]]:
    res: list[list[int]] = []
    for start, end in sorted(intervals):
        if not res or start > res[-1][1]:
            res.append([start, end])
        else:
            res[-1][1] = max(res[-1][1], end)
    return res


def p24(tokens: list[str]) -> int:
    st: list[int] = []
    for tok in tokens:
        if tok == "+":
            b, a = st.pop(), st.pop()
            st.append(a + b)
        elif tok == "-":
            b, a = st.pop(), st.pop()
            st.append(a - b)
        elif tok == "*":
            b, a = st.pop(), st.pop()
            st.append(a * b)
        elif tok == "/":
            b, a = st.pop(), st.pop()
            st.append(int(a / b))
        else:
            st.append(int(tok))
    return st[-1]


def d01(numbers: list[int]) -> float:
    return round(sum(numbers) / len(numbers), 2) if numbers else 0.0


def d02(numbers: list[int]) -> list[int]:
    return [x for x in numbers if x >= 0]


def d03(numbers: list[int], target: int) -> int:
    import bisect

    idx = bisect.bisect_left(numbers, target)
    return idx if idx < len(numbers) and numbers[idx] == target else -1


def d04(text: str) -> str:
    import itertools

    return "".join(f"{ch}{sum(1 for _ in grp)}" for ch, grp in itertools.groupby(text))


def ps01(numbers: list[int]) -> list[int]:
    return [x * 2 for x in numbers if x > 0]


def ps02(text: str) -> str | None:
    if not text:
        return None
    from collections import Counter

    counts = Counter(text)
    max_freq = max(counts.values())
    for ch in text:
        if counts[ch] == max_freq:
            return ch
    return None


def ps03(text: str) -> str:
    return " ".join(reversed(text.split()))


def ps04(numbers: list[int], target: int) -> list[int] | None:
    for j in range(len(numbers)):
        for i in range(j):
            if numbers[i] + numbers[j] == target:
                return [i, j]
    return None


def io01(stdin_text: str) -> str:
    a, b = map(int, stdin_text.split())
    return f"{a + b}\n{a - b}\n{a * b}\n"


def io02(stdin_text: str) -> str:
    s = float(stdin_text.strip())
    if s < 0 or s > 10:
        return "Khong hop le\n"
    if s >= 8.5:
        return "Gioi\n"
    if s >= 7.0:
        return "Kha\n"
    if s >= 5.0:
        return "Trung binh\n"
    return "Yeu\n"


def io03(stdin_text: str) -> str:
    lines = stdin_text.splitlines()
    n = int(lines[0].strip())
    nums = list(map(int, lines[1].split()))[:n] if n > 0 else []
    return f"{sum(1 for x in nums if x > 0)} {sum(x for x in nums if x % 2 == 0)}\n"


def io04(stdin_text: str) -> str:
    return " ".join(w.capitalize() for w in stdin_text.split()) + "\n"


ORACLES = {
    **{
        f"P{index:02}": oracle
        for index, oracle in enumerate(
            [
                p01,
                p02,
                p03,
                p04,
                p05,
                p06,
                p07,
                p08,
                p09,
                p10,
                p11,
                p12,
                p13,
                p14,
                p15,
                p16,
                p17,
                p18,
                p19,
                p20,
            ],
            start=1,
        )
    },
    "P21": p21,
    "P22": p22,
    "P23": p23,
    "P24": p24,
    "D01": d01,
    "D02": d02,
    "D03": d03,
    "D04": d04,
    "PS01": ps01,
    "PS02": ps02,
    "PS03": ps03,
    "PS04": ps04,
    "IO01": io01,
    "IO02": io02,
    "IO03": io03,
    "IO04": io04,
}


def test_catalog_has_36_complete_unique_problems_and_20_core_first() -> None:
    assert len(CORE_PROBLEMS) == 20
    assert [item["source_key"] for item in CORE_PROBLEMS] == [
        f"P{index:02}" for index in range(1, 21)
    ]
    assert [item["source_key"] for item in ALL_PROBLEMS[:20]] == [
        f"P{index:02}" for index in range(1, 21)
    ]
    assert len(ALL_PROBLEMS) == 36
    assert len({item["slug"] for item in ALL_PROBLEMS}) == 36
    assert len({item["source_key"] for item in ALL_PROBLEMS}) == 36
    assert len({item["function_name"] for item in ALL_PROBLEMS}) == 36

    levels = {item["difficulty_level"] for item in ALL_PROBLEMS}
    types = {item["exercise_type"] for item in ALL_PROBLEMS}
    io_modes = {item.get("io_mode", "function") for item in ALL_PROBLEMS}
    assert levels == {"L1", "L2", "L3", "L4"}
    assert types == {"coding", "debugging", "parsons"}
    assert io_modes == {"function", "stdio"}


def test_every_problem_has_eight_verified_json_tests() -> None:
    for item in ALL_PROBLEMS:
        tests = item["tests"]
        assert len(tests) == 8, item["source_key"]
        assert [test["test_index"] for test in tests] == list(range(1, 9))
        assert sum(test["is_public"] for test in tests) == 3
        oracle = ORACLES[item["source_key"]]
        io_mode = item.get("io_mode", "function")
        for test in tests:
            json.dumps(test["args"], ensure_ascii=False, allow_nan=False)
            json.dumps(test["expected"], ensure_ascii=False, allow_nan=False)
            if io_mode == "stdio":
                assert stdio_outputs_equal(oracle(*test["args"]), test["expected"]), (
                    item["source_key"],
                    test["test_index"],
                )
            else:
                assert oracle(*test["args"]) == test["expected"], (
                    item["source_key"],
                    test["test_index"],
                )


def test_reference_and_wrong_samples_match_declared_outcomes() -> None:
    import contextlib
    import copy
    import io
    import sys

    def run_stdio_snippet(code: str, stdin_text: str) -> str:
        compiled = compile(code, "<stdio-test>", "exec")
        buf = io.StringIO()
        old_stdin = sys.stdin
        sys.stdin = io.StringIO(stdin_text)
        try:
            with contextlib.redirect_stdout(buf):
                exec(compiled, {"__name__": "__main__"})
        finally:
            sys.stdin = old_stdin
        return buf.getvalue()

    for item in ALL_PROBLEMS:
        io_mode = item.get("io_mode", "function")
        if io_mode == "stdio":
            for test in item["tests"]:
                actual = run_stdio_snippet(item["reference_code"], test["args"][0])
                assert stdio_outputs_equal(actual, test["expected"]), (
                    item["source_key"],
                    test["test_index"],
                    actual,
                    test["expected"],
                )
            assert item["wrong_samples"]
            for sample in item["wrong_samples"]:
                actual_failed: list[int] = []
                for test in item["tests"]:
                    try:
                        val = run_stdio_snippet(sample["source_code"], test["args"][0])
                        if not stdio_outputs_equal(val, test["expected"]):
                            actual_failed.append(test["test_index"])
                    except Exception:
                        actual_failed.append(test["test_index"])
                assert actual_failed == sorted(sample["expected_failed_test_indexes"]), (
                    item["source_key"],
                    actual_failed,
                    sample["expected_failed_test_indexes"],
                )
            continue

        ref_ns: dict = {}
        exec(compile(item["reference_code"], f"<{item['source_key']}-ref>", "exec"), ref_ns)
        ref_fn = ref_ns[item["function_name"]]
        for test in item["tests"]:
            actual = json.loads(
                json.dumps(ref_fn(*copy.deepcopy(test["args"])), ensure_ascii=False, allow_nan=False)
            )
            assert values_equal(actual, test["expected"]), (
                item["source_key"],
                test["test_index"],
            )

        assert item["wrong_samples"]
        for sample in item["wrong_samples"]:
            wrong_ns: dict = {}
            exec(compile(sample["source_code"], f"<{item['source_key']}-wrong>", "exec"), wrong_ns)
            wrong_fn = wrong_ns[item["function_name"]]
            actual_failed = []
            for test in item["tests"]:
                try:
                    val = json.loads(
                        json.dumps(
                            wrong_fn(*copy.deepcopy(test["args"])),
                            ensure_ascii=False,
                            allow_nan=False,
                        )
                    )
                    if not values_equal(val, test["expected"]):
                        actual_failed.append(test["test_index"])
                except Exception:
                    actual_failed.append(test["test_index"])
            assert actual_failed == sorted(sample["expected_failed_test_indexes"]), (
                item["source_key"],
                actual_failed,
                sample["expected_failed_test_indexes"],
            )


def test_parsons_blocks_and_debugging_starters_are_well_formed() -> None:
    for item in ALL_PROBLEMS:
        if item["exercise_type"] == "debugging":
            assert item["starter_code"], item["source_key"]
            compile(item["starter_code"], f"<{item['source_key']}-starter>", "exec")
        elif item["exercise_type"] == "parsons":
            blocks = item["exercise_config"].get("blocks", [])
            assert len(blocks) >= 5, item["source_key"]
            non_distractors = [b for b in blocks if "distractor_hint" not in b]
            distractors = [b for b in blocks if "distractor_hint" in b]
            assert distractors, f"{item['source_key']} should include at least 1 distractor"
            ref_lines = {line.strip() for line in item["reference_code"].strip().splitlines()}
            block_lines = {b["code"].strip() for b in non_distractors}
            assert block_lines == ref_lines, item["source_key"]


if __name__ == "__main__":
    test_catalog_has_36_complete_unique_problems_and_20_core_first()
    test_every_problem_has_eight_verified_json_tests()
    test_reference_and_wrong_samples_match_declared_outcomes()
    test_parsons_blocks_and_debugging_starters_are_well_formed()
    print("PASS catalog: 36 problems, 288 independently verified tests")

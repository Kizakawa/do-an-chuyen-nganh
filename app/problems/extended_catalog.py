"""Bộ 12 bài tập mở rộng đa cấp độ (L1->L4) và đa dạng hình thức (Coding L3-L4, Debugging, Parsons)."""

from __future__ import annotations

from typing import Any


def _case(args: list[Any], expected: Any, purpose: str) -> tuple[list[Any], Any, str]:
    return args, expected, purpose


def _extended_problem(
    *,
    code: str,
    slug_name: str,
    title: str,
    function_name: str,
    signature: str,
    statement: str,
    constraints: str,
    reference_code: str,
    wrong_code: str,
    expected_failed: list[int],
    cases: list[tuple[list[Any], Any, str]],
    difficulty_level: str,
    exercise_type: str,
    topic_slug: str,
    bloom_level: str,
    xp_reward: int,
    estimated_minutes: int,
    curriculum_order: int,
    lesson_summary: str,
    starter_code: str | None = None,
    exercise_config: dict[str, Any] | None = None,
    io_mode: str = "function",
) -> dict[str, Any]:
    assert len(cases) == 8
    return {
        "slug": f"{code.lower()}-{slug_name}",
        "source_name": "self_authored",
        "source_key": code,
        "version": 1,
        "test_version": 1,
        "is_published": True,
        "title": title,
        "statement": statement,
        "function_name": function_name,
        "function_signature": signature,
        "constraints_text": constraints,
        "reference_code": reference_code.strip() + "\n",
        "difficulty_level": difficulty_level,
        "exercise_type": exercise_type,
        "topic_slug": topic_slug,
        "bloom_level": bloom_level,
        "xp_reward": xp_reward,
        "estimated_minutes": estimated_minutes,
        "curriculum_order": curriculum_order,
        "lesson_summary": lesson_summary,
        "starter_code": (starter_code.strip() + "\n") if starter_code else None,
        "exercise_config": exercise_config or {},
        "io_mode": io_mode,
        "wrong_samples": [
            {
                "name": "common_mistake",
                "source_code": wrong_code.strip() + "\n",
                "expected_failed_test_indexes": expected_failed,
            }
        ],
        "tests": [
            {
                "test_index": index,
                "args": args,
                "expected": expected,
                "is_public": index <= 3,
                "purpose": purpose,
            }
            for index, (args, expected, purpose) in enumerate(cases, start=1)
        ],
    }


# =====================================================================
# 4 BÀI VIẾT MÃ NÂNG CAO (L3 - L4) — MỞ RỘNG VƯỢT QUA 20 BÀI MẪU
# =====================================================================

P21 = _extended_problem(
    code="P21",
    slug_name="max-subarray-sum-k",
    title="Cửa sổ trượt: Tổng lớn nhất đoạn k",
    function_name="max_subarray_sum_k",
    signature="max_subarray_sum_k(numbers, k)",
    statement=(
        "Cho danh sách số nguyên numbers và số nguyên dương k. "
        "Trả về tổng lớn nhất của một đoạn con liên tiếp gồm đúng k phần tử; "
        "nếu k <= 0 hoặc k > len(numbers), trả về None."
    ),
    constraints="Danh sách tối đa 1000 số nguyên (có thể chứa toàn số âm).",
    reference_code="""
def max_subarray_sum_k(numbers, k):
    if k <= 0 or k > len(numbers):
        return None
    window_sum = sum(numbers[:k])
    best = window_sum
    for index in range(k, len(numbers)):
        window_sum += numbers[index] - numbers[index - k]
        if window_sum > best:
            best = window_sum
    return best
""",
    wrong_code="""
def max_subarray_sum_k(numbers, k):
    if k <= 0 or k > len(numbers):
        return None
    best = 0
    for index in range(len(numbers) - k + 1):
        total = sum(numbers[index:index + k])
        if total > best:
            best = total
    return best
""",
    expected_failed=[3, 7],
    cases=[
        _case([[2, 1, 5, 1, 3, 2], 3], 9, "Đoạn tối ưu ở giữa"),
        _case([[1, 2], 3], None, "k lớn hơn độ dài danh sách"),
        _case([[-5, -2, -8, -1], 2], -7, "Toàn số âm"),
        _case([[4, 2, 1, 7], 1], 7, "Cửa sổ kích thước 1"),
        _case([[3, -1, 4], 3], 6, "k bằng độ dài danh sách"),
        _case([[1, 2, 3], 0], None, "k bằng 0 không hợp lệ"),
        _case([[-10, -3, -4], 2], -7, "Hai số âm cuối tốt nhất"),
        _case([[5, 5, -1, 6, 2], 2], 10, "Đoạn đầu đạt tổng lớn nhất"),
    ],
    difficulty_level="L3",
    exercise_type="coding",
    topic_slug="ds-patterns",
    bloom_level="analyze",
    xp_reward=160,
    estimated_minutes=14,
    curriculum_order=250,
    lesson_summary=(
        "Kỹ thuật Cửa sổ trượt (Sliding Window): tính tổng k phần tử đầu tiên làm giá trị best ban đầu "
        "(không khởi tạo best = 0!), rồi trượt từng bước bằng cách cộng phần tử mới và trừ phần tử rời cửa sổ."
    ),
    exercise_config={"concept_tags": ["sliding-window", "negative-numbers", "edge-guard"]},
)

P22 = _extended_problem(
    code="P22",
    slug_name="group-anagrams",
    title="Nhóm các từ đảo chữ (Anagrams)",
    function_name="group_anagrams",
    signature="group_anagrams(words)",
    statement=(
        "Cho danh sách chuỗi words. Hãy gom các từ là đảo chữ của nhau (cùng tập ký tự và số lần xuất hiện) "
        "vào cùng một nhóm. Giữ nguyên thứ tự xuất hiện của từng nhóm và thứ tự các từ trong mỗi nhóm."
    ),
    constraints="Phân biệt hoa thường; danh sách rỗng trả về [].",
    reference_code="""
def group_anagrams(words):
    groups = {}
    for word in words:
        key = "".join(sorted(word))
        groups.setdefault(key, []).append(word)
    return list(groups.values())
""",
    wrong_code="""
def group_anagrams(words):
    groups = {}
    for word in words:
        key = "".join(sorted(set(word)))
        groups.setdefault(key, []).append(word)
    return list(groups.values())
""",
    expected_failed=[3, 7],
    cases=[
        _case([["eat", "tea", "tan", "ate", "nat", "bat"]], [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]], "Nhiều nhóm đảo chữ"),
        _case([[]], [], "Danh sách rỗng"),
        _case([["aab", "abb", "baa"]], [["aab", "baa"], ["abb"]], "Cùng tập ký tự nhưng khác tần suất"),
        _case([[""]], [[""]], "Một chuỗi rỗng"),
        _case([["a", "b", "c"]], [["a"], ["b"], ["c"]], "Không có từ nào cùng nhóm"),
        _case([["Tea", "eat", "tae"]], [["Tea"], ["eat", "tae"]], "Phân biệt hoa thường"),
        _case([["boo", "bob", "obo"]], [["boo", "obo"], ["bob"]], "Ký tự lặp phân biệt nhóm"),
        _case([["ab", "ba", "ab"]], [["ab", "ba", "ab"]], "Từ lặp lại trong cùng nhóm"),
    ],
    difficulty_level="L4",
    exercise_type="coding",
    topic_slug="hash-sets-dicts",
    bloom_level="analyze",
    xp_reward=190,
    estimated_minutes=16,
    curriculum_order=310,
    lesson_summary=(
        "Khóa chuẩn hóa (Canonical Key): sắp xếp ký tự của mỗi từ `''.join(sorted(word))` để làm khóa "
        "trong Dictionary. Tránh dùng `set(word)` vì sẽ gom nhầm 'aab' và 'abb' vào chung nhóm."
    ),
    exercise_config={"concept_tags": ["hash-map", "canonical-key", "order-preservation"]},
)

P23 = _extended_problem(
    code="P23",
    slug_name="merge-intervals",
    title="Gộp các khoảng giao nhau",
    function_name="merge_intervals",
    signature="merge_intervals(intervals)",
    statement=(
        "Cho danh sách các khoảng đóng [start, end] với start <= end. "
        "Hãy gộp mọi khoảng giao nhau hoặc chạm biên (start_sau <= end_trước) "
        "và trả về danh sách các khoảng kết quả đã sắp xếp tăng dần."
    ),
    constraints="intervals có thể chưa được sắp xếp và có thể rỗng. Không làm hỏng dữ liệu đầu vào.",
    reference_code="""
def merge_intervals(intervals):
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda pair: (pair[0], pair[1]))
    merged = [[ordered[0][0], ordered[0][1]]]
    for start, end in ordered[1:]:
        if start <= merged[-1][1]:
            if end > merged[-1][1]:
                merged[-1][1] = end
        else:
            merged.append([start, end])
    return merged
""",
    wrong_code="""
def merge_intervals(intervals):
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda pair: (pair[0], pair[1]))
    merged = [[ordered[0][0], ordered[0][1]]]
    for start, end in ordered[1:]:
        if start < merged[-1][1]:
            merged[-1][1] = end
        else:
            merged.append([start, end])
    return merged
""",
    expected_failed=[3, 5, 7, 8],
    cases=[
        _case([[[1, 3], [2, 6], [8, 10], [15, 18]]], [[1, 6], [8, 10], [15, 18]], "Giao nhau thông thường"),
        _case([[]], [], "Danh sách rỗng"),
        _case([[[1, 4], [4, 5]]], [[1, 5]], "Hai khoảng chạm đúng điểm biên"),
        _case([[[5, 7], [1, 2]]], [[1, 2], [5, 7]], "Đầu vào chưa sắp xếp và không giao"),
        _case([[[1, 10], [2, 5], [3, 7]]], [[1, 10]], "Khoảng sau nằm trọn bên trong khoảng trước"),
        _case([[[3, 3]]], [[3, 3]], "Một khoảng đơn điểm"),
        _case([[[-5, -1], [-3, 2], [2, 4]]], [[-5, 4]], "Có số âm và gộp nối tiếp"),
        _case([[[2, 6], [1, 4], [8, 9], [8, 8]]], [[1, 6], [8, 9]], "Khoảng lồng ở cuối và chưa sắp"),
    ],
    difficulty_level="L4",
    exercise_type="coding",
    topic_slug="lists-arrays",
    bloom_level="analyze",
    xp_reward=200,
    estimated_minutes=18,
    curriculum_order=320,
    lesson_summary=(
        "Mẫu Merge Intervals: (1) Sắp xếp tăng dần theo điểm bắt đầu; (2) So sánh start <= merged[-1][1] "
        "(chú ý dấu <= cho trường hợp chạm biên); (3) Cập nhật end = max(merged[-1][1], end) để không thu hẹp khoảng bao trùm."
    ),
    exercise_config={"concept_tags": ["sorting", "intervals", "greedy-merge"]},
)

P24 = _extended_problem(
    code="P24",
    slug_name="eval-rpn",
    title="Định giá biểu thức hậu tố (RPN)",
    function_name="eval_rpn",
    signature="eval_rpn(tokens)",
    statement=(
        "Cho danh sách chuỗi tokens biểu diễn một biểu thức hậu tố hợp lệ gồm số nguyên và 4 phép toán '+', '-', '*', '/'. "
        "Hãy tính và trả về giá trị số nguyên của biểu thức. Phép chia '/' cắt bỏ phần thập phân về phía 0 (ví dụ -7 / 2 = -3)."
    ),
    constraints="tokens luôn biểu diễn một biểu thức hậu tố hợp lệ và không có phép chia cho 0.",
    reference_code="""
def eval_rpn(tokens):
    stack = []
    for token in tokens:
        if token in {"+", "-", "*", "/"}:
            right = stack.pop()
            left = stack.pop()
            if token == "+":
                stack.append(left + right)
            elif token == "-":
                stack.append(left - right)
            elif token == "*":
                stack.append(left * right)
            else:
                stack.append(int(left / right))
        else:
            stack.append(int(token))
    return stack[-1]
""",
    wrong_code="""
def eval_rpn(tokens):
    stack = []
    for token in tokens:
        if token in {"+", "-", "*", "/"}:
            right = stack.pop()
            left = stack.pop()
            if token == "+":
                stack.append(left + right)
            elif token == "-":
                stack.append(left - right)
            elif token == "*":
                stack.append(left * right)
            else:
                stack.append(left // right)
        else:
            stack.append(int(token))
    return stack[-1]
""",
    expected_failed=[3, 7],
    cases=[
        _case([["2", "1", "+", "3", "*"]], 9, "Cộng rồi nhân"),
        _case([["4", "13", "5", "/", "+"]], 6, "Chia số dương"),
        _case([["-7", "2", "/"]], -3, "Chia số âm cắt về 0"),
        _case([["42"]], 42, "Một toán hạng duy nhất"),
        _case([["10", "3", "-"]], 7, "Thứ tự toán hạng phép trừ"),
        _case([["3", "-4", "*"]], -12, "Nhân số âm"),
        _case([["10", "6", "9", "3", "+", "-11", "*", "/", "*", "17", "+", "5", "+"]], 22, "Biểu thức phức hợp có chia số âm"),
        _case([["5", "1", "2", "+", "4", "*", "+", "3", "-"]], 14, "Biểu thức nhiều phép tính"),
    ],
    difficulty_level="L4",
    exercise_type="coding",
    topic_slug="ds-patterns",
    bloom_level="analyze",
    xp_reward=210,
    estimated_minutes=18,
    curriculum_order=330,
    lesson_summary=(
        "Ứng dụng Stack tính biểu thức hậu tố: gặp số thì push; gặp toán tử thì pop `right` TRƯỚC rồi mới pop `left` "
        "(rất quan trọng cho `-` và `/`). Với phép chia cắt về 0 trong Python, dùng `int(left / right)` thay vì `//`."
    ),
    exercise_config={"concept_tags": ["stack", "rpn", "trunc-division"]},
)


# =====================================================================
# 4 BÀI SĂN LỖI (DEBUGGING / BUG HUNT — TRẢI ĐỀU L1 -> L4)
# =====================================================================

_D01_BUGGY = """
def safe_average(numbers):
    total = 0
    for value in numbers:
        total += value
    return round(total / len(numbers), 2)
"""

D01 = _extended_problem(
    code="D01",
    slug_name="debug-safe-average",
    title="[Săn lỗi] Sửa hàm tính trung bình an toàn",
    function_name="safe_average",
    signature="safe_average(numbers)",
    statement=(
        "Đoạn mã cho sẵn có nhiệm vụ tính trung bình cộng của danh sách số nguyên (làm tròn 2 chữ số thập phân), "
        "và trả về 0.0 nếu danh sách rỗng. Hãy tìm và sửa lỗi khiến hàm bị crash ở trường hợp biên."
    ),
    constraints="Danh sách có tối đa 100 số nguyên. Kết quả làm tròn bằng round(..., 2).",
    reference_code="""
def safe_average(numbers):
    if not numbers:
        return 0.0
    total = 0
    for value in numbers:
        total += value
    return round(total / len(numbers), 2)
""",
    wrong_code=_D01_BUGGY,
    expected_failed=[2],
    cases=[
        _case([[2, 4, 6]], 4.0, "Chia hết"),
        _case([[]], 0.0, "Danh sách rỗng gây ZeroDivisionError"),
        _case([[1, 2, 2]], 1.67, "Làm tròn 2 chữ số thập phân"),
        _case([[-5, -10]], -7.5, "Số âm"),
        _case([[0, 0, 0]], 0.0, "Toàn số 0"),
        _case([[7]], 7.0, "Một phần tử"),
        _case([[1, 1, 2]], 1.33, "Số thập phân vô hạn tuần hoàn"),
        _case([[-3, 3, 1]], 0.33, "Số âm và dương"),
    ],
    difficulty_level="L1",
    exercise_type="debugging",
    topic_slug="loops-conditions",
    bloom_level="analyze",
    xp_reward=95,
    estimated_minutes=6,
    curriculum_order=35,
    lesson_summary=(
        "Kỹ năng săn lỗi biên (Defensive Programming): trước mọi phép chia cho độ dài danh sách `len(numbers)`, "
        "hãy tự hỏi chuyện gì xảy ra khi đầu vào là danh sách rỗng `[]`."
    ),
    starter_code=_D01_BUGGY,
    exercise_config={
        "bug_category": "ZeroDivisionError / Missing Empty Guard",
        "concept_tags": ["debugging", "empty-guard", "zero-division"],
    },
)

_D02_BUGGY = """
def remove_negatives(numbers):
    result = list(numbers)
    for item in result:
        if item < 0:
            result.remove(item)
    return result
"""

D02 = _extended_problem(
    code="D02",
    slug_name="debug-remove-negatives",
    title="[Săn lỗi] Sửa lỗi xóa phần tử khi đang duyệt",
    function_name="remove_negatives",
    signature="remove_negatives(numbers)",
    statement=(
        "Đoạn mã cho sẵn cố gắng loại bỏ toàn bộ số âm khỏi danh sách (giữ lại số 0 và số dương theo đúng thứ tự). "
        "Tuy nhiên khi có nhiều số âm đứng liền nhau, một số phần tử âm bị bỏ sót! Hãy sửa dứt điểm lỗi này."
    ),
    constraints="Không làm thay đổi danh sách numbers gốc.",
    reference_code="""
def remove_negatives(numbers):
    return [item for item in numbers if item >= 0]
""",
    wrong_code=_D02_BUGGY,
    expected_failed=[2, 4, 6, 8],
    cases=[
        _case([[1, -2, 3]], [1, 3], "Một số âm xen kẽ"),
        _case([[-1, -2, 3]], [3], "Hai số âm đứng liền nhau"),
        _case([[0, -5, 2]], [0, 2], "Giữ lại số 0"),
        _case([[-1, -2, -3, -4]], [], "Toàn số âm liên tiếp"),
        _case([[]], [], "Danh sách rỗng"),
        _case([[5, -1, -1, 0, -2, -3]], [5, 0], "Nhiều cụm số âm liền nhau"),
        _case([[2, 4, 6]], [2, 4, 6], "Không có số âm"),
        _case([[-9, -8, -7, 1]], [1], "Ba số âm đầu danh sách"),
    ],
    difficulty_level="L2",
    exercise_type="debugging",
    topic_slug="lists-arrays",
    bloom_level="analyze",
    xp_reward=125,
    estimated_minutes=8,
    curriculum_order=145,
    lesson_summary=(
        "Bẫy mutate danh sách khi duyệt: gọi `result.remove(item)` ngay trong `for item in result` làm dịch "
        "chỉ số các phần tử phía sau, khiến vòng lặp nhảy cóc qua phần tử liền kề. Hãy xây danh sách mới thay vì xóa tại chỗ."
    ),
    starter_code=_D02_BUGGY,
    exercise_config={
        "bug_category": "Mutating List During Iteration",
        "concept_tags": ["debugging", "list-mutation", "filtering"],
    },
)

_D03_BUGGY = """
def binary_search(numbers, target):
    low = 0
    high = len(numbers) - 1
    while low < high:
        mid = (low + high) // 2
        if numbers[mid] == target:
            return mid
        elif numbers[mid] < target:
            low = mid
        else:
            high = mid - 1
    return -1
"""

D03 = _extended_problem(
    code="D03",
    slug_name="debug-binary-search",
    title="[Săn lỗi] Sửa thuật toán tìm kiếm nhị phân",
    function_name="binary_search",
    signature="binary_search(numbers, target)",
    statement=(
        "Hàm binary_search cho sẵn tìm chỉ số của target trong danh sách số nguyên tăng dần (không trùng lặp), "
        "trả về -1 nếu không có. Đoạn mã hiện mắc đồng thời lỗi sót phần tử biên và nguy cơ lặp vô hạn! Hãy sửa lại cho chuẩn."
    ),
    constraints="numbers đã sắp xếp tăng dần nghiêm ngặt; có thể rỗng.",
    reference_code="""
def binary_search(numbers, target):
    low = 0
    high = len(numbers) - 1
    while low <= high:
        mid = (low + high) // 2
        if numbers[mid] == target:
            return mid
        elif numbers[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
""",
    wrong_code="""
def binary_search(numbers, target):
    low = 0
    high = len(numbers) - 1
    while low < high:
        mid = (low + high) // 2
        if numbers[mid] == target:
            return mid
        elif numbers[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
""",
    expected_failed=[2, 3, 5, 7],
    cases=[
        _case([[1, 3, 5, 7, 9], 5], 2, "Tìm thấy ở giữa"),
        _case([[5], 5], 0, "Danh sách 1 phần tử"),
        _case([[1, 3, 5, 7], 7], 3, "Phần tử ở biên phải cuối cùng"),
        _case([[], 4], -1, "Danh sách rỗng"),
        _case([[2, 4, 6, 8], 2], 0, "Phần tử ở biên trái đầu tiên"),
        _case([[2, 4, 6, 8], 5], -1, "Không tồn tại ở giữa"),
        _case([[-10, -3, 0, 4, 9], 9], 4, "Có số âm và tìm biên phải"),
        _case([[1, 2, 3], 0], -1, "Nhỏ hơn mọi phần tử"),
    ],
    difficulty_level="L3",
    exercise_type="debugging",
    topic_slug="math-algorithms",
    bloom_level="analyze",
    xp_reward=155,
    estimated_minutes=12,
    curriculum_order=225,
    lesson_summary=(
        "Hai lỗi kinh điển của Tìm kiếm nhị phân: (1) dùng `low < high` làm sót khi đoạn thu về 1 phần tử; "
        "(2) cập nhật `low = mid` thay vì `low = mid + 1` gây lặp vô hạn khi `high == low + 1`."
    ),
    starter_code=_D03_BUGGY,
    exercise_config={
        "bug_category": "Off-by-one & Infinite Loop in Binary Search",
        "concept_tags": ["debugging", "binary-search", "loop-invariant"],
    },
)

_D04_BUGGY = """
def compress_rle(text):
    parts = []
    current = text[0]
    count = 1
    for char in text[1:]:
        if char == current:
            count += 1
        else:
            parts.append(f"{current}{count}")
            current = char
            count = 1
    return "".join(parts)
"""

D04 = _extended_problem(
    code="D04",
    slug_name="debug-compress-rle",
    title="[Săn lỗi] Sửa thuật toán nén chuỗi RLE",
    function_name="compress_rle",
    signature="compress_rle(text)",
    statement=(
        "Hàm compress_rle thực hiện nén chuỗi kiểu Run-Length Encoding: mỗi dãy ký tự giống nhau liên tiếp "
        "được thay bằng ký tự đó kèm số lần lặp (ví dụ 'aaabbc' -> 'a3b2c1', chuỗi rỗng trả về ''). "
        "Hãy tìm và sửa 2 lỗi trong đoạn mã cho sẵn."
    ),
    constraints="Phân biệt hoa thường; text chứa ký tự bất kỳ (độ dài 0..500).",
    reference_code="""
def compress_rle(text):
    if not text:
        return ""
    parts = []
    current = text[0]
    count = 1
    for char in text[1:]:
        if char == current:
            count += 1
        else:
            parts.append(f"{current}{count}")
            current = char
            count = 1
    parts.append(f"{current}{count}")
    return "".join(parts)
""",
    wrong_code=_D04_BUGGY,
    expected_failed=[1, 2, 3, 4, 5, 6, 7, 8],
    cases=[
        _case(["aaabbc"], "a3b2c1", "Nhiều nhóm liên tiếp"),
        _case([""], "", "Chuỗi rỗng"),
        _case(["x"], "x1", "Một ký tự duy nhất"),
        _case(["aaaa"], "a4", "Chỉ có một nhóm ký tự"),
        _case(["aba"], "a1b1a1", "Ký tự giống nhau không liên tiếp"),
        _case(["AAaa"], "A2a2", "Phân biệt hoa thường"),
        _case(["  a"], " 2a1", "Có dấu cách liên tiếp"),
        _case(["abbccc"], "a1b2c3", "Độ dài nhóm tăng dần"),
    ],
    difficulty_level="L4",
    exercise_type="debugging",
    topic_slug="strings",
    bloom_level="analyze",
    xp_reward=185,
    estimated_minutes=12,
    curriculum_order=315,
    lesson_summary=(
        "Mẫu xử lý nhóm liên tiếp (Run Grouping): luôn kiểm tra chuỗi rỗng trước khi lấy `text[0]`, "
        "và nhớ flush (ghi nốt) nhóm đang đếm dở sau khi vòng lặp kết thúc."
    ),
    starter_code=_D04_BUGGY,
    exercise_config={
        "bug_category": "Missing Empty Guard & Unflushed Final Group",
        "concept_tags": ["debugging", "rle", "state-flush"],
    },
)


# =====================================================================
# 4 BÀI PARSONS PROBLEMS (SẮP XẾP KHỐI LỆNH CÓ DÒNG NHIỄU — L1 -> L4)
# =====================================================================

PS01 = _extended_problem(
    code="PS01",
    slug_name="parsons-double-positives",
    title="[Parsons] Sắp xếp khối: Lọc số dương và nhân đôi",
    function_name="double_positives",
    signature="double_positives(numbers)",
    statement=(
        "Sắp xếp các khối lệnh cho sẵn theo đúng thứ tự và mức thụt lề (bỏ qua dòng nhiễu) "
        "để viết hàm double_positives(numbers) trả về danh sách các số dương (> 0) đã được nhân đôi."
    ),
    constraints="Số 0 và số âm bị loại bỏ. Giữ nguyên thứ tự ban đầu.",
    reference_code="""
def double_positives(numbers):
    result = []
    for num in numbers:
        if num > 0:
            result.append(num * 2)
    return result
""",
    wrong_code="""
def double_positives(numbers):
    result = []
    for num in numbers:
        if num >= 0:
            result.append(num * 2)
    return result
""",
    expected_failed=[2, 6, 8],
    cases=[
        _case([[1, -2, 3]], [2, 6], "Có số dương và số âm"),
        _case([[0, -1, 2]], [4], "Số 0 không phải số dương"),
        _case([[]], [], "Danh sách rỗng"),
        _case([[-5, -3]], [], "Toàn số âm"),
        _case([[4, 5]], [8, 10], "Toàn số dương"),
        _case([[0, 0]], [], "Chỉ có số 0"),
        _case([[10]], [20], "Một phần tử dương"),
        _case([[-1, 0, 1, 2]], [2, 4], "Đủ âm, 0 và dương"),
    ],
    difficulty_level="L1",
    exercise_type="parsons",
    topic_slug="loops-conditions",
    bloom_level="understand",
    xp_reward=85,
    estimated_minutes=6,
    curriculum_order=25,
    lesson_summary=(
        "Bài tập Parsons giúp bạn tập trung 100% vào luồng logic & cấu trúc thụt lề Python: "
        "hãy phân biệt kỹ `num > 0` (số dương) với dòng nhiễu `num >= 0` (số không âm)."
    ),
    exercise_config={
        "concept_tags": ["parsons", "filtering", "indentation"],
        "blocks": [
            {"id": "b1", "code": "return result", "indent": 1},
            {"id": "b2", "code": "if num > 0:", "indent": 2},
            {"id": "b3", "code": "def double_positives(numbers):", "indent": 0},
            {"id": "b4", "code": "result.append(num * 2)", "indent": 3},
            {"id": "b5", "code": "for num in numbers:", "indent": 1},
            {"id": "b6", "code": "result = []", "indent": 1},
            {"id": "d1", "code": "if num >= 0:", "indent": 2, "distractor_hint": "Cẩn thận: số 0 có phải số dương không?"},
        ],
    },
)

PS02 = _extended_problem(
    code="PS02",
    slug_name="parsons-most-frequent-char",
    title="[Parsons] Sắp xếp khối: Ký tự xuất hiện nhiều nhất",
    function_name="most_frequent_char",
    signature="most_frequent_char(text)",
    statement=(
        "Sắp xếp các khối lệnh (loại bỏ dòng nhiễu) để xây dựng hàm most_frequent_char(text) "
        "trả về ký tự xuất hiện nhiều nhất trong chuỗi. Nếu nhiều ký tự có cùng tần suất lớn nhất, "
        "trả về ký tự xuất hiện đầu tiên; chuỗi rỗng trả về None."
    ),
    constraints="Phân biệt hoa thường; tính cả khoảng trắng.",
    reference_code="""
def most_frequent_char(text):
    if not text:
        return None
    counts = {}
    for ch in text:
        counts[ch] = counts.get(ch, 0) + 1
    best_char = text[0]
    for ch, freq in counts.items():
        if freq > counts[best_char]:
            best_char = ch
    return best_char
""",
    wrong_code="""
def most_frequent_char(text):
    if not text:
        return None
    counts = {}
    for ch in text:
        counts[ch] = counts.get(ch, 0) + 1
    best_char = text[0]
    for ch, freq in counts.items():
        if freq >= counts[best_char]:
            best_char = ch
    return best_char
""",
    expected_failed=[3, 5, 8],
    cases=[
        _case(["banana"], "a", "Một ký tự trội nhất"),
        _case([""], None, "Chuỗi rỗng"),
        _case(["ab"], "a", "Hòa tần suất lấy ký tự đầu"),
        _case(["z"], "z", "Một ký tự"),
        _case(["aabb"], "a", "Hòa tần suất bằng 2"),
        _case(["AaA"], "A", "Phân biệt hoa thường"),
        _case(["  a"], " ", "Khoảng trắng xuất hiện nhiều nhất"),
        _case(["cbacba"], "c", "Ba ký tự hòa nhau lấy đầu tiên"),
    ],
    difficulty_level="L2",
    exercise_type="parsons",
    topic_slug="hash-sets-dicts",
    bloom_level="understand",
    xp_reward=115,
    estimated_minutes=8,
    curriculum_order=165,
    lesson_summary=(
        "Khi chọn phần tử đạt cực đại và giữ người xuất hiện ĐẦU TIÊN lúc hòa, phải dùng so sánh chặt `>` "
        "(chỉ thay thế khi lớn hơn hẳn) thay vì `>=`."
    ),
    exercise_config={
        "concept_tags": ["parsons", "dictionary", "tie-breaking"],
        "blocks": [
            {"id": "b1", "code": "counts[ch] = counts.get(ch, 0) + 1", "indent": 2},
            {"id": "b2", "code": "if not text:", "indent": 1},
            {"id": "b3", "code": "return best_char", "indent": 1},
            {"id": "b4", "code": "def most_frequent_char(text):", "indent": 0},
            {"id": "b5", "code": "for ch, freq in counts.items():", "indent": 1},
            {"id": "b6", "code": "best_char = text[0]", "indent": 1},
            {"id": "b7", "code": "return None", "indent": 2},
            {"id": "b8", "code": "counts = {}", "indent": 1},
            {"id": "b9", "code": "if freq > counts[best_char]:", "indent": 2},
            {"id": "b10", "code": "best_char = ch", "indent": 3},
            {"id": "b11", "code": "for ch in text:", "indent": 1},
            {"id": "d1", "code": "if freq >= counts[best_char]:", "indent": 2, "distractor_hint": "Dấu >= sẽ ghi đè khi hòa tần suất!"},
        ],
    },
)

PS03 = _extended_problem(
    code="PS03",
    slug_name="parsons-reverse-words",
    title="[Parsons] Sắp xếp khối: Đảo thứ tự từ trong câu",
    function_name="reverse_words",
    signature="reverse_words(text)",
    statement=(
        "Sắp xếp các khối lệnh (loại bỏ dòng nhiễu) để viết hàm reverse_words(text) "
        "tách các từ theo khoảng trắng chuẩn, đảo ngược thứ tự các từ (giữ nguyên chính tả từng từ) "
        "và ghép lại bằng đúng một dấu cách."
    ),
    constraints="Chuỗi rỗng hoặc toàn khoảng trắng trả về ''.",
    reference_code="""
def reverse_words(text):
    words = text.split()
    reversed_list = []
    for index in range(len(words) - 1, -1, -1):
        reversed_list.append(words[index])
    return " ".join(reversed_list)
""",
    wrong_code="""
def reverse_words(text):
    words = text.split()
    reversed_list = []
    for index in range(len(words) - 1, 0, -1):
        reversed_list.append(words[index])
    return " ".join(reversed_list)
""",
    expected_failed=[1, 4, 5, 6, 7, 8],
    cases=[
        _case(["hello world"], "world hello", "Hai từ"),
        _case([""], "", "Chuỗi rỗng"),
        _case(["   "], "", "Toàn khoảng trắng"),
        _case(["python"], "python", "Một từ duy nhất"),
        _case(["  hoc   lap   trinh  "], "trinh lap hoc", "Thừa nhiều khoảng trắng"),
        _case(["a\tb\nc"], "c b a", "Có tab và xuống dòng"),
        _case(["1 2 3 4"], "4 3 2 1", "Bốn từ số"),
        _case(["xin chào Việt Nam"], "Nam Việt chào xin", "Tiếng Việt Unicode"),
    ],
    difficulty_level="L3",
    exercise_type="parsons",
    topic_slug="strings",
    bloom_level="understand",
    xp_reward=140,
    estimated_minutes=9,
    curriculum_order=215,
    lesson_summary=(
        "Duyệt ngược chỉ số với range: để đi từ phần tử cuối `len(words) - 1` về tới tận phần tử `0`, "
        "tham số dừng phải là `-1` (không phải `0`!) với bước `-1`."
    ),
    exercise_config={
        "concept_tags": ["parsons", "reverse-range", "str-split-join"],
        "blocks": [
            {"id": "b1", "code": "reversed_list.append(words[index])", "indent": 2},
            {"id": "b2", "code": 'return " ".join(reversed_list)', "indent": 1},
            {"id": "b3", "code": "words = text.split()", "indent": 1},
            {"id": "b4", "code": "def reverse_words(text):", "indent": 0},
            {"id": "b5", "code": "for index in range(len(words) - 1, -1, -1):", "indent": 1},
            {"id": "b6", "code": "reversed_list = []", "indent": 1},
            {"id": "d1", "code": "for index in range(len(words) - 1, 0, -1):", "indent": 1, "distractor_hint": "Cận dừng 0 sẽ bỏ sót phần tử đầu tiên words[0]!"},
        ],
    },
)

PS04 = _extended_problem(
    code="PS04",
    slug_name="parsons-two-sum",
    title="[Parsons] Sắp xếp khối: Two Sum O(n) bằng HashMap",
    function_name="two_sum_indices",
    signature="two_sum_indices(numbers, target)",
    statement=(
        "Sắp xếp các khối lệnh đúng thứ tự (bỏ qua dòng nhiễu) để giải bài Two Sum trong O(n): "
        "trả về danh sách [i, j] (i < j) là cặp chỉ số ĐẦU TIÊN có numbers[i] + numbers[j] == target; "
        "nếu không tìm thấy, trả về None."
    ),
    constraints="Không được ghép một phần tử với chính nó (i != j).",
    reference_code="""
def two_sum_indices(numbers, target):
    seen = {}
    for index, value in enumerate(numbers):
        complement = target - value
        if complement in seen:
            return [seen[complement], index]
        if value not in seen:
            seen[value] = index
    return None
""",
    wrong_code="""
def two_sum_indices(numbers, target):
    seen = {}
    for index, value in enumerate(numbers):
        seen[value] = index
        complement = target - value
        if complement in seen:
            return [seen[complement], index]
    return None
""",
    expected_failed=[2, 3, 6, 8],
    cases=[
        _case([[2, 7, 11, 15], 9], [0, 1], "Cặp ở ngay đầu"),
        _case([[3, 2, 4], 6], [1, 2], "Tránh tự ghép số 3 với chính nó"),
        _case([[3, 3], 6], [0, 1], "Hai phần tử giống nhau hợp lệ"),
        _case([[1, 2, 3], 10], None, "Không có cặp nào"),
        _case([[], 5], None, "Danh sách rỗng"),
        _case([[5], 10], None, "Một phần tử không thể tự ghép"),
        _case([[-3, 4, 3, 90], 0], [0, 2], "Có số âm tổng bằng 0"),
        _case([[1, 5, 1, 5], 10], [1, 3], "Giữ chỉ số đầu tiên của giá trị lặp"),
    ],
    difficulty_level="L4",
    exercise_type="parsons",
    topic_slug="hash-sets-dicts",
    bloom_level="analyze",
    xp_reward=180,
    estimated_minutes=12,
    curriculum_order=305,
    lesson_summary=(
        "Trình tự câu lệnh trong Two Sum O(n) mang tính sống còn: phải kiểm tra `complement in seen` TRƯỚC "
        "khi lưu `seen[value] = index`, đồng thời giữ chỉ số xuất hiện đầu tiên khi có giá trị trùng."
    ),
    exercise_config={
        "concept_tags": ["parsons", "hash-map", "two-sum", "order-of-operations"],
        "blocks": [
            {"id": "b1", "code": "complement = target - value", "indent": 2},
            {"id": "b2", "code": "return [seen[complement], index]", "indent": 3},
            {"id": "b3", "code": "def two_sum_indices(numbers, target):", "indent": 0},
            {"id": "b4", "code": "if value not in seen:", "indent": 2},
            {"id": "b5", "code": "return None", "indent": 1},
            {"id": "b6", "code": "seen = {}", "indent": 1},
            {"id": "b7", "code": "if complement in seen:", "indent": 2},
            {"id": "b8", "code": "seen[value] = index", "indent": 3},
            {"id": "b9", "code": "for index, value in enumerate(numbers):", "indent": 1},
            {"id": "d1", "code": "return [index, index]", "indent": 3, "distractor_hint": "Không bao giờ được ghép cùng một chỉ số!"},
        ],
    },
)

# =====================================================================
# 4 BÀI VÀO/RA CHUẨN STDIN/STDOUT (input() / print()) — IO01 -> IO04
# =====================================================================

IO01 = _extended_problem(
    code="IO01",
    slug_name="sum-diff-prod",
    title="Tính tổng, hiệu, tích từ stdin",
    function_name="stdio_io01",
    signature="stdin (input) -> stdout (print)",
    statement=(
        "Đọc hai số nguyên a và b trên cùng một dòng (cách nhau bởi dấu cách). "
        "In ra 3 dòng lần lượt là tổng (a + b), hiệu (a - b) và tích (a * b)."
    ),
    constraints="-10000 <= a, b <= 10000. Dùng input().split() để đọc dữ liệu.",
    reference_code="""
a, b = map(int, input().split())
print(a + b)
print(a - b)
print(a * b)
""",
    wrong_code="""
a = int(input())
b = int(input())
print(a + b)
print(a - b)
print(a * b)
""",
    expected_failed=[1, 2, 3, 4, 5, 6, 7, 8],
    cases=[
        _case(["5 3\n"], "8\n2\n15\n", "Hai số dương"),
        _case(["0 0\n"], "0\n0\n0\n", "Cả hai bằng 0"),
        _case(["-4 6\n"], "2\n-10\n-24\n", "Một số âm một số dương"),
        _case(["-5 -2\n"], "-7\n-3\n10\n", "Hai số âm"),
        _case(["100 25\n"], "125\n75\n2500\n", "Số lớn hơn"),
        _case(["7 7\n"], "14\n0\n49\n", "Hai số bằng nhau"),
        _case(["0 -9\n"], "-9\n9\n0\n", "Số 0 và số âm"),
        _case(["12   4\n"], "16\n8\n48\n", "Nhiều khoảng trắng giữa hai số"),
    ],
    difficulty_level="L1",
    exercise_type="coding",
    topic_slug="loops-conditions",
    bloom_level="apply",
    xp_reward=70,
    estimated_minutes=5,
    curriculum_order=5,
    lesson_summary=(
        "Đọc nhiều số trên cùng một dòng chuẩn: dùng `a, b = map(int, input().split())`. "
        "Tránh gọi hai lệnh `input()` riêng lẻ vì sẽ gặp lỗi `EOFError` khi chỉ có 1 dòng dữ liệu."
    ),
    io_mode="stdio",
    exercise_config={"concept_tags": ["stdio", "input-split", "arithmetic"]},
)

IO02 = _extended_problem(
    code="IO02",
    slug_name="grade-classifier",
    title="Xếp loại điểm số học phần",
    function_name="stdio_io02",
    signature="stdin (input) -> stdout (print)",
    statement=(
        "Đọc một số thực s biểu thị điểm học phần từ stdin. "
        "Nếu s < 0 hoặc s > 10 in 'Khong hop le'; nếu s >= 8.5 in 'Gioi'; "
        "nếu s >= 7.0 in 'Kha'; nếu s >= 5.0 in 'Trung binh'; ngược lại in 'Yeu'."
    ),
    constraints="Đọc một dòng chứa số thực s. Kết quả không dấu, phân biệt đúng chữ hoa đầu dòng.",
    reference_code="""
s = float(input().strip())
if s < 0 or s > 10:
    print("Khong hop le")
elif s >= 8.5:
    print("Gioi")
elif s >= 7.0:
    print("Kha")
elif s >= 5.0:
    print("Trung binh")
else:
    print("Yeu")
""",
    wrong_code="""
s = float(input().strip())
if s >= 8.5:
    print("Gioi")
elif s >= 7.0:
    print("Kha")
elif s >= 5.0:
    print("Trung binh")
elif s < 0 or s > 10:
    print("Khong hop le")
else:
    print("Yeu")
""",
    expected_failed=[3],
    cases=[
        _case(["8.5\n"], "Gioi\n", "Biên dưới loại Giỏi"),
        _case(["6.2\n"], "Trung binh\n", "Điểm trung bình"),
        _case(["11\n"], "Khong hop le\n", "Vượt quá 10"),
        _case(["-0.5\n"], "Khong hop le\n", "Điểm âm"),
        _case(["7.0\n"], "Kha\n", "Biên dưới loại Khá"),
        _case(["4.9\n"], "Yeu\n", "Ngay dưới mức đạt"),
        _case(["10.0\n"], "Gioi\n", "Biên trên hợp lệ"),
        _case(["0\n"], "Yeu\n", "Điểm 0 hợp lệ"),
    ],
    difficulty_level="L1",
    exercise_type="coding",
    topic_slug="loops-conditions",
    bloom_level="apply",
    xp_reward=80,
    estimated_minutes=6,
    curriculum_order=8,
    lesson_summary=(
        "Thứ tự nhánh `if / elif / else` quyết định tính đúng: luôn kiểm tra miền không hợp lệ (`s < 0 or s > 10`) "
        "TRƯỚC khi xét `s >= 8.5`, nếu không `11` sẽ rơi nhầm vào nhánh `Gioi`!"
    ),
    io_mode="stdio",
    exercise_config={"concept_tags": ["stdio", "if-elif-else", "boundary-check"]},
)

IO03 = _extended_problem(
    code="IO03",
    slug_name="sequence-stats",
    title="Thống kê dãy số từ stdin",
    function_name="stdio_io03",
    signature="stdin (input) -> stdout (print)",
    statement=(
        "Dòng đầu chứa số nguyên không âm n. Nếu n > 0, dòng thứ hai chứa n số nguyên cách nhau bởi dấu cách. "
        "In ra trên một dòng gồm 2 số cách nhau 1 dấu cách: <số lượng số dương (> 0)> <tổng các số chẵn>."
    ),
    constraints="0 <= n <= 1000. Nếu n == 0, có thể không có dòng thứ hai; kết quả in '0 0'.",
    reference_code="""
n = int(input().strip())
nums = list(map(int, input().split()))[:n] if n > 0 else []
pos_count = sum(1 for x in nums if x > 0)
even_sum = sum(x for x in nums if x % 2 == 0)
print(pos_count, even_sum)
""",
    wrong_code="""
n = int(input().strip())
nums = list(map(int, input().split()))[:n]
pos_count = sum(1 for x in nums if x > 0)
even_sum = sum(x for x in nums if x % 2 == 0)
print(pos_count, even_sum)
""",
    expected_failed=[2],
    cases=[
        _case(["5\n1 -2 3 4 0\n"], "3 2\n", "Đủ dương, âm, 0 và chẵn"),
        _case(["0\n"], "0 0\n", "Dãy rỗng n = 0 không có dòng 2"),
        _case(["3\n-5 -2 -4\n"], "0 -6\n", "Toàn số âm"),
        _case(["4\n2 4 6 8\n"], "4 20\n", "Toàn số dương chẵn"),
        _case(["3\n1 3 5\n"], "3 0\n", "Toàn số lẻ"),
        _case(["1\n0\n"], "0 0\n", "Một số 0 duy nhất"),
        _case(["6\n10 -10 1 -1 2 3\n"], "4 2\n", "Cặp số đối nhau"),
        _case(["2\n-1 7\n"], "1 0\n", "Hai số lẻ trái dấu"),
    ],
    difficulty_level="L2",
    exercise_type="coding",
    topic_slug="lists-arrays",
    bloom_level="apply",
    xp_reward=110,
    estimated_minutes=8,
    curriculum_order=105,
    lesson_summary=(
        "Với đề bài đọc n trước rồi đọc dãy số, cần xử lý biên `n == 0` để tránh gọi `input()` khi không còn dòng dữ liệu thứ 2 "
        "(gây `EOFError`)."
    ),
    io_mode="stdio",
    exercise_config={"concept_tags": ["stdio", "n-then-array", "eof-guard"]},
)

IO04 = _extended_problem(
    code="IO04",
    slug_name="normalize-fullname",
    title="Chuẩn hóa họ tên tiếng Việt",
    function_name="stdio_io04",
    signature="stdin (input) -> stdout (print)",
    statement=(
        "Đọc một dòng văn bản biểu diễn họ tên từ stdin. Hãy loại bỏ toàn bộ khoảng trắng thừa ở đầu, cuối "
        "và giữa các từ, đồng thời viết hoa chữ cái đầu mỗi từ và viết thường các chữ cái còn lại. "
        "In chuỗi đã chuẩn hóa ra stdout (nếu chỉ có khoảng trắng thì in dòng trống)."
    ),
    constraints="Chuỗi tối đa 200 ký tự Unicode.",
    reference_code="""
line = input()
words = [word.capitalize() for word in line.split()]
print(" ".join(words))
""",
    wrong_code="""
line = input()
print(line.strip().title())
""",
    expected_failed=[1, 3, 4, 6, 7, 8],
    cases=[
        _case(["  nGuYeN   vAn   aN \n"], "Nguyen Van An\n", "Thừa dấu cách và lộn xộn hoa thường"),
        _case(["   \n"], "\n", "Chỉ có khoảng trắng"),
        _case(["tRaN\tthi   bInH\n"], "Tran Thi Binh\n", "Có ký tự tab"),
        _case(["  lÊ   vĂn   tÁm \n"], "Lê Văn Tám\n", "Tiếng Việt có dấu"),
        _case(["Hoang\n"], "Hoang\n", "Một từ đã chuẩn"),
        _case(["  a   b   c  \n"], "A B C\n", "Các từ một ký tự"),
        _case(["PHAM  minh   DUC\n"], "Pham Minh Duc\n", "Xen kẽ in hoa toàn bộ"),
        _case(["  đẶnG   nGọC   aNh\n"], "Đặng Ngọc Anh\n", "Ký tự đ/Đ tiếng Việt"),
    ],
    difficulty_level="L2",
    exercise_type="coding",
    topic_slug="strings",
    bloom_level="apply",
    xp_reward=105,
    estimated_minutes=8,
    curriculum_order=125,
    lesson_summary=(
        "Kết hợp `line.split()` để thu gọn mọi khoảng trắng/tab thừa, `word.capitalize()` cho từng từ "
        "và `' '.join(...)` để ghép lại bằng đúng một dấu cách."
    ),
    io_mode="stdio",
    exercise_config={"concept_tags": ["stdio", "string-normalization", "unicode"]},
)

EXTENDED_PROBLEMS: list[dict[str, Any]] = [
    P21,
    P22,
    P23,
    P24,
    D01,
    D02,
    D03,
    D04,
    PS01,
    PS02,
    PS03,
    PS04,
    IO01,
    IO02,
    IO03,
    IO04,
]

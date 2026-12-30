"""Khung chương trình học Python 4 cấp độ, 6 chủ đề kiến thức, bài định vị đầu vào & kiểm tra khái niệm."""

from __future__ import annotations

from typing import Any


LEVEL_ORDER: tuple[str, ...] = ("L1", "L2", "L3", "L4")

LEVEL_DEFINITIONS: dict[str, dict[str, Any]] = {
    "L1": {
        "code": "L1",
        "rank": 1,
        "name": "Mức 1 · Nền tảng Python",
        "english_name": "Foundation",
        "tagline": "Nhóm bài rèn biến, vào/ra chuẩn, điều kiện, vòng lặp và thao tác cơ bản trên chuỗi & danh sách.",
        "target_skills": [
            "Đọc hiểu luồng rẽ nhánh và vòng lặp",
            "Xử lý biên rỗng và số âm cơ bản",
            "Duyệt danh sách, tích lũy giá trị và cắt chuỗi",
        ],
        "promotion_rule": "Đây là nhãn độ khó của bài tập (không phải đánh giá cố định về bạn). Nên đạt khoảng 70% nhóm L1 để nắm chắc nền tảng.",
        "accent": "level-l1",
    },
    "L2": {
        "code": "L2",
        "rank": 2,
        "name": "Mức 2 · Tư duy Cấu trúc",
        "english_name": "Structured Thinking",
        "tagline": "Nhóm bài kết hợp set, dictionary, thuật toán số học và xử lý chuẩn hóa dữ liệu có hệ thống.",
        "target_skills": [
            "Khử trùng lặp giữ thứ tự bằng set/dict",
            "Lập luận số học (nguyên tố, Euclid, Fibonacci)",
            "Tránh lỗi biến đổi danh sách khi đang duyệt",
        ],
        "promotion_rule": "Hoàn thành phần lớn bài mức L2 giúp bạn tự tin hơn trước các mẫu thuật toán L3.",
        "accent": "level-l2",
    },
    "L3": {
        "code": "L3",
        "rank": 3,
        "name": "Mức 3 · Thuật toán & Cấu trúc dữ liệu",
        "english_name": "Algorithms & Data Structures",
        "tagline": "Nhóm bài áp dụng hai con trỏ, cửa sổ trượt, tìm kiếm nhị phân, ma trận 2D và ngăn xếp (Stack).",
        "target_skills": [
            "Kỹ thuật hai con trỏ & cửa sổ trượt O(n)",
            "Tìm kiếm nhị phân không lặp vô hạn",
            "Mô hình hóa bài toán bằng Stack & ma trận 2D",
        ],
        "promotion_rule": "Nhóm bài trung cấp giúp tối ưu hóa lời giải và quản lý biên dữ liệu chặt chẽ.",
        "accent": "level-l3",
    },
    "L4": {
        "code": "L4",
        "rank": 4,
        "name": "Mức 4 · Tối ưu & Ứng dụng Tổng hợp",
        "english_name": "Proficient Mastery",
        "tagline": "Nhóm bài tổng hợp đa bước: HashMap O(n), gộp khoảng, nén dữ liệu & đánh giá biểu thức.",
        "target_skills": [
            "Thiết kế khóa chuẩn hóa & ánh xạ HashMap O(n)",
            "Sắp xếp kết hợp gộp trạng thái (Merge Intervals)",
            "Xử lý trạng thái phức tạp, phân tích độ phức tạp & biên ẩn",
        ],
        "promotion_rule": "Nhóm bài mở rộng dành cho sinh viên muốn rèn sâu tư duy thuật toán.",
        "accent": "level-l4",
    },
}

IO_MODE_DEFINITIONS: dict[str, dict[str, str]] = {
    "function": {
        "code": "function",
        "label": "Viết hàm (JSON)",
        "short_label": "Viết hàm",
    },
    "stdio": {
        "code": "stdio",
        "label": "Vào/Ra chuẩn (stdin/stdout)",
        "short_label": "stdin/stdout",
    },
}

TOPIC_WORKED_EXAMPLES: dict[str, dict[str, Any]] = {
    "loops-conditions": {
        "title": "Bài mẫu tương tự: Đếm số phần tử lớn hơn ngưỡng k",
        "problem_prompt": (
            "Đếm số nguyên trong danh sách `vals` lớn hơn hẳn `k` (ví dụ `vals = [1, 5, 2, 7], k = 3` -> `2`)."
        ),
        "sample_code": (
            "def count_above(vals, k):\n"
            "    cnt = 0\n"
            "    for x in vals:\n"
            "        if x > k:\n"
            "            cnt += 1\n"
            "    return cnt"
        ),
        "checklist": [
            "Kiểm tra xem biến tích lũy/bộ đếm đã được khởi tạo TRƯỚC vòng lặp chưa.",
            "Kiểm tra vị trí `return` hoặc `print()`: có vô tình đặt thụt vào bên trong vòng lặp không?",
            "Tự chạy tay với trường hợp biên: danh sách rỗng `[]`, toàn số âm, hoặc số bằng đúng ngưỡng.",
        ],
    },
    "strings": {
        "title": "Bài mẫu tương tự: Đếm nguyên âm trong chuỗi",
        "problem_prompt": (
            "Đếm số nguyên âm ASCII `a, e, i, o, u` trong chuỗi `s` không phân biệt hoa thường."
        ),
        "sample_code": (
            "def count_vowels(s):\n"
            "    vowels = set('aeiou')\n"
            "    return sum(1 for ch in s.lower() if ch in vowels)"
        ),
        "checklist": [
            "Đề bài có yêu cầu phân biệt chữ hoa/thường hay không? Có đếm dấu cách hay ký tự Unicode không?",
            "Chú ý khác biệt giữa `text.split()` (gom khoảng trắng) và `text.split(' ')` (tạo chuỗi rỗng).",
            "Thử nghiệm với chuỗi rỗng `''`, chuỗi chỉ gồm dấu cách `'   '`, và chuỗi 1 ký tự.",
        ],
    },
    "lists-arrays": {
        "title": "Bài mẫu tương tự: Lọc các số lẻ từ danh sách",
        "problem_prompt": (
            "Trả về danh sách mới chỉ chứa các số lẻ, giữ nguyên thứ tự gốc (không sửa danh sách đầu vào)."
        ),
        "sample_code": (
            "def keep_odds(vals):\n"
            "    out = []\n"
            "    for x in vals:\n"
            "        if x % 2 != 0:\n"
            "            out.append(x)\n"
            "    return out"
        ),
        "checklist": [
            "Không gọi `.remove()` hoặc `.pop()` trên chính danh sách đang duyệt bằng vòng `for`.",
            "Kiểm tra điều kiện rỗng `if not vals:` trước khi truy cập `vals[0]` hoặc chia cho `len(vals)`.",
            "Nếu dùng `stdin/stdout`, đảm bảo không gọi `input()` vượt quá số dòng khi `n == 0`.",
        ],
    },
    "math-algorithms": {
        "title": "Bài mẫu tương tự: Liệt kê các ước dương của n",
        "problem_prompt": (
            "Trả về danh sách tất cả ước số nguyên dương của số nguyên `n >= 1` theo thứ tự tăng dần."
        ),
        "sample_code": (
            "def list_divisors(n):\n"
            "    small, large = [], []\n"
            "    d = 1\n"
            "    while d * d <= n:\n"
            "        if n % d == 0:\n"
            "            small.append(d)\n"
            "            if d != n // d:\n"
            "                large.append(n // d)\n"
            "        d += 1\n"
            "    return small + large[::-1]"
        ),
        "checklist": [
            "Kiểm tra cận của `range(start, stop)`: nhớ rằng `stop` KHÔNG được bao gồm.",
            "Với số học quanh căn bậc hai, thử tay các số chính phương như `4`, `9`, `25`, `49`.",
            "Kiểm tra biên nhỏ nhất (`n = 0`, `n = 1`, `n = 2`) và số âm nếu đề cho phép.",
        ],
    },
    "hash-sets-dicts": {
        "title": "Bài mẫu tương tự: Kiểm tra phần tử trùng lặp đầu tiên",
        "problem_prompt": (
            "Trả về phần tử đầu tiên xuất hiện lần thứ hai trong danh sách `vals`, hoặc `None` nếu không có."
        ),
        "sample_code": (
            "def first_duplicate(vals):\n"
            "    seen = set()\n"
            "    for x in vals:\n"
            "        if x in seen:\n"
            "            return x\n"
            "        seen.add(x)\n"
            "    return None"
        ),
        "checklist": [
            "Tránh `sorted(set(...))` nếu đề bài yêu cầu giữ nguyên thứ tự xuất hiện ban đầu.",
            "Khi đếm trong dictionary, luôn dùng `counts.get(key, 0) + 1` để tránh `KeyError`.",
            "Khóa của `dict` / phần tử của `set` phải là kiểu bất biến (`str`, `tuple`, `int`), không dùng `list`.",
        ],
    },
    "ds-patterns": {
        "title": "Bài mẫu tương tự: Đảo ngược chuỗi bằng Stack",
        "problem_prompt": (
            "Dùng cấu trúc Ngăn xếp (LIFO) đẩy từng ký tự vào rồi lần lượt lấy ra để tạo chuỗi đảo ngược."
        ),
        "sample_code": (
            "def reverse_with_stack(text):\n"
            "    stack = []\n"
            "    for ch in text:\n"
            "        stack.append(ch)\n"
            "    out = []\n"
            "    while stack:\n"
            "        out.append(stack.pop())\n"
            "    return ''.join(out)"
        ),
        "checklist": [
            "Luôn kiểm tra `if not stack:` trước khi gọi `stack.pop()`, và kiểm tra stack có còn dư cuối vòng lặp không.",
            "Với hai con trỏ / cửa sổ trượt, tự vẽ chỉ số `i`, `j` trên ví dụ 3–4 phần tử để tránh lệch biên.",
            "Đảm bảo mọi nhánh `while` đều cập nhật biến điều khiển để không rơi vào vòng lặp vô hạn.",
        ],
    },
}

TOPIC_DEFINITIONS: dict[str, dict[str, Any]] = {
    "loops-conditions": {
        "slug": "loops-conditions",
        "name": "Vòng lặp & Điều kiện",
        "short_name": "Vòng lặp",
        "description": "Biến tích lũy, điều kiện rẽ nhánh, thoát sớm và kiểm soát biên lặp.",
    },
    "strings": {
        "slug": "strings",
        "name": "Chuỗi & Xử lý Văn bản",
        "short_name": "Chuỗi",
        "description": "Slicing, tách/nối từ, chuẩn hóa khoảng trắng, Unicode và nén chuỗi.",
    },
    "lists-arrays": {
        "slug": "lists-arrays",
        "name": "Danh sách & Ma trận 2D",
        "short_name": "Danh sách",
        "description": "Chỉ số mảng, lọc an toàn không mutate sai, ma trận vuông và gộp khoảng.",
    },
    "math-algorithms": {
        "slug": "math-algorithms",
        "name": "Toán học & Thuật toán số",
        "short_name": "Thuật toán số",
        "description": "Giai thừa, Fibonacci, số nguyên tố, Euclid và tìm kiếm nhị phân.",
    },
    "hash-sets-dicts": {
        "slug": "hash-sets-dicts",
        "name": "Set, Dictionary & Ánh xạ",
        "short_name": "Set & Dict",
        "description": "Đếm tần suất, tra cứu O(1), gom nhóm theo khóa và khử trùng lặp.",
    },
    "ds-patterns": {
        "slug": "ds-patterns",
        "name": "Mẫu Thuật toán & Stack",
        "short_name": "Stack & Patterns",
        "description": "Hai con trỏ, cửa sổ trượt, ngăn xếp kiểm tra ngoặc và biểu thức hậu tố.",
    },
}

EXERCISE_TYPE_DEFINITIONS: dict[str, dict[str, str]] = {
    "coding": {
        "code": "coding",
        "label": "Viết mã từ đầu",
        "short_label": "Viết mã",
        "pedagogical_role": "Rèn tư duy thiết kế lời giải độc lập từ đặc tả và ca kiểm thử.",
    },
    "debugging": {
        "code": "debugging",
        "label": "Săn lỗi (Debug)",
        "short_label": "Săn lỗi",
        "pedagogical_role": "Đọc hiểu mã có sẵn, phát hiện lỗi tư duy ẩn và sửa đúng trọng tâm.",
    },
    "parsons": {
        "code": "parsons",
        "label": "Sắp xếp khối lệnh",
        "short_label": "Parsons",
        "pedagogical_role": "Giảm tải cú pháp bằng cách sắp xếp logic, chỉnh thụt lề và loại bỏ dòng nhiễu.",
    },
    "concept_check": {
        "code": "concept_check",
        "label": "Đọc hiểu & Khái niệm",
        "short_label": "Khái niệm",
        "pedagogical_role": "Kiểm tra khả năng đọc vết chạy biến (code tracing) và nhận diện bẫy tư duy.",
    },
}

# Ánh xạ metadata sư phạm cho 20 bài cốt lõi P01-P20 (giữ nguyên toàn bộ test & slug gốc).
CORE_PROBLEM_PEDAGOGY: dict[str, dict[str, Any]] = {
    "P01": {
        "difficulty_level": "L1",
        "exercise_type": "coding",
        "topic_slug": "loops-conditions",
        "bloom_level": "apply",
        "xp_reward": 80,
        "estimated_minutes": 6,
        "curriculum_order": 10,
        "lesson_summary": (
            "Mẫu biến tích lũy (Accumulator Pattern): khởi tạo total = 0 trước vòng lặp, "
            "cộng dồn từng phần tử bên trong vòng lặp và chỉ return sau khi duyệt hết danh sách."
        ),
        "concept_tags": ["accumulator", "for-loop", "empty-list"],
    },
    "P02": {
        "difficulty_level": "L1",
        "exercise_type": "coding",
        "topic_slug": "loops-conditions",
        "bloom_level": "apply",
        "xp_reward": 80,
        "estimated_minutes": 6,
        "curriculum_order": 20,
        "lesson_summary": (
            "Toán tử chia lấy dư (%) trong Python: một số nguyên n là số chẵn khi và chỉ khi n % 2 == 0 "
            "(đúng cho cả số 0 và số âm như -2, -4)."
        ),
        "concept_tags": ["modulo", "filtering", "negative-numbers"],
    },
    "P03": {
        "difficulty_level": "L1",
        "exercise_type": "coding",
        "topic_slug": "lists-arrays",
        "bloom_level": "apply",
        "xp_reward": 90,
        "estimated_minutes": 8,
        "curriculum_order": 30,
        "lesson_summary": (
            "Bẫy khởi tạo giá trị lớn nhất: KHÔNG khởi tạo largest = 0 vì danh sách có thể chứa toàn số âm. "
            "Hãy kiểm tra rỗng trước rồi khởi tạo từ phần tử đầu tiên numbers[0]."
        ),
        "concept_tags": ["initialization-trap", "empty-guard", "linear-scan"],
    },
    "P04": {
        "difficulty_level": "L1",
        "exercise_type": "coding",
        "topic_slug": "strings",
        "bloom_level": "understand",
        "xp_reward": 80,
        "estimated_minutes": 5,
        "curriculum_order": 40,
        "lesson_summary": (
            "Slicing chuỗi trong Python: cú pháp text[start:stop:step] với step = -1 duyệt ngược toàn bộ "
            "chuỗi, bảo toàn nguyên vẹn cả ký tự Unicode và dấu cách."
        ),
        "concept_tags": ["slicing", "unicode", "immutable-string"],
    },
    "P05": {
        "difficulty_level": "L1",
        "exercise_type": "coding",
        "topic_slug": "strings",
        "bloom_level": "apply",
        "xp_reward": 85,
        "estimated_minutes": 7,
        "curriculum_order": 50,
        "lesson_summary": (
            "Đọc kỹ yêu cầu phân biệt hoa/thường và khoảng trắng. Chuỗi đối xứng có thể kiểm tra bằng "
            "so sánh chuỗi gốc với chuỗi đảo ngược hoặc đối xứng hai đầu bằng chỉ số."
        ),
        "concept_tags": ["palindrome", "case-sensitivity", "boolean-return"],
    },
    "P06": {
        "difficulty_level": "L1",
        "exercise_type": "coding",
        "topic_slug": "math-algorithms",
        "bloom_level": "apply",
        "xp_reward": 90,
        "estimated_minutes": 8,
        "curriculum_order": 60,
        "lesson_summary": (
            "Chú ý cận trên của range(start, stop): Python dừng trước stop, nên để nhân đến n cần dùng "
            "range(1, n + 1) hoặc range(2, n + 1). Khởi tạo tích bằng 1 giúp tự nhiên thỏa mãn 0! = 1."
        ),
        "concept_tags": ["range-bounds", "off-by-one", "product-accumulator"],
    },
    "P13": {
        "difficulty_level": "L1",
        "exercise_type": "coding",
        "topic_slug": "lists-arrays",
        "bloom_level": "apply",
        "xp_reward": 90,
        "estimated_minutes": 7,
        "curriculum_order": 70,
        "lesson_summary": (
            "Tìm vị trí ĐẦU TIÊN khác với vị trí CUỐI CÙNG: dùng enumerate(items) để vừa có chỉ số vừa có "
            "giá trị, và trả về ngay khi gặp phần tử khớp đầu tiên (early return)."
        ),
        "concept_tags": ["enumerate", "early-return", "linear-search"],
    },
    "P15": {
        "difficulty_level": "L1",
        "exercise_type": "coding",
        "topic_slug": "math-algorithms",
        "bloom_level": "apply",
        "xp_reward": 90,
        "estimated_minutes": 8,
        "curriculum_order": 80,
        "lesson_summary": (
            "Tách chữ số của số nguyên âm: luôn lấy trị tuyệt đối abs(n) trước khi lặp while n > 0 "
            "hoặc chuyển sang chuỗi để tránh vòng lặp bỏ qua số âm hoặc lỗi dấu '-'."
        ),
        "concept_tags": ["abs", "digit-extraction", "while-loop"],
    },
    "P07": {
        "difficulty_level": "L2",
        "exercise_type": "coding",
        "topic_slug": "math-algorithms",
        "bloom_level": "apply",
        "xp_reward": 110,
        "estimated_minutes": 10,
        "curriculum_order": 110,
        "lesson_summary": (
            "Truy hồi tuyến tính với 2 biến trạng thái (a, b = 0, 1): sau mỗi bước gán đồng thời "
            "a, b = b, a + b, biến a luôn giữ đúng F(k) ở bước thứ k."
        ),
        "concept_tags": ["fibonacci", "state-transition", "tuple-unpacking"],
    },
    "P08": {
        "difficulty_level": "L2",
        "exercise_type": "coding",
        "topic_slug": "math-algorithms",
        "bloom_level": "analyze",
        "xp_reward": 120,
        "estimated_minutes": 10,
        "curriculum_order": 120,
        "lesson_summary": (
            "Kiểm tra số nguyên tố hiệu quả: mọi n < 2 trả False; chỉ cần thử ước d sao cho d * d <= n "
            "(cẩn thận lỗi thiếu dấu '=' làm nhận nhầm số chính phương như 4 hoặc 49 là số nguyên tố!)."
        ),
        "concept_tags": ["primality", "sqrt-bound", "square-edge-case"],
    },
    "P09": {
        "difficulty_level": "L2",
        "exercise_type": "coding",
        "topic_slug": "math-algorithms",
        "bloom_level": "apply",
        "xp_reward": 115,
        "estimated_minutes": 9,
        "curriculum_order": 130,
        "lesson_summary": (
            "Thuật toán Euclid: gcd(a, b) = gcd(b, a % b) cho đến khi b == 0. Cách lặp while b "
            "tự động xử lý chuẩn cả trường hợp một số bằng 0 hoặc cả hai bằng 0."
        ),
        "concept_tags": ["euclid", "gcd", "while-loop"],
    },
    "P10": {
        "difficulty_level": "L2",
        "exercise_type": "coding",
        "topic_slug": "hash-sets-dicts",
        "bloom_level": "apply",
        "xp_reward": 120,
        "estimated_minutes": 10,
        "curriculum_order": 140,
        "lesson_summary": (
            "Kết hợp set (kiểm tra đã xuất hiện trong O(1)) với list (giữ nguyên thứ tự đầu tiên). "
            "Tránh dùng sorted(set(items)) vì sẽ phá vỡ thứ tự xuất hiện gốc."
        ),
        "concept_tags": ["set-lookup", "order-preservation", "deduplication"],
    },
    "P11": {
        "difficulty_level": "L2",
        "exercise_type": "coding",
        "topic_slug": "hash-sets-dicts",
        "bloom_level": "analyze",
        "xp_reward": 120,
        "estimated_minutes": 10,
        "curriculum_order": 150,
        "lesson_summary": (
            "Giá trị lớn thứ hai PHÂN BIỆT: nếu danh sách là [5, 5, 4] thì lớn thứ hai là 4 chứ không phải 5. "
            "Khử trùng bằng set trước khi tìm hoặc duy trì hai biến top1/top2 bỏ qua giá trị bằng top1."
        ),
        "concept_tags": ["distinct-values", "edge-case-none", "sorting-vs-scan"],
    },
    "P14": {
        "difficulty_level": "L2",
        "exercise_type": "coding",
        "topic_slug": "hash-sets-dicts",
        "bloom_level": "apply",
        "xp_reward": 115,
        "estimated_minutes": 9,
        "curriculum_order": 160,
        "lesson_summary": (
            "Mẫu bảng tần suất (Frequency Map): dùng dict.get(key, 0) + 1 để đếm mọi ký tự (kể cả dấu cách, "
            "chữ hoa/thường và Unicode) trong một lần duyệt O(n)."
        ),
        "concept_tags": ["dictionary", "frequency-count", "dict-get"],
    },
    "P16": {
        "difficulty_level": "L2",
        "exercise_type": "coding",
        "topic_slug": "strings",
        "bloom_level": "apply",
        "xp_reward": 110,
        "estimated_minutes": 8,
        "curriculum_order": 170,
        "lesson_summary": (
            "Sự khác biệt quan trọng giữa text.split() (không đối số: gom mọi nhóm space/tab/newline và bỏ "
            "khoảng trắng thừa hai đầu) và text.split(' ') (tạo ra nhiều chuỗi rỗng)."
        ),
        "concept_tags": ["str-split", "str-join", "whitespace-normalization"],
    },
    "P19": {
        "difficulty_level": "L2",
        "exercise_type": "coding",
        "topic_slug": "strings",
        "bloom_level": "understand",
        "xp_reward": 105,
        "estimated_minutes": 7,
        "curriculum_order": 180,
        "lesson_summary": (
            "Đếm từ chuẩn với str.split(): trả về danh sách rỗng [] cho chuỗi '' hoặc '   ', "
            "giúp tránh lỗi đếm nhầm chuỗi rỗng thành 1 từ khi dùng split(' ')."
        ),
        "concept_tags": ["tokenization", "whitespace", "empty-string"],
    },
    "P12": {
        "difficulty_level": "L3",
        "exercise_type": "coding",
        "topic_slug": "ds-patterns",
        "bloom_level": "analyze",
        "xp_reward": 150,
        "estimated_minutes": 14,
        "curriculum_order": 210,
        "lesson_summary": (
            "Kỹ thuật hai con trỏ (Two Pointers) cho bước Merge của Merge Sort: so sánh left[i] và right[j], "
            "đẩy phần tử nhỏ hơn vào kết quả trong O(n + m), sau đó nối phần còn dư của hai mảng."
        ),
        "concept_tags": ["two-pointers", "merge", "linear-time"],
    },
    "P17": {
        "difficulty_level": "L3",
        "exercise_type": "coding",
        "topic_slug": "hash-sets-dicts",
        "bloom_level": "analyze",
        "xp_reward": 145,
        "estimated_minutes": 12,
        "curriculum_order": 220,
        "lesson_summary": (
            "Giao hai danh sách giữ thứ tự của left: chuyển right sang set để tra cứu O(1), duyệt left "
            "và dùng thêm tập seen để tránh thêm trùng lặp."
        ),
        "concept_tags": ["set-intersection", "order-preservation", "complexity"],
    },
    "P18": {
        "difficulty_level": "L3",
        "exercise_type": "coding",
        "topic_slug": "lists-arrays",
        "bloom_level": "apply",
        "xp_reward": 140,
        "estimated_minutes": 10,
        "curriculum_order": 230,
        "lesson_summary": (
            "Truy cập mảng 2 chiều (Ma trận vuông n x n): phần tử nằm trên đường chéo chính có chỉ số hàng "
            "bằng chỉ số cột: matrix[i][i] với i chạy từ 0 đến len(matrix) - 1."
        ),
        "concept_tags": ["matrix-2d", "indexing", "diagonal"],
    },
    "P20": {
        "difficulty_level": "L3",
        "exercise_type": "coding",
        "topic_slug": "ds-patterns",
        "bloom_level": "analyze",
        "xp_reward": 165,
        "estimated_minutes": 15,
        "curriculum_order": 240,
        "lesson_summary": (
            "Cấu trúc Ngăn xếp (Stack - LIFO): chỉ đếm số ngoặc mở/đóng là SAI với trường hợp '([)]' hay ')('. "
            "Cần đẩy ngoặc mở vào stack, gặp ngoặc đóng phải khớp đúng đỉnh stack và cuối cùng stack phải rỗng."
        ),
        "concept_tags": ["stack", "lifo", "matching-pairs"],
    },
}

# =====================================================================
# BÀI ĐÁNH GIÁ ĐỊNH VỊ TRÌNH ĐỘ ĐẦU VÀO (PLACEMENT DIAGNOSTIC — 8 CÂU L1->L4)
# =====================================================================
PLACEMENT_QUESTIONS: list[dict[str, Any]] = [
    {
        "id": "PL01",
        "difficulty_level": "L1",
        "topic_slug": "loops-conditions",
        "prompt": "Đoạn mã sau trả về giá trị nào khi gọi `calc([2, 3, 4])`?",
        "code": (
            "def calc(nums):\n"
            "    total = 0\n"
            "    for x in nums:\n"
            "        total += x\n"
            "        return total\n"
            "    return total"
        ),
        "options": [
            {"key": "A", "label": "9"},
            {"key": "B", "label": "2"},
            {"key": "C", "label": "0"},
            {"key": "D", "label": "Lỗi cú pháp (SyntaxError)"},
        ],
        "correct_option": "B",
        "explanations": {
            "A": "Sai: lệnh `return total` bị thụt vào bên trong vòng lặp `for`, nên hàm thoát ngay ở phần tử đầu tiên thay vì cộng hết.",
            "B": "Chính xác! Ở vòng lặp đầu tiên `x = 2`, `total` thành `2` rồi gặp ngay `return total` nên hàm kết thúc luôn.",
            "C": "Sai: `total += x` chạy trước lệnh `return` nên `total` đã tăng từ `0` lên `2`.",
            "D": "Sai: mã hoàn toàn đúng cú pháp Python, đây là lỗi logic do thụt lề sai vị trí lệnh `return`.",
        },
    },
    {
        "id": "PL02",
        "difficulty_level": "L1",
        "topic_slug": "lists-arrays",
        "prompt": "Hàm tìm số lớn nhất dưới đây sẽ bị SAI với đầu vào nào?",
        "code": (
            "def find_max(nums):\n"
            "    best = 0\n"
            "    for x in nums:\n"
            "        if x > best:\n"
            "            best = x\n"
            "    return best"
        ),
        "options": [
            {"key": "A", "label": "[0, 1, 5]"},
            {"key": "B", "label": "[10, 2, 10]"},
            {"key": "C", "label": "[-7, -2, -9]"},
            {"key": "D", "label": "[4]"},
        ],
        "correct_option": "C",
        "explanations": {
            "A": "Sai: danh sách có số dương > 0 nên `best` cập nhật đúng thành 5.",
            "B": "Sai: `best` cập nhật đúng thành 10 dù số 10 lặp lại.",
            "C": "Chính xác! Vì khởi tạo `best = 0`, mọi số âm đều nhỏ hơn 0 nên hàm trả nhầm `0` thay vì `-2`.",
            "D": "Sai: `4 > 0` nên hàm vẫn trả đúng `4`.",
        },
    },
    {
        "id": "PL03",
        "difficulty_level": "L2",
        "topic_slug": "strings",
        "prompt": "Kết quả của `len('   '.split(' '))` và `len('   '.split())` lần lượt là gì?",
        "code": (
            "a = len('   '.split(' '))\n"
            "b = len('   '.split())"
        ),
        "options": [
            {"key": "A", "label": "a = 0, b = 0"},
            {"key": "B", "label": "a = 4, b = 0"},
            {"key": "C", "label": "a = 3, b = 1"},
            {"key": "D", "label": "a = 1, b = 0"},
        ],
        "correct_option": "B",
        "explanations": {
            "A": "Sai: `split(' ')` cắt theo từng dấu cách riêng lẻ, 3 dấu cách tạo ra 4 chuỗi rỗng `['', '', '', '']`.",
            "B": "Chính xác! `'   '.split(' ')` sinh 4 chuỗi rỗng (len = 4), còn `'   '.split()` gom mọi khoảng trắng nên trả `[]` (len = 0).",
            "C": "Sai: n dấu phân tách tạo ra n + 1 phần tử; còn `split()` không đối số bỏ toàn bộ khoảng trắng thừa.",
            "D": "Sai: `split(' ')` không gom nhóm các dấu cách liền kề.",
        },
    },
    {
        "id": "PL04",
        "difficulty_level": "L2",
        "topic_slug": "hash-sets-dicts",
        "prompt": "Để loại bỏ phần tử trùng trong danh sách `items` nhưng GIỮ NGUYÊN thứ tự xuất hiện đầu tiên với độ phức tạp trung bình O(n), cách nào đúng nhất?",
        "code": "# Ví dụ: [3, 1, 3, 2, 1] -> [3, 1, 2]",
        "options": [
            {"key": "A", "label": "return sorted(set(items))"},
            {"key": "B", "label": "Dùng một `set` lưu phần tử đã thấy kết hợp `list` để nối phần tử mới"},
            {"key": "C", "label": "Dùng `list(set(items))` vì `set` luôn giữ thứ tự chèn"},
            {"key": "D", "label": "Sắp xếp danh sách rồi bỏ phần tử kề nhau giống nhau"},
        ],
        "correct_option": "B",
        "explanations": {
            "A": "Sai: `sorted()` làm mất thứ tự xuất hiện ban đầu (`[3, 1, 2]` thành `[1, 2, 3]`).",
            "B": "Chính xác! Tra cứu `item not in seen` trên `set` tốn O(1), kết hợp `result.append(item)` giữ đúng thứ tự gốc trong O(n).",
            "C": "Sai: `set` trong Python KHÔNG đảm bảo giữ thứ tự chèn (chỉ `dict` từ Python 3.7+ mới giữ thứ tự chèn).",
            "D": "Sai: sắp xếp làm thay đổi thứ tự xuất hiện ban đầu và tốn O(n log n).",
        },
    },
    {
        "id": "PL05",
        "difficulty_level": "L3",
        "topic_slug": "ds-patterns",
        "prompt": "Vì sao chỉ đếm số ngoặc mở bằng số ngoặc đóng là KHÔNG ĐỦ để kiểm tra ngoặc cân bằng?",
        "code": "s1 = ')('\ns2 = '([)]'",
        "options": [
            {"key": "A", "label": "Vì hàm `.count()` chạy quá chậm với chuỗi ngắn"},
            {"key": "B", "label": "Vì không kiểm soát được thứ tự đóng mở và quy tắc lồng nhau LIFO"},
            {"key": "C", "label": "Vì Python không cho phép đếm ký tự ngoặc vuông"},
            {"key": "D", "label": "Chỉ sai với `s1`, còn `s2` là chuỗi hợp lệ"},
        ],
        "correct_option": "B",
        "explanations": {
            "A": "Sai: vấn đề nằm ở tính đúng đắn thuật toán, không phải tốc độ `.count()`.",
            "B": "Chính xác! Cả `')('` lẫn `'([)]'` đều có số ngoặc mở = ngoặc đóng nhưng vi phạm thứ tự đóng-mở LIFO của ngăn xếp (Stack).",
            "C": "Sai: `.count('[')` hoàn toàn hợp lệ trong Python.",
            "D": "Sai: `'([)]'` cũng sai vì `)` đóng trước khi `]` được đóng.",
        },
    },
    {
        "id": "PL06",
        "difficulty_level": "L3",
        "topic_slug": "math-algorithms",
        "prompt": "Trong vòng lặp tìm kiếm nhị phân chuẩn với `low = 0, high = len(arr) - 1`, điều kiện dừng nào đảm bảo KHÔNG bỏ sót mảng 1 phần tử?",
        "code": (
            "while ???:\n"
            "    mid = (low + high) // 2\n"
            "    if arr[mid] == target: return mid\n"
            "    elif arr[mid] < target: low = mid + 1\n"
            "    else: high = mid - 1"
        ),
        "options": [
            {"key": "A", "label": "while low < high:"},
            {"key": "B", "label": "while low <= high:"},
            {"key": "C", "label": "while low != high:"},
            {"key": "D", "label": "while mid > 0:"},
        ],
        "correct_option": "B",
        "explanations": {
            "A": "Sai: khi mảng có 1 phần tử (`low == high == 0`), `low < high` sai ngay từ đầu nên không kiểm tra `arr[0]`.",
            "B": "Chính xác! Do đoạn tìm kiếm là đoạn đóng `[low, high]`, cần `low <= high` để kiểm tra cả trường hợp còn đúng 1 phần tử.",
            "C": "Sai: cũng bỏ qua trường hợp `low == high` và dễ lặp vô hạn nếu `low` vượt `high`.",
            "D": "Sai: `mid` chưa được khởi tạo trước vòng lặp và có thể bằng 0 khi tìm phần tử đầu tiên.",
        },
    },
    {
        "id": "PL07",
        "difficulty_level": "L4",
        "topic_slug": "hash-sets-dicts",
        "prompt": "Để gom nhóm các từ đảo chữ (anagrams như `'eat'`, `'tea'`, `'ate'`) bằng Dictionary, khóa (key) nào hợp lệ và phân nhóm chính xác nhất?",
        "code": "words = ['eat', 'tea', 'tan', 'ate', 'nat', 'bat']",
        "options": [
            {"key": "A", "label": "key = sorted(word)  # kiểu list"},
            {"key": "B", "label": "key = set(word)"},
            {"key": "C", "label": "key = ''.join(sorted(word))  # hoặc tuple(sorted(word))"},
            {"key": "D", "label": "key = sum(ord(c) for c in word)"},
        ],
        "correct_option": "C",
        "explanations": {
            "A": "Sai: `list` là kiểu khả biến (unhashable), sẽ gây lỗi `TypeError: unhashable type: 'list'` khi làm key của dict.",
            "B": "Sai: vừa unhashable (`set` không làm key được), vừa đánh mất số lần lặp ký tự (`'aab'` và `'abb'` có cùng tập ký tự).",
            "C": "Chính xác! Chuỗi hoặc tuple các ký tự đã sắp xếp vừa hashable vừa biểu diễn duy nhất đa tập ký tự của từ.",
            "D": "Sai: hai từ không phải đảo chữ vẫn có thể trùng tổng mã ASCII (va chạm hash, ví dụ `'ac'` và `'bb'`).",
        },
    },
    {
        "id": "PL08",
        "difficulty_level": "L4",
        "topic_slug": "lists-arrays",
        "prompt": "Trước khi gộp các khoảng giao nhau (Merge Intervals), bước tiền xử lý bắt buộc giúp thuật toán chạy trong O(n log n) chỉ với 1 lần duyệt là gì?",
        "code": "intervals = [[8, 10], [1, 3], [2, 6]]  # kết quả: [[1, 6], [8, 10]]",
        "options": [
            {"key": "A", "label": "Sắp xếp các khoảng tăng dần theo điểm bắt đầu (start)"},
            {"key": "B", "label": "Sắp xếp các khoảng theo độ dài (end - start)"},
            {"key": "C", "label": "Chuyển toàn bộ các điểm nguyên trong khoảng vào một tập hợp"},
            {"key": "D", "label": "Đảo ngược danh sách rồi so sánh từng cặp liền kề"},
        ],
        "correct_option": "A",
        "explanations": {
            "A": "Chính xác! Khi đã sắp tăng dần theo `start`, mọi khoảng có thể giao nhau luôn đứng liền kề nhau nên chỉ cần so sánh `cur_start <= last_end` trong 1 lượt duyệt.",
            "B": "Sai: sắp theo độ dài không đảm bảo các khoảng giao nhau đứng cạnh nhau.",
            "C": "Sai: không hoạt động với khoảng rộng (tốn bộ nhớ lớn) và mất ranh giới khoảng rời nhau sát cạnh như `[1,2]` và `[3,4]`.",
            "D": "Sai: thứ tự ban đầu tùy ý nên đảo ngược không đảm bảo tính kề nhau.",
        },
    },
]

# =====================================================================
# CÁC MÔ-ĐUN KIỂM TRA ĐỌC HIỂU CODE & KHÁI NIỆM THEO 4 CẤP ĐỘ (CONCEPT CHECK)
# =====================================================================
CONCEPT_MODULES: list[dict[str, Any]] = [
    {
        "module_key": "concept-l1",
        "difficulty_level": "L1",
        "topic_slug": "loops-conditions",
        "title": "Đọc hiểu Vòng lặp, Điều kiện & Biên rỗng (L1)",
        "description": "Rèn kỹ năng đọc vết chạy biến (code tracing) trước khi viết mã L1.",
        "xp_reward": 60,
        "questions": [
            {
                "id": "CL1-1",
                "prompt": "Vòng lặp `for i in range(1, 5):` duyệt qua những giá trị nào của `i`?",
                "code": "res = []\nfor i in range(1, 5):\n    res.append(i)",
                "options": [
                    {"key": "A", "label": "[1, 2, 3, 4, 5]"},
                    {"key": "B", "label": "[1, 2, 3, 4]"},
                    {"key": "C", "label": "[0, 1, 2, 3, 4]"},
                    {"key": "D", "label": "[2, 3, 4, 5]"},
                ],
                "correct_option": "B",
                "explanations": {
                    "A": "Sai: cận trên `5` trong `range(1, 5)` KHÔNG được bao gồm (half-open interval `[1, 5)`).",
                    "B": "Chính xác! `range(start, stop)` bắt đầu từ `start` và dừng tại `stop - 1`.",
                    "C": "Sai: `start` đã được chỉ định là `1`, không bắt đầu từ `0`.",
                    "D": "Sai: `start = 1` được bao gồm trong dãy.",
                },
            },
            {
                "id": "CL1-2",
                "prompt": "Trong Python, biểu thức `(-4) % 2 == 0` có giá trị là gì?",
                "code": "print((-4) % 2 == 0, (-3) % 2 == 1)",
                "options": [
                    {"key": "A", "label": "False vì số âm không chia hết cho 2"},
                    {"key": "B", "label": "True vì -4 chia 2 dư 0"},
                    {"key": "C", "label": "Báo lỗi ValueError"},
                    {"key": "D", "label": "Trả về -0 nên khác 0"},
                ],
                "correct_option": "B",
                "explanations": {
                    "A": "Sai: theo toán học lẫn Python, số nguyên âm chẵn luôn có phần dư chia 2 bằng 0.",
                    "B": "Chính xác! `(-4) % 2` bằng `0`, do đó điều kiện `n % 2 == 0` đúng với mọi số chẵn kể cả 0 và số âm.",
                    "C": "Sai: phép `%` hoạt động bình thường trên số âm.",
                    "D": "Sai: số nguyên trong Python không có `-0` tách biệt khỏi `0`.",
                },
            },
            {
                "id": "CL1-3",
                "prompt": "Giá trị của `text[:-1]` khi `text = 'Python'` là gì?",
                "code": "text = 'Python'\nprint(text[:-1])",
                "options": [
                    {"key": "A", "label": "'nohtyP'"},
                    {"key": "B", "label": "'Pytho'"},
                    {"key": "C", "label": "'ython'"},
                    {"key": "D", "label": "'n'"},
                ],
                "correct_option": "B",
                "explanations": {
                    "A": "Sai: đảo chuỗi cần hai dấu hai chấm `text[::-1]` (step = -1), còn `text[:-1]` là cắt bỏ ký tự cuối.",
                    "B": "Chính xác! `:-1` có nghĩa là lấy từ đầu đến trước ký tự cuối cùng.",
                    "C": "Sai: `'ython'` là kết quả của `text[1:]`.",
                    "D": "Sai: `'n'` là kết quả của `text[-1]`.",
                },
            },
        ],
    },
    {
        "module_key": "concept-l2",
        "difficulty_level": "L2",
        "topic_slug": "hash-sets-dicts",
        "title": "Bẫy Mutate List, Dict & Biên Số học (L2)",
        "description": "Nhận diện nhanh các lỗi kinh điển ở trình độ L2: sửa list khi đang duyệt, số chính phương và dict.",
        "xp_reward": 80,
        "questions": [
            {
                "id": "CL2-1",
                "prompt": "Điều gì xảy ra khi chạy đoạn mã xóa số âm dưới đây với `nums = [-1, -2, 3]`?",
                "code": (
                    "nums = [-1, -2, 3]\n"
                    "for x in nums:\n"
                    "    if x < 0:\n"
                    "        nums.remove(x)\n"
                    "print(nums)"
                ),
                "options": [
                    {"key": "A", "label": "[3]"},
                    {"key": "B", "label": "[-2, 3]"},
                    {"key": "C", "label": "[-1, 3]"},
                    {"key": "D", "label": "RuntimeError"},
                ],
                "correct_option": "B",
                "explanations": {
                    "A": "Sai: khi xóa `-1` ở index 0, `-2` bị trượt xuống index 0 còn con trỏ vòng lặp nhảy sang index 1 (`3`), nên `-2` bị bỏ sót!",
                    "B": "Chính xác! Xóa phần tử trên chính list đang duyệt làm dịch chỉ số và bỏ sót phần tử kế tiếp. Hãy tạo list mới hoặc lọc bằng list comprehension.",
                    "C": "Sai: `-1` bị xóa ở bước đầu tiên, phần tử bị bỏ sót là `-2`.",
                    "D": "Sai: Python chỉ ném RuntimeError khi đổi kích thước `dict`/`set` lúc duyệt, còn `list` thì âm thầm chạy sai logic!",
                },
            },
            {
                "id": "CL2-2",
                "prompt": "Nếu kiểm tra số nguyên tố bằng `for d in range(2, int(n ** 0.5)):`, hàm sẽ trả kết quả SAI với số nào?",
                "code": "n = 25\nlist(range(2, int(n ** 0.5)))  # -> [2, 3, 4]",
                "options": [
                    {"key": "A", "label": "n = 15"},
                    {"key": "B", "label": "n = 25"},
                    {"key": "C", "label": "n = 17"},
                    {"key": "D", "label": "n = 20"},
                ],
                "correct_option": "B",
                "explanations": {
                    "A": "Sai: `15` chia hết cho `3`, và `3` nằm trong `range(2, 3)`? Thực ra với 15, `int(15**0.5)=3` nên 15 cũng sai — nhưng `25 = 5*5` là ví dụ kinh điển nhất vì ước duy nhất của nó đúng bằng căn bậc hai `5`!",
                    "B": "Chính xác! `int(25 ** 0.5)` là `5`, nên `range(2, 5)` chỉ thử `2, 3, 4` và bỏ qua đúng ước `5`! Cần `int(n ** 0.5) + 1` hoặc `while d * d <= n`.",
                    "C": "Sai: 17 là số nguyên tố nên vẫn trả đúng True.",
                    "D": "Sai: 20 chia hết cho 2 nên dừng đúng ở `d = 2`.",
                },
            },
            {
                "id": "CL2-3",
                "prompt": "Cách nào an toàn và ngắn gọn nhất để tăng bộ đếm của khóa `ch` trong dictionary `counts`?",
                "code": "counts = {}",
                "options": [
                    {"key": "A", "label": "counts[ch] += 1"},
                    {"key": "B", "label": "counts[ch] = counts.get(ch, 0) + 1"},
                    {"key": "C", "label": "counts.add(ch)"},
                    {"key": "D", "label": "counts.get(ch, 0) += 1"},
                ],
                "correct_option": "B",
                "explanations": {
                    "A": "Sai: ném `KeyError` ở lần đầu tiên khóa `ch` chưa tồn tại trong `counts`.",
                    "B": "Chính xác! `counts.get(ch, 0)` trả về `0` nếu `ch` chưa có, sau đó cộng `1` và gán lại vào `counts[ch]`.",
                    "C": "Sai: `dict` không có phương thức `.add()` (đó là phương thức của `set`).",
                    "D": "Sai: không thể gán `+=` vào kết quả trả về của lời gọi hàm (`SyntaxError`).",
                },
            },
        ],
    },
    {
        "module_key": "concept-l3",
        "difficulty_level": "L3",
        "topic_slug": "ds-patterns",
        "title": "Cửa sổ trượt, Hai con trỏ & Stack (L3)",
        "description": "Củng cố tư duy tối ưu từ O(n*k) xuống O(n) và mô hình hóa bằng ngăn xếp.",
        "xp_reward": 100,
        "questions": [
            {
                "id": "CL3-1",
                "prompt": "Khi dùng kỹ thuật Cửa sổ trượt (Sliding Window) tính tổng lớn nhất của đoạn con độ dài `k`, bước cập nhật tổng từ vị trí `i - 1` sang `i` tốn độ phức tạp bao nhiêu?",
                "code": "window_sum += nums[i] - nums[i - k]",
                "options": [
                    {"key": "A", "label": "O(k) cho mỗi bước trượt"},
                    {"key": "B", "label": "O(1) cho mỗi bước trượt (tổng toàn bài O(n))"},
                    {"key": "C", "label": "O(n log n)"},
                    {"key": "D", "label": "O(n^2)"},
                ],
                "correct_option": "B",
                "explanations": {
                    "A": "Sai: đó là cách tính lại `sum(nums[i-k+1:i+1])` ở mỗi vị trí khiến tổng thời gian thành O(n*k).",
                    "B": "Chính xác! Chỉ cộng 1 phần tử mới vào và trừ 1 phần tử vừa rời cửa sổ nên mỗi bước chỉ tốn O(1).",
                    "C": "Sai: không cần sắp xếp dữ liệu trong bài toán cửa sổ trượt.",
                    "D": "Sai: cửa sổ trượt loại bỏ hoàn toàn vòng lặp lồng nhau.",
                },
            },
            {
                "id": "CL3-2",
                "prompt": "Trong thuật toán trộn hai danh sách đã sắp `left` và `right` bằng hai con trỏ `i, j`, vì sao sau vòng `while i < len(left) and j < len(right)` vẫn cần nối `left[i:]` và `right[j:]`?",
                "code": "return result + left[i:] + right[j:]",
                "options": [
                    {"key": "A", "label": "Để sắp xếp lại danh sách kết quả"},
                    {"key": "B", "label": "Vì vòng while dừng ngay khi MỘT trong hai danh sách hết phần tử, danh sách kia vẫn còn dư"},
                    {"key": "C", "label": "Để loại bỏ phần tử trùng lặp"},
                    {"key": "D", "label": "Chỉ cần nối khi hai danh sách có độ dài bằng nhau"},
                ],
                "correct_option": "B",
                "explanations": {
                    "A": "Sai: các phần tử còn dư vốn đã được sắp tăng dần và lớn hơn hoặc bằng mọi phần tử trong `result`.",
                    "B": "Chính xác! Ngay cả khi hai danh sách dài bằng nhau, một bên vẫn luôn chạm cuối trước bên còn lại.",
                    "C": "Sai: bước này giữ nguyên toàn bộ phần tử còn dư, không xóa trùng.",
                    "D": "Sai: cần cho mọi trường hợp (cả bằng nhau lẫn khác độ dài).",
                },
            },
            {
                "id": "CL3-3",
                "prompt": "Trong bài kiểm tra ngoặc cân bằng bằng Stack, tại sao ở cuối hàm phải `return not stack` thay vì `return True`?",
                "code": "text = '((('",
                "options": [
                    {"key": "A", "label": "Để trả về số lượng ngoặc đã khớp"},
                    {"key": "B", "label": "Để phát hiện trường hợp còn dư ngoặc mở chưa được đóng (như `'((('`)"},
                    {"key": "C", "label": "Để tránh lỗi chia cho 0"},
                    {"key": "D", "label": "Hai cách giống hệt nhau"},
                ],
                "correct_option": "B",
                "explanations": {
                    "A": "Sai: `not stack` trả về `bool` (`True` nếu rỗng, `False` nếu còn phần tử).",
                    "B": "Chính xác! Với `'((('`, vòng lặp không bao giờ gặp ngoặc đóng sai, nhưng kết thúc vẫn còn 3 ngoặc mở trong `stack` nên phải trả `False`.",
                    "C": "Sai: không có phép chia nào trong thuật toán này.",
                    "D": "Sai: `return True` sẽ nhận nhầm mọi chuỗi chỉ gồm ngoặc mở là hợp lệ.",
                },
            },
        ],
    },
    {
        "module_key": "concept-l4",
        "difficulty_level": "L4",
        "topic_slug": "ds-patterns",
        "title": "Tư duy Tối ưu & Biên Ẩn Nâng cao (L4)",
        "description": "Phân tích sắc bén các chi tiết tinh tế ở trình độ L4: RPN chia số âm, Two Sum HashMap và nén RLE.",
        "xp_reward": 120,
        "questions": [
            {
                "id": "CL4-1",
                "prompt": "Trong Python, khi tính biểu thức hậu tố (RPN) yêu cầu phép chia cắt phần thập phân về 0 (như `-7 / 2 = -3`), biểu thức nào ĐÚNG?",
                "code": "a, b = -7, 2\n# -7 // 2 == -4 (làm tròn xuống -∞!)",
                "options": [
                    {"key": "A", "label": "a // b"},
                    {"key": "B", "label": "int(a / b)"},
                    {"key": "C", "label": "round(a / b)"},
                    {"key": "D", "label": "abs(a) // abs(b)"},
                ],
                "correct_option": "B",
                "explanations": {
                    "A": "Sai: phép `//` trong Python làm tròn xuống âm vô cực (`-7 // 2 == -4`, không phải `-3`).",
                    "B": "Chính xác! `int(a / b)` cắt bỏ phần thập phân hướng về 0 (`int(-3.5) == -3`), khớp chuẩn bài toán RPN.",
                    "C": "Sai: `round(-3.5)` trả `-4` theo quy tắc banker's rounding.",
                    "D": "Sai: làm mất dấu âm của thương.",
                },
            },
            {
                "id": "CL4-2",
                "prompt": "Khi giải Two Sum bằng HashMap trong 1 lần duyệt (`seen`), nếu mảng là `[3, 2, 4]` và `target = 6`, vì sao phải kiểm tra `complement in seen` TRƯỚC khi ghi `seen[num] = i`?",
                "code": "for i, num in enumerate(nums):\n    comp = target - num\n    ...",
                "options": [
                    {"key": "A", "label": "Để không vô tình ghép phần tử `3` ở index 0 với CHÍNH NÓ (`[0, 0]`)"},
                    {"key": "B", "label": "Để tiết kiệm bộ nhớ RAM"},
                    {"key": "C", "label": "Vì Python không cho phép kiểm tra sau khi gán"},
                    {"key": "D", "label": "Thứ tự nào cũng cho cùng kết quả"},
                ],
                "correct_option": "A",
                "explanations": {
                    "A": "Chính xác! Nếu ghi `seen[3] = 0` trước rồi mới tìm `6 - 3 = 3`, thuật toán sẽ tự ghép phần tử index 0 với chính nó!",
                    "B": "Sai: bộ nhớ sử dụng như nhau, đây là vấn đề tính đúng đắn với trường hợp `2 * num == target`.",
                    "C": "Sai: hoàn toàn hợp lệ về cú pháp nhưng sai về logic.",
                    "D": "Sai: với `[3, 2, 4], target = 6`, ghi trước sẽ trả sai `[0, 0]` thay vì `[1, 2]`.",
                },
            },
            {
                "id": "CL4-3",
                "prompt": "Khi triển khai thuật toán nén chuỗi Run-Length Encoding (`'aaabb'` -> `'a3b2'`) bằng cách duyệt từng ký tự và ghi kết quả mỗi khi ký tự thay đổi, lỗi phổ biến nhất là gì?",
                "code": "# Khi i đi tới hết chuỗi 'aaabb', nhóm 'b2' có thể chưa được đẩy vào kết quả!",
                "options": [
                    {"key": "A", "label": "Dùng sai kiểu float"},
                    {"key": "B", "label": "Quên flush (ghi nốt) nhóm ký tự cuối cùng sau khi kết thúc vòng lặp"},
                    {"key": "C", "label": "Không thể nối chuỗi trong Python"},
                    {"key": "D", "label": "Chuỗi chỉ có 1 ký tự gây chia cho 0"},
                ],
                "correct_option": "B",
                "explanations": {
                    "A": "Sai: bài nén chuỗi chỉ dùng `str` và `int`.",
                    "B": "Chính xác! Vì nhóm cuối cùng không có ký tự khác đứng sau để kích hoạt nhánh `else`, cần ghi nốt nhóm cuối sau vòng lặp.",
                    "C": "Sai: Python nối chuỗi dễ dàng bằng `''.join(parts)`.",
                    "D": "Sai: không có phép chia nào trong thuật toán RLE.",
                },
            },
        ],
    },
]

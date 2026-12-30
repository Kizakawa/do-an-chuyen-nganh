"""Chẩn đoán sư phạm miễn phí (không tốn quota AI): Việt hóa lỗi Python & Cổng kiểm tra nỗ lực tối thiểu."""

from __future__ import annotations

import ast
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class EffortCheckResult:
    sufficient: bool
    reason_code: str | None = None
    guidance_vi: str | None = None


def _normalize_whitespace(code: str) -> str:
    return "\n".join(line.rstrip() for line in code.strip().splitlines())


def _is_stub_body(statements: list[ast.stmt]) -> bool:
    meaningful: list[ast.stmt] = []
    for stmt in statements:
        # Bỏ qua docstring hoặc Ellipsis (...) hoặc pass
        if isinstance(stmt, ast.Pass):
            continue
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
            if stmt.value.value is Ellipsis or isinstance(stmt.value.value, str):
                continue
        if isinstance(stmt, ast.Return) and stmt.value is None:
            continue
        meaningful.append(stmt)
    return len(meaningful) == 0


def check_minimum_effort(
    source_code: str,
    function_name: str,
    *,
    exercise_type: str = "coding",
    starter_code: str | None = None,
    io_mode: str = "function",
) -> EffortCheckResult:
    """Kiểm tra sinh viên đã thực sự thử viết/sửa mã trước khi xin gợi ý AI (không trừ quota nếu chưa đạt)."""
    cleaned = source_code.strip()
    if not cleaned:
        return EffortCheckResult(
            sufficient=False,
            reason_code="insufficient_attempt",
            guidance_vi=(
                "Bạn chưa viết mã nguồn. Hãy thử tự phác thảo hướng xử lý cơ bản "
                "và nộp lại trước khi yêu cầu trợ giảng AI."
            ),
        )

    if (
        exercise_type == "debugging"
        and starter_code
        and _normalize_whitespace(cleaned) == _normalize_whitespace(starter_code)
    ):
        return EffortCheckResult(
            sufficient=False,
            reason_code="insufficient_attempt",
            guidance_vi=(
                "Đây là bài Săn lỗi nhưng mã nộp vẫn giống hệt mã lỗi ban đầu. "
                "Hãy đọc kết quả các test sai, thử sửa ít nhất một dòng nghi ngờ rồi nộp lại trước khi xin gợi ý!"
            ),
        )

    try:
        tree = ast.parse(cleaned)
    except SyntaxError:
        # Mã có lỗi cú pháp vẫn là nỗ lực thực sự (cho phép đi tiếp hoặc nhận chẩn đoán cú pháp)
        return EffortCheckResult(sufficient=True)

    if io_mode == "stdio":
        if not tree.body or _is_stub_body(tree.body):
            return EffortCheckResult(
                sufficient=False,
                reason_code="insufficient_attempt",
                guidance_vi=(
                    "Chương trình `stdin/stdout` hiện chưa có câu lệnh thực thi. "
                    "Hãy thử đọc dữ liệu bằng `input()` và in kết quả bằng `print()` trước khi xin gợi ý!"
                ),
            )
        return EffortCheckResult(sufficient=True)

    target_func: ast.FunctionDef | ast.AsyncFunctionDef | None = None
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == function_name:
            target_func = node
            break

    if target_func is not None and _is_stub_body(target_func.body):
        return EffortCheckResult(
            sufficient=False,
            reason_code="insufficient_attempt",
            guidance_vi=(
                f"Hàm `{function_name}` hiện mới chỉ có khung mẫu trống (`pass`). "
                "Để không bị mất lượt gợi ý, hãy đọc mục Kiến thức cốt lõi bên trái, "
                "tự viết một phiên bản thử nghiệm trước rồi nộp lại nhé!"
            ),
        )

    return EffortCheckResult(sufficient=True)


_NAME_ERROR_RE = re.compile(r"name ['\"]([^'\"]+)['\"] is not defined", re.IGNORECASE)
_KEY_ERROR_RE = re.compile(r"KeyError:\s*(.+)")
_ATTR_ERROR_RE = re.compile(
    r"['\"]([^'\"]+)['\"] object has no attribute ['\"]([^'\"]+)['\"]", re.IGNORECASE
)


def translate_python_error_vi(status: str, error_summary: str | None) -> str | None:
    """Chuyển thông báo lỗi Python kỹ thuật sang giải thích tiếng Việt dễ hiểu cho sinh viên CS1."""
    if status == "passed":
        return None
    if status == "time_limit_exceeded":
        return (
            "Quá thời gian chạy (TLE): Chương trình có thể đang rơi vào vòng lặp vô hạn "
            "(ví dụ biến điều kiện trong `while` không thay đổi) hoặc thuật toán quá chậm."
        )

    msg = (error_summary or "").strip()
    if not msg:
        return None
    lowered = msg.lower()

    if status == "syntax_error" or "syntaxerror" in lowered or "indentationerror" in lowered:
        if "indentationerror" in lowered or "unexpected indent" in lowered or "expected an indented block" in lowered:
            return (
                "Lỗi thụt lề (IndentationError): Các dòng bên trong `def`, `if`, `for`, `while` "
                "phải thụt vào đồng nhất (nên dùng đúng 4 dấu cách)."
            )
        if "expected ':'" in lowered:
            return (
                "Lỗi cú pháp (SyntaxError): Thiếu dấu hai chấm `:` ở cuối dòng `def`, `if`, `elif`, `else`, `for` hoặc `while`."
            )
        if "was never closed" in lowered or "eol while scanning" in lowered or "unterminated string" in lowered:
            return (
                "Lỗi cú pháp (SyntaxError): Có dấu ngoặc `()`, `[]`, `{}` hoặc dấu nháy chuỗi chưa được đóng khớp."
            )
        return (
            "Lỗi cú pháp (SyntaxError): Python không thể biên dịch đoạn mã. "
            "Hãy kiểm tra lại dấu hai chấm `:`, dấu ngoặc, phép so sánh `==` (khác phép gán `=`) và thụt lề."
        )

    if "zerodivisionerror" in lowered:
        return (
            "Lỗi chia cho 0 (ZeroDivisionError): Mẫu số đang bằng 0 (thường gặp khi danh sách rỗng `len(...) == 0`). "
            "Hãy kiểm tra điều kiện biên trước khi thực hiện phép chia."
        )
    if "indexerror" in lowered:
        return (
            "Lỗi vượt chỉ số (IndexError): Bạn đang truy cập vị trí ngoài phạm vi danh sách/chuỗi "
            "(nhớ rằng danh sách có `n` phần tử chỉ có chỉ số từ `0` đến `n - 1`, hoặc danh sách đang rỗng)."
        )
    if "nameerror" in lowered:
        match = _NAME_ERROR_RE.search(msg)
        if match:
            var = match.group(1)
            return (
                f"Lỗi chưa khai báo tên (NameError): Biến hoặc hàm `{var}` chưa được định nghĩa trước khi dùng "
                "(kiểm tra lỗi chính tả hoặc phân biệt chữ hoa/thường)."
            )
        return "Lỗi chưa khai báo tên (NameError): Có biến hoặc hàm được sử dụng trước khi gán giá trị."
    if "typeerror" in lowered:
        if "unhashable type" in lowered:
            return (
                "Lỗi kiểu dữ liệu (TypeError): Kiểu khả biến như `list` hoặc `set` không thể làm khóa (key) của `dict`/`set`. "
                "Hãy chuyển sang kiểu bất biến như `tuple` hoặc `str`."
            )
        if "not subscriptable" in lowered:
            return (
                "Lỗi kiểu dữ liệu (TypeError): Bạn đang dùng dấu ngoặc vuông `[...]` trên một biến kiểu số hoặc `None`."
            )
        if "missing" in lowered and "required positional argument" in lowered:
            return "Lỗi tham số hàm (TypeError): Chữ ký hàm của bạn chưa khớp số lượng tham số đề bài yêu cầu."
        return (
            "Lỗi kiểu dữ liệu (TypeError): Phép toán hoặc hàm đang nhận sai kiểu dữ liệu "
            "(ví dụ cộng `int` với `str`, hoặc thao tác trên `None`)."
        )
    if "keyerror" in lowered:
        match = _KEY_ERROR_RE.search(msg)
        key_repr = match.group(1).strip() if match else ""
        suffix = f" ({key_repr})" if key_repr else ""
        return (
            f"Lỗi không tìm thấy khóa (KeyError{suffix}): Khóa chưa tồn tại trong dictionary. "
            "Hãy dùng `dict.get(key, 0)` hoặc kiểm tra `if key in d:` trước khi truy cập."
        )
    if "attributeerror" in lowered:
        match = _ATTR_ERROR_RE.search(msg)
        if match:
            obj_type, attr = match.group(1), match.group(2)
            return (
                f"Lỗi thuộc tính (AttributeError): Kiểu `{obj_type}` không có phương thức `.{attr}()`. "
                "Hãy kiểm tra lại kiểu dữ liệu thực tế của biến."
            )
        return "Lỗi thuộc tính (AttributeError): Bạn đang gọi phương thức không tồn tại trên kiểu dữ liệu của biến."
    if "recursionerror" in lowered:
        return (
            "Lỗi tràn đệ quy (RecursionError): Hàm gọi đệ quy quá sâu do thiếu điều kiện dừng (base case) "
            "hoặc tham số không tiến về điều kiện dừng."
        )
    if "eoferror" in lowered:
        return (
            "Lỗi thiếu dữ liệu đầu vào (EOFError): Chương trình gọi `input()` nhiều lần hơn "
            "số dòng dữ liệu của ca kiểm thử (thường gặp khi đọc dữ liệu trên cùng một dòng "
            "bằng nhiều lệnh `input()` thay vì `input().split()`)."
        )
    if "valueerror" in lowered:
        return (
            "Lỗi giá trị (ValueError): Kiểu dữ liệu hợp lệ nhưng giá trị không phù hợp "
            "(ví dụ gọi `int()` trên chuỗi không phải số, hoặc tìm phần tử không tồn tại bằng `.index()`)."
        )
    return None

from typing import Any


def values_equal(actual: Any, expected: Any) -> bool:
    """So sánh JSON theo cả kiểu và giá trị; `True` khác `1`."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            values_equal(left, right) for left, right in zip(actual, expected, strict=True)
        )
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            values_equal(actual[key], expected[key]) for key in expected
        )
    return actual == expected


def normalize_stdio_text(text: str) -> str:
    """Chuẩn hóa stdout theo chuẩn chấm thi VNOJ/CodeRunner: CRLF -> LF, cắt khoảng trắng cuối mỗi dòng và dòng trống cuối."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip(" \t") for line in normalized.split("\n")]
    return "\n".join(lines).rstrip("\n")


def stdio_outputs_equal(actual: Any, expected: Any) -> bool:
    """So sánh hai kết quả stdout dạng chuỗi sau khi chuẩn hóa khoảng trắng cuối dòng."""
    if not isinstance(actual, str) or not isinstance(expected, str):
        return False
    return normalize_stdio_text(actual) == normalize_stdio_text(expected)

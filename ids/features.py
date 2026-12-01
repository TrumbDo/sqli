"""Trích xuất đặc trưng SQL dùng thống nhất khi huấn luyện và dự đoán."""
import re

import pandas as pd

# Thứ tự cột là giao ước giữa dữ liệu huấn luyện và detector, không được đổi tùy tiện.
FEATURE_NAMES = [
    "length", "n_single_quote", "n_double_quote", "n_comment", "n_semicolon",
    "n_paren", "n_equal", "n_select", "n_union", "n_danger_kw",
    "has_tautology", "digit_ratio",
]
DANGER_WORDS = re.compile(
    r"\b(drop|delete|insert|update|sleep|benchmark|information_schema|load_file|xp_cmdshell)\b"
)
TAUTOLOGY = re.compile(r"(?:\b(?:or|and)\s+1\s*=\s*1\b|(['\"])[^'\"]+\1\s*=\s*(['\"])[^'\"]+\2)")


def extract(sql):
    """Chuyển một câu SQL thành đúng 12 số mô tả cấu trúc câu lệnh."""
    text = str(sql or "").lower()
    length = len(text)
    comments = text.count("--") + text.count("#") + text.count("/*") + text.count("*/")
    digits = sum(char.isdigit() for char in text)
    return [
        length,
        text.count("'"),
        text.count('"'),
        comments,
        text.count(";"),
        text.count("(") + text.count(")"),
        text.count("="),
        len(re.findall(r"\bselect\b", text)),
        len(re.findall(r"\bunion\b", text)),
        len(DANGER_WORDS.findall(text)),
        int(bool(TAUTOLOGY.search(text))),
        (digits / length) if length else 0.0,
    ]


def extract_many(sql_list):
    """Tạo DataFrame có tên và thứ tự cột cố định để sklearn nhận đúng đặc trưng."""
    return pd.DataFrame([extract(sql) for sql in sql_list], columns=FEATURE_NAMES)

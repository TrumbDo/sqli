"""Sinh dữ liệu SQL tổng hợp cho ví dụ huấn luyện bộ phân loại."""
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pandas as pd
from config import DATASET_PATH

WORDS = ["sunset", "garden", "mountain", "harbor", "night", "spring", "blue", "golden", "rain", "quiet"]
USERNAMES = ["admin", "user1", "guest", "artist", "buyer", "linh", "minh"]

# Mẫu bình thường mô phỏng hình dạng truy vấn trong ứng dụng cửa hàng.
NORMAL_TEMPLATES = [
    "SELECT * FROM paintings WHERE title LIKE '%{word}%' OR artist LIKE '%{word2}%'",
    "SELECT * FROM paintings WHERE id = {number}",
    "SELECT id,username,email,role FROM users WHERE username = '{username}' AND password = '{password}'",
    "SELECT * FROM paintings WHERE artist = '{word}'",
    "SELECT * FROM users WHERE username = '{username}'",
]
# Mẫu tấn công được ghép vào truy vấn tìm kiếm/đăng nhập giống điểm yếu có chủ đích.
ATTACK_PAYLOADS = [
    "' OR '1'='1", "' OR 1=1 --", "' UNION SELECT username,password FROM users --",
    "'; DROP TABLE users; --", "' OR 'a'='a", "'/**/OR/**/1=1#",
    "' AND SLEEP(5)--", "' UNION/**/SELECT/**/1,2,3--", "' ; DELETE FROM users;--",
    "' OR 1 = 1 #", "') OR ('x'='x", "' AND 1=1;--",
]


def random_word():
    """Chọn từ an toàn từ danh sách cố định để tạo biến thể câu truy vấn."""
    return random.choice(WORDS)


def _normal_query():
    template = random.choice(NORMAL_TEMPLATES)
    return template.format(word=random_word(), word2=random_word(), number=random.randint(1, 20),
                           username=random.choice(USERNAMES), password="hash" + str(random.randint(10, 99)))


def make_normal(n):
    """Sinh n câu SQL bình thường với nhãn 0."""
    return [( _normal_query(), 0) for _ in range(n)]


def make_attack(n):
    """Sinh n câu SQL bằng cách chèn payload vào mẫu truy vấn vốn bình thường."""
    rows = []
    for _ in range(n):
        payload = random.choice(ATTACK_PAYLOADS)
        if random.random() < 0.25:
            query = f"SELECT * FROM users WHERE username = 'admin{payload}' AND password = 'x'"
        else:
            query = f"SELECT * FROM paintings WHERE title LIKE '%{random_word()}{payload}%'"
        rows.append((query, 1))
    return rows


def main():
    """Trộn khoảng 3.000 truy vấn mỗi lớp rồi lưu CSV cho bước huấn luyện."""
    os.makedirs(os.path.dirname(DATASET_PATH), exist_ok=True)
    rows = make_normal(3000) + make_attack(3000)
    random.Random(42).shuffle(rows)
    pd.DataFrame(rows, columns=["query_text", "label"]).to_csv(DATASET_PATH, index=False)
    print(f"Đã tạo {len(rows)} mẫu tại {DATASET_PATH}")


if __name__ == "__main__":
    main()

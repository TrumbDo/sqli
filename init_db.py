"""Tạo lược đồ SQLite và dữ liệu mẫu cho cửa hàng tranh."""
import hashlib
import os
import sqlite3

from config import DB_PATH, IDS_ENABLED


def hash_password(password):
    """Băm mật khẩu thành SHA-256 để dữ liệu đăng nhập không lưu dạng rõ."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def create_tables(conn):
    """Tạo các bảng cần thiết; IF NOT EXISTS giúp chạy khởi tạo nhiều lần an toàn."""
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            email TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user','admin'))
        );
        CREATE TABLE IF NOT EXISTS paintings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            artist TEXT NOT NULL,
            price REAL NOT NULL,
            description TEXT NOT NULL,
            image TEXT
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            total REAL NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            painting_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY(order_id) REFERENCES orders(id),
            FOREIGN KEY(painting_id) REFERENCES paintings(id)
        );
        CREATE TABLE IF NOT EXISTS query_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            source_ip TEXT,
            endpoint TEXT,
            query_text TEXT NOT NULL,
            probability REAL NOT NULL,
            is_attack INTEGER NOT NULL,
            blocked INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
    """)
    conn.commit()


def seed_data(conn):
    """Bổ sung tài khoản và tranh mẫu nếu cơ sở dữ liệu chưa có dữ liệu."""
    conn.execute("INSERT OR IGNORE INTO users(username,password,email,role) VALUES(?,?,?,?)",
                 ("admin", hash_password("admin123"), "admin@example.com", "admin"))
    conn.execute("INSERT OR IGNORE INTO users(username,password,email,role) VALUES(?,?,?,?)",
                 ("user1", hash_password("user123"), "user1@example.com", "user"))
    conn.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('ids_enabled', ?)",
                 ("1" if IDS_ENABLED else "0",))
    paintings = [
        ("Sunset over the Lake", "Linh Tran", 120.0, "A warm sunset reflected on a quiet lake."),
        ("Blue Garden", "Minh Nguyen", 95.0, "A vivid garden in shades of blue."),
        ("Old Town Morning", "An Pham", 150.0, "A peaceful morning in the old quarter."),
        ("Golden Field", "Linh Tran", 180.0, "Golden light over a field of flowers."),
        ("Rainy Window", "Mai Le", 80.0, "Soft rain on a city window."),
        ("Mountain Path", "Quang Do", 210.0, "A winding trail through the mountains."),
        ("Red Poppies", "Mai Le", 110.0, "Bright poppies against a pale sky."),
        ("Quiet Harbor", "An Pham", 135.0, "Boats resting in a quiet harbor."),
        ("Night Market", "Minh Nguyen", 160.0, "Colorful lights at a lively night market."),
        ("Spring Branch", "Quang Do", 75.0, "Fresh blossoms on a spring branch."),
    ]
    for title, artist, price, description in paintings:
        conn.execute("INSERT INTO paintings(title,artist,price,description,image) "
                     "SELECT ?,?,?,?,'' WHERE NOT EXISTS "
                     "(SELECT 1 FROM paintings WHERE title=? AND artist=?)",
                     (title, artist, price, description, title, artist))
    conn.commit()


def main():
    """Tạo thư mục dữ liệu, mở SQLite, tạo bảng và nạp dữ liệu ban đầu."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()
    print(f"Đã khởi tạo cơ sở dữ liệu: {DB_PATH}")


if __name__ == "__main__":
    main()

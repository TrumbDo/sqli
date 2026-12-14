"""Lớp truy cập SQLite tập trung, nơi mọi câu lệnh đều được IDS kiểm tra trước."""
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from config import DB_PATH, IDS_ENABLED, IDS_MODE
from ids import detector


class QueryBlocked(Exception):
    """Ngoại lệ mang câu SQL và xác suất khi IDS quyết định chặn truy vấn."""
    def __init__(self, sql, probability):
        super().__init__("Truy vấn đã bị IDS chặn")
        self.sql = sql
        self.probability = probability


def get_conn():
    """Mở kết nối SQLite độc lập cho một thao tác và trả hàng dạng dict-like Row."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _ensure_settings_table(conn):
    """Đảm bảo bảng settings tồn tại để lưu trạng thái bật/tắt IDS dùng chung."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
    )


def is_ids_enabled(conn=None):
    """Đọc trạng thái IDS (ON/OFF) từ SQLite; mặc định theo cấu hình IDS_ENABLED."""
    own_conn = conn is None
    if own_conn:
        conn = get_conn()
    try:
        _ensure_settings_table(conn)
        row = conn.execute(
            "SELECT value FROM settings WHERE key = 'ids_enabled'"
        ).fetchone()
        if row is None:
            return bool(IDS_ENABLED)
        return row["value"] == "1"
    except sqlite3.Error:
        return bool(IDS_ENABLED)
    finally:
        if own_conn:
            conn.close()


def set_ids_enabled(enabled):
    """Cập nhật trạng thái IDS (ON/OFF) vào SQLite để webapp và dashboard dùng chung."""
    conn = get_conn()
    try:
        _ensure_settings_table(conn)
        value = "1" if enabled else "0"
        conn.execute(
            "INSERT OR REPLACE INTO settings(key, value) VALUES('ids_enabled', ?)",
            (value,),
        )
        conn.commit()
        return bool(enabled)
    finally:
        conn.close()


def clear_query_logs():
    """Xóa toàn bộ nhật ký truy vấn IDS trong bảng query_logs."""
    conn = get_conn()
    try:
        cursor = conn.execute("DELETE FROM query_logs")
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


def _analysis_sql(sql, params):
    """Tạo bản SQL gần với câu thực thi để IDS thấy dữ liệu người dùng trong tham số."""
    if not params:
        return sql
    values = iter(params)
    # Thay dấu ? lần lượt bằng biểu diễn an toàn để phân tích, không dùng bản này để chạy.
    def replacement(_match):
        value = next(values, "?")
        return "NULL" if value is None else "'" + str(value).replace("'", "''") + "'"
    return re.sub(r"\?", replacement, sql)


def log_query(conn, sql, ip, endpoint, probability, is_attack, blocked):
    """Ghi lại quyết định IDS vào cùng SQLite để dashboard đọc được ngay."""
    conn.execute("INSERT INTO query_logs(source_ip,endpoint,query_text,probability,is_attack,blocked) "
                 "VALUES(?,?,?,?,?,?)",
                 (ip, endpoint, sql, float(probability), int(is_attack), int(blocked)))
    conn.commit()


def run_query(sql, params=(), fetch="all", ip="", endpoint=""):
    """Kiểm tra, ghi log rồi thực thi SQL; lỗi SQLite được quy đổi thành kết quả rỗng."""
    conn = get_conn()
    try:
        full_sql = _analysis_sql(sql, params)
        ids_enabled = is_ids_enabled(conn)
        if ids_enabled:
            try:
                is_attack, probability = detector.check(full_sql)
            except Exception as exc:
                # Chế độ fail-open bảo đảm lỗi mô hình không làm cửa hàng ngừng hoạt động.
                print(f"IDS error, allowing query: {exc}")
                is_attack, probability = False, 0.0
        else:
            is_attack, probability = False, 0.0
        blocked = bool(ids_enabled and is_attack and IDS_MODE == "block")
        try:
            log_query(conn, full_sql, ip, endpoint, probability, is_attack, blocked)
        except sqlite3.Error as exc:
            print(f"Không ghi được query log: {exc}")
        if blocked:
            raise QueryBlocked(full_sql, probability)
        try:
            cursor = conn.execute(sql, tuple(params))
            conn.commit()
            if fetch == "one":
                row = cursor.fetchone()
                return dict(row) if row is not None else None
            if fetch == "none":
                return cursor.rowcount
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as exc:
            # Truy vấn lỗi cú pháp/constraint không làm Flask trả lỗi 500.
            print(f"SQLite error: {exc}")
            conn.rollback()
            return None if fetch == "one" else ([] if fetch == "all" else 0)
    finally:
        conn.close()

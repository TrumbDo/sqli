"""Flask dashboard chỉ đọc bảng query_logs từ SQLite."""
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from flask import Flask, jsonify, render_template, request
from config import DASHBOARD_PORT, DB_PATH
from webapp.db import clear_query_logs, is_ids_enabled, set_ids_enabled

app = Flask(__name__)


def read_rows(sql, params=()):
    """Thực hiện truy vấn chỉ đọc và chuyển mỗi hàng thành dict cho JSON/API."""
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


@app.route("/")
def home():
    """Phục vụ khung dashboard, dữ liệu được tải bằng các API bên dưới."""
    return render_template("dashboard.html")


@app.route("/api/ids")
def ids_status():
    """Trả trạng thái bật/tắt hiện tại của IDS."""
    return jsonify({"ids_enabled": is_ids_enabled()})


@app.route("/api/ids/toggle", methods=["POST"])
def ids_toggle():
    """Bật hoặc tắt IDS từ giao diện dashboard."""
    data = request.get_json(silent=True) or {}
    if "ids_enabled" in data:
        new_state = set_ids_enabled(bool(data["ids_enabled"]))
    else:
        new_state = set_ids_enabled(not is_ids_enabled())
    return jsonify({"ids_enabled": new_state})


@app.route("/api/logs/clear", methods=["POST"])
def clear_logs():
    """Xóa toàn bộ dữ liệu nhật ký IDS để làm mới dashboard."""
    deleted = clear_query_logs()
    return jsonify({"deleted": deleted})


@app.route("/api/stats")
def stats():
    """Tổng hợp số truy vấn, tấn công, chặn và tấn công trong một giờ gần nhất."""
    rows = read_rows("SELECT COUNT(*) total, COALESCE(SUM(is_attack),0) attacks, "
                     "COALESCE(SUM(blocked),0) blocked, "
                     "COALESCE(SUM(CASE WHEN is_attack=1 AND created_at >= datetime('now','-1 hour') "
                     "THEN 1 ELSE 0 END),0) attacks_last_hour FROM query_logs")
    result = rows[0]
    result["attack_rate"] = (result["attacks"] / result["total"]) if result["total"] else 0.0
    return jsonify(result)


@app.route("/api/alerts")
def alerts():
    """Trả 50 cảnh báo gần nhất, mới nhất trước để bảng phản ánh sự kiện vừa xảy ra."""
    return jsonify(read_rows("SELECT created_at,source_ip,endpoint,query_text,probability,blocked "
                             "FROM query_logs WHERE is_attack=1 ORDER BY id DESC LIMIT 50"))


@app.route("/api/timeline")
def timeline():
    """Tổng hợp số tấn công theo giờ trong cửa sổ 24 giờ gần nhất."""
    return jsonify(read_rows("SELECT strftime('%Y-%m-%d %H:00',created_at) hour, COUNT(*) attacks "
                             "FROM query_logs WHERE is_attack=1 "
                             "AND created_at >= datetime('now','-24 hours') "
                             "GROUP BY hour ORDER BY hour"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=DASHBOARD_PORT, debug=False)

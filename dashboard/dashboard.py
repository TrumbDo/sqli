"""Dashboard IDS có xác thực quản trị và nhật ký thao tác."""
import hashlib
import os
import secrets
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from config import DASHBOARD_PORT, DB_PATH, SECRET_KEY
from webapp.db import clear_query_logs, is_ids_enabled, set_ids_enabled

app = Flask(__name__)
app.secret_key = SECRET_KEY


def _connect(uri_read_only=False):
    path = f"file:{DB_PATH}?mode=ro" if uri_read_only else DB_PATH
    return sqlite3.connect(path, uri=uri_read_only)


def read_rows(sql, params=()):
    """Thực hiện truy vấn chỉ đọc và chuyển mỗi hàng thành dict cho JSON/API."""
    conn = _connect(uri_read_only=True)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def write_audit(actor, action, details=""):
    """Lưu thao tác quản trị bền vững, tách khỏi query_logs có thể bị xóa."""
    conn = _connect()
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS dashboard_audit_logs ("
                     "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                     "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
                     "actor TEXT NOT NULL, action TEXT NOT NULL, details TEXT NOT NULL DEFAULT '')")
        conn.execute("INSERT INTO dashboard_audit_logs(actor,action,details) VALUES(?,?,?)",
                     (actor, action, details))
        conn.commit()
    finally:
        conn.close()


@app.before_request
def protect_dashboard():
    """Yêu cầu đăng nhập cho dashboard/API và CSRF token cho mọi POST."""
    if request.endpoint == "login" or request.endpoint == "static":
        return None
    if not session.get("dashboard_user"):
        if request.path.startswith("/api/"):
            return jsonify({"error": "authentication_required"}), 401
        return redirect(url_for("login"))
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        expected = session.get("csrf_token", "")
        supplied = request.headers.get("X-CSRF-Token", "")
        if request.is_json:
            supplied = supplied or (request.get_json(silent=True) or {}).get("csrf_token", "")
        else:
            supplied = supplied or request.form.get("csrf_token", "")
        if not expected or not secrets.compare_digest(expected, supplied):
            return jsonify({"error": "csrf_validation_failed"}), 403
    return None


@app.route("/login", methods=["GET", "POST"])
def login():
    """Đăng nhập tài khoản quản trị đã được tạo trong cơ sở dữ liệu cửa hàng."""
    session.setdefault("csrf_token", secrets.token_urlsafe(32))
    error = None
    if request.method == "POST":
        supplied_csrf = request.form.get("csrf_token", "")
        if not secrets.compare_digest(session.get("csrf_token", ""), supplied_csrf):
            return "Yêu cầu không hợp lệ (CSRF).", 403
        username = request.form.get("username", "").strip()
        password = hashlib.sha256(request.form.get("password", "").encode("utf-8")).hexdigest()
        conn = _connect(uri_read_only=True)
        conn.row_factory = sqlite3.Row
        try:
            row = conn.execute("SELECT username,password,role FROM users WHERE username=?", (username,)).fetchone()
        finally:
            conn.close()
        if row and row["role"] == "admin" and secrets.compare_digest(row["password"], password):
            session.clear()
            session["dashboard_user"] = row["username"]
            session["csrf_token"] = secrets.token_urlsafe(32)
            write_audit(row["username"], "login")
            return redirect(url_for("home"))
        error = "Tên đăng nhập hoặc mật khẩu quản trị không đúng."
    return render_template("login.html", error=error, csrf_token=session["csrf_token"])


@app.route("/logout", methods=["POST"])
def logout():
    actor = session.get("dashboard_user", "unknown")
    write_audit(actor, "logout")
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def home():
    """Phục vụ khung dashboard, dữ liệu được tải bằng các API bên dưới."""
    return render_template("dashboard.html", csrf_token=session["csrf_token"],
                           dashboard_user=session["dashboard_user"])


@app.route("/api/ids")
def ids_status():
    """Trả trạng thái bật/tắt hiện tại của IDS."""
    return jsonify({"ids_enabled": is_ids_enabled()})


@app.route("/api/ids/toggle", methods=["POST"])
def ids_toggle():
    """Bật/tắt IDS và ghi người thao tác vào nhật ký quản trị."""
    data = request.get_json(silent=True) or {}
    if "ids_enabled" in data:
        new_state = set_ids_enabled(bool(data["ids_enabled"]))
    else:
        new_state = set_ids_enabled(not is_ids_enabled())
    write_audit(session["dashboard_user"], "ids_toggle", f"ids_enabled={int(new_state)}")
    return jsonify({"ids_enabled": new_state})


@app.route("/api/logs/clear", methods=["POST"])
def clear_logs():
    """Xóa query_logs và ghi thao tác vào audit log độc lập."""
    deleted = clear_query_logs()
    write_audit(session["dashboard_user"], "clear_query_logs", f"deleted={deleted}")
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
    """Trả 50 cảnh báo gần nhất, mới nhất trước."""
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

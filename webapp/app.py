"""Ứng dụng Flask cửa hàng tranh; các truy vấn đều đi qua lớp db có móc IDS."""
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from flask import Flask, abort, redirect, render_template, request, session, url_for
from config import SECRET_KEY, WEB_PORT
from webapp.db import QueryBlocked, run_query

app = Flask(__name__)
app.secret_key = SECRET_KEY


def hash_password(password):
    """Băm mật khẩu theo SHA-256 giống quy trình tạo tài khoản mẫu."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def query(sql, params=(), fetch="all"):
    """Gắn IP và endpoint hiện tại vào mọi lời gọi lớp truy cập dữ liệu."""
    return run_query(sql, params=params, fetch=fetch,
                     ip=request.remote_addr or "", endpoint=request.endpoint or "")


@app.route("/")
def index():
    """Hiển thị danh sách tranh mới nhất ở trang chủ."""
    paintings = query("SELECT * FROM paintings ORDER BY id", fetch="all") or []
    return render_template("index.html", paintings=paintings)


@app.route("/search")
def search():
    """Tìm theo tên tranh hoặc họa sĩ; phép nối chuỗi là lỗ hổng demo có chủ ý."""
    term = request.args.get("q", "")
    # Cố ý nối trực tiếp đầu vào để minh họa SQL injection và kiểm tra khả năng IDS chặn.
    sql = ("SELECT * FROM paintings WHERE title LIKE '%" + term +
           "%' OR artist LIKE '%" + term + "%' ORDER BY id")
    paintings = query(sql, fetch="all") or []
    return render_template("index.html", paintings=paintings, term=term)


@app.route("/painting/<int:painting_id>")
def painting_detail(painting_id):
    """Lấy chi tiết tranh bằng tham số hóa để tránh nối dữ liệu vào câu SQL."""
    painting = query("SELECT * FROM paintings WHERE id = ?", (painting_id,), "one")
    if painting is None:
        abort(404)
    return render_template("painting.html", painting=painting)


@app.route("/cart/add/<int:painting_id>", methods=["POST"])
def add_to_cart(painting_id):
    """Thêm một bản tranh vào giỏ phiên hiện tại sau khi kiểm tra tranh tồn tại."""
    if query("SELECT id FROM paintings WHERE id = ?", (painting_id,), "one") is None:
        abort(404)
    cart = session.get("cart", {})
    key = str(painting_id)
    cart[key] = int(cart.get(key, 0)) + 1
    session["cart"] = cart
    return redirect(url_for("view_cart"))


@app.route("/cart")
def view_cart():
    """Đọc chi tiết các mặt hàng trong giỏ và tính tổng tiền để hiển thị."""
    cart = session.get("cart", {})
    items, total = [], 0.0
    for painting_id, quantity in cart.items():
        painting = query("SELECT * FROM paintings WHERE id = ?", (int(painting_id),), "one")
        if painting:
            subtotal = float(painting["price"]) * int(quantity)
            items.append({"painting": painting, "quantity": int(quantity), "subtotal": subtotal})
            total += subtotal
    return render_template("cart.html", items=items, total=total)


@app.route("/checkout", methods=["POST"])
def checkout():
    """Tạo đơn và từng dòng hàng; yêu cầu người dùng đăng nhập trước khi đặt."""
    if not session.get("user_id"):
        return redirect(url_for("login"))
    cart = session.get("cart", {})
    if not cart:
        return redirect(url_for("view_cart"))
    total = 0.0
    products = []
    for painting_id, quantity in cart.items():
        painting = query("SELECT * FROM paintings WHERE id = ?", (int(painting_id),), "one")
        if painting:
            products.append((painting, int(quantity)))
            total += float(painting["price"]) * int(quantity)
    order_id = query("INSERT INTO orders(user_id,total) VALUES(?,?)",
                     (session["user_id"], total), "none")
    # Lấy ID đơn vừa tạo; kết nối riêng nên dùng truy vấn SELECT gần nhất theo người dùng và thời gian.
    order = query("SELECT id FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 1",
                  (session["user_id"],), "one")
    if order:
        for painting, quantity in products:
            query("INSERT INTO order_items(order_id,painting_id,quantity,price) VALUES(?,?,?,?)",
                  (order["id"], painting["id"], quantity, painting["price"]), "none")
    session.pop("cart", None)
    return render_template("cart.html", items=[], total=0, message="Đặt hàng thành công!")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Tạo tài khoản mới qua câu lệnh tham số hóa và thông báo kết quả cho biểu mẫu."""
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        if username and email and password:
            result = query("INSERT INTO users(username,password,email,role) VALUES(?,?,?,'user')",
                           (username, hash_password(password), email), "none")
            if result:
                return redirect(url_for("login"))
            error = "Tên đăng nhập đã tồn tại hoặc dữ liệu không hợp lệ."
        else:
            error = "Vui lòng điền đầy đủ thông tin."
    return render_template("register.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    """Đăng nhập; nối chuỗi ở đây là lỗ hổng demo thứ hai theo yêu cầu dự án."""
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = hash_password(request.form.get("password", ""))
        # Cố ý nối username/password để demo IDS; không dùng cách này trong ứng dụng thật.
        sql = ("SELECT id,username,role FROM users WHERE username = '" + username +
               "' AND password = '" + password + "'")
        user = query(sql, fetch="one")
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("index"))
        error = "Sai tên đăng nhập hoặc mật khẩu."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    """Xóa thông tin xác thực khỏi phiên hiện tại rồi quay về trang chủ."""
    session.clear()
    return redirect(url_for("index"))


@app.errorhandler(QueryBlocked)
def blocked(error):
    """Trả trang giải thích và mã HTTP 403 khi detector ở chế độ block."""
    return render_template("blocked.html", probability=error.probability), 403


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=WEB_PORT, debug=False)

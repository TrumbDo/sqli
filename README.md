# Cửa hàng tranh và hệ thống phát hiện SQL Injection

Dự án gồm ứng dụng cửa hàng tranh, dashboard theo dõi truy vấn và mô hình IDS. Hai ứng dụng dùng chung cơ sở dữ liệu SQLite.

## Chạy bằng Docker

Cần cài Docker Desktop và bật Docker Compose. Mở terminal tại thư mục dự án rồi chạy:

```bash
docker compose up --build
```

Lần chạy đầu, Docker tạo image, khởi tạo cơ sở dữ liệu và dữ liệu mẫu rồi bật hai dịch vụ:

- Cửa hàng: <http://localhost:5000>
- Dashboard IDS: <http://localhost:5001>

Tài khoản mẫu:

| Vai trò | Tên đăng nhập | Mật khẩu |
| --- | --- | --- |
| Quản trị | `admin` | `admin123` |
| Người dùng | `user1` | `user123` |

Dữ liệu SQLite được lưu trong Docker volume `shop-data`, nên vẫn còn sau khi dừng và chạy lại container. Dừng dịch vụ bằng `Ctrl+C`, hoặc chạy `docker compose down`. Muốn xóa cả dữ liệu đã lưu, chạy `docker compose down -v`.

Có thể đặt khóa phiên riêng bằng cách tạo tệp `.env` trong thư mục dự án:

```env
SHOP_IDS_SECRET=thay-bang-chuoi-bi-mat-cua-ban
```

## Chạy trực tiếp bằng Python

Cần Python 3.10 trở lên. Tạo môi trường ảo, cài thư viện, khởi tạo dữ liệu và chạy mỗi ứng dụng trong một terminal riêng:

```bash
python -m venv .venv
```

Kích hoạt môi trường ảo trên Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Trên macOS/Linux:

```bash
source .venv/bin/activate
```

Cài đặt và khởi tạo:

```bash
pip install -r requirements.txt
python init_db.py
```

Chạy cửa hàng:

```bash
python -m flask --app webapp.app run --host 0.0.0.0 --port 5000
```

Chạy dashboard ở terminal khác, cùng môi trường ảo:

```bash
python -m flask --app dashboard.dashboard run --host 0.0.0.0 --port 5001
```

Mở các địa chỉ localhost ở trên. Cơ sở dữ liệu mặc định nằm tại `data/shop.db`; mô hình IDS tại `ids/model/rf_model.pkl`.

## Lưu ý

Đây là dự án minh họa bảo mật. Một số truy vấn cố ý dễ bị SQL injection để IDS có thể phát hiện và chặn; không dùng cấu hình hay mã nguồn này trực tiếp cho môi trường sản xuất.

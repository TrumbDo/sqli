"""Cấu hình dùng chung cho ứng dụng cửa hàng và bộ phát hiện xâm nhập."""
import os

# Lấy thư mục chứa tệp cấu hình làm gốc để các đường dẫn luôn đúng dù chạy lệnh ở đâu.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "shop.db")
DATASET_PATH = os.path.join(BASE_DIR, "data", "dataset.csv")
MODEL_PATH = os.path.join(BASE_DIR, "ids", "model", "rf_model.pkl")

# Hai dịch vụ dùng hai cổng riêng như yêu cầu của bản demo.
WEB_PORT = 5000
DASHBOARD_PORT = 5001

# IDS_MODE có thể là "detect" (chỉ ghi nhận) hoặc "block" (chặn truy vấn đáng ngờ).
IDS_ENABLED = True
IDS_MODE = "block"
ALERT_THRESHOLD = 0.5
SECRET_KEY = os.environ.get("SHOP_IDS_SECRET", "demo-secret-key-change-me")

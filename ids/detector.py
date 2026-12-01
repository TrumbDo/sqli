"""Bộ phát hiện tại tiến trình: nạp mô hình một lần, sau đó chấm SQL mỗi lần gọi."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import joblib
from config import ALERT_THRESHOLD, IDS_ENABLED, MODEL_PATH
from ids.features import FEATURE_NAMES, extract_many

_model = None


def load_model():
    """Nạp mô hình theo kiểu lazy; lần kế tiếp dùng lại đối tượng trong bộ nhớ."""
    global _model
    if _model is None:
        if not os.path.isfile(MODEL_PATH):
            raise FileNotFoundError(f"Chưa có mô hình IDS tại {MODEL_PATH}; hãy chạy ids/train_model.py")
        _model = joblib.load(MODEL_PATH)
    return _model


def check(sql):
    """Trả về cờ tấn công và xác suất dự đoán; IDS tắt thì luôn cho qua."""
    if not IDS_ENABLED:
        return False, 0.0
    model = load_model()
    features = extract_many([sql])
    probabilities = model.predict_proba(features)
    attack_index = list(model.classes_).index(1)
    probability = float(probabilities[0][attack_index])
    return probability >= ALERT_THRESHOLD, probability

"""Huấn luyện, đánh giá và lưu Random Forest IDS từ dữ liệu SQL tổng hợp."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score)
from sklearn.model_selection import train_test_split

from config import DATASET_PATH, MODEL_PATH
from ids.features import FEATURE_NAMES, extract_many


def load_data():
    """Đọc CSV, biến câu SQL thành ma trận đặc trưng và lấy nhãn 0/1."""
    data = pd.read_csv(DATASET_PATH)
    return extract_many(data["query_text"].fillna("").tolist()), data["label"].astype(int)


def train(X, y):
    """Chia dữ liệu có giữ tỷ lệ lớp rồi huấn luyện mô hình có thể tái lập."""
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    model = RandomForestClassifier(n_estimators=100, max_depth=10, n_jobs=1, random_state=42)
    model.fit(X_train, y_train)
    return model, X_test, y_test


def evaluate(model, X_test, y_test):
    """In các chỉ số phân loại và mức đóng góp của từng đặc trưng."""
    prediction = model.predict(X_test)
    print(f"Accuracy:  {accuracy_score(y_test, prediction):.4f}")
    print(f"Precision: {precision_score(y_test, prediction, zero_division=0):.4f}")
    print(f"Recall:    {recall_score(y_test, prediction, zero_division=0):.4f}")
    print(f"F1:        {f1_score(y_test, prediction, zero_division=0):.4f}")
    print("Confusion matrix (true rows, predicted columns):")
    print(confusion_matrix(y_test, prediction))
    print("Feature importances:")
    for name, value in sorted(zip(FEATURE_NAMES, model.feature_importances_), key=lambda item: -item[1]):
        print(f"  {name}: {value:.4f}")


def main():
    """Chạy toàn bộ quy trình đọc, huấn luyện, đánh giá và lưu mô hình."""
    X, y = load_data()
    model, X_test, y_test = train(X, y)
    evaluate(model, X_test, y_test)
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"Đã lưu mô hình tại {MODEL_PATH}")


if __name__ == "__main__":
    main()

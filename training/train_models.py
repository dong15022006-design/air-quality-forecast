import json
import joblib
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error

# Import hàm tạo feature từ thư mục app (đảm bảo bạn đã tạo file app/feature_builder.py)
from app.feature_builder import build_feature_frame

INPUT_PARQUET = Path("data/observations.parquet")
ARTIFACTS_DIR = Path("artifacts")
ARTIFACTS_DIR.mkdir(exist_ok=True)

def main():
    print("1. Đang đọc dữ liệu sạch...")
    df = pd.read_parquet(INPUT_PARQUET)
    
    print("2. Đang tạo các đặc trưng (Lag, Rolling, Time)... Quá trình này có thể mất 1-2 phút.")
    df = build_feature_frame(df)
    
    # Tạo Target (PM2.5 ở giờ tiếp theo)
    HORIZON = 1
    df["pm25_target"] = df.groupby("station")["pm25"].shift(-HORIZON)
    
    # Bỏ các dòng không có target hoặc thiếu feature (do lag)
    df = df.dropna().reset_index(drop=True)
    
    print("3. Đang chia tập Train/Valid/Test...")
    TRAIN_END = pd.Timestamp("2015-12-31 23:00:00")
    VALID_END = pd.Timestamp("2016-08-31 23:00:00")
    
    dt = df["source_datetime"]
    train = df[dt <= TRAIN_END]
    valid = df[(dt > TRAIN_END) & (dt <= VALID_END)]
    test = df[dt > VALID_END]
    
    # Chọn features
    feature_columns = [
        "pm25", "pm10", "so2", "no2", "co", "o3",
        "temperature", "pressure", "dew_point", "rain", "wind_speed",
        "hour", "day_of_week", "month",
        "hour_sin", "hour_cos", "dow_sin", "dow_cos", "month_sin", "month_cos",
        "pm25_lag_1", "pm25_lag_2", "pm25_lag_3", "pm25_lag_6", "pm25_lag_12", "pm25_lag_24",
        "pm25_roll_mean_3", "pm25_roll_mean_6", "pm25_roll_mean_12", "pm25_roll_mean_24",
        "pm25_roll_std_3", "pm25_roll_std_6", "pm25_roll_std_12", "pm25_roll_std_24",
        "station"
    ]
    
    X_train = train[feature_columns]
    y_train = train["pm25_target"]
    X_valid = valid[feature_columns]
    y_valid = valid["pm25_target"]
    X_test = test[feature_columns]
    y_test = test["pm25_target"]
    
    print("4. Đang cấu hình và huấn luyện Random Forest (Vui lòng đợi)...")
    categorical = ["station"]
    numeric = [c for c in feature_columns if c != "station"]
    
    preprocessor = ColumnTransformer(
        transformers=[
            ("station", OneHotEncoder(handle_unknown="ignore"), categorical),
            ("numeric", "passthrough", numeric),
        ]
    )
    
    rf = RandomForestRegressor(
        n_estimators=100,
        max_depth=20,
        min_samples_leaf=2,
        max_features=0.7,
        n_jobs=-1,
        random_state=42,
    )
    
    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("model", rf)
    ])
    
    pipeline.fit(X_train, y_train)
    
    print("5. Đang đánh giá mô hình...")
    def evaluate(model, X, y, name):
        preds = model.predict(X)
        mae = mean_absolute_error(y, preds)
        rmse = mean_squared_error(y, preds) ** 0.5
        print(f" - {name}: MAE = {mae:.2f}, RMSE = {rmse:.2f}")
        return {"mae": mae, "rmse": rmse}
        
    valid_metrics = evaluate(pipeline, X_valid, y_valid, "Validation")
    test_metrics = evaluate(pipeline, X_test, y_test, "Test")
    
    print("6. Đang train lại trên Train+Valid và lưu model...")
    X_train_valid = pd.concat([X_train, X_valid])
    y_train_valid = pd.concat([y_train, y_valid])
    
    pipeline.fit(X_train_valid, y_train_valid)
    
    # Lưu model và các file cấu hình
    joblib.dump(pipeline, ARTIFACTS_DIR / "model.joblib", compress=3)
    (ARTIFACTS_DIR / "feature_columns.json").write_text(json.dumps(feature_columns, indent=2))
    
    test_metrics["model_name"] = "random_forest"
    (ARTIFACTS_DIR / "metrics.json").write_text(json.dumps(test_metrics, indent=2))
    
    print("Hoàn tất! Model đã lưu vào thư mục artifacts/")

if __name__ == "__main__":
    main()
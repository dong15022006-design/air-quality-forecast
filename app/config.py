import os
from dotenv import load_dotenv

# Tự động load các biến từ file .env vào môi trường
load_dotenv()

class Settings:
    def __init__(self):
        self.observation_base_url = os.getenv("OBSERVATION_BASE_URL", "https://beijing-observation-simulator.onrender.com")
        self.observation_live_path = os.getenv("OBSERVATION_LIVE_PATH", "/api/v1/live")
        self.observation_ws_path = os.getenv("OBSERVATION_WS_PATH", "/ws/v1/live")
        self.forecast_horizon = int(os.getenv("FORECAST_HORIZON", 1))
        self.lookback_hours = int(os.getenv("LOOKBACK_HOURS", 24))
        self.model_path = os.getenv("MODEL_PATH", "artifacts/model.joblib")
        self.feature_columns_path = os.getenv("FEATURE_COLUMNS_PATH", "artifacts/feature_columns.json")
        self.metrics_path = os.getenv("METRICS_PATH", "artifacts/metrics.json")
        self.buffer_max_rows = int(os.getenv("BUFFER_MAX_ROWS", 5000))

settings = Settings()
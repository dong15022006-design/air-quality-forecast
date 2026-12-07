import numpy as np
import pandas as pd

MEASUREMENTS = ["pm25", "pm10", "so2", "no2", "co", "o3", "temperature", "pressure", "dew_point", "rain", "wind_speed"]
LAGS = [1, 2, 3, 6, 12, 24]
ROLLING_WINDOWS = [3, 6, 12, 24]

def build_feature_frame(history: pd.DataFrame) -> pd.DataFrame:
    if history.empty:
        return history

    df = history.copy()
    df["source_datetime"] = pd.to_datetime(df["source_datetime"])
    df = df.sort_values(["station", "source_datetime"]).reset_index(drop=True)
    grouped = df.groupby("station", group_keys=False)

    # 1. Impute
    df[MEASUREMENTS] = grouped[MEASUREMENTS].ffill()

    # 2. Time features
    dt = df["source_datetime"]
    df["hour"] = dt.dt.hour
    df["day_of_week"] = dt.dt.dayofweek
    df["month"] = dt.dt.month
    df["hour_sin"] = np.sin(2 * np.pi * df["hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["hour"] / 24)
    df["dow_sin"] = np.sin(2 * np.pi * df["day_of_week"] / 7)
    df["dow_cos"] = np.cos(2 * np.pi * df["day_of_week"] / 7)
    df["month_sin"] = np.sin(2 * np.pi * (df["month"] - 1) / 12)
    df["month_cos"] = np.cos(2 * np.pi * (df["month"] - 1) / 12)

    # 3. Lag features
    for lag in LAGS:
        df[f"pm25_lag_{lag}"] = grouped["pm25"].shift(lag)

    # 4. Rolling features (Shift trước khi roll để tránh leak)
    past_pm25 = grouped["pm25"].shift(1)
    for window in ROLLING_WINDOWS:
        df[f"pm25_roll_mean_{window}"] = past_pm25.groupby(df["station"]).rolling(window).mean().reset_index(level=0, drop=True)
        df[f"pm25_roll_std_{window}"] = past_pm25.groupby(df["station"]).rolling(window).std().reset_index(level=0, drop=True)

    return df
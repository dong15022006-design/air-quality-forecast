import pandas as pd
import numpy as np
from pathlib import Path

RAW_DATA_DIR = Path("data/raw")
OUTPUT_PARQUET = Path("data/observations.parquet")

def load_and_merge_data():
    all_files = list(RAW_DATA_DIR.glob("*.csv"))
    if not all_files:
        raise FileNotFoundError(f"Không tìm thấy file CSV nào trong {RAW_DATA_DIR}")
    
    print(f"Đang tìm thấy {len(all_files)} file. Bắt đầu gộp...")
    dfs = []
    for file in all_files:
        print(f" - Đang đọc: {file.name}")
        df = pd.read_csv(file)
        dfs.append(df)
        
    merged_df = pd.concat(dfs, ignore_index=True)
    print(f"Tổng số dòng sau khi gộp: {len(merged_df)}")
    return merged_df

def process_data(df):
    df = df.rename(columns={
        "year": "year", "month": "month", "day": "day", "hour": "hour",
        "PM2.5": "pm25", "PM10": "pm10", "SO2": "so2", "NO2": "no2",
        "CO": "co", "O3": "o3", "TEMP": "temperature", "PRES": "pressure",
        "DEWP": "dew_point", "RAIN": "rain", "WSPM": "wind_speed"
    })
    df["source_datetime"] = pd.to_datetime(df[["year", "month", "day", "hour"]])
    df = df.sort_values(["station", "source_datetime"]).reset_index(drop=True)
    cols_to_keep = [
        "station", "source_datetime", 
        "pm25", "pm10", "so2", "no2", "co", "o3",
        "temperature", "pressure", "dew_point", "rain", "wind_speed"
    ]
    df = df[cols_to_keep]
    return df

if __name__ == "__main__":
    OUTPUT_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    raw_df = load_and_merge_data()
    clean_df = process_data(raw_df)
    clean_df.to_parquet(OUTPUT_PARQUET, index=False)
    print(f"Đã lưu dữ liệu sạch tại: {OUTPUT_PARQUET}")
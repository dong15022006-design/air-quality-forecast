import asyncio
import json
import logging
import httpx
import pandas as pd
import websockets
from app.config import settings

logger = logging.getLogger(__name__)
buffer_lock = asyncio.Lock()
observation_buffer = pd.DataFrame()

def _normalize_records(payload) -> list[dict]:
    """Chuẩn hóa dữ liệu trả về từ API của Dự án 3-0"""
    # Xử lý nếu payload là dict (ví dụ: {"data": [...]})
    if isinstance(payload, dict):
        for key in ("data", "items", "observations", "records"):
            if key in payload and isinstance(payload[key], list):
                payload = payload[key]
                break
        else:
            return []
            
    if not isinstance(payload, list):
        return []

    # Mapping tên cột để đảm bảo luôn có 'source_datetime'
    for record in payload:
        if "source_datetime" not in record:
            # Thử đổi tên từ các trường phổ biến
            if "timestamp" in record:
                record["source_datetime"] = record["timestamp"]
            elif "datetime" in record:
                record["source_datetime"] = record["datetime"]
            elif "time" in record:
                record["source_datetime"] = record["time"]
                
        # Đảm bảo trường 'station' tồn tại
        if "station" not in record:
            record["station"] = "Unknown"
            
    # Lọc bỏ các record không có source_datetime để tránh lỗi
    valid_records = [r for r in payload if "source_datetime" in r]
    return valid_records

async def poll_loop(interval_seconds: int = 30) -> None:
    url = settings.observation_base_url + settings.observation_live_path
    async with httpx.AsyncClient() as client:
        while True:
            try:
                resp = await client.get(url, timeout=15)
                resp.raise_for_status()
                records = _normalize_records(resp.json())
                
                if records:
                    df = pd.DataFrame(records)
                    async with buffer_lock:
                        global observation_buffer
                        observation_buffer = pd.concat([observation_buffer, df], ignore_index=True).drop_duplicates(subset=["station", "source_datetime"], keep="last")
                        if len(observation_buffer) > settings.buffer_max_rows:
                            observation_buffer = observation_buffer.tail(settings.buffer_max_rows).reset_index(drop=True)
                    logger.info(f"Đã cập nhật thêm dữ liệu từ API (Tổng: {len(observation_buffer)} dòng)")
            except Exception as exc:
                logger.warning(f"Lỗi khi gọi API (Poll): {exc}")
            await asyncio.sleep(interval_seconds)

async def ws_loop() -> None:
    ws_url = settings.observation_base_url.replace("https", "wss") + settings.observation_ws_path
    while True:
        try:
            async with websockets.connect(ws_url, ping_interval=20) as ws:
                async for raw in ws:
                    try:
                        records = _normalize_records(json.loads(raw))
                        if records:
                            df = pd.DataFrame(records)
                            async with buffer_lock:
                                global observation_buffer
                                observation_buffer = pd.concat([observation_buffer, df], ignore_index=True).drop_duplicates(subset=["station", "source_datetime"], keep="last")
                                if len(observation_buffer) > settings.buffer_max_rows:
                                    observation_buffer = observation_buffer.tail(settings.buffer_max_rows).reset_index(drop=True)
                    except json.JSONDecodeError:
                        pass
        except Exception as exc:
            logger.warning(f"Lỗi WebSocket: {exc} — Thử lại sau 5s")
            await asyncio.sleep(5)

def get_buffer() -> pd.DataFrame:
    return observation_buffer.copy()
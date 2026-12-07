from fastapi import Form
from fastapi.responses import RedirectResponse
from app.database import SessionLocal, User
from passlib.context import CryptContext
import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import pandas as pd
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
import joblib
import json

from app import consumer  # Import file consumer vừa tạo
from app.config import settings
from app.schemas import ForecastPoint, ForecastResponse
from app.feature_builder import build_feature_frame

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MODEL = None
FEATURE_COLS = []

# 1. Quản lý vòng đời ứng dụng (Load model + Bật consumer)
@asynccontextmanager
async def lifespan(app: FastAPI):
    global MODEL, FEATURE_COLS
    model_path = BASE_DIR / "artifacts/model.joblib"
    feature_path = BASE_DIR / "artifacts/feature_columns.json"   
    
    if model_path.exists():
        MODEL = joblib.load(model_path)
        FEATURE_COLS = json.loads(feature_path.read_text(encoding="utf-8"))
        logger.info("Đã load Model AI thành công!")
    else:
        logger.error("Không tìm thấy file model.joblib")

    # Bật 2 tiến trình chạy ngầm để lấy dữ liệu Realtime
    tasks = [
        asyncio.create_task(consumer.poll_loop(30)), # Gọi API mỗi 30s
        asyncio.create_task(consumer.ws_loop()),     # Lắng nghe WebSocket
    ]
    yield
    # Tắt tiến trình khi server tắt
    for t in tasks:
        t.cancel()
        await asyncio.gather(t, return_exceptions=True)

app = FastAPI(title="Air Quality Forecast API", lifespan=lifespan)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

# --- BẮT ĐẦU CODE ĐĂNG NHẬP / ĐĂNG KÝ ---
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def init_db():
    db = SessionLocal()
    if not db.query(User).filter(User.username == "admin").first():
        admin = User(username="admin", hashed_password=get_password_hash("123456"))
        db.add(admin)
        db.commit()
    db.close()

init_db()

# --- GIAO DIỆN ĐĂNG NHẬP ---
@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")

# Xử lý Đăng nhập
@app.post("/login")
async def login(username: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    user = db.query(User).filter(User.username == username).first()
    db.close()
    
    if not user or not verify_password(password, user.hashed_password):
        return RedirectResponse(url="/login?error=1", status_code=303)
    
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(key="session_user", value=username)
    return response

# --- GIAO DIỆN ĐĂNG KÝ ---
@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse(request=request, name="register.html")

# Xử lý Đăng ký tài khoản mới
@app.post("/register")
async def register_user(username: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    # Kiểm tra xem username đã tồn tại chưa
    existing_user = db.query(User).filter(User.username == username).first()
    if existing_user:
        db.close()
        return RedirectResponse(url="/register?error=exists", status_code=303)
    
    # Tạo user mới
    new_user = User(username=username, hashed_password=get_password_hash(password))
    db.add(new_user)
    db.commit()
    db.close()
    
    # Đăng ký xong tự động chuyển sang đăng nhập
    return RedirectResponse(url="/login?success=1", status_code=303)

# --- BẢO VỆ TRANG CHỦ ---
@app.get("/", response_class=HTMLResponse)
async def serve_dashboard(request: Request):
    user = request.cookies.get("session_user")
    if not user:
        return RedirectResponse(url="/login")
    return templates.TemplateResponse(request=request, name="dashboard.html")

# Tính năng Đăng xuất
@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/login")
    response.delete_cookie("session_user")
    return response
# --- KẾT THÚC CODE ĐĂNG NHẬP / ĐĂNG KÝ ---

# Route 1: Giao diện Web
@app.get("/", response_class=HTMLResponse)
async def serve_dashboard(request: Request):
    return templates.TemplateResponse(request=request, name="dashboard.html")

# Route 2: Kiểm tra sức khỏe Server
@app.get("/health")
def health():
    return {
        "status": "ok", 
        "model_loaded": MODEL is not None,
        "buffer_rows": len(consumer.get_buffer())
    }

# Route 3: API Dự báo (Lấy dữ liệu từ RAM)
@app.get("/api/v1/forecast", response_model=ForecastResponse)
def forecast():
    if MODEL is None:
        raise HTTPException(503, "Model chưa được load")
    
    # 1. Lấy dữ liệu lịch sử từ file Parquet làm nền
    BASE_DIR = Path(__file__).resolve().parent.parent
    df_hist = pd.read_parquet(BASE_DIR / "data/observations.parquet")
    df_hist["source_datetime"] = pd.to_datetime(df_hist["source_datetime"])
    
    # 2. Lấy dữ liệu realtime từ RAM
    df_rt = consumer.get_buffer()
    
    if not df_rt.empty:
        df_rt["source_datetime"] = pd.to_datetime(df_rt["source_datetime"])
        # Gộp dữ liệu lịch sử và realtime, xóa trùng lặp
        df_combined = pd.concat([df_hist, df_rt], ignore_index=True)
        df_combined = df_combined.drop_duplicates(subset=["station", "source_datetime"], keep="last")
    else:
        # Nếu chưa có realtime, chỉ dùng dữ liệu lịch sử để test
        df_combined = df_hist
        
    # 3. Lấy 50 dòng gần nhất của mỗi trạm
    latest_data = df_combined.sort_values("source_datetime").groupby("station").tail(50)
    
    try:
        # Tạo feature
        featured_df = build_feature_frame(latest_data)
        
        # Lấy dòng cuối cùng của mỗi trạm
        predict_df = featured_df.groupby("station", as_index=False).tail(1)
        predict_df = predict_df.dropna(subset=FEATURE_COLS)
        
        if predict_df.empty:
            raise HTTPException(503, "Không đủ dữ liệu để dự báo")

        X_pred = predict_df[FEATURE_COLS]
        predictions = MODEL.predict(X_pred)
        predict_df["predicted_pm25"] = predictions
        
        points = []
        for _, row in predict_df.iterrows():
            points.append(ForecastPoint(
                station=row["station"],
                source_datetime=row["source_datetime"].to_pydatetime(),
                predicted_pm25=float(row["predicted_pm25"]),
                horizon=1
            ))
            
        return ForecastResponse(
            generated_at=datetime.now(timezone.utc), 
            horizon=1, 
            points=points
        )
    except Exception as e:
        logger.error(f"Lỗi dự báo: {e}")
        raise HTTPException(500, f"Lỗi xử lý dữ liệu: {str(e)}")
from fastapi import Form, FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
import asyncio
import logging
import pandas as pd
import joblib
import json

# Import các module nội bộ
from app import consumer
from app.config import settings
from app.schemas import ForecastPoint, ForecastResponse
from app.feature_builder import build_feature_frame
from app.database import SessionLocal, User
from passlib.context import CryptContext

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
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
        asyncio.create_task(consumer.poll_loop(30)),
        asyncio.create_task(consumer.ws_loop()),
    ]
    yield
    for t in tasks:
        t.cancel()
        await asyncio.gather(t, return_exceptions=True)

app = FastAPI(title="Air Quality Forecast API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

# ==================== QUẢN LÝ XÁC THỰC ====================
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

@app.post("/login")
async def login(username: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    user = db.query(User).filter(User.username == username).first()
    db.close()
    
    if not user or not verify_password(password, user.hashed_password):
        return RedirectResponse(url="/login?error=1", status_code=303)
    
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(key="session_user", value=username, httponly=True)
    return response

# --- GIAO DIỆN ĐĂNG KÝ ---
@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse(request=request, name="register.html")

@app.post("/register")
async def register_user(username: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    existing_user = db.query(User).filter(User.username == username).first()
    if existing_user:
        db.close()
        return RedirectResponse(url="/register?error=exists", status_code=303)
    
    new_user = User(username=username, hashed_password=get_password_hash(password))
    db.add(new_user)
    db.commit()
    db.close()
    
    return RedirectResponse(url="/login?success=1", status_code=303)

# --- CHẾ ĐỘ KHÁCH (GUEST MODE) ---
@app.get("/guest")
async def guest_mode():
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(key="session_user", value="guest", httponly=True)
    return response

# --- BẢO VỆ TRANG CHỦ (ĐÃ SỬA LỖI TRÙNG LẶP) ---
@app.get("/", response_class=HTMLResponse)
async def serve_dashboard(request: Request):
    user = request.cookies.get("session_user")
    # Nếu chưa có cookie (chưa đăng nhập và chưa phải khách) -> chuyển về login
    if not user:
        return RedirectResponse(url="/login")
    return templates.TemplateResponse(request=request, name="dashboard.html")

# --- ĐĂNG XUẤT ---
@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/login")
    response.delete_cookie("session_user")
    return response

# ==================== CÁC API KHÁC ====================

@app.get("/health")
def health():
    return {
        "status": "ok", 
        "model_loaded": MODEL is not None,
        "buffer_rows": len(consumer.get_buffer())
    }

@app.get("/api/v1/forecast", response_model=ForecastResponse)
def forecast():
    if MODEL is None:
        raise HTTPException(503, "Model chưa được load")
    
    df_hist = pd.read_parquet(BASE_DIR / "data/observations.parquet")
    df_hist["source_datetime"] = pd.to_datetime(df_hist["source_datetime"])
    
    df_rt = consumer.get_buffer()
    
    if not df_rt.empty:
        df_rt["source_datetime"] = pd.to_datetime(df_rt["source_datetime"])
        df_combined = pd.concat([df_hist, df_rt], ignore_index=True)
        df_combined = df_combined.drop_duplicates(subset=["station", "source_datetime"], keep="last")
    else:
        df_combined = df_hist
        
    latest_data = df_combined.sort_values("source_datetime").groupby("station").tail(50)
    
    try:
        featured_df = build_feature_frame(latest_data)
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
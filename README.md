# 🌫️ Air Quality Forecast Platform (Dự án 3)

Hệ thống dự báo chất lượng không khí (PM2.5) thời gian thực, tích hợp Mô hình Học máy (Random Forest), API Backend (FastAPI), Giao diện Dashboard (HTML/JS) và cơ sở dữ liệu (SQLite).

## 🌟 Tính năng nổi bật
- **Dự báo Realtime:** Tự động tiêu thụ dữ liệu từ Dự án 3-0 (Observation Simulator) qua HTTP Polling và WebSocket.
- **Trí tuệ nhân tạo:** Sử dụng mô hình Random Forest Regressor để dự báo nồng độ PM2.5 trong 1 giờ tới dựa trên dữ liệu của 12 trạm quan trắc tại Bắc Kinh.
- **Xác thực người dùng:** Hệ thống Đăng nhập / Đăng ký bảo mật với mật khẩu được mã hóa (Bcrypt) và lưu trữ tại SQLite Database.
- **Dashboard "VIP PRO":** 
  - Giao diện Kính mờ (Glassmorphism) kết hợp Dark Mode cực ngầu.
  - Tab Tổng quan: Thẻ thống kê KPI và Bảng dữ liệu chi tiết.
  - Tab Phân tích: Trực quan hóa dữ liệu với 3 biểu đồ (Cột, Đường, Radar) bằng thư viện Chart.js.
- **Triển khai Cloud:** Tự động hóa quá trình train model và deploy trên Render.com.

## 🛠️ Công nghệ sử dụng
- **Ngôn ngữ:** Python 3.11
- **Backend:** FastAPI, Uvicorn
- **Machine Learning:** Scikit-learn (Random Forest), Pandas, Numpy
- **Frontend:** HTML5, CSS3, JavaScript (Vanilla), Chart.js
- **Database:** SQLite, SQLAlchemy
- **Triển khai:** Render.com, GitHub

## 📂 Cấu trúc thư mục
```text
air-quality-forecast-platform/
├── app/                  # Mã nguồn Backend
│   ├── config.py         # Cấu hình biến môi trường
│   ├── consumer.py       # Lấy dữ liệu realtime từ Dự án 3-0
│   ├── database.py       # Kết nối SQLite
│   ├── feature_builder.py# Xử lý đặc trưng (Lag, Rolling)
│   ├── main.py           # API chính và khởi tạo Server
│   ├── model_service.py  # Load và dự báo bằng AI
│   └── schemas.py        # Định nghĩa dữ liệu Pydantic
├── data/
│   ├── raw/              # 12 file CSV dữ liệu gốc
│   └── observations.parquet # Dữ liệu đã xử lý (tự động tạo)
├── static/               # File tĩnh Frontend (CSS, JS)
├── templates/            # Giao diện HTML (Dashboard, Login, Register)
├── training/             # Code huấn luyện AI
│   ├── prepare_training_data.py
│   └── train_models.py
├── artifacts/            # Nơi lưu Model AI sau khi train
├── requirements.txt      # Danh sách thư viện
└── render.yaml           # Cấu hình deploy Render
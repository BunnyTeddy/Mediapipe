# 🏥 Smart Rehab 5G

> **Trạm hỗ trợ tập phục hồi chức năng thông minh tích hợp AI và giám sát thời gian thực qua 5G**

## 📋 Mô tả

Hệ thống sử dụng **Laptop (Edge Device)** làm trạm tập luyện. AI chạy cục bộ trên Python (MediaPipe Pose) để phân tích tư thế bệnh nhân. Kết quả được đẩy lên **Firebase** qua mạng **5G** và hiển thị tức thời trên **Web Dashboard** để bác sĩ giám sát từ xa.

## 🏗️ Cấu trúc dự án

```
smart-rehab-5g/
│
├── edge_device/          # Python - Xử lý AI tại biên (Hoàng Chí Bằng)
│   ├── main.py           # File chạy chính (khởi động camera & AI)
│   ├── firebase_config.py# Cấu hình kết nối Firebase Admin SDK
│   ├── utils/
│   │   ├── geometry.py   # Các hàm toán học tính góc giữa 3 điểm
│   │   └── audio_feedback.py # Xử lý Text-to-Speech
│   ├── exercises/
│   │   ├── squat.py      # Logic riêng cho bài Squat
│   │   └── bicep_curl.py # Logic riêng cho bài Bicep Curl
│   └── requirements.txt  # Danh sách thư viện Python
│
├── web_dashboard/        # HTML/JS - Dashboard bác sĩ (Thái Dương Hoàng)
│   ├── index.html        # Giao diện chính của bác sĩ
│   ├── css/
│   │   └── style.css     # Giao diện dashboard
│   ├── js/
│   │   ├── firebase_init.js # Khởi tạo Firebase Web SDK
│   │   ├── dashboard.js  # Logic nhận dữ liệu & cập nhật UI
│   │   └── charts.js     # Cấu hình biểu đồ Chart.js
│   └── assets/           # Hình ảnh, icon minh họa
│
├── docs/                 # Tài liệu đồ án
│   ├── report.docx
│   ├── presentation.pptx
│   └── latency_tests.xlsx
│
└── README.md
```

## 🚀 Hướng dẫn cài đặt nhanh

### 1. Edge Device (Python)

```bash
cd edge_device
pip install -r requirements.txt
```

**Cấu hình Firebase:**
1. Tải file `serviceAccountKey.json` từ Firebase Console → Project Settings → Service accounts
2. Đặt file vào thư mục `edge_device/`
3. Cập nhật đường dẫn trong `firebase_config.py`

**Chạy:**
```bash
python main.py
```

### 2. Web Dashboard

1. Mở file `web_dashboard/index.html` trực tiếp trên trình duyệt
2. Hoặc sử dụng Live Server extension trong VS Code

## 📡 Cấu trúc dữ liệu JSON (Giao thức giữa Edge ↔ Cloud)

```json
{
  "session_id": "session_20260310_143000",
  "timestamp": 1710052200000,
  "exercise": "bicep_curl",
  "angle": 95.5,
  "reps": 5,
  "is_error": true,
  "error_message": "Khuỷu tay di chuyển quá nhiều",
  "phase": "UP",
  "frame_base64": "data:image/jpeg;base64,/9j/4AAQ..."
}
```

## 👥 Phân công

| Thành viên | Vai trò |
|---|---|
| **Hoàng Chí Bằng** | Thuật toán AI (MediaPipe), xử lý dữ liệu tại biên & Backend Firebase |
| **Thái Dương Hoàng** | Web Dashboard giám sát & Kết nối Cloud IoT |

## ⚙️ Quy trình phối hợp

1. **Bằng** định nghĩa cấu trúc JSON gửi lên Firebase
2. **Hoàng** dựa vào cấu trúc JSON để viết code hiển thị trên Web
3. Cả hai cùng test trên mạng 5G để kiểm chứng độ mượt của dữ liệu

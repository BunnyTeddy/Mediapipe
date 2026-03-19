"""
main.py - File chạy chính của Edge Device
==========================================
Khởi động camera, chạy MediaPipe Pose Detection,
phân tích bài tập và đồng bộ dữ liệu lên Firebase qua 5G.

Nâng cấp:
- Hiển thị latency & connection status trên UI
- Sử dụng FirebaseManager nâng cao
- In thống kê latency khi thoát

Tác giả: Hoàng Chí Bằng
"""

import cv2
import mediapipe as mp
import time
import base64
import numpy as np
from datetime import datetime

# Import các module nội bộ
from firebase_config import (
    initialize_firebase, push_exercise_data, push_video_frame,
    get_firebase_manager
)
from utils.geometry import calculate_angle, get_landmark_coords
from utils.audio_feedback import AudioFeedback
from exercises.bicep_curl import BicepCurlExercise
from exercises.squat import SquatExercise

# ============================================================
# CẤU HÌNH
# ============================================================
CAMERA_INDEX = 0               # Index camera (0 = webcam mặc định)
FRAME_WIDTH = 640              # Độ rộng khung hình
FRAME_HEIGHT = 480             # Độ cao khung hình
MODEL_COMPLEXITY = 1           # Độ phức tạp model (0=Lite, 1=Full, 2=Heavy)
MIN_DETECTION_CONFIDENCE = 0.5
MIN_TRACKING_CONFIDENCE = 0.5
SYNC_INTERVAL_MS = 2000        # Đồng bộ Firebase mỗi 2 giây
STREAM_QUALITY = 50            # Chất lượng JPEG cho video stream (%)

# Danh sách bài tập hỗ trợ
EXERCISES = {
    "bicep_curl": BicepCurlExercise,
    "squat": SquatExercise,
}


def create_session_id():
    """Tạo session ID duy nhất dựa trên thời gian hiện tại."""
    return f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


def encode_frame_to_base64(frame, quality=STREAM_QUALITY):
    """Mã hóa frame OpenCV thành chuỗi Base64 để truyền qua Firebase."""
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
    _, buffer = cv2.imencode('.jpg', frame, encode_param)
    return base64.b64encode(buffer).decode('utf-8')


def draw_skeleton(frame, landmarks, mp_pose):
    """Vẽ khung xương lên frame OpenCV."""
    mp_drawing = mp.solutions.drawing_utils
    mp_drawing_styles = mp.solutions.drawing_styles
    mp_drawing.draw_landmarks(
        frame,
        landmarks,
        mp_pose.POSE_CONNECTIONS,
        landmark_drawing_spec=mp_drawing_styles.get_default_pose_landmarks_style()
    )


def draw_ui(frame, exercise_name, reps, angle, phase, is_error, error_message,
            latency_ms=0, is_connected=True, buffer_size=0):
    """Vẽ giao diện thông tin lên frame."""
    h, w = frame.shape[:2]

    # --- Panel chính (góc trên trái) ---
    cv2.rectangle(frame, (0, 0), (350, 190), (0, 0, 0), -1)
    cv2.rectangle(frame, (0, 0), (350, 190), (0, 255, 255), 2)

    # Thông tin bài tập
    cv2.putText(frame, f'BAI TAP: {exercise_name.upper()}',
                (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
    cv2.putText(frame, f'SO LAN (Reps): {reps}',
                (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
    cv2.putText(frame, f'GOC: {angle:.1f} do',
                (10, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
    cv2.putText(frame, f'PHASE: {phase}',
                (10, 115), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

    # --- Thông tin 5G / Network (dòng thêm) ---
    # Màu latency: xanh (<100ms), vàng (100-200ms), đỏ (>200ms)
    if latency_ms < 100:
        lat_color = (0, 255, 0)    # Xanh lá
    elif latency_ms < 200:
        lat_color = (0, 255, 255)  # Vàng
    else:
        lat_color = (0, 0, 255)    # Đỏ

    conn_text = "5G CONNECTED" if is_connected else "OFFLINE"
    conn_color = (0, 255, 0) if is_connected else (0, 0, 255)

    cv2.putText(frame, f'LATENCY: {latency_ms:.0f}ms',
                (10, 145), cv2.FONT_HERSHEY_SIMPLEX, 0.50, lat_color, 2)
    cv2.putText(frame, conn_text,
                (10, 175), cv2.FONT_HERSHEY_SIMPLEX, 0.50, conn_color, 2)

    # Buffer indicator (nếu có dữ liệu chờ)
    if buffer_size > 0:
        cv2.putText(frame, f'BUFFER: {buffer_size}',
                    (230, 175), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 165, 255), 2)

    # --- Cảnh báo lỗi (phía dưới) ---
    if is_error:
        cv2.rectangle(frame, (0, h - 60), (w, h), (0, 0, 200), -1)
        cv2.putText(frame, f'CANH BAO: {error_message}',
                    (10, h - 25), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)


def select_exercise():
    """Cho phép người dùng chọn bài tập."""
    print("\n" + "=" * 54)
    print("  SMART REHAB 5G - TRAM TAP PHUC HOI CHUC NANG")
    print("=" * 54)
    print("\nChon bai tap:")
    for i, (key, cls) in enumerate(EXERCISES.items(), 1):
        print(f"  {i}. {key.replace('_', ' ').title()}")

    while True:
        try:
            choice = int(input("\nNhap so (1-{}): ".format(len(EXERCISES))))
            if 1 <= choice <= len(EXERCISES):
                exercise_key = list(EXERCISES.keys())[choice - 1]
                return exercise_key, EXERCISES[exercise_key]()
        except ValueError:
            pass
        print("Lua chon khong hop le. Vui long thu lai.")


def print_session_summary(session_id, exercise_name, reps, duration_s):
    """In tóm tắt phiên tập khi kết thúc."""
    manager = get_firebase_manager()

    print("\n" + "=" * 54)
    print("  📊 TÓM TẮT PHIÊN TẬP")
    print("=" * 54)
    print(f"  Session:   {session_id}")
    print(f"  Bài tập:   {exercise_name}")
    print(f"  Số lần:    {reps} reps")
    print(f"  Thời gian: {duration_s:.1f} giây")

    if manager:
        stats = manager.get_latency_stats()
        if stats["count"] > 0:
            print(f"\n  📡 THỐNG KÊ LATENCY (5G):")
            print(f"  Trung bình: {stats['avg_ms']:.1f} ms")
            print(f"  Thấp nhất:  {stats['min_ms']:.1f} ms")
            print(f"  Cao nhất:   {stats['max_ms']:.1f} ms")
            print(f"  Số lần đo:  {stats['count']}")

        buf = manager.get_buffer_size()
        if buf > 0:
            print(f"\n  ⚠️  Còn {buf} messages chưa gửi trong buffer")

    print("=" * 54 + "\n")


def main():
    """Hàm chính - Vòng lặp xử lý chính của hệ thống."""

    # --- Khởi tạo Firebase ---
    print("[Firebase] Đang kết nối...")
    db = initialize_firebase()
    manager = get_firebase_manager()
    print("[Firebase] Kết nối thành công!")

    # --- Chọn bài tập ---
    exercise_name, exercise = select_exercise()
    session_id = create_session_id()
    print(f"\n[Session] {session_id}")
    print(f"[Bài tập] {exercise_name}")

    # --- Khởi tạo Audio Feedback ---
    audio = AudioFeedback()

    # --- Khởi tạo MediaPipe ---
    mp_pose = mp.solutions.pose
    pose = mp_pose.Pose(
        model_complexity=MODEL_COMPLEXITY,
        min_detection_confidence=MIN_DETECTION_CONFIDENCE,
        min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
    )

    # --- Khởi tạo Camera ---
    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    if not cap.isOpened():
        print("[LỖI] Không thể mở camera!")
        return

    print("\n[Camera] Đã sẵn sàng. Nhấn 'q' để thoát.\n")

    last_sync_time = 0
    session_start_time = time.time()
    frame_count = 0

    try:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                print("[LỖI] Không đọc được frame từ camera.")
                break

            frame_count += 1

            # Chuyển màu BGR -> RGB cho MediaPipe
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb_frame.flags.writeable = False

            # --- POSE DETECTION ---
            results = pose.process(rgb_frame)
            rgb_frame.flags.writeable = True

            # Biến mặc định
            angle = 0.0
            reps = exercise.rep_count
            phase = exercise.phase
            is_error = False
            error_message = ""

            if results.pose_landmarks:
                landmarks = results.pose_landmarks.landmark

                # Vẽ khung xương
                draw_skeleton(frame, results.pose_landmarks, mp_pose)

                # --- XỬ LÝ BÀI TẬP ---
                result = exercise.process(landmarks)
                angle = result.get("angle", 0.0)
                reps = result.get("reps", 0)
                phase = result.get("phase", "IDLE")
                is_error = result.get("is_error", False)
                error_message = result.get("error_message", "")

                # --- AUDIO FEEDBACK ---
                if is_error:
                    audio.speak_async(error_message)
                if result.get("new_rep", False):
                    audio.speak_async(f"Lần {reps}")

            # --- Lấy thông tin network ---
            latency_ms = 0
            is_connected = True
            buffer_size = 0
            if manager:
                latency_ms = manager.last_latency_ms
                is_connected = manager.is_connected
                buffer_size = manager.get_buffer_size()

            # --- VẼ UI ---
            draw_ui(frame, exercise_name, reps, angle, phase,
                    is_error, error_message,
                    latency_ms, is_connected, buffer_size)

            # --- ĐỒNG BỘ FIREBASE (theo chu kỳ URLLC) ---
            current_time = time.time() * 1000  # ms
            if current_time - last_sync_time >= SYNC_INTERVAL_MS:
                data = {
                    "session_id": session_id,
                    "timestamp": int(current_time),
                    "exercise": exercise_name,
                    "angle": round(angle, 2),
                    "reps": reps,
                    "is_error": is_error,
                    "error_message": error_message,
                    "phase": phase,
                }
                push_exercise_data(db, data)

                # Gửi video frame (eMBB)
                frame_b64 = encode_frame_to_base64(frame)
                push_video_frame(db, session_id, frame_b64)

                last_sync_time = current_time

            # --- HIỂN THỊ ---
            cv2.imshow('Smart Rehab 5G', frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                print("\n[Thoát] Kết thúc phiên tập.")
                break

    except KeyboardInterrupt:
        print("\n[Thoát] Người dùng dừng chương trình.")

    finally:
        duration = time.time() - session_start_time
        cap.release()
        cv2.destroyAllWindows()
        pose.close()

        # In tóm tắt phiên tập
        print_session_summary(session_id, exercise_name, exercise.rep_count, duration)

        # Dọn dẹp Firebase manager
        if manager:
            manager.shutdown()

        print("[Hoàn tất] Đã giải phóng tài nguyên.")


if __name__ == "__main__":
    main()

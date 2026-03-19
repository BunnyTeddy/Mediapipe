"""
firebase_config.py - Cấu hình kết nối Firebase Admin SDK
=========================================================
Khởi tạo kết nối Firebase và cung cấp các hàm đẩy dữ liệu
lên Realtime Database.

Nâng cấp:
- Offline buffer: lưu tạm dữ liệu khi mất mạng
- Retry logic: tự động push lại khi có mạng
- Latency measurement: đo độ trễ upload

Tác giả: Hoàng Chí Bằng
"""

import firebase_admin
from firebase_admin import credentials, db
import time
import threading
import json
from collections import deque

# ============================================================
# CẤU HÌNH FIREBASE
# ============================================================
SERVICE_ACCOUNT_KEY_PATH = "serviceAccountKey.json"
DATABASE_URL = "https://smart-rehab-5g-default-rtdb.firebaseio.com/"

# Cấu hình offline buffer
MAX_BUFFER_SIZE = 500  # Số lượng message tối đa trong buffer
RETRY_INTERVAL_SECONDS = 5  # Thử lại mỗi 5 giây khi mất mạng


class FirebaseManager:
    """
    Quản lý kết nối Firebase với offline buffer và retry logic.
    Thread-safe.
    """

    def __init__(self, service_account_path=SERVICE_ACCOUNT_KEY_PATH,
                 database_url=DATABASE_URL):
        self.service_account_path = service_account_path
        self.database_url = database_url
        self.db_ref = None
        self.is_connected = False

        # Offline buffer (thread-safe deque)
        self._data_buffer = deque(maxlen=MAX_BUFFER_SIZE)
        self._frame_buffer = deque(maxlen=10)  # Buffer nhỏ hơn cho video

        # Latency tracking
        self.last_latency_ms = 0
        self._latency_history = deque(maxlen=100)

        # Retry thread
        self._retry_thread = None
        self._stop_retry = False

    def initialize(self):
        """
        Khởi tạo Firebase Admin SDK.

        Returns:
            db.Reference: Reference tới root của database
        """
        try:
            cred = credentials.Certificate(self.service_account_path)
            firebase_admin.initialize_app(cred, {
                'databaseURL': self.database_url
            })
            self.db_ref = db.reference()
            self.is_connected = True
            print("[Firebase] Khởi tạo thành công!")

            # Bắt đầu retry thread
            self._start_retry_thread()

            return self.db_ref
        except FileNotFoundError:
            print(f"[LỖI] Không tìm thấy file: {self.service_account_path}")
            print("      Tải file từ Firebase Console > Project Settings > Service accounts")
            raise
        except Exception as e:
            print(f"[LỖI] Không thể kết nối Firebase: {e}")
            raise

    def push_exercise_data(self, data):
        """
        Đẩy dữ liệu bài tập lên Firebase (URLLC channel).
        Nếu mất mạng, lưu vào buffer và tự push lại khi có mạng.

        Args:
            data: dict chứa thông tin bài tập
        """
        start_time = time.time()

        try:
            session_id = data.get("session_id", "unknown")
            self.db_ref.child(f"sessions/{session_id}/latest").set(data)
            self.db_ref.child(f"sessions/{session_id}/history").push(data)

            # Đo latency
            self.last_latency_ms = (time.time() - start_time) * 1000
            self._latency_history.append(self.last_latency_ms)
            self.is_connected = True

        except Exception as e:
            print(f"[Firebase] Lỗi push data, lưu vào buffer: {e}")
            self.is_connected = False
            self._data_buffer.append(('exercise', data))

    def push_video_frame(self, session_id, frame_base64):
        """
        Đẩy frame video (Base64) lên Firebase (eMBB channel).

        Args:
            session_id: ID phiên tập
            frame_base64: Chuỗi Base64 của frame JPEG
        """
        try:
            self.db_ref.child(f"stream/{session_id}/frame").set({
                "data": frame_base64,
                "timestamp": {".sv": "timestamp"}
            })
            self.is_connected = True
        except Exception as e:
            print(f"[Firebase] Lỗi push video frame: {e}")
            self.is_connected = False
            self._frame_buffer.append((session_id, frame_base64))

    def get_latency_stats(self):
        """
        Lấy thống kê latency để đo thông số 5G.

        Returns:
            dict: {avg_ms, min_ms, max_ms, count}
        """
        if not self._latency_history:
            return {"avg_ms": 0, "min_ms": 0, "max_ms": 0, "count": 0}

        history = list(self._latency_history)
        return {
            "avg_ms": round(sum(history) / len(history), 2),
            "min_ms": round(min(history), 2),
            "max_ms": round(max(history), 2),
            "count": len(history),
        }

    def get_buffer_size(self):
        """Số lượng message đang chờ trong buffer."""
        return len(self._data_buffer) + len(self._frame_buffer)

    # === Private Methods ===

    def _start_retry_thread(self):
        """Bắt đầu thread tự động push buffer khi có mạng."""
        self._stop_retry = False
        self._retry_thread = threading.Thread(target=self._retry_loop, daemon=True)
        self._retry_thread.start()

    def _retry_loop(self):
        """Vòng lặp retry: push các message trong buffer."""
        while not self._stop_retry:
            if self._data_buffer or self._frame_buffer:
                self._flush_buffer()
            time.sleep(RETRY_INTERVAL_SECONDS)

    def _flush_buffer(self):
        """Push hết message trong buffer lên Firebase."""
        # Flush data buffer
        retried = 0
        while self._data_buffer:
            msg_type, data = self._data_buffer[0]
            try:
                if msg_type == 'exercise':
                    session_id = data.get("session_id", "unknown")
                    self.db_ref.child(f"sessions/{session_id}/latest").set(data)
                    self.db_ref.child(f"sessions/{session_id}/history").push(data)
                self._data_buffer.popleft()
                retried += 1
                self.is_connected = True
            except Exception:
                break  # Vẫn mất mạng, thử lại sau

        # Flush frame buffer (chỉ push frame mới nhất, bỏ cũ)
        while len(self._frame_buffer) > 1:
            self._frame_buffer.popleft()  # Bỏ frames cũ

        if self._frame_buffer:
            session_id, frame_b64 = self._frame_buffer[0]
            try:
                self.db_ref.child(f"stream/{session_id}/frame").set({
                    "data": frame_b64,
                    "timestamp": {".sv": "timestamp"}
                })
                self._frame_buffer.popleft()
                self.is_connected = True
            except Exception:
                pass

        if retried > 0:
            print(f"[Firebase] Retry thành công {retried} messages từ buffer.")

    def shutdown(self):
        """Dọn dẹp trước khi thoát."""
        self._stop_retry = True
        if self._data_buffer:
            print(f"[Firebase] Còn {len(self._data_buffer)} messages chưa gửi trong buffer.")


# ============================================================
# BACKWARD-COMPATIBLE FUNCTIONS
# (Giữ nguyên API cũ để main.py không cần thay đổi nhiều)
# ============================================================

_manager = None


def initialize_firebase():
    """Khởi tạo Firebase (backward-compatible)."""
    global _manager
    _manager = FirebaseManager()
    return _manager.initialize()


def push_exercise_data(db_ref, data):
    """Push dữ liệu bài tập (backward-compatible)."""
    global _manager
    if _manager:
        _manager.push_exercise_data(data)
    else:
        # Fallback: push trực tiếp nếu không dùng manager
        try:
            session_id = data.get("session_id", "unknown")
            db_ref.child(f"sessions/{session_id}/latest").set(data)
            db_ref.child(f"sessions/{session_id}/history").push(data)
        except Exception as e:
            print(f"[Firebase] Lỗi: {e}")


def push_video_frame(db_ref, session_id, frame_base64):
    """Push video frame (backward-compatible)."""
    global _manager
    if _manager:
        _manager.push_video_frame(session_id, frame_base64)
    else:
        try:
            db_ref.child(f"stream/{session_id}/frame").set({
                "data": frame_base64,
                "timestamp": {".sv": "timestamp"}
            })
        except Exception as e:
            print(f"[Firebase] Lỗi: {e}")


def get_firebase_manager():
    """Lấy instance FirebaseManager."""
    return _manager

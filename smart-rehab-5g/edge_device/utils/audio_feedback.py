"""
audio_feedback.py - Xử lý Text-to-Speech
==========================================
Cung cấp phản hồi bằng giọng nói cho bệnh nhân
trong quá trình tập luyện.

Tác giả: Hoàng Chí Bằng
"""

import pyttsx3
import threading
import time


class AudioFeedback:
    """
    Quản lý phản hồi âm thanh (Text-to-Speech).
    Sử dụng threading để không block vòng lặp chính.
    """

    def __init__(self, rate=150, volume=0.9):
        """
        Khởi tạo engine TTS.

        Args:
            rate: Tốc độ nói (words per minute)
            volume: Âm lượng (0.0 - 1.0)
        """
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', rate)
        self.engine.setProperty('volume', volume)

        # Cooldown để tránh nói quá nhanh
        self._last_speak_time = 0
        self._cooldown_seconds = 2.0  # Tối thiểu 2 giây giữa 2 lần nói
        self._is_speaking = False

    def speak(self, text):
        """
        Phát giọng nói (đồng bộ - block).

        Args:
            text: Nội dung cần nói
        """
        current_time = time.time()
        if current_time - self._last_speak_time < self._cooldown_seconds:
            return  # Bỏ qua nếu còn trong cooldown

        self._last_speak_time = current_time
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            print(f"[Audio] Loi TTS: {e}")

    def speak_async(self, text):
        """
        Phát giọng nói (bất đồng bộ - không block vòng lặp chính).

        Args:
            text: Nội dung cần nói
        """
        if self._is_speaking:
            return  # Bỏ qua nếu đang nói

        current_time = time.time()
        if current_time - self._last_speak_time < self._cooldown_seconds:
            return

        thread = threading.Thread(target=self._speak_thread, args=(text,))
        thread.daemon = True
        thread.start()

    def _speak_thread(self, text):
        """Thread xử lý TTS."""
        self._is_speaking = True
        self._last_speak_time = time.time()
        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', 150)
            engine.setProperty('volume', 0.9)
            engine.say(text)
            engine.runAndWait()
            engine.stop()
        except Exception as e:
            print(f"[Audio] Loi TTS thread: {e}")
        finally:
            self._is_speaking = False

    def set_cooldown(self, seconds):
        """
        Thiết lập thời gian cooldown giữa 2 lần nói.

        Args:
            seconds: Số giây cooldown
        """
        self._cooldown_seconds = seconds

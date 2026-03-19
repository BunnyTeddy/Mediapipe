"""
base_exercise.py - Lớp cơ sở cho tất cả bài tập
===================================================
Định nghĩa interface chung để dễ dàng thêm bài tập mới.
Tất cả exercise module (Squat, Bicep Curl, ...) đều kế thừa
từ lớp này.

Tác giả: Hoàng Chí Bằng
"""

from abc import ABC, abstractmethod
from enum import Enum


class ExercisePhase(Enum):
    """Các pha trong một chu kỳ bài tập (State Machine)."""
    IDLE = "IDLE"       # Chưa bắt đầu
    READY = "READY"     # Đã vào vị trí bắt đầu
    DOWN = "DOWN"       # Đang trong pha đi xuống / gập
    UP = "UP"           # Đang trong pha đi lên / duỗi
    HOLD = "HOLD"       # Giữ vị trí (nếu cần)


class ExerciseResult:
    """Kết quả xử lý 1 frame của bài tập."""

    def __init__(self, angle=0.0, reps=0, phase="IDLE",
                 is_error=False, error_message="", new_rep=False):
        self.angle = angle
        self.reps = reps
        self.phase = phase
        self.is_error = is_error
        self.error_message = error_message
        self.new_rep = new_rep

    def to_dict(self):
        """Chuyển thành dict để push lên Firebase."""
        return {
            "angle": self.angle,
            "reps": self.reps,
            "phase": self.phase,
            "is_error": self.is_error,
            "error_message": self.error_message,
            "new_rep": self.new_rep,
        }


class BaseExercise(ABC):
    """
    Lớp cơ sở cho tất cả bài tập.

    Để thêm bài tập mới, tạo class kế thừa và implement:
    - process(landmarks) -> dict
    - reset()
    """

    def __init__(self, name):
        self.name = name
        self.rep_count = 0
        self.phase = ExercisePhase.IDLE.value
        self._errors = []  # Danh sách lỗi trong frame hiện tại

    @abstractmethod
    def process(self, landmarks):
        """
        Xử lý 1 frame từ MediaPipe.

        Args:
            landmarks: Danh sách 33 landmarks từ MediaPipe Pose

        Returns:
            dict: Kết quả phân tích bài tập
        """
        pass

    @abstractmethod
    def reset(self):
        """Reset bài tập về trạng thái ban đầu."""
        pass

    def _add_error(self, message):
        """Thêm một lỗi vào danh sách lỗi frame hiện tại."""
        self._errors.append(message)

    def _clear_errors(self):
        """Xóa danh sách lỗi."""
        self._errors = []

    def _get_primary_error(self):
        """Lấy lỗi quan trọng nhất (lỗi đầu tiên)."""
        if self._errors:
            return True, self._errors[0]
        return False, ""

    def get_info(self):
        """Trả về thông tin bài tập."""
        return {
            "name": self.name,
            "reps": self.rep_count,
            "phase": self.phase,
        }

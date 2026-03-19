"""
bicep_curl.py - Logic riêng cho bài tập Bicep Curl
====================================================
Phân tích tư thế gập cơ tay trước (Bicep Curl).
Đếm số lần lặp (Reps) và phát hiện lỗi tư thế.

Nâng cấp:
- Kế thừa BaseExercise
- Hỗ trợ cả tay trái và tay phải (auto-detect)
- Phát hiện lỗi: khuỷu tay di chuyển, vai nhún, lưng cong

Tác giả: Hoàng Chí Bằng
"""

from exercises.base_exercise import BaseExercise, ExercisePhase
from utils.geometry import calculate_angle, get_landmark_coords, LANDMARKS


class BicepCurlExercise(BaseExercise):
    """
    Bài tập Bicep Curl (Gập tay tạ).

    Cơ chế:
    - Tự động phát hiện bên tập (trái/phải) dựa trên visibility
    - Theo dõi góc khuỷu tay (Shoulder → Elbow → Wrist)
    - Đếm rep khi hoàn thành chu kỳ: Duỗi → Gập → Duỗi
    - Phát hiện lỗi: khuỷu tay dịch chuyển, vai nhún, lưng cong
    """

    # Ngưỡng góc (đơn vị: độ)
    ANGLE_START = 160    # Góc khi tay duỗi thẳng (vị trí bắt đầu)
    ANGLE_END = 40       # Góc khi tay gập hoàn toàn (vị trí kết thúc)

    # Ngưỡng phát hiện lỗi
    ELBOW_DRIFT_THRESHOLD = 0.05     # Khuỷu tay dịch chuyển tối đa (normalized)
    SHOULDER_RAISE_THRESHOLD = 0.03  # Vai nhún lên tối đa (normalized)
    BACK_LEAN_THRESHOLD = 155        # Góc lưng (shoulder-hip-knee) tối thiểu (độ)

    def __init__(self):
        """Khởi tạo trạng thái bài tập."""
        super().__init__(name="Bicep Curl")
        self._prev_elbow_x = None
        self._prev_shoulder_y = None
        self._active_side = None  # 'left' hoặc 'right', auto-detect

    def _detect_active_side(self, landmarks):
        """
        Tự động phát hiện bên nào đang tập dựa trên visibility của wrist.
        Bên nào có wrist visibility cao hơn = bên đang tập.

        Args:
            landmarks: Danh sách landmarks từ MediaPipe

        Returns:
            str: 'left' hoặc 'right'
        """
        left_vis = landmarks[LANDMARKS['LEFT_WRIST']].visibility
        right_vis = landmarks[LANDMARKS['RIGHT_WRIST']].visibility

        # Nếu chênh lệch nhỏ, giữ nguyên bên cũ (tránh nhảy liên tục)
        if self._active_side and abs(left_vis - right_vis) < 0.1:
            return self._active_side

        return 'left' if left_vis >= right_vis else 'right'

    def _get_joint_indices(self, side):
        """Lấy chỉ số landmark theo bên tập."""
        if side == 'left':
            return {
                'shoulder': LANDMARKS['LEFT_SHOULDER'],
                'elbow': LANDMARKS['LEFT_ELBOW'],
                'wrist': LANDMARKS['LEFT_WRIST'],
                'hip': LANDMARKS['LEFT_HIP'],
                'knee': LANDMARKS['LEFT_KNEE'],
            }
        else:
            return {
                'shoulder': LANDMARKS['RIGHT_SHOULDER'],
                'elbow': LANDMARKS['RIGHT_ELBOW'],
                'wrist': LANDMARKS['RIGHT_WRIST'],
                'hip': LANDMARKS['RIGHT_HIP'],
                'knee': LANDMARKS['RIGHT_KNEE'],
            }

    def process(self, landmarks):
        """
        Xử lý 1 frame, trả về kết quả phân tích.

        Args:
            landmarks: Danh sách 33 landmarks từ MediaPipe

        Returns:
            dict: Kết quả phân tích bài tập
        """
        new_rep = False
        self._clear_errors()

        # --- Auto-detect bên tập ---
        self._active_side = self._detect_active_side(landmarks)
        joints = self._get_joint_indices(self._active_side)

        # --- Lấy tọa độ các khớp ---
        shoulder = get_landmark_coords(landmarks, joints['shoulder'])
        elbow = get_landmark_coords(landmarks, joints['elbow'])
        wrist = get_landmark_coords(landmarks, joints['wrist'])
        hip = get_landmark_coords(landmarks, joints['hip'])
        knee = get_landmark_coords(landmarks, joints['knee'])

        # --- Tính góc khuỷu tay ---
        angle = calculate_angle(shoulder, elbow, wrist)

        # --- Máy trạng thái đếm Rep ---
        if self.phase == ExercisePhase.IDLE.value:
            if angle > self.ANGLE_START:
                self.phase = ExercisePhase.READY.value
        elif self.phase == ExercisePhase.READY.value:
            if angle < self.ANGLE_END:
                self.phase = ExercisePhase.DOWN.value
        elif self.phase == ExercisePhase.DOWN.value:
            if angle > self.ANGLE_START:
                self.phase = ExercisePhase.UP.value
                self.rep_count += 1
                new_rep = True

        # Reset về READY sau khi hoàn thành 1 rep
        if self.phase == ExercisePhase.UP.value:
            self.phase = ExercisePhase.READY.value

        # --- Phát hiện lỗi tư thế ---

        # Lỗi 1: Khuỷu tay di chuyển ngang
        if self._prev_elbow_x is not None:
            elbow_drift = abs(elbow[0] - self._prev_elbow_x)
            if elbow_drift > self.ELBOW_DRIFT_THRESHOLD:
                self._add_error("Giữ khuỷu tay cố định, không di chuyển!")

        # Lỗi 2: Vai nhún lên
        if self._prev_shoulder_y is not None:
            shoulder_raise = self._prev_shoulder_y - shoulder[1]
            if shoulder_raise > self.SHOULDER_RAISE_THRESHOLD:
                self._add_error("Không nhún vai! Dùng sức cơ tay.")

        # Lỗi 3: Lưng cong (góc shoulder-hip-knee quá nhỏ)
        back_angle = calculate_angle(shoulder, hip, knee)
        if back_angle < self.BACK_LEAN_THRESHOLD:
            self._add_error("Giữ lưng thẳng, không nghiêng người!")

        # Cập nhật vị trí trước đó
        self._prev_elbow_x = elbow[0]
        self._prev_shoulder_y = shoulder[1]

        # Lấy lỗi chính (ưu tiên lỗi đầu tiên)
        is_error, error_message = self._get_primary_error()

        return {
            "angle": angle,
            "reps": self.rep_count,
            "phase": self.phase,
            "is_error": is_error,
            "error_message": error_message,
            "new_rep": new_rep,
            "side": self._active_side,
        }

    def reset(self):
        """Reset bài tập về trạng thái ban đầu."""
        self.rep_count = 0
        self.phase = ExercisePhase.IDLE.value
        self._prev_elbow_x = None
        self._prev_shoulder_y = None
        self._active_side = None

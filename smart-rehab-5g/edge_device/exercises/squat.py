"""
squat.py - Logic riêng cho bài tập Squat
==========================================
Phân tích tư thế Squat (Ngồi xổm).
Đếm số lần lặp (Reps) và phát hiện lỗi tư thế.

Nâng cấp:
- Kế thừa BaseExercise
- Kiểm tra đối xứng 2 chân
- Thêm kiểm tra squat chưa đủ sâu

Tác giả: Hoàng Chí Bằng
"""

from exercises.base_exercise import BaseExercise, ExercisePhase
from utils.geometry import calculate_angle, get_landmark_coords, LANDMARKS


class SquatExercise(BaseExercise):
    """
    Bài tập Squat (Ngồi xổm).

    Cơ chế:
    - Theo dõi góc đầu gối cả 2 bên
    - Đếm rep khi hoàn thành chu kỳ: Đứng → Ngồi → Đứng
    - Phát hiện lỗi: gối vượt ngón chân, lưng cong, 2 chân không đều, chưa đủ sâu
    """

    # Ngưỡng góc (đơn vị: độ)
    ANGLE_STANDING = 160   # Góc đầu gối khi đứng thẳng
    ANGLE_SQUAT = 90       # Góc đầu gối khi ngồi đủ sâu
    ANGLE_PARTIAL = 120    # Ngưỡng cảnh báo "chưa đủ sâu"

    # Ngưỡng phát hiện lỗi
    KNEE_OVER_TOE_THRESHOLD = 0.02   # Gối vượt quá ngón chân (normalized)
    BACK_LEAN_THRESHOLD = 30          # Góc lưng nghiêng tối đa (độ)
    SYMMETRY_THRESHOLD = 15           # Chênh lệch góc 2 chân tối đa (độ)

    def __init__(self):
        """Khởi tạo trạng thái bài tập."""
        super().__init__(name="Squat")
        self._min_angle_in_rep = 180  # Góc nhỏ nhất đạt được trong rep hiện tại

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

        # --- Lấy tọa độ các khớp (CẢ 2 BÊN) ---
        left_hip = get_landmark_coords(landmarks, LANDMARKS['LEFT_HIP'])
        left_knee = get_landmark_coords(landmarks, LANDMARKS['LEFT_KNEE'])
        left_ankle = get_landmark_coords(landmarks, LANDMARKS['LEFT_ANKLE'])
        left_shoulder = get_landmark_coords(landmarks, LANDMARKS['LEFT_SHOULDER'])
        left_foot = get_landmark_coords(landmarks, LANDMARKS['LEFT_FOOT_INDEX'])

        right_hip = get_landmark_coords(landmarks, LANDMARKS['RIGHT_HIP'])
        right_knee = get_landmark_coords(landmarks, LANDMARKS['RIGHT_KNEE'])
        right_ankle = get_landmark_coords(landmarks, LANDMARKS['RIGHT_ANKLE'])

        # --- Tính góc đầu gối 2 bên ---
        left_knee_angle = calculate_angle(left_hip, left_knee, left_ankle)
        right_knee_angle = calculate_angle(right_hip, right_knee, right_ankle)

        # Dùng góc trung bình làm góc chính
        knee_angle = (left_knee_angle + right_knee_angle) / 2

        # --- Tính góc lưng (Shoulder → Hip → Knee) ---
        back_angle = calculate_angle(left_shoulder, left_hip, left_knee)

        # --- Theo dõi góc nhỏ nhất trong rep ---
        if self.phase in [ExercisePhase.READY.value, ExercisePhase.DOWN.value]:
            self._min_angle_in_rep = min(self._min_angle_in_rep, knee_angle)

        # --- Máy trạng thái đếm Rep ---
        if self.phase == ExercisePhase.IDLE.value:
            if knee_angle > self.ANGLE_STANDING:
                self.phase = ExercisePhase.READY.value
                self._min_angle_in_rep = knee_angle
        elif self.phase == ExercisePhase.READY.value:
            if knee_angle < self.ANGLE_SQUAT:
                self.phase = ExercisePhase.DOWN.value
        elif self.phase == ExercisePhase.DOWN.value:
            if knee_angle > self.ANGLE_STANDING:
                self.phase = ExercisePhase.UP.value
                self.rep_count += 1
                new_rep = True

        # Reset về READY sau khi hoàn thành 1 rep
        if self.phase == ExercisePhase.UP.value:
            # Cảnh báo nếu không ngồi đủ sâu
            if self._min_angle_in_rep > self.ANGLE_PARTIAL:
                self._add_error(f"Ngồi chưa đủ sâu! Góc tối thiểu: {self._min_angle_in_rep:.0f}°")

            self.phase = ExercisePhase.READY.value
            self._min_angle_in_rep = knee_angle

        # --- Phát hiện lỗi tư thế ---

        # Lỗi 1: Đầu gối vượt quá ngón chân
        knee_x = left_knee[0]
        toe_x = left_foot[0]
        if knee_x - toe_x > self.KNEE_OVER_TOE_THRESHOLD:
            self._add_error("Đầu gối không được vượt quá ngón chân!")

        # Lỗi 2: Lưng nghiêng quá nhiều
        if back_angle < (180 - self.BACK_LEAN_THRESHOLD):
            self._add_error("Giữ lưng thẳng, không nghiêng về phía trước!")

        # Lỗi 3: 2 chân không đều (mất đối xứng)
        angle_diff = abs(left_knee_angle - right_knee_angle)
        if angle_diff > self.SYMMETRY_THRESHOLD:
            self._add_error(f"2 chân không đều! Chênh lệch {angle_diff:.0f}°")

        # Lấy lỗi chính
        is_error, error_message = self._get_primary_error()

        return {
            "angle": knee_angle,
            "reps": self.rep_count,
            "phase": self.phase,
            "is_error": is_error,
            "error_message": error_message,
            "new_rep": new_rep,
            "left_knee_angle": round(left_knee_angle, 1),
            "right_knee_angle": round(right_knee_angle, 1),
        }

    def reset(self):
        """Reset bài tập về trạng thái ban đầu."""
        self.rep_count = 0
        self.phase = ExercisePhase.IDLE.value
        self._min_angle_in_rep = 180

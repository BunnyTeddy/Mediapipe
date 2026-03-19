"""
geometry.py - Các hàm toán học tính góc giữa 3 điểm
=====================================================
Cung cấp các utility để tính góc khớp xương từ tọa độ
landmark của MediaPipe Pose.

Tác giả: Hoàng Chí Bằng
"""

import numpy as np


def calculate_angle(point_a, point_b, point_c):
    """
    Tính góc tại điểm B (đỉnh) trong tam giác ABC.

    Sử dụng công thức:
        angle = arccos( (BA · BC) / (|BA| × |BC|) )

    Args:
        point_a: tuple/list (x, y) hoặc (x, y, z) - Điểm A
        point_b: tuple/list (x, y) hoặc (x, y, z) - Điểm B (đỉnh góc)
        point_c: tuple/list (x, y) hoặc (x, y, z) - Điểm C

    Returns:
        float: Góc tại B tính bằng độ (0-180)
    """
    a = np.array(point_a[:2])  # Chỉ lấy x, y
    b = np.array(point_b[:2])
    c = np.array(point_c[:2])

    # Vector BA và BC
    ba = a - b
    bc = c - b

    # Tính cosine của góc
    cosine_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-6)

    # Clamp để tránh lỗi domain cho arccos
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)

    # Chuyển từ radian sang độ
    angle = np.degrees(np.arccos(cosine_angle))

    return angle


def get_landmark_coords(landmarks, index):
    """
    Trích xuất tọa độ (x, y, z) từ landmark MediaPipe.

    Args:
        landmarks: Danh sách landmarks từ MediaPipe
        index: Chỉ số landmark (0-32)

    Returns:
        tuple: (x, y, z) tọa độ chuẩn hóa
    """
    lm = landmarks[index]
    return (lm.x, lm.y, lm.z)


def get_landmark_visibility(landmarks, index):
    """
    Kiểm tra độ tin cậy (visibility) của một landmark.

    Args:
        landmarks: Danh sách landmarks từ MediaPipe
        index: Chỉ số landmark

    Returns:
        float: Giá trị visibility (0.0 - 1.0)
    """
    return landmarks[index].visibility


def calculate_distance(point_a, point_b):
    """
    Tính khoảng cách Euclidean giữa 2 điểm.

    Args:
        point_a: tuple (x, y)
        point_b: tuple (x, y)

    Returns:
        float: Khoảng cách
    """
    a = np.array(point_a[:2])
    b = np.array(point_b[:2])
    return np.linalg.norm(a - b)


# ============================================================
# CHỈ SỐ LANDMARK MEDIAPIPE POSE (33 điểm)
# ============================================================
LANDMARKS = {
    'NOSE': 0,
    'LEFT_EYE_INNER': 1,
    'LEFT_EYE': 2,
    'LEFT_EYE_OUTER': 3,
    'RIGHT_EYE_INNER': 4,
    'RIGHT_EYE': 5,
    'RIGHT_EYE_OUTER': 6,
    'LEFT_EAR': 7,
    'RIGHT_EAR': 8,
    'MOUTH_LEFT': 9,
    'MOUTH_RIGHT': 10,
    'LEFT_SHOULDER': 11,
    'RIGHT_SHOULDER': 12,
    'LEFT_ELBOW': 13,
    'RIGHT_ELBOW': 14,
    'LEFT_WRIST': 15,
    'RIGHT_WRIST': 16,
    'LEFT_PINKY': 17,
    'RIGHT_PINKY': 18,
    'LEFT_INDEX': 19,
    'RIGHT_INDEX': 20,
    'LEFT_THUMB': 21,
    'RIGHT_THUMB': 22,
    'LEFT_HIP': 23,
    'RIGHT_HIP': 24,
    'LEFT_KNEE': 25,
    'RIGHT_KNEE': 26,
    'LEFT_ANKLE': 27,
    'RIGHT_ANKLE': 28,
    'LEFT_HEEL': 29,
    'RIGHT_HEEL': 30,
    'LEFT_FOOT_INDEX': 31,
    'RIGHT_FOOT_INDEX': 32,
}

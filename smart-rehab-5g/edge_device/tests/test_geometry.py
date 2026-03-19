"""
test_geometry.py - Unit Tests cho module Geometry
===================================================
Kiểm tra tính chính xác của các hàm toán học
tính góc và khoảng cách.

Chạy: python -m pytest tests/test_geometry.py -v
Hoặc: python tests/test_geometry.py
"""

import sys
import os
import math

# Thêm đường dẫn để import module
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from utils.geometry import calculate_angle, calculate_distance, LANDMARKS


def test_right_angle():
    """Góc vuông 90° giữa 3 điểm tạo thành chữ L."""
    a = (0, 0)
    b = (1, 0)  # Đỉnh góc
    c = (1, 1)
    angle = calculate_angle(a, b, c)
    assert abs(angle - 90.0) < 1.0, f"Expected ~90°, got {angle}°"
    print(f"  ✅ Góc vuông: {angle:.1f}° (expected ~90°)")


def test_straight_angle():
    """Góc thẳng 180° khi 3 điểm thẳng hàng."""
    a = (0, 0)
    b = (1, 0)  # Đỉnh góc
    c = (2, 0)
    angle = calculate_angle(a, b, c)
    assert abs(angle - 180.0) < 1.0, f"Expected ~180°, got {angle}°"
    print(f"  ✅ Góc thẳng: {angle:.1f}° (expected ~180°)")


def test_acute_angle():
    """Góc nhọn ~45°."""
    # BA = (-1, 0). Để góc(BA,BC) = 45°, BC hướng (-cos45, sin45)
    a = (0, 0)
    b = (1, 0)  # Đỉnh góc
    c = (1 - math.cos(math.radians(45)), math.sin(math.radians(45)))
    angle = calculate_angle(a, b, c)
    expected = 45.0
    assert abs(angle - expected) < 2.0, f"Expected ~{expected}°, got {angle}°"
    print(f"  ✅ Góc nhọn: {angle:.1f}° (expected ~{expected}°)")


def test_obtuse_angle():
    """Góc tù ~135°."""
    a = (0, 1)
    b = (1, 0)  # Đỉnh góc
    c = (2, 0)
    angle = calculate_angle(a, b, c)
    assert 120.0 < angle < 150.0, f"Expected obtuse angle, got {angle}°"
    print(f"  ✅ Góc tù: {angle:.1f}° (expected 120-150°)")


def test_zero_angle():
    """Góc 0° khi 2 cạnh trùng nhau."""
    a = (2, 0)
    b = (0, 0)  # Đỉnh góc
    c = (2, 0)  # Trùng với A
    angle = calculate_angle(a, b, c)
    assert abs(angle) < 1.0, f"Expected ~0°, got {angle}°"
    print(f"  ✅ Góc 0: {angle:.1f}° (expected ~0°)")


def test_with_3d_coords():
    """Hàm vẫn hoạt động khi truyền tọa độ 3D (chỉ dùng x, y)."""
    a = (0, 0, 0.5)
    b = (1, 0, 0.3)
    c = (1, 1, 0.7)
    angle = calculate_angle(a, b, c)
    assert abs(angle - 90.0) < 1.0, f"Expected ~90° with 3D coords, got {angle}°"
    print(f"  ✅ 3D coords: {angle:.1f}° (expected ~90°)")


def test_bicep_curl_angles():
    """Test góc mô phỏng bài Bicep Curl."""
    # Tay duỗi thẳng: vai(0,0) → khuỷu(1,0) → cổ tay(2,0)
    shoulder = (0.5, 0.3)
    elbow = (0.5, 0.6)
    wrist = (0.5, 0.9)
    angle_straight = calculate_angle(shoulder, elbow, wrist)
    assert angle_straight > 150, f"Tay duỗi phải > 150°, got {angle_straight}°"
    print(f"  ✅ Bicep Curl (duỗi): {angle_straight:.1f}° (expected >150°)")

    # Tay gập: vai(0,0) → khuỷu(0,1) → cổ tay(0.8, 0.2)
    wrist_bent = (0.8, 0.35)
    angle_bent = calculate_angle(shoulder, elbow, wrist_bent)
    assert angle_bent < 90, f"Tay gập phải < 90°, got {angle_bent}°"
    print(f"  ✅ Bicep Curl (gập): {angle_bent:.1f}° (expected <90°)")


def test_squat_angles():
    """Test góc mô phỏng bài Squat."""
    # Đứng thẳng: hip → knee → ankle thẳng hàng
    hip = (0.5, 0.4)
    knee = (0.5, 0.6)
    ankle = (0.5, 0.8)
    angle_standing = calculate_angle(hip, knee, ankle)
    assert angle_standing > 150, f"Đứng thẳng phải > 150°, got {angle_standing}°"
    print(f"  ✅ Squat (đứng): {angle_standing:.1f}° (expected >150°)")

    # Ngồi xổm: hip hạ xuống
    hip_low = (0.4, 0.55)
    knee_bent = (0.5, 0.6)
    angle_squat = calculate_angle(hip_low, knee_bent, ankle)
    assert angle_squat < 120, f"Ngồi xổm phải < 120°, got {angle_squat}°"
    print(f"  ✅ Squat (ngồi): {angle_squat:.1f}° (expected <120°)")


def test_distance():
    """Test khoảng cách Euclidean."""
    d = calculate_distance((0, 0), (3, 4))
    assert abs(d - 5.0) < 0.01, f"Expected 5.0, got {d}"
    print(f"  ✅ Distance (3,4): {d:.1f} (expected 5.0)")

    d2 = calculate_distance((1, 1), (1, 1))
    assert abs(d2) < 0.01, f"Expected 0.0, got {d2}"
    print(f"  ✅ Distance (same point): {d2:.1f} (expected 0.0)")


def test_landmarks_dict():
    """Kiểm tra bảng LANDMARKS đủ 33 điểm."""
    assert len(LANDMARKS) == 33, f"Expected 33 landmarks, got {len(LANDMARKS)}"
    assert LANDMARKS['NOSE'] == 0
    assert LANDMARKS['LEFT_SHOULDER'] == 11
    assert LANDMARKS['LEFT_ELBOW'] == 13
    assert LANDMARKS['LEFT_WRIST'] == 15
    assert LANDMARKS['LEFT_HIP'] == 23
    assert LANDMARKS['LEFT_KNEE'] == 25
    assert LANDMARKS['LEFT_ANKLE'] == 27
    assert LANDMARKS['RIGHT_FOOT_INDEX'] == 32
    print(f"  ✅ LANDMARKS: {len(LANDMARKS)} điểm (expected 33)")


# ============================================================
# CHẠY TESTS
# ============================================================
if __name__ == "__main__":
    tests = [
        ("1. Góc vuông (90°)", test_right_angle),
        ("2. Góc thẳng (180°)", test_straight_angle),
        ("3. Góc nhọn (~45°)", test_acute_angle),
        ("4. Góc tù (~135°)", test_obtuse_angle),
        ("5. Góc 0°", test_zero_angle),
        ("6. Tọa độ 3D", test_with_3d_coords),
        ("7. Bicep Curl angles", test_bicep_curl_angles),
        ("8. Squat angles", test_squat_angles),
        ("9. Distance", test_distance),
        ("10. LANDMARKS dict", test_landmarks_dict),
    ]

    print("\n" + "=" * 55)
    print("  🧪 UNIT TESTS: geometry.py")
    print("=" * 55)

    passed = 0
    failed = 0

    for name, test_fn in tests:
        try:
            print(f"\n📋 {name}")
            test_fn()
            passed += 1
        except AssertionError as e:
            print(f"  ❌ FAIL: {e}")
            failed += 1
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            failed += 1

    print("\n" + "=" * 55)
    print(f"  KẾT QUẢ: {passed} passed, {failed} failed / {len(tests)} tests")
    print("=" * 55 + "\n")

    if failed > 0:
        sys.exit(1)

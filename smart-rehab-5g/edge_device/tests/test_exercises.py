"""
test_exercises.py - Unit Tests cho Bicep Curl & Squat
======================================================
Test state machine, phát hiện lỗi, và reset logic.

Sử dụng Mock Landmarks để mô phỏng MediaPipe output.

Chạy: cd edge_device && source venv/bin/activate
      python tests/test_exercises.py
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from exercises.bicep_curl import BicepCurlExercise
from exercises.squat import SquatExercise
from exercises.base_exercise import BaseExercise, ExercisePhase


class MockLandmark:
    """Mock một landmark MediaPipe."""
    def __init__(self, x, y, z=0.0, visibility=0.9):
        self.x = x
        self.y = y
        self.z = z
        self.visibility = visibility


def create_landmarks(overrides=None):
    """
    Tạo danh sách 33 mock landmarks ở vị trí đứng thẳng mặc định.
    
    Args:
        overrides: dict {index: (x, y, z, visibility)} để ghi đè giá trị
    """
    # Vị trí mặc định: người đứng thẳng, quay mặt về camera
    defaults = {
        0: (0.5, 0.1, 0.0, 0.9),    # NOSE
        11: (0.4, 0.3, 0.0, 0.9),   # LEFT_SHOULDER
        12: (0.6, 0.3, 0.0, 0.9),   # RIGHT_SHOULDER
        13: (0.35, 0.5, 0.0, 0.9),  # LEFT_ELBOW
        14: (0.65, 0.5, 0.0, 0.9),  # RIGHT_ELBOW
        15: (0.35, 0.7, 0.0, 0.9),  # LEFT_WRIST
        16: (0.65, 0.7, 0.0, 0.9),  # RIGHT_WRIST
        23: (0.45, 0.55, 0.0, 0.9), # LEFT_HIP
        24: (0.55, 0.55, 0.0, 0.9), # RIGHT_HIP
        25: (0.45, 0.75, 0.0, 0.9), # LEFT_KNEE
        26: (0.55, 0.75, 0.0, 0.9), # RIGHT_KNEE
        27: (0.45, 0.95, 0.0, 0.9), # LEFT_ANKLE
        28: (0.55, 0.95, 0.0, 0.9), # RIGHT_ANKLE
        31: (0.43, 0.98, 0.0, 0.9), # LEFT_FOOT_INDEX
        32: (0.57, 0.98, 0.0, 0.9), # RIGHT_FOOT_INDEX
    }
    
    if overrides:
        defaults.update(overrides)
    
    landmarks = []
    for i in range(33):
        if i in defaults:
            x, y, z, vis = defaults[i]
            landmarks.append(MockLandmark(x, y, z, vis))
        else:
            landmarks.append(MockLandmark(0.5, 0.5, 0.0, 0.5))
    
    return landmarks


# ============================================================
# BICEP CURL TESTS
# ============================================================

def test_bicep_curl_init():
    """Test khởi tạo Bicep Curl."""
    ex = BicepCurlExercise()
    assert ex.name == "Bicep Curl"
    assert ex.rep_count == 0
    assert ex.phase == "IDLE"
    print("  ✅ Init OK")


def test_bicep_curl_inherits_base():
    """Test kế thừa từ BaseExercise."""
    ex = BicepCurlExercise()
    assert isinstance(ex, BaseExercise)
    print("  ✅ Kế thừa BaseExercise OK")


def test_bicep_curl_process_returns_dict():
    """Test process trả về dict đúng format."""
    ex = BicepCurlExercise()
    landmarks = create_landmarks()
    result = ex.process(landmarks)
    
    required_keys = ["angle", "reps", "phase", "is_error", "error_message", "new_rep", "side"]
    for key in required_keys:
        assert key in result, f"Missing key: {key}"
    
    assert isinstance(result["angle"], (int, float))
    assert isinstance(result["reps"], int)
    assert isinstance(result["is_error"], bool)
    print(f"  ✅ Process format OK (angle={result['angle']:.1f}°, side={result['side']})")


def test_bicep_curl_auto_detect_side():
    """Test tự động phát hiện bên tập."""
    ex = BicepCurlExercise()
    
    # Left wrist visibility cao hơn
    landmarks = create_landmarks({
        15: (0.35, 0.7, 0.0, 0.95),  # LEFT_WRIST high vis
        16: (0.65, 0.7, 0.0, 0.3),   # RIGHT_WRIST low vis
    })
    result = ex.process(landmarks)
    assert result["side"] == "left", f"Expected left, got {result['side']}"
    print("  ✅ Auto-detect left OK")
    
    # Right wrist visibility cao hơn
    ex2 = BicepCurlExercise()
    landmarks2 = create_landmarks({
        15: (0.35, 0.7, 0.0, 0.3),   # LEFT_WRIST low vis
        16: (0.65, 0.7, 0.0, 0.95),  # RIGHT_WRIST high vis
    })
    result2 = ex2.process(landmarks2)
    assert result2["side"] == "right", f"Expected right, got {result2['side']}"
    print("  ✅ Auto-detect right OK")


def test_bicep_curl_reset():
    """Test reset bài tập."""
    ex = BicepCurlExercise()
    ex.rep_count = 5
    ex.phase = "DOWN"
    ex.reset()
    assert ex.rep_count == 0
    assert ex.phase == "IDLE"
    assert ex._active_side is None
    print("  ✅ Reset OK")


# ============================================================
# SQUAT TESTS
# ============================================================

def test_squat_init():
    """Test khởi tạo Squat."""
    ex = SquatExercise()
    assert ex.name == "Squat"
    assert ex.rep_count == 0
    assert ex.phase == "IDLE"
    print("  ✅ Init OK")


def test_squat_inherits_base():
    """Test kế thừa từ BaseExercise."""
    ex = SquatExercise()
    assert isinstance(ex, BaseExercise)
    print("  ✅ Kế thừa BaseExercise OK")


def test_squat_process_returns_dict():
    """Test process trả về dict đúng format."""
    ex = SquatExercise()
    landmarks = create_landmarks()
    result = ex.process(landmarks)
    
    required_keys = ["angle", "reps", "phase", "is_error", "error_message", 
                     "new_rep", "left_knee_angle", "right_knee_angle"]
    for key in required_keys:
        assert key in result, f"Missing key: {key}"
    
    print(f"  ✅ Process format OK (L={result['left_knee_angle']}°, R={result['right_knee_angle']}°)")


def test_squat_bilateral_tracking():
    """Test theo dõi 2 chân."""
    ex = SquatExercise()
    landmarks = create_landmarks()
    result = ex.process(landmarks)
    
    assert "left_knee_angle" in result
    assert "right_knee_angle" in result
    # Với tư thế đứng thẳng đối xứng, 2 bên phải gần bằng nhau
    diff = abs(result["left_knee_angle"] - result["right_knee_angle"])
    assert diff < 30, f"Quá chênh lệch khi đứng thẳng: {diff}°"
    print(f"  ✅ Bilateral tracking OK (diff={diff:.1f}°)")


def test_squat_reset():
    """Test reset bài tập."""
    ex = SquatExercise()
    ex.rep_count = 10
    ex.phase = "DOWN"
    ex.reset()
    assert ex.rep_count == 0
    assert ex.phase == "IDLE"
    print("  ✅ Reset OK")


# ============================================================
# CHẠY TESTS
# ============================================================
if __name__ == "__main__":
    tests = [
        ("=== BICEP CURL ===", None),
        ("1. Init", test_bicep_curl_init),
        ("2. Kế thừa BaseExercise", test_bicep_curl_inherits_base),
        ("3. Process format", test_bicep_curl_process_returns_dict),
        ("4. Auto-detect side", test_bicep_curl_auto_detect_side),
        ("5. Reset", test_bicep_curl_reset),
        ("=== SQUAT ===", None),
        ("6. Init", test_squat_init),
        ("7. Kế thừa BaseExercise", test_squat_inherits_base),
        ("8. Process format", test_squat_process_returns_dict),
        ("9. Bilateral tracking", test_squat_bilateral_tracking),
        ("10. Reset", test_squat_reset),
    ]

    print("\n" + "=" * 55)
    print("  🧪 UNIT TESTS: exercises (Bicep Curl & Squat)")
    print("=" * 55)

    passed = 0
    failed = 0

    for name, test_fn in tests:
        if test_fn is None:
            print(f"\n{name}")
            continue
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
    print(f"  KẾT QUẢ: {passed} passed, {failed} failed / {passed + failed} tests")
    print("=" * 55 + "\n")

    if failed > 0:
        sys.exit(1)

"""
measure_latency.py - Script đo độ trễ Firebase qua 5G
=======================================================
Đo latency từ Edge Device → Firebase → ghi vào CSV.
Dùng cho phần thực nghiệm báo cáo đồ án.

Cách dùng:
    cd edge_device
    source venv/bin/activate
    python tools/measure_latency.py --count 100

Tác giả: Hoàng Chí Bằng
"""

import time
import json
import csv
import argparse
import statistics
from datetime import datetime

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from firebase_config import FirebaseManager


def measure_single_push(manager, session_id, index):
    """
    Đo thời gian push 1 message lên Firebase.

    Returns:
        float: Latency tính bằng ms
    """
    data = {
        "session_id": session_id,
        "timestamp": int(time.time() * 1000),
        "exercise": "latency_test",
        "angle": 90.0 + index,
        "reps": index,
        "is_error": False,
        "error_message": "",
        "phase": "TEST",
        "test_index": index,
    }

    start = time.time()
    manager.push_exercise_data(data)
    end = time.time()

    return (end - start) * 1000  # ms


def run_latency_test(count=100, interval_ms=100, output_csv="latency_results.csv"):
    """
    Chạy bài test đo latency.

    Args:
        count: Số lần đo
        interval_ms: Khoảng cách giữa 2 lần đo (ms)
        output_csv: File CSV lưu kết quả
    """
    print("\n" + "=" * 60)
    print("  📡 SMART REHAB 5G - ĐO ĐỘ TRỄ FIREBASE (LATENCY TEST)")
    print("=" * 60)
    print(f"  Số lần đo:      {count}")
    print(f"  Interval:        {interval_ms} ms")
    print(f"  Output:          {output_csv}")
    print("=" * 60)

    # Khởi tạo Firebase
    print("\n[1/3] Kết nối Firebase...")
    manager = FirebaseManager()
    manager.initialize()

    session_id = f"latency_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    print(f"[2/3] Session: {session_id}")

    # Chạy test
    print(f"[3/3] Bắt đầu đo {count} lần...\n")
    results = []
    errors = 0

    for i in range(count):
        try:
            latency = measure_single_push(manager, session_id, i)
            results.append({
                "index": i,
                "latency_ms": round(latency, 2),
                "timestamp": datetime.now().isoformat(),
                "status": "OK",
            })

            # In progress
            bar_len = 30
            filled = int(bar_len * (i + 1) / count)
            bar = "█" * filled + "░" * (bar_len - filled)
            print(f"\r  [{bar}] {i + 1}/{count}  |  {latency:.1f} ms", end="", flush=True)

        except Exception as e:
            results.append({
                "index": i,
                "latency_ms": -1,
                "timestamp": datetime.now().isoformat(),
                "status": f"ERROR: {e}",
            })
            errors += 1

        # Wait interval
        time.sleep(interval_ms / 1000)

    print("\n")

    # Tính thống kê
    valid_latencies = [r["latency_ms"] for r in results if r["latency_ms"] > 0]

    if valid_latencies:
        avg = statistics.mean(valid_latencies)
        median = statistics.median(valid_latencies)
        min_val = min(valid_latencies)
        max_val = max(valid_latencies)
        stdev = statistics.stdev(valid_latencies) if len(valid_latencies) > 1 else 0
        p95 = sorted(valid_latencies)[int(len(valid_latencies) * 0.95)]
        p99 = sorted(valid_latencies)[int(len(valid_latencies) * 0.99)]

        # Đếm số lượng < 100ms (URLLC target)
        under_100 = sum(1 for l in valid_latencies if l < 100)
        under_100_pct = under_100 / len(valid_latencies) * 100

        print("=" * 60)
        print("  📊 KẾT QUẢ ĐO LATENCY")
        print("=" * 60)
        print(f"  Tổng số đo:         {count}")
        print(f"  Thành công:          {len(valid_latencies)}")
        print(f"  Lỗi:                {errors}")
        print(f"  ─────────────────────────────")
        print(f"  Trung bình (Avg):    {avg:.2f} ms")
        print(f"  Trung vị (Median):   {median:.2f} ms")
        print(f"  Thấp nhất (Min):     {min_val:.2f} ms")
        print(f"  Cao nhất (Max):      {max_val:.2f} ms")
        print(f"  Độ lệch chuẩn (SD): {stdev:.2f} ms")
        print(f"  P95:                 {p95:.2f} ms")
        print(f"  P99:                 {p99:.2f} ms")
        print(f"  ─────────────────────────────")
        print(f"  < 100ms (URLLC):     {under_100}/{len(valid_latencies)} ({under_100_pct:.1f}%)")
        print("=" * 60)
    else:
        print("  ❌ Không có dữ liệu hợp lệ!")

    # Ghi CSV
    csv_path = os.path.join(os.path.dirname(__file__), '..', output_csv)
    with open(csv_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=["index", "latency_ms", "timestamp", "status"])
        writer.writeheader()
        writer.writerows(results)
    print(f"\n  📁 Đã lưu kết quả vào: {csv_path}")

    # Dọn dẹp
    manager.shutdown()
    print("  ✅ Hoàn tất!\n")

    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Đo độ trễ Firebase qua 5G")
    parser.add_argument("--count", type=int, default=100, help="Số lần đo (default: 100)")
    parser.add_argument("--interval", type=int, default=100, help="Interval giữa 2 lần đo, ms (default: 100)")
    parser.add_argument("--output", type=str, default="latency_results.csv", help="File CSV output")
    args = parser.parse_args()

    run_latency_test(count=args.count, interval_ms=args.interval, output_csv=args.output)

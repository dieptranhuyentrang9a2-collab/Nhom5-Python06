"""Chạy toàn bộ kiểm thử và in tổng kết.  Dùng:  python tests/run_all.py"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
FILES = ["test_vy.py", "test_auth.py", "test_features.py"]
SCRIPTS = ["test_leader.py", "test_integration.py"]      # viết dạng script (in PASS/FAIL)

failed = []
for name in FILES + SCRIPTS:
    result = subprocess.run([sys.executable, os.path.join(ROOT, name)],
                            cwd=ROOT, capture_output=True, text=True)
    tail = (result.stdout + result.stderr).strip().splitlines()[-3:]
    status = "ĐẠT " if result.returncode == 0 else "LỖI "
    print(f"[{status}] {name}")
    if result.returncode != 0:
        failed.append(name)
        print("\n".join(tail))

print("\nTất cả kiểm thử đều đạt." if not failed else f"\nCó lỗi ở: {failed}")
sys.exit(1 if failed else 0)

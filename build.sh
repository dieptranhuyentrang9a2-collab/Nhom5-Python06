#!/usr/bin/env bash
# Đóng gói ứng dụng (macOS / Linux): dist/QuanLyCongViec
set -e
python3 -m pip install -r requirements.txt
python3 -m PyInstaller --noconfirm --onefile --windowed --name QuanLyCongViec --hidden-import babel.numbers main.py
mkdir -p dist/data && cp -r data/. dist/data/
echo "Xong! File chạy: dist/QuanLyCongViec (thư mục dist/data chứa dữ liệu mẫu)"

# Hướng dẫn cài đặt và sử dụng

Ứng dụng **Quản lý công việc Kanban – Nhóm 5** (Python + Tkinter, lưu dữ liệu bằng JSON).

## 1. Yêu cầu
- Python **3.9 trở lên** (trên Windows nhớ tick *Add Python to PATH* và giữ mục *tcl/tk and IDLE*).
- Kiểm tra: `python --version` và `python -m tkinter` (hiện cửa sổ nhỏ là Tkinter hoạt động). Ubuntu/Debian nếu thiếu: `sudo apt install python3-tk`.
- Thư viện ngoài: `pip install -r requirements.txt` (`tkcalendar` để chọn hạn chót bằng lịch – thiếu thì form dùng ô nhập ngày `YYYY-MM-DD`; `pyinstaller` chỉ cần khi đóng gói).

## 2. Chạy từ mã nguồn
```
python main.py
```
- Tài khoản: **admin / admin123**; mẫu `trang`, `linh`, `hang`, `thuyvy` / `123456`. Có thể tự đăng ký tài khoản mới ở màn hình đăng nhập.
- Dữ liệu trong `data/`, bản sao lưu tự động trong `data/backups/`.
- Xóa `tasks.json` và `projects.json` (hoặc chạy `python main.py --reset-data`) thì ứng dụng nạp lại dữ liệu mẫu.

## 3. Phân quyền
| Chức năng | Admin | User |
|---|:-:|:-:|
| Thêm/sửa công việc, chuyển cột, bình luận, tìm kiếm, lọc, sắp xếp, thống kê, xuất báo cáo, đổi mật khẩu | ✔ | ✔ |
| Xóa công việc | mọi việc | chỉ việc do mình tạo |
| Tạo/sửa/xóa dự án, chọn thành viên dự án | ✔ | chỉ xem |
| Quản lý tài khoản (đổi vai trò, khóa/mở khóa, xóa) | ✔ | ✘ |
| Cập nhật từ API, tạo dữ liệu mẫu, sao lưu, khôi phục, xem nhật ký | ✔ | ✘ |

## 4. Các chức năng trong giao diện
- Menu **Tệp**: Xuất báo cáo (CSV/JSON/TXT), Sao lưu dữ liệu, Khôi phục từ bản sao lưu, Xem nhật ký thay đổi, Thoát.
- Menu **Dự án**: Tạo dự án, Danh sách dự án (sửa: tên, mô tả, chọn thành viên; xóa), Tổng quan (biểu đồ), Bảng Kanban.
- Menu **Tài khoản**: Đổi mật khẩu, Quản lý tài khoản, Đăng xuất.
- Nút **Tiện ích**: Cập nhật dữ liệu từ API (có cache khi mất mạng), Tạo dữ liệu mẫu.
- Thẻ công việc: Sửa, Xóa, **Bình luận (n)**, nút ◀ ▶ hoặc kéo-thả để đổi cột.
- Danh sách dạng bảng: tìm kiếm, lọc theo dự án / người / trạng thái / ưu tiên / nhãn, sắp xếp, nút Bình luận.
- Tổng quan: 4 thẻ thống kê (bấm để xem danh sách), biểu đồ theo trạng thái, ưu tiên, tỉ lệ hoàn thành và theo từng người.

## 5. Công cụ dòng lệnh (`tienich.py`)
| Lệnh | Tác dụng |
|---|---|
| `python tienich.py --info` | Thông tin Python, hệ điều hành, thư mục dữ liệu |
| `python tienich.py --sample 30` | Sao lưu, xóa dữ liệu cũ, sinh dữ liệu mẫu |
| `python tienich.py --fetch 10` | Lấy việc từ API (mất mạng thì dùng `data/api_cache.json`) |
| `python tienich.py --export all` | Xuất `tasks.csv`, `tasks.json`, `summary.txt` vào `exports/` |

## 6. Chạy kiểm thử
```
python run_all.py                 # chạy tất cả, in tổng kết
python -m unittest discover       # 61 ca unittest
```
Bảng tình huống: `tests/test_cases.md`.

## 7. Đóng gói thành file chạy
- **Windows:** nhấp đúp `build.bat` → `dist\QuanLyCongViec.exe` và `dist\data\`.
- **macOS/Linux:** `./build.sh`.
- Đóng gói trên hệ điều hành nào chỉ chạy trên hệ điều hành đó. Giữ thư mục `data` **cạnh** file chạy (nếu thiếu, ứng dụng tự tạo dữ liệu mẫu).
- Báo thiếu module `babel`: `pip install babel`. Phần mềm diệt virus đôi khi báo nhầm file PyInstaller.

## 8. Xử lý sự cố
| Lỗi | Cách xử lý |
|---|---|
| `No module named tkinter` | Cài lại Python có Tcl/Tk (hoặc `sudo apt install python3-tk`) |
| `ModuleNotFoundError` | Chạy lệnh trong thư mục chứa `main.py` |
| Quên mật khẩu admin | Xóa `data/users.json` rồi mở lại app: `admin / admin123` được tạo lại |
| File dữ liệu hỏng/rỗng | Tự khôi phục từ `data/backups/*.bak` (hoặc Tệp > Khôi phục từ bản sao lưu) |
| Tài khoản bị khóa | Admin mở Tài khoản > Quản lý tài khoản > Khóa / Mở khóa |
| `--fetch` báo nguồn `cache` | Không có Internet; đang dùng `data/api_cache.json` |

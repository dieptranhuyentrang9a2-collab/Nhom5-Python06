# Quản lý công việc Kanban – Nhóm 5 (Python06)

Ứng dụng quản lý công việc theo bảng Kanban viết bằng **Python + Tkinter**, lưu dữ liệu bằng **JSON** (không dùng cơ sở dữ liệu).

## Chạy nhanh
```
pip install -r requirements.txt
python main.py
```
Tài khoản demo: **admin / admin123** (quản trị viên); `trang`, `linh`, `hang`, `thuyvy` / `123456` (người dùng thường).
Lần chạy đầu tiên (hoặc khi xóa file dữ liệu) ứng dụng tự nạp dữ liệu mẫu. `python main.py --reset-data` nạp lại dữ liệu mẫu, `python main.py --info` xem thông tin môi trường.

Hướng dẫn đầy đủ: [HUONG_DAN_CAI_DAT.md](HUONG_DAN_CAI_DAT.md).

## Các file chính
| File | Vai trò |
|---|---|
| `main.py` | Khởi động + toàn bộ giao diện Tkinter (đăng nhập, bảng Kanban, form, bình luận, thống kê, quản lý tài khoản, nhật ký) |
| `config.py` | Đường dẫn, tên file, cấu hình API, bảng phân quyền `PERMISSIONS` |
| `base_entity.py`, `task.py`, `project.py`, `user.py` | Lớp dữ liệu (`BaseEntity` trừu tượng; Task có kiểm tra bằng setter) |
| `task_manager.py`, `project_manager.py`, `auth_manager.py` | Lớp nghiệp vụ: CRUD, tìm kiếm/lọc/sắp xếp, thống kê, đăng nhập, phân quyền |
| `json_storage.py` | Đọc/ghi JSON an toàn, tự sao lưu, tự khôi phục khi file hỏng |
| `validator.py` | Regex kiểm tra tên đăng nhập, email, mã việc, ngày |
| `api_service.py`, `sample_data_generator.py`, `report_exporter.py`, `activity_log.py`, `env_info.py` | API + cache, dữ liệu mẫu (random), xuất báo cáo, nhật ký, tiện ích `sys` |
| `tienich.py` | Công cụ dòng lệnh (`--info`, `--sample`, `--fetch`, `--export`) |
| `test_*.py`, `run_all.py`, `tests/test_cases.md` | Kiểm thử và bảng tình huống |
| `data/` | Dữ liệu JSON mẫu (`users`, `projects`, `tasks`, `logs`, `api_cache`) |
| `build.bat`, `build.sh`, `requirements.txt` | Đóng gói PyInstaller và danh sách thư viện |
| `docs/` | Báo cáo, bảng phân công, hướng dẫn cập nhật báo cáo |

Luồng chạy: giao diện (`main.py`) → manager (kiểm tra bằng `Task`/`Validator`) → `JsonStorage` → file JSON.

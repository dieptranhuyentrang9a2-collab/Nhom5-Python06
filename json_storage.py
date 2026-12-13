import json
import os
import shutil


class JsonStorage:
    """Đọc / ghi / sao lưu / khôi phục file JSON.

    - load(): không bao giờ làm app sập. File hỏng hoặc rỗng -> tự khôi phục từ bản sao lưu.
    - save(): sao lưu bản đang tốt, ghi vào file tạm rồi os.replace nên file gốc không bị hỏng
      nếu chương trình lỗi giữa chừng.
    """

    def __init__(self, path, backup_dir="backups"):
        self._path = str(path)
        self._backup_dir = str(backup_dir)

        folder = os.path.dirname(self._path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        os.makedirs(self._backup_dir, exist_ok=True)

    # ---------- hàm nội bộ ----------

    def _backup_path(self):
        return os.path.join(self._backup_dir, os.path.basename(self._path) + ".bak")

    @staticmethod
    def _read(path):
        """Đọc một file JSON; lỗi gốc được ném lên cho nơi gọi xử lý."""
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)

    def _write(self, data):
        """Ghi file tạm rồi thay file thật. Trả về True nếu thành công."""
        temp_path = self._path + ".tmp"
        try:
            with open(temp_path, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=4)
            os.replace(temp_path, self._path)
            return True
        except (OSError, TypeError, ValueError) as error:
            print("Lỗi khi lưu dữ liệu:", error)
            return False
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    # ---------- giao diện công khai ----------

    def load(self):
        """Đọc dữ liệu. Không có file -> []. File hỏng/rỗng -> khôi phục từ backup."""
        try:
            return self._read(self._path)

        except FileNotFoundError:
            return []

        except json.JSONDecodeError:
            print("File JSON hỏng hoặc rỗng, đang khôi phục từ bản sao lưu...")
            return self.restore()

        except OSError as error:
            print("Lỗi khi đọc dữ liệu:", error)
            return []

    def save(self, data):
        """Sao lưu bản hiện tại (nếu còn tốt) rồi ghi dữ liệu mới."""
        try:
            self._read(self._path)       # chỉ sao lưu khi file hiện tại còn đọc được,
            self.backup()                # để không ghi đè bản .bak tốt bằng file hỏng
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            pass

        return self._write(data)

    def backup(self):
        """Chép file hiện tại vào thư mục backup. Trả về True nếu thành công."""
        try:
            if not os.path.exists(self._path):
                return False
            os.makedirs(self._backup_dir, exist_ok=True)
            shutil.copy2(self._path, self._backup_path())
            return True
        except OSError as error:
            print("Lỗi khi sao lưu:", error)
            return False

    def restore(self):
        """Đọc bản sao lưu gần nhất và ghi lại thành file chính. Lỗi -> []."""
        try:
            data = self._read(self._backup_path())
        except FileNotFoundError:
            print("Không tìm thấy file sao lưu.")
            return []
        except (json.JSONDecodeError, OSError):
            print("File sao lưu không hợp lệ.")
            return []

        self._write(data)          # ghi lại để lần sau không phải khôi phục nữa
        return data

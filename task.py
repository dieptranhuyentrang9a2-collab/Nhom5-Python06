from datetime import date, datetime

from base_entity import BaseEntity
from validator import Validator

# Mã trạng thái / độ ưu tiên -> nhãn tiếng Việt hiển thị trên giao diện.
# Dùng dict để vừa kiểm tra hợp lệ (`in`) vừa lấy được nhãn (`.get`).
STATUSES = {
    "todo": "Cần làm",
    "doing": "Đang làm",
    "done": "Hoàn thành",
}
PRIORITIES = {
    "low": "Thấp",
    "medium": "Trung bình",
    "high": "Cao",
}

TITLE_MAX_LENGTH = 100


class Task(BaseEntity):
    """Công việc. Dữ liệu được kiểm tra ngay khi gán (property + setter)."""

    def __init__(self, id, project_id, title, description="", status="todo",
                 assignee="", due_date=None, priority="medium",
                 labels=None, comments=None, created_by=""):

        super().__init__(id)

        self.project_id = project_id
        self.title = title            # đi qua setter để kiểm tra
        self.description = description
        self.status = status          # đi qua setter
        self.assignee = assignee
        self.due_date = due_date      # đi qua setter
        self.priority = priority      # đi qua setter
        self.labels = [] if labels is None else labels
        self.comments = [] if comments is None else comments
        self.created_by = created_by  # người tạo, dùng cho phân quyền xóa

    # ---------- Các thuộc tính có kiểm tra (đóng gói) ----------

    @property
    def title(self):
        return self._title

    @title.setter
    def title(self, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Tiêu đề không được để trống.")
        value = value.strip()
        if len(value) > TITLE_MAX_LENGTH:
            raise ValueError(f"Tiêu đề tối đa {TITLE_MAX_LENGTH} ký tự.")
        self._title = value

    @property
    def status(self):
        return self._status

    @status.setter
    def status(self, value):
        if value not in STATUSES:
            raise ValueError(f"Trạng thái không hợp lệ: {value}")
        self._status = value

    @property
    def priority(self):
        return self._priority

    @priority.setter
    def priority(self, value):
        if value not in PRIORITIES:
            raise ValueError(f"Mức ưu tiên không hợp lệ: {value}")
        self._priority = value

    @property
    def due_date(self):
        return self._due_date

    @due_date.setter
    def due_date(self, value):
        # Rỗng / None = không đặt hạn
        if value in (None, ""):
            self._due_date = None
            return
        if not Validator.is_valid_date(value):
            raise ValueError(
                "Ngày không hợp lệ, cần dạng YYYY-MM-DD (ví dụ 2026-11-20)."
            )
        self._due_date = value

    # ---------- Phương thức ----------

    def to_dict(self):
        return {
            "id": self.id,
            "project_id": self.project_id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "assignee": self.assignee,
            "due_date": self.due_date,
            "priority": self.priority,
            "labels": self.labels,
            "comments": self.comments,
            "created_by": self.created_by,
        }

    def is_overdue(self):
        """Kiểm tra công việc quá hạn."""
        if not self.due_date or self.status == "done":
            return False

        try:
            due = datetime.strptime(self.due_date, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            return False

        return due < date.today()

    def move_to(self, status):
        """Thay đổi trạng thái công việc."""
        if status not in STATUSES:
            raise ValueError(f"Trạng thái không hợp lệ: {status}")

        self.status = status

    def add_comment(self, user, text):
        """Thêm bình luận vào công việc."""
        self.comments.append({
            "user": user,
            "text": text,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })

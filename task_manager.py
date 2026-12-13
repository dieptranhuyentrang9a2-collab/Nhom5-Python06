import copy

from task import Task, STATUSES, PRIORITIES

_UPDATABLE_FIELDS = {
    "project_id", "title", "description", "status", "assignee",
    "due_date", "priority", "labels", "comments", "created_by",
}


class TaskManager:
    """Lớp quản lý công việc: CRUD, tìm kiếm, lọc, sắp xếp, thống kê. Tự lưu qua JsonStorage."""

    def __init__(self, storage):
        self._storage = storage
        self._tasks = []

        for data in (storage.load() or []):
            try:
                self._tasks.append(Task.from_dict(data))
            except (ValueError, TypeError, KeyError):
                continue            # bỏ qua bản ghi hỏng, không làm app sập

    # ---------- nội bộ ----------

    def _save(self):
        self._storage.save([task.to_dict() for task in self._tasks])

    def _next_id(self):
        nums = []

        for task in self._tasks:
            task_id = str(task.id)

            if task_id.startswith("T") and task_id[1:].isdigit():
                nums.append(int(task_id[1:]))

        return f"T{max(nums, default=0) + 1:03d}"

    # ---------- CRUD ----------

    def add_task(self, project_id, title, **kwargs):
        """Thêm công việc mới; dữ liệu sai -> ValueError (do lớp Task kiểm tra)."""
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Tên công việc không được để trống.")

        task = Task(self._next_id(), project_id, title.strip(), **kwargs)

        self._tasks.append(task)
        self._save()

        return task

    def get_all(self):
        return list(self._tasks)

    def get_by_id(self, task_id):
        for task in self._tasks:
            if task.id == task_id:
                return task

        return None

    def update_task(self, task_id, **changes):
        """Cập nhật nhiều trường cùng lúc. Có lỗi ở trường nào -> không trường nào bị đổi."""
        task = self.get_by_id(task_id)

        if task is None:
            return False

        for key in changes:
            if key not in _UPDATABLE_FIELDS:
                raise ValueError(f"Thuộc tính không hợp lệ: {key}")

        if "title" in changes:
            if not isinstance(changes["title"], str) or not changes["title"].strip():
                raise ValueError("Tên công việc không được để trống.")

        if "status" in changes and changes["status"] not in STATUSES:
            raise ValueError("Trạng thái công việc không hợp lệ.")

        if "priority" in changes and changes["priority"] not in PRIORITIES:
            raise ValueError("Độ ưu tiên không hợp lệ.")

        old_values = {key: copy.deepcopy(getattr(task, key)) for key in changes}

        try:
            for key, value in changes.items():
                setattr(task, key, value)       # setter của Task kiểm tra từng trường
        except ValueError:
            for key, value in old_values.items():   # hoàn tác để dữ liệu không bị nửa vời
                setattr(task, key, value)
            raise

        self._save()
        return True

    def add_comment(self, task_id, user, text):
        """Thêm bình luận vào công việc và lưu. Nội dung rỗng -> ValueError."""
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Nội dung bình luận không được để trống.")

        task = self.get_by_id(task_id)

        if task is None:
            return False

        task.add_comment(user, text.strip())
        self._save()

        return True

    def reload(self):
        """Đọc lại dữ liệu từ file (dùng sau khi khôi phục từ bản sao lưu)."""
        self._tasks = []

        for data in (self._storage.load() or []):
            try:
                self._tasks.append(Task.from_dict(data))
            except (ValueError, TypeError, KeyError):
                continue

    def delete_task(self, task_id):
        task = self.get_by_id(task_id)

        if task is None:
            return False

        self._tasks.remove(task)
        self._save()

        return True

    def delete_by_project(self, project_id):
        """Xóa mọi công việc của một dự án. Trả về số công việc đã xóa."""
        before = len(self._tasks)
        self._tasks = [t for t in self._tasks if t.project_id != project_id]
        removed = before - len(self._tasks)

        if removed:
            self._save()

        return removed

    def unassign_user(self, username):
        """Đưa công việc của một tài khoản về 'chưa phân công'. Trả về số công việc đổi."""
        count = 0

        for task in self._tasks:
            if task.assignee == username:
                task.assignee = ""
                count += 1

        if count:
            self._save()

        return count

    # ---------- tìm kiếm / lọc / sắp xếp ----------

    def search(self, keyword):
        """Tìm theo từ khóa trong tiêu đề hoặc mô tả (không phân biệt hoa thường)."""
        if not isinstance(keyword, str):
            return []

        keyword = keyword.strip().casefold()

        if not keyword:
            return []

        return [
            task for task in self._tasks
            if keyword in task.title.casefold()
            or keyword in (task.description or "").casefold()
        ]

    def find(self, keyword="", assignee="", status="", priority="",
             label="", project_id=""):
        """Tìm + lọc theo nhiều tiêu chí cùng lúc. Tiêu chí bỏ trống thì bỏ qua.

        keyword khớp với tiêu đề, mô tả, người phụ trách hoặc mã công việc.
        """
        keyword = (keyword or "").strip().casefold()
        result = []

        for task in self._tasks:
            if keyword and not (
                keyword in task.title.casefold()
                or keyword in (task.description or "").casefold()
                or keyword in (task.assignee or "").casefold()
                or keyword in str(task.id).casefold()
            ):
                continue

            if assignee and (task.assignee or "").strip() != assignee:
                continue
            if status and task.status != status:
                continue
            if priority and task.priority != priority:
                continue
            if label and label not in task.labels:
                continue
            if project_id and task.project_id != project_id:
                continue

            result.append(task)

        return result

    def filter_by(self, **conditions):
        return [
            task for task in self._tasks
            if all(getattr(task, key, None) == value for key, value in conditions.items())
        ]

    _SORT_FIELDS = {
        "id", "title", "status", "assignee",
        "due_date", "priority", "project_id"
    }
    _SORT_RANK = {
        "priority": {"high": 0, "medium": 1, "low": 2},   # cao trước
        "status": {"todo": 0, "doing": 1, "done": 2},     # theo thứ tự cột
    }

    def sort_tasks(self, tasks, field, reverse=False):
        """Sắp xếp một danh sách công việc. Giá trị trống luôn nằm cuối."""
        if field not in self._SORT_FIELDS:
            raise ValueError(f"Không thể sắp xếp theo: {field}")

        rank = self._SORT_RANK.get(field)

        def key(task):
            value = getattr(task, field)
            return rank.get(value, 99) if rank else str(value).casefold()

        filled = [t for t in tasks if getattr(t, field) not in (None, "")]
        empty = [t for t in tasks if getattr(t, field) in (None, "")]

        return sorted(filled, key=key, reverse=reverse) + empty

    def sort_by(self, field, reverse=False):
        return self.sort_tasks(self._tasks, field, reverse)

    # ---------- trạng thái / thống kê ----------

    def move_task(self, task_id, status):
        task = self.get_by_id(task_id)

        if task is None:
            return False

        task.move_to(status)
        self._save()

        return True

    def get_overdue(self):
        return [task for task in self._tasks if task.is_overdue()]

    def statistics(self, tasks=None):
        """Số liệu thống kê: tổng, theo trạng thái, quá hạn, theo người phụ trách.

        Danh sách rỗng vẫn trả về đủ khóa (giá trị 0), không gây lỗi chia cho 0.
        """
        tasks = self._tasks if tasks is None else tasks

        stats = {
            "total": len(tasks),
            "todo": 0,
            "doing": 0,
            "done": 0,
            "overdue": 0,
            "by_assignee": {},
        }

        for task in tasks:
            if task.status in STATUSES:
                stats[task.status] += 1

            if task.is_overdue():
                stats["overdue"] += 1

            name = (task.assignee or "").strip() or "(chưa phân công)"
            stats["by_assignee"][name] = stats["by_assignee"].get(name, 0) + 1

        return stats

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import sys
from datetime import datetime
import tkinter.font as tkfont

try:  # DateEntry: chọn ngày bằng lịch (pip install tkcalendar)
    from tkcalendar import DateEntry
except ImportError:  # chưa cài thì form tự quay về ô nhập ngày thường
    DateEntry = None


# =========================================================
# KẾT NỐI CÁC MODULE NGHIỆP VỤ
# =========================================================

from json_storage import JsonStorage
from task_manager import TaskManager
from project_manager import ProjectManager
from auth_manager import AuthManager
from activity_log import ActivityLog
from validator import Validator
from task import STATUSES, PRIORITIES
from api_service import ApiService
from sample_data_generator import SampleDataGenerator
from report_exporter import ReportExporter
from env_info import EnvInfo
import config

FONT_BODY = "Segoe UI"
FONT_DISPLAY = "Trebuchet MS"

# Đường dẫn lấy từ config.py (tự đổi sang thư mục chứa .exe khi đã đóng gói)
DATA_DIR = config.DATA_DIR
BACKUP_DIR = config.BACKUP_DIR

# =========================================================
# KHỞI TẠO HỆ THỐNG LƯU TRỮ VÀ QUẢN LÝ DỮ LIỆU
# =========================================================

DATA_DIR.mkdir(parents=True, exist_ok=True)


def make_storage(file_name):
    """Tạo JsonStorage trong thư mục data, bản sao lưu nằm trong data/backups."""
    return JsonStorage(str(DATA_DIR / file_name), str(BACKUP_DIR))


def seed_data_if_needed(force=False):
    """Nạp dữ liệu mẫu khi chạy lần đầu, khi file dữ liệu bị xóa hoặc khi có cờ --reset-data.

    Phải chạy TRƯỚC khi tạo các bộ quản lý để chúng đọc dữ liệu mới.
    """
    tasks_missing = not (DATA_DIR / config.TASKS_FILE).exists()
    projects_missing = not (DATA_DIR / config.PROJECTS_FILE).exists()

    if force or (tasks_missing and projects_missing):
        SampleDataGenerator().reset_all_data(
            make_storage(config.TASKS_FILE), make_storage(config.PROJECTS_FILE),
            make_storage(config.USERS_FILE), make_storage(config.LOGS_FILE),
        )


seed_data_if_needed(force="--reset-data" in sys.argv)

task_storage = make_storage(config.TASKS_FILE)
project_storage = make_storage(config.PROJECTS_FILE)
user_storage = make_storage(config.USERS_FILE)
log_storage = make_storage(config.LOGS_FILE)

# Khởi tạo bộ quản lý công việc, dự án, tài khoản và nhật ký
task_manager = TaskManager(task_storage)
project_manager = ProjectManager(project_storage)
activity_log = ActivityLog(log_storage)
auth_manager = AuthManager(user_storage, activity_log)
api_cache_storage = make_storage(config.API_CACHE_FILE)

# Các tiện ích bổ sung dùng chung cấu hình và thư mục dữ liệu hiện tại.
api_service = ApiService(api_cache_storage)
sample_data_generator = SampleDataGenerator()
report_exporter = ReportExporter(str(config.EXPORT_DIR))
# =========================================================
# BẢNG MÀU
# =========================================================

COLORS = {
    "blue": "#7186D8",
    "blue_light": "#E9ECFF",
    "text": "#30365F",
    "muted": "#8589A8",
    "white": "#FFFFFF",
    "border": "#E6E5F2",
    "board": "#EDF0FA",
    "green": "#4D9B83",
    "green_light": "#E0F4ED",
    "yellow": "#C18B3A",
    "yellow_light": "#FFF2D9",
    "red": "#D66F83",
    "red_light": "#FCE8ED",
    "purple": "#8B79C8",
    "purple_light": "#F0ECFF",
    "lavender": "#E7E5F7",
    "mint": "#DDF1EC",
    "surface": "#FBFAFF",
    "ink": "#34395F"
}

# Màu riêng cho từng trạng thái (dùng ở cột, thẻ thống kê, biểu đồ)
STATUS_STYLES = {
    "todo": {"accent": "#C18B3A", "tint": "#FFF2D9", "icon": "○"},
    "doing": {"accent": "#7186D8", "tint": "#EEF0FF", "icon": "◷"},
    "done": {"accent": "#4D9B83", "tint": "#E0F4ED", "icon": "✓"}
}

# Các nhãn (label) có thể gắn cho công việc
LABEL_CHOICES = ["Bug", "Tính năng", "Khẩn cấp", "Tài liệu"]

PRIORITY_STYLES = {
    "high": (COLORS["red_light"], COLORS["red"]),
    "medium": (COLORS["yellow_light"], COLORS["yellow"]),
    "low": (COLORS["green_light"], COLORS["green"])
}


# =========================================================
# HÀM TIỆN ÍCH GIAO DIỆN
# =========================================================

def setup_theme(root):
    """Chọn font có sẵn trên máy và cấu hình kiểu ttk cho toàn ứng dụng."""
    global FONT_BODY, FONT_DISPLAY

    available_fonts = set(tkfont.families(root))
    FONT_BODY = next(
        (name for name in ("Inter", "Aptos", "Segoe UI", "Arial")
         if name in available_fonts),
        "TkDefaultFont"
    )
    FONT_DISPLAY = next(
        (name for name in ("Inter Display", "Segoe UI Variable Display",
                           "Aptos Display", "Trebuchet MS", FONT_BODY)
         if name in available_fonts),
        FONT_BODY
    )

    root.option_add("*Font", f"{{{FONT_BODY}}} 10")

    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "TCombobox",
        fieldbackground="#F8F8FE",
        background="#E9ECFF",
        foreground=COLORS["text"],
        bordercolor="#DCDDF0",
        padding=7
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", "#F8F8FE")],
        selectbackground=[("readonly", "#E9ECFF")],
        selectforeground=[("readonly", COLORS["text"])]
    )


def center_window(window, parent, width, height):
    """Đặt cửa sổ con vào giữa cửa sổ cha."""
    parent.update_idletasks()
    x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
    y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 2)
    window.geometry(f"{width}x{height}+{x}+{y}")


def clear_window(root):
    """Xóa toàn bộ widget trên cửa sổ (dùng khi chuyển Đăng nhập <-> Kanban)."""
    for widget in root.winfo_children():
        widget.destroy()


# =========================================================
# HỘP THOẠI THÊM / SỬA CÔNG VIỆC
# =========================================================

class TaskForm(tk.Toplevel):

    def __init__(self, parent, on_save, task=None, default_project_id=None):
        super().__init__(parent)

        self.on_save = on_save
        self.task = task
        self.default_project_id = default_project_id

        self.title("Thông tin công việc")
        center_window(self, parent, 500, 800)
        self.resizable(False, False)
        self.configure(bg=COLORS["white"])
        self.transient(parent)
        self.grab_set()

        self.create_form()

    def create_form(self):
        header = tk.Frame(self, bg=COLORS["blue"], height=75)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="Sửa công việc" if self.task else "Thêm công việc",
            bg=COLORS["blue"],
            fg="white",
            font=(FONT_DISPLAY, 21, "bold")
        ).pack(side="left", padx=25, pady=20)

        form = tk.Frame(self, bg="white")
        form.pack(fill="both", expand=True, padx=28, pady=15)

        self.title_var = tk.StringVar(
            value=self.task.title if self.task else ""
        )
        self.assignee_var = tk.StringVar(
            value=self.task.assignee if self.task else ""
        )
        self.no_due_var = tk.BooleanVar(
            value=bool(self.task) and not self.task.due_date
        )

        # Combobox hiển thị nhãn tiếng Việt, khi lưu sẽ đổi lại thành mã.
        status_key = self.task.status if self.task else "todo"
        priority_key = self.task.priority if self.task else "medium"

        self.status_var = tk.StringVar(
            value=STATUSES.get(status_key, status_key)
        )
        # Radiobutton lưu MÃ ưu tiên (low/medium/high)
        self.priority_var = tk.StringVar(value=priority_key)

        projects = project_manager.get_all()

        self.project_options = {
            f"{project.id} - {project.name}": project.id
            for project in projects
        }

        if self.task:
            current_project = self.task.project_id
        elif self.default_project_id:
            current_project = self.default_project_id
        else:
            current_project = projects[0].id if projects else ""

        project_display = next(
            (
                label for label, project_id
                in self.project_options.items()
                if project_id == current_project
            ),
            ""
        )

        self.project_var = tk.StringVar(value=project_display)

        title_entry = self.add_entry(form, "Tên công việc", self.title_var)

        # Mô tả: Text nhiều dòng
        self._label(form, "Mô tả")
        self.description_text = tk.Text(
            form, height=4, wrap="word", font=(FONT_BODY, 10),
            relief="solid", bd=1
        )
        self.description_text.pack(fill="x")
        if self.task and self.task.description:
            self.description_text.insert("1.0", self.task.description)

        project_combo = self.add_combo(
            form, "Dự án", self.project_var,
            list(self.project_options.keys())
        )
        self.add_combo(
            form, "Trạng thái", self.status_var,
            list(STATUSES.values())
        )

        # Người phụ trách: Combobox gợi ý thành viên của dự án đang chọn, vẫn gõ tay được
        self._label(form, "Người phụ trách")
        self.assignee_combo = ttk.Combobox(
            form, textvariable=self.assignee_var, values=self._assignee_choices()
        )
        self.assignee_combo.pack(fill="x", ipady=4)
        project_combo.bind(
            "<<ComboboxSelected>>",
            lambda _e: self.assignee_combo.config(values=self._assignee_choices())
        )

        # Hạn chót: DateEntry (lịch) + ô "Không đặt hạn"
        self._label(form, "Hạn hoàn thành")
        due_row = tk.Frame(form, bg="white")
        due_row.pack(fill="x")
        initial_due = self.task.due_date if self.task and self.task.due_date else None
        if DateEntry is not None:
            kwargs = {"date_pattern": "yyyy-mm-dd", "width": 14}
            if initial_due:
                try:
                    d = datetime.strptime(initial_due, "%Y-%m-%d")
                    kwargs.update(year=d.year, month=d.month, day=d.day)
                except ValueError:
                    pass  # ngày cũ hỏng: để DateEntry mặc định là hôm nay
            self.due_widget = DateEntry(due_row, **kwargs)
        else:
            self.due_widget = tk.Entry(due_row, width=16, relief="solid", bd=1)
            self.due_widget.insert(0, initial_due or "")
        self.due_widget.pack(side="left", ipady=4)
        tk.Checkbutton(
            due_row, text="Không đặt hạn", variable=self.no_due_var,
            bg="white", activebackground="white", selectcolor="white"
        ).pack(side="left", padx=12)

        # Mức ưu tiên: Radiobutton
        self._label(form, "Mức ưu tiên")
        prio_row = tk.Frame(form, bg="white")
        prio_row.pack(fill="x")
        for key, text in PRIORITIES.items():
            tk.Radiobutton(
                prio_row, text=text, value=key, variable=self.priority_var,
                bg="white", activebackground="white", selectcolor="white",
                fg=PRIORITY_STYLES.get(key, ("", COLORS["text"]))[1],
                font=(FONT_BODY, 10, "bold")
            ).pack(side="left", padx=(0, 16))

        # Nhãn: Checkbutton
        self._label(form, "Nhãn")
        label_row = tk.Frame(form, bg="white")
        label_row.pack(fill="x")
        current_labels = list(self.task.labels) if self.task else []
        choices = LABEL_CHOICES + [x for x in current_labels if x not in LABEL_CHOICES]
        self.label_vars = {}
        for name in choices:
            var = tk.BooleanVar(value=name in current_labels)
            self.label_vars[name] = var
            tk.Checkbutton(
                label_row, text=name, variable=var, bg="white",
                activebackground="white", selectcolor="white"
            ).pack(side="left", padx=(0, 10))

        # Nút Lưu / Hủy
        buttons = tk.Frame(form, bg="white")
        buttons.pack(fill="x", pady=(24, 5))
        tk.Button(
            buttons, text="Lưu", bg=COLORS["blue"], fg="white",
            activebackground="#5D72C8", activeforeground="white",
            relief="flat", font=(FONT_BODY, 10, "bold"), cursor="hand2",
            command=self.save_task, pady=10
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Button(
            buttons, text="Hủy", bg="#F0F1FB", fg=COLORS["muted"],
            relief="flat", font=(FONT_BODY, 10, "bold"), cursor="hand2",
            command=self.destroy, pady=10
        ).pack(side="left", fill="x", expand=True, padx=(6, 0))

        self.bind("<Escape>", lambda _e: self.destroy())
        title_entry.focus_set()

    def _label(self, parent, text):
        tk.Label(
            parent, text=text, bg="white", fg=COLORS["text"],
            font=(FONT_BODY, 9, "bold")
        ).pack(anchor="w", pady=(9, 4))

    def add_entry(self, parent, label, variable):
        self._label(parent, label)

        entry = tk.Entry(
            parent,
            textvariable=variable,
            font=(FONT_BODY, 10),
            relief="solid",
            bd=1
        )
        entry.pack(fill="x", ipady=7)
        return entry

    def _assignee_choices(self):
        """Dự án có thành viên -> gợi ý các thành viên đó; ngược lại gợi ý mọi tài khoản."""
        project = project_manager.get_by_id(self.project_options.get(self.project_var.get()))

        if project is not None and project.members:
            names = set(project.members)
        else:
            names = {u.username for u in auth_manager.get_all_users()}

        if self.task and self.task.assignee:
            names.add(self.task.assignee)

        return sorted(names, key=str.casefold)

    def add_combo(self, parent, label, variable, values):
        tk.Label(
            parent,
            text=label,
            bg="white",
            fg=COLORS["text"],
            font=(FONT_BODY, 9, "bold")
        ).pack(anchor="w", pady=(9, 4))

        combo = ttk.Combobox(
            parent,
            textvariable=variable,
            values=values,
            state="readonly"
        )
        combo.pack(fill="x", ipady=4)
        return combo

    @staticmethod
    def _label_to_key(mapping, label):
        """Đổi nhãn tiếng Việt về mã (vd: 'Cần làm' -> 'todo')."""
        for key, text in mapping.items():
            if text == label:
                return key
        return label

    def save_task(self):
        title = self.title_var.get().strip()

        if not title:
            messagebox.showwarning(
                "Thiếu thông tin",
                "Vui lòng nhập tên công việc.",
                parent=self
            )
            return

        project_id = self.project_options.get(self.project_var.get())

        if not project_id:
            messagebox.showwarning(
                "Thiếu dự án",
                "Vui lòng chọn dự án.",
                parent=self
            )
            return

        due_date = None if self.no_due_var.get() else self.due_widget.get().strip()

        if due_date and not Validator.is_valid_date(due_date):
            messagebox.showwarning(
                "Ngày không hợp lệ",
                "Ngày phải có dạng YYYY-MM-DD.",
                parent=self
            )
            return

        data = {
            "project_id": project_id,
            "title": title,
            "description": self.description_text.get("1.0", "end-1c").strip(),
            "status": self._label_to_key(STATUSES, self.status_var.get()),
            "priority": self.priority_var.get(),
            "assignee": self.assignee_var.get().strip(),
            "due_date": due_date or None,
            "labels": [n for n, v in self.label_vars.items() if v.get()],
        }

        try:
            if self.task:
                success = task_manager.update_task(self.task.id, **data)

                if not success:
                    raise ValueError("Không tìm thấy công việc.")

                action = f"Sửa công việc {self.task.id}"
            else:
                user = auth_manager.current_user
                data["created_by"] = user.username if user else ""
                task = task_manager.add_task(**data)
                action = f"Thêm công việc {task.id}"

        except ValueError as error:
            # Lỗi nhập liệu: cảnh báo và GIỮ NGUYÊN form để người dùng sửa
            messagebox.showwarning("Dữ liệu chưa hợp lệ", str(error), parent=self)
            return
        except OSError as error:
            messagebox.showerror("Lỗi lưu dữ liệu", str(error), parent=self)
            return

        self.on_save(action)
        self.destroy()


# =========================================================
# KHUNG BO GÓC DÙNG CHUNG
# =========================================================

class RoundedPanel(tk.Frame):
    """Khung nền bo góc vẽ bằng Canvas, dùng làm nền cho nội dung."""

    def __init__(self, parent, bg="#FFFFFF", radius=16, padding=8, **kwargs):
        parent_bg = parent.cget("bg") if "bg" in parent.keys() else "#FFFFFF"
        super().__init__(parent, bg=parent_bg, bd=0, highlightthickness=0, **kwargs)
        self.panel_bg = bg
        self.outline_color = None
        self.radius = max(4, int(radius))
        self.padding = max(0, int(padding))

        self.canvas = tk.Canvas(
            self,
            bg=parent_bg,
            bd=0,
            highlightthickness=0,
            relief="flat"
        )
        self.canvas.pack(fill="both", expand=True)

        self.body = tk.Frame(self.canvas, bg=bg, bd=0, highlightthickness=0)
        self.window_id = self.canvas.create_window(
            (self.padding, self.padding),
            window=self.body,
            anchor="nw"
        )
        self.shape_id = None

        self.canvas.bind("<Configure>", self._redraw)
        self.body.bind("<Configure>", self._fit_height)
        self.after_idle(self._fit_height)

    def _rounded_points(self, x1, y1, x2, y2, r):
        return [
            x1+r, y1, x2-r, y1, x2, y1, x2, y1+r,
            x2, y2-r, x2, y2, x2-r, y2, x1+r, y2,
            x1, y2, x1, y2-r, x1, y1+r, x1, y1
        ]

    def set_outline(self, color=None):
        """Đổi màu viền (dùng để làm nổi cột khi kéo thả thẻ qua)."""
        if color != self.outline_color:
            self.outline_color = color
            self._redraw()

    def _redraw(self, event=None):
        if not self.winfo_exists():
            return

        width = max(2, self.canvas.winfo_width())
        height = max(2, self.canvas.winfo_height())
        inset = self.padding
        self.canvas.coords(self.window_id, inset, inset)
        self.canvas.itemconfigure(
            self.window_id,
            width=max(1, width - inset * 2),
            height=max(self.body.winfo_reqheight(), height - inset * 2)
        )
        if self.shape_id is not None:
            self.canvas.delete(self.shape_id)
        points = self._rounded_points(
            1, 1, width-1, height-1,
            min(self.radius, width//2, height//2)
        )
        self.shape_id = self.canvas.create_polygon(
            points,
            smooth=True,
            splinesteps=24,
            fill=self.panel_bg,
            outline=self.outline_color or self.panel_bg,
            width=3 if self.outline_color else 1
        )
        self.canvas.tag_lower(self.shape_id)

    def _fit_height(self, event=None):
        if not self.winfo_exists():
            return
        self.update_idletasks()
        needed = self.body.winfo_reqheight() + self.padding * 2
        if needed > 1:
            self.canvas.configure(height=needed)
        self._redraw()


# =========================================================
# THANH CUỘN TỐI GIẢN - CHỈ HIỆN KHI RÊ CHUỘT
# =========================================================


class HoverScrollbar(tk.Canvas):
    """Thanh cuộn mảnh, luôn hiển thị và kéo trực tiếp bằng chuột."""

    def __init__(self, parent, command, bg="#EDF0FA", **kwargs):
        super().__init__(
            parent,
            width=10,
            bg=bg,
            highlightthickness=0,
            bd=0,
            relief="flat",
            **kwargs
        )

        self.command = command
        self.first = 0.0
        self.last = 1.0
        self.hovered = False
        self.dragging = False

        self.bind("<Configure>", self._draw)
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click)
        self.bind("<B1-Motion>", self._drag)

        self._draw()

    def set(self, first, last):
        self.first = float(first)
        self.last = float(last)
        self._draw()

    def _enter(self, _event=None):
        self.hovered = True
        self._draw()

    def _leave(self, _event=None):
        self.hovered = False
        self.dragging = False
        self._draw()

    def _draw(self, _event=None):
        self.delete("all")

        height = max(1, self.winfo_height())
        width = max(1, self.winfo_width())

        # Đường ray luôn hiển thị
        self.create_rectangle(
            width // 2 - 2, 5,
            width // 2 + 2, max(5, height - 5),
            fill="#D8D3EA",
            outline=""
        )

        # Tính vị trí nút kéo
        top = max(5, int(self.first * height))
        bottom = min(
            height - 5,
            max(top + 28, int(self.last * height))
        )

        # Nếu không cần cuộn, vẫn hiển thị nút kéo
        if self.last - self.first >= 0.999:
            top = 5
            bottom = max(top + 1, height - 5)

        color = "#7565B5" if self.hovered else "#9889D2"

        self.create_oval(
            width // 2 - 3, top,
            width // 2 + 3, min(top + 7, bottom),
            fill=color,
            outline=""
        )

        self.create_rectangle(
            width // 2 - 3, min(top + 3, bottom),
            width // 2 + 3, max(top + 3, bottom - 3),
            fill=color,
            outline=""
        )

        self.create_oval(
            width // 2 - 3, max(top, bottom - 7),
            width // 2 + 3, bottom,
            fill=color,
            outline=""
        )

    def _scroll_to(self, y):
        height = max(1, self.winfo_height())
        fraction = min(1.0, max(0.0, y / height))
        span = max(0.01, self.last - self.first)

        if span >= 0.999:
            return

        position = min(
            1.0 - span,
            max(0.0, fraction - span / 2)
        )

        self.command("moveto", position)

    def _click(self, event):
        self.dragging = True
        self._scroll_to(event.y)

    def _drag(self, event):
        if self.dragging:
            self._scroll_to(event.y)

# =========================================================
# HỘP THOẠI BÌNH LUẬN
# =========================================================

class CommentDialog(tk.Toplevel):
    """Xem và thêm bình luận cho một công việc."""

    def __init__(self, parent, task, on_change):
        super().__init__(parent)

        self.task = task
        self.on_change = on_change

        self.title(f"Bình luận - {task.id}")
        center_window(self, parent, 480, 460)
        self.minsize(380, 340)
        self.configure(bg="white")
        self.transient(parent)
        self.grab_set()

        tk.Label(
            self, text=task.title, bg="white", fg=COLORS["text"],
            font=(FONT_DISPLAY, 13, "bold"), wraplength=430, justify="left"
        ).pack(anchor="w", padx=20, pady=(16, 8))

        # Khu vực nhập đặt trước (side=bottom) để luôn thấy khi thu nhỏ cửa sổ
        entry_row = tk.Frame(self, bg="white")
        entry_row.pack(side="bottom", fill="x", padx=20, pady=14)

        self.text_var = tk.StringVar()
        self.entry = tk.Entry(
            entry_row, textvariable=self.text_var, font=(FONT_BODY, 10),
            relief="solid", bd=1
        )
        self.entry.pack(side="left", fill="x", expand=True, ipady=6)

        user = auth_manager.current_user
        allowed = user is None or auth_manager.has_permission("task.comment")
        self.send_button = tk.Button(
            entry_row, text="Gửi", bg=COLORS["blue"], fg="white", relief="flat",
            cursor="hand2", padx=16, pady=5, command=self.send,
            state="normal" if allowed else "disabled"
        )
        self.send_button.pack(side="left", padx=(8, 0))

        list_wrap = tk.Frame(self, bg="white")
        list_wrap.pack(fill="both", expand=True, padx=20)
        scroll = ttk.Scrollbar(list_wrap, orient="vertical")
        scroll.pack(side="right", fill="y")
        self.listing = tk.Text(
            list_wrap, wrap="word", state="disabled", relief="solid", bd=1,
            font=(FONT_BODY, 10), yscrollcommand=scroll.set
        )
        self.listing.pack(side="left", fill="both", expand=True)
        scroll.config(command=self.listing.yview)
        self.listing.tag_configure("meta", foreground=COLORS["muted"], font=(FONT_BODY, 8, "bold"))

        self.render()
        self.bind("<Return>", lambda _e: self.send())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.entry.focus_set()

    def render(self):
        """Vẽ lại danh sách bình luận từ dữ liệu mới nhất."""
        task = task_manager.get_by_id(self.task.id) or self.task
        self.listing.config(state="normal")
        self.listing.delete("1.0", "end")

        if not task.comments:
            self.listing.insert("end", "Chưa có bình luận nào.")
        for item in task.comments:
            self.listing.insert(
                "end", f"{item.get('user', '?')} · {item.get('time', '')}\n", "meta"
            )
            self.listing.insert("end", f"{item.get('text', '')}\n\n")

        self.listing.config(state="disabled")
        self.listing.see("end")

    def send(self):
        user = auth_manager.current_user
        name = user.username if user else "khach"

        try:
            task_manager.add_comment(self.task.id, name, self.text_var.get())
        except ValueError as error:
            messagebox.showwarning("Chưa gửi được", str(error), parent=self)
            return
        except OSError as error:
            messagebox.showerror("Lỗi lưu dữ liệu", str(error), parent=self)
            return

        self.text_var.set("")
        self.render()
        self.on_change(f"Bình luận công việc {self.task.id}")


# =========================================================
# THẺ CÔNG VIỆC (có kéo thả)
# =========================================================

class TaskCard(RoundedPanel):

    DRAG_THRESHOLD = 6  # px: kéo quá ngưỡng này mới tính là kéo thả

    def __init__(self, parent, task, app):
        super().__init__(parent, bg="#FFFFFF", radius=17, padding=2)

        self.task = task
        self.app = app

        self._press_xy = None
        self._dragging = False
        self._ghost = None

        self.pack(fill="x", padx=9, pady=7)

        # Thẻ quá hạn: viền đỏ
        if task.is_overdue():
            self.set_outline(COLORS["red"])

        priority_bg, priority_fg = PRIORITY_STYLES.get(
            task.priority, ("#F1F2F4", COLORS["muted"])
        )

        # Vạch màu mảnh theo độ ưu tiên giúp nhận diện nhanh từng thẻ.
        tk.Frame(self.body, bg=priority_fg, height=3).pack(fill="x")

        content = tk.Frame(self.body, bg="white", cursor="fleur")
        content.pack(fill="x", padx=14, pady=13)

        # Mã công việc
        tk.Label(
            content,
            text=task.id,
            bg="white",
            fg=COLORS["muted"],
            font=(FONT_BODY, 8)
        ).pack(anchor="w")
        # Tiêu đề
        tk.Label(
            content,
            text=task.title,
            bg="white",
            fg=COLORS["text"],
            font=(FONT_BODY, 11, "bold"),
            wraplength=260,
            justify="left"
        ).pack(anchor="w", pady=(5, 6))

        # Thanh nút (đưa lên cao để luôn nhìn thấy)
        actions = tk.Frame(content, bg="white")
        actions.pack(fill="x", pady=(4, 8))

        tk.Button(
            actions,
            text="Sửa",
            bg="#EEF0FF",
            fg=COLORS["blue"],
            relief="flat",
            cursor="hand2",
            command=self.edit,
            padx=9
        ).pack(side="left", padx=(0, 5))

        tk.Button(
            actions,
            text="Xóa",
            bg="#F0F1FB",
            fg=COLORS["muted"],
            relief="flat",
            cursor="hand2",
            command=self.delete,
            padx=9
        ).pack(side="left", padx=5)

        # Nút chuyển cột an toàn (luôn dùng được, kể cả khi kéo thả lỗi)
        order = list(STATUSES.keys())
        index = order.index(task.status) if task.status in order else 0
        for text, delta, side in (("▶", 1, "right"), ("◀", -1, "right")):
            target = index + delta
            tk.Button(
                actions,
                text=text,
                bg="#EEEAFE",
                fg="#806FC0",
                relief="flat",
                cursor="hand2",
                state="normal" if 0 <= target < len(order) else "disabled",
                command=lambda d=delta: self.move_step(d),
                padx=8
            ).pack(side=side, padx=(3, 0))

        tk.Button(
            content,
            text=f"Bình luận ({len(task.comments)})",
            bg="white",
            fg=COLORS["muted"],
            relief="flat",
            cursor="hand2",
            command=self.comments,
            padx=0
        ).pack(anchor="w", pady=(0, 6))

        # Mô tả
        if task.description:
            tk.Label(
                content,
                text=task.description,
                bg="white",
                fg=COLORS["muted"],
                font=(FONT_BODY, 9),
                wraplength=260,
                justify="left"
            ).pack(anchor="w", pady=(0, 7))

        # Nhãn ưu tiên
        tk.Label(
            content,
            text=f"  {PRIORITIES.get(task.priority, task.priority)}  ",
            bg=priority_bg,
            fg=priority_fg,
            font=(FONT_BODY, 8, "bold"),
            padx=5,
            pady=3
        ).pack(anchor="w", pady=5)

        # Người phụ trách
        tk.Label(
            content,
            text=f"Người phụ trách: {task.assignee or 'Chưa phân công'}",
            bg="white",
            fg=COLORS["muted"],
            font=(FONT_BODY, 8)
        ).pack(anchor="w", pady=3)

        # Hạn hoàn thành
        overdue = task.is_overdue()
        due_text = task.due_date or "Chưa đặt hạn"
        if overdue:
            due_text += "  (quá hạn)"

        tk.Label(
            content,
            text=f"Hạn hoàn thành: {due_text}",
            bg="white",
            fg=COLORS["red"] if overdue else COLORS["muted"],
            font=(FONT_BODY, 8, "bold" if overdue else "normal")
        ).pack(anchor="w", pady=3)

        # Gắn sự kiện kéo thả
        self._bind_drag(self.canvas)

    # ---------------- Các nút ----------------

    def edit(self):
        TaskForm(self.winfo_toplevel(), self.app.on_data_changed, self.task)

    def comments(self):
        CommentDialog(self.winfo_toplevel(), self.task, self.app.on_data_changed)

    def delete(self):
        if not auth_manager.can_delete_task(self.task):
            messagebox.showwarning(
                "Không có quyền",
                "Bạn chỉ được xóa công việc do chính mình tạo.\nLiên hệ Admin để xóa công việc này.",
                parent=self.winfo_toplevel()
            )
            return

        confirm = messagebox.askyesno(
            "Xác nhận xóa",
            f"Bạn có muốn xóa công việc '{self.task.title}'?",
            parent=self.winfo_toplevel()
        )

        if confirm:
            try:
                task_manager.delete_task(self.task.id)
                self.app.on_data_changed(f"Xóa công việc {self.task.id}")
            except (ValueError, OSError) as error:
                messagebox.showerror("Lỗi", str(error))

    def move_step(self, delta):
        """Chuyển thẻ sang cột kế bên (delta = -1: trái, +1: phải)."""
        statuses = list(STATUSES.keys())
        if self.task.status not in statuses:
            return
        target = statuses.index(self.task.status) + delta
        if 0 <= target < len(statuses):
            self.move_to(statuses[target])

    def move_to(self, status):
        try:
            if task_manager.move_task(self.task.id, status):
                self.app.on_data_changed(
                    f"Chuyển {self.task.id} sang {STATUSES.get(status, status)}"
                )
        except (ValueError, OSError) as error:
            messagebox.showerror("Lỗi", str(error))

    # ---------------- Kéo thả ----------------

    def _bind_drag(self, widget):
        """Gắn sự kiện chuột cho widget và mọi widget con (bỏ qua nút bấm)."""
        if isinstance(widget, tk.Button):
            return
        widget.bind("<ButtonPress-1>", self._drag_start, add="+")
        widget.bind("<B1-Motion>", self._drag_motion, add="+")
        widget.bind("<Double-Button-1>", lambda _e: self.edit(), add="+")
        widget.bind("<ButtonRelease-1>", self._drag_end, add="+")
        for child in widget.winfo_children():
            self._bind_drag(child)

    def _drag_start(self, event):
        self._press_xy = (event.x_root, event.y_root)
        self._dragging = False

    def _drag_motion(self, event):
        if self._press_xy is None:
            return

        dx = event.x_root - self._press_xy[0]
        dy = event.y_root - self._press_xy[1]

        if not self._dragging:
            if abs(dx) < self.DRAG_THRESHOLD and abs(dy) < self.DRAG_THRESHOLD:
                return
            self._dragging = True
            self._create_ghost()

        if self._ghost is not None:
            self._ghost.geometry(f"+{event.x_root + 12}+{event.y_root + 8}")

        self.app.highlight_column(
            self.app.column_at(event.x_root, event.y_root)
        )

    def _drag_end(self, event):
        was_dragging = self._dragging
        self._press_xy = None
        self._dragging = False
        self._destroy_ghost()

        if not was_dragging:
            return

        target = self.app.column_at(event.x_root, event.y_root)
        self.app.highlight_column(None)

        if target and target != self.task.status:
            self.move_to(target)

    def _create_ghost(self):
        """Tạo 'bóng' của thẻ đi theo con trỏ khi kéo."""
        ghost = tk.Toplevel(self)
        ghost.overrideredirect(True)
        try:
            ghost.attributes("-alpha", 0.88)
            ghost.attributes("-topmost", True)
        except tk.TclError:
            pass

        accent = PRIORITY_STYLES.get(
            self.task.priority, ("#F1F2F4", COLORS["blue"])
        )[1]
        frame = tk.Frame(
            ghost, bg="white",
            highlightbackground=accent, highlightthickness=2
        )
        frame.pack()
        tk.Label(
            frame, text=f"{self.task.id}  ·  {self.task.title}",
            bg="white", fg=COLORS["text"],
            font=(FONT_BODY, 10, "bold"), padx=14, pady=10,
            wraplength=240, justify="left"
        ).pack()
        self._ghost = ghost

    def _destroy_ghost(self):
        if self._ghost is not None:
            self._ghost.destroy()
            self._ghost = None


# =========================================================
# BIỂU ĐỒ THỐNG KÊ VẼ BẰNG CANVAS
# =========================================================

class StatsChart(RoundedPanel):
    """Vẽ 3 biểu đồ: cột theo trạng thái, thanh theo ưu tiên, vòng hoàn thành."""

    def __init__(self, parent):
        super().__init__(parent, bg="#FFFFFF", radius=20, padding=3)

        self.stats = {"total": 0, "todo": 0, "doing": 0, "done": 0, "overdue": 0,
                      "by_assignee": {}}
        self.priority_counts = {key: 0 for key in PRIORITIES}

        # Biểu đồ theo từng người đặt phía dưới (pack side=bottom trước để luôn hiện)
        self.assignee_chart = tk.Canvas(
            self.body, bg="#FFFFFF", highlightthickness=0, bd=0, height=190
        )
        self.assignee_chart.pack(side="bottom", fill="x", padx=22, pady=(0, 16))
        self.assignee_chart.bind("<Configure>", lambda _e: self.draw_assignees())

        self.chart = tk.Canvas(
            self.body, bg="#FFFFFF", highlightthickness=0, bd=0, height=300
        )
        self.chart.pack(fill="both", expand=True, padx=22, pady=(18, 0))
        self.chart.bind("<Configure>", lambda _e: self.draw_chart())

    def update_statistics(self, stats, priority_counts):
        self.stats = dict(stats)
        self.priority_counts = dict(priority_counts)
        self.draw_chart()
        self.draw_assignees()

    def draw_assignees(self):
        """Thanh ngang: số công việc của từng người (tối đa 6 người nhiều việc nhất)."""
        c = self.assignee_chart
        c.delete("all")

        data = self.stats.get("by_assignee") or {}
        if not self.stats.get("total", 0) or not data:
            return

        width = max(c.winfo_width(), 600)
        c.create_text(
            0, 4, text="Công việc theo từng người", anchor="nw",
            fill=COLORS["text"], font=(FONT_DISPLAY, 12, "bold")
        )

        rows = sorted(data.items(), key=lambda kv: (-kv[1], kv[0].casefold()))[:6]
        peak = max(count for _, count in rows)
        left, right = 150, width - 50

        for i, (name, count) in enumerate(rows):
            y = 40 + i * 24
            c.create_text(0, y, text=name, anchor="w", fill=COLORS["text"],
                          font=(FONT_BODY, 9))
            c.create_rectangle(left, y - 6, right, y + 6, fill="#EEEDF7", outline="")
            c.create_rectangle(left, y - 6, left + (right - left) * count / peak, y + 6,
                               fill=COLORS["blue"], outline="")
            c.create_text(right + 10, y, text=str(count), anchor="w",
                          fill=COLORS["blue"], font=(FONT_BODY, 10, "bold"))

    # ---- vẽ ----

    def draw_chart(self):
        c = self.chart
        c.delete("all")

        width = max(c.winfo_width(), 600)
        height = max(c.winfo_height(), 240)

        # Chưa có công việc nào: báo "Chưa có dữ liệu" thay vì vẽ biểu đồ rỗng
        if not self.stats.get("total", 0):
            c.create_text(
                width / 2, height / 2, text="Chưa có dữ liệu",
                fill=COLORS["muted"], font=(FONT_DISPLAY, 14, "bold")
            )
            return

        split1 = int(width * 0.46)
        split2 = int(width * 0.76)

        self._draw_status_bars(0, split1 - 24, height)
        self._draw_priority_bars(split1 + 24, split2 - 24, height)
        self._draw_completion_ring(split2 + 24, width, height)

        for x in (split1, split2):
            c.create_line(x, 10, x, height - 10, fill=COLORS["border"])

    def _title(self, x, text):
        self.chart.create_text(
            x, 4, text=text, anchor="nw",
            fill=COLORS["text"], font=(FONT_DISPLAY, 12, "bold")
        )

    def _draw_status_bars(self, x1, x2, height):
        c = self.chart
        self._title(x1, "Công việc theo trạng thái")

        items = [
            ("Cần làm", self.stats.get("todo", 0), STATUS_STYLES["todo"]["accent"]),
            ("Đang làm", self.stats.get("doing", 0), STATUS_STYLES["doing"]["accent"]),
            ("Hoàn thành", self.stats.get("done", 0), STATUS_STYLES["done"]["accent"]),
            ("Quá hạn", self.stats.get("overdue", 0), COLORS["red"]),
        ]

        left = x1 + 30
        right = x2
        top = 48
        bottom = height - 34

        # Thang chia trục Y: 4 khoảng, làm tròn lên số nguyên
        max_value = max([value for _, value, _ in items] + [1])
        step = max(1, -(-max_value // 4))
        scale_max = step * 4

        for i in range(5):
            value = step * i
            y = bottom - (bottom - top) * value / scale_max
            c.create_line(left, y, right, y, fill="#EEEDF7")
            c.create_text(
                left - 8, y, text=str(value), anchor="e",
                fill=COLORS["muted"], font=(FONT_BODY, 8)
            )

        slot = (right - left) / len(items)
        bar_width = min(54, slot * 0.5)

        for i, (label, value, color) in enumerate(items):
            cx = left + slot * (i + 0.5)
            bar_top = bottom - (bottom - top) * value / scale_max
            if value > 0:
                c.create_rectangle(
                    cx - bar_width / 2, bar_top, cx + bar_width / 2, bottom,
                    fill=color, outline=""
                )
            c.create_text(
                cx, bar_top - 10, text=str(value),
                fill=color, font=(FONT_BODY, 10, "bold")
            )
            c.create_text(
                cx, bottom + 16, text=label,
                fill=COLORS["muted"], font=(FONT_BODY, 9)
            )

    def _draw_priority_bars(self, x1, x2, height):
        c = self.chart
        self._title(x1, "Theo độ ưu tiên")

        total = max(1, sum(self.priority_counts.values()))
        order = ["high", "medium", "low"]

        row_top = 64
        row_gap = max(56, (height - 90) / 3)
        track_left = x1
        track_right = x2

        for i, key in enumerate(order):
            value = self.priority_counts.get(key, 0)
            tint, color = PRIORITY_STYLES[key]
            y = row_top + row_gap * i

            c.create_text(
                track_left, y, text=PRIORITIES[key], anchor="w",
                fill=COLORS["text"], font=(FONT_BODY, 9, "bold")
            )
            c.create_text(
                track_right, y, text=str(value), anchor="e",
                fill=color, font=(FONT_BODY, 10, "bold")
            )

            bar_y = y + 18
            c.create_rectangle(
                track_left, bar_y, track_right, bar_y + 10,
                fill=tint, outline=""
            )
            fill_right = track_left + (track_right - track_left) * value / total
            if value > 0:
                c.create_rectangle(
                    track_left, bar_y, fill_right, bar_y + 10,
                    fill=color, outline=""
                )

    def _draw_completion_ring(self, x1, x2, height):
        c = self.chart
        self._title(x1, "Tỉ lệ hoàn thành")

        total = self.stats.get("total", 0)
        done = self.stats.get("done", 0)
        percent = done / total if total else 0

        size = min(x2 - x1, height - 70)
        radius = max(30, size / 2 - 12)
        cx = (x1 + x2) / 2
        cy = 40 + (height - 40) / 2
        ring = 14

        box = (cx - radius, cy - radius, cx + radius, cy + radius)
        c.create_oval(*box, outline=COLORS["green_light"], width=ring)

        if percent > 0:
            extent = -359.9 if percent >= 1 else -360 * percent
            c.create_arc(
                *box, start=90, extent=extent, style="arc",
                outline=COLORS["green"], width=ring
            )

        c.create_text(
            cx, cy - 8, text=f"{percent * 100:.0f}%",
            fill=COLORS["text"], font=(FONT_DISPLAY, 22, "bold")
        )
        c.create_text(
            cx, cy + 20, text=f"{done}/{total} công việc",
            fill=COLORS["muted"], font=(FONT_BODY, 9)
        )


# =========================================================
# CỬA SỔ ĐĂNG NHẬP / ĐĂNG KÝ
# =========================================================

class LoginWindow:

    def __init__(self, root, auth, on_success):
        self.root = root
        self.auth = auth
        self.on_success = on_success
        self.mode = "login"

        self.root.title("Kanban - Đăng nhập")
        self.root.geometry("1000x780")
        self.root.minsize(760, 720)
        self.root.configure(bg="#E9E8F8")

        self.frame = tk.Frame(root, bg="#E9E8F8")
        self.frame.pack(fill="both", expand=True)

        self.card = RoundedPanel(self.frame, bg="#FFFFFF", radius=24, padding=4)
        self.card.place(relx=0.5, rely=0.5, anchor="center", width=430)

        self.show_login()

    # ---------- dựng giao diện ----------

    def _clear_card(self):
        for widget in self.card.body.winfo_children():
            widget.destroy()

    def _refit_card(self):
        """Tính lại chiều cao khung bo góc sau khi dựng lại form
        (tránh bị cắt mất phần cuối khi chuyển Đăng nhập <-> Đăng ký)."""
        self.card.update_idletasks()
        self.card._fit_height()
        self.card.after_idle(self.card._fit_height)

    def _header(self, subtitle):
        body = self.card.body

        tk.Label(
            body, text="KANBAN", bg="white", fg="#7180C9",
            font=(FONT_DISPLAY, 26, "bold")
        ).pack(pady=(28, 2))

        tk.Label(
            body, text=subtitle, bg="white", fg=COLORS["muted"],
            font=(FONT_BODY, 10)
        ).pack()

        # Thanh chuyển tab Đăng nhập / Đăng ký
        tabs = tk.Frame(body, bg="#F0F1FB")
        tabs.pack(fill="x", padx=36, pady=(20, 6))

        for key, text, command in (
            ("login", "Đăng nhập", self.show_login),
            ("register", "Đăng ký", self.show_register),
        ):
            active = key == self.mode
            tk.Button(
                tabs, text=text, command=command,
                bg=COLORS["blue"] if active else "#F0F1FB",
                fg="white" if active else COLORS["text"],
                activebackground="#5D72C8", activeforeground="white",
                relief="flat", bd=0, cursor="hand2",
                font=(FONT_BODY, 10, "bold" if active else "normal"),
                pady=8
            ).pack(side="left", fill="x", expand=True, padx=3, pady=3)

    def _field(self, label, variable, show=None):
        body = self.card.body
        tk.Label(
            body, text=label, bg="white", fg=COLORS["text"],
            font=(FONT_BODY, 9, "bold")
        ).pack(anchor="w", padx=36, pady=(10, 4))

        entry = tk.Entry(
            body, textvariable=variable, show=show or "",
            font=(FONT_BODY, 10), relief="solid", bd=1,
            bg="#F8F8FE", fg=COLORS["text"]
        )
        entry.pack(fill="x", padx=36, ipady=7)
        return entry

    def _submit_button(self, text, command):
        tk.Button(
            self.card.body, text=text, command=command,
            bg=COLORS["blue"], fg="white",
            activebackground="#5D72C8", activeforeground="white",
            relief="flat", cursor="hand2",
            font=(FONT_BODY, 10, "bold"), pady=10
        ).pack(fill="x", padx=36, pady=(22, 8))

    def show_login(self, username=""):
        self.mode = "login"
        self._clear_card()
        self.root.title("Kanban - Đăng nhập")
        self._header("Đăng nhập để quản lý công việc")

        self.username_var = tk.StringVar(value=username)
        self.password_var = tk.StringVar()
        self.show_pw_var = tk.BooleanVar(value=False)

        user_entry = self._field("Tên đăng nhập", self.username_var)
        self.password_entry = self._field("Mật khẩu", self.password_var, show="•")

        tk.Checkbutton(
            self.card.body, text="Hiện mật khẩu",
            variable=self.show_pw_var, command=self._toggle_password,
            bg="white", fg=COLORS["muted"], activebackground="white",
            selectcolor="white", font=(FONT_BODY, 9), bd=0,
            highlightthickness=0
        ).pack(anchor="w", padx=32, pady=(6, 0))

        self._submit_button("Đăng nhập", self.do_login)

        tk.Label(
            self.card.body,
            text="Tài khoản mặc định: admin / admin123",
            bg="white", fg=COLORS["muted"], font=(FONT_BODY, 8)
        ).pack(pady=(0, 26))

        self.root.bind("<Return>", lambda _e: self.do_login())
        self._refit_card()
        (self.password_entry if username else user_entry).focus_set()

    def show_register(self):
        self.mode = "register"
        self._clear_card()
        self.root.title("Kanban - Đăng ký")
        self._header("Tạo tài khoản mới")

        self.reg_fullname_var = tk.StringVar()
        self.reg_email_var = tk.StringVar()
        self.reg_username_var = tk.StringVar()
        self.reg_password_var = tk.StringVar()
        self.reg_confirm_var = tk.StringVar()

        first = self._field("Họ và tên", self.reg_fullname_var)
        self._field("Email", self.reg_email_var)
        self._field("Tên đăng nhập (3-20 ký tự: chữ, số, _)", self.reg_username_var)
        self._field("Mật khẩu (ít nhất 6 ký tự)", self.reg_password_var, show="•")
        self._field("Nhập lại mật khẩu", self.reg_confirm_var, show="•")

        self._submit_button("Tạo tài khoản", self.do_register)
        tk.Frame(self.card.body, bg="white", height=14).pack()

        self.root.bind("<Return>", lambda _e: self.do_register())
        self._refit_card()
        first.focus_set()

    def _toggle_password(self):
        self.password_entry.configure(show="" if self.show_pw_var.get() else "•")

    # ---------- xử lý ----------

    def do_login(self):
        username = self.username_var.get().strip()
        password = self.password_var.get()

        if not username or not password:
            messagebox.showwarning(
                "Thiếu thông tin",
                "Vui lòng nhập tên đăng nhập và mật khẩu.",
                parent=self.root
            )
            return

        success, message = self.auth.login(username, password)

        if not success:
            messagebox.showerror("Đăng nhập thất bại", message, parent=self.root)
            self.password_var.set("")
            return

        self.root.unbind("<Return>")
        self.on_success(self.auth.current_user)

    def do_register(self):
        password = self.reg_password_var.get()

        if password != self.reg_confirm_var.get():
            messagebox.showwarning(
                "Mật khẩu không khớp",
                "Mật khẩu nhập lại không trùng khớp.",
                parent=self.root
            )
            return

        username = self.reg_username_var.get().strip()
        success, message = self.auth.register(
            username,
            password,
            self.reg_fullname_var.get().strip(),
            self.reg_email_var.get().strip()
        )

        if not success:
            messagebox.showerror("Đăng ký thất bại", message, parent=self.root)
            return

        messagebox.showinfo(
            "Thành công",
            f"{message}\nHãy đăng nhập bằng tài khoản '{username}'.",
            parent=self.root
        )
        self.show_login(username)


# =========================================================
# GIAO DIỆN CHÍNH
# =========================================================

class MainWindow:

    def __init__(self, root, current_user=None, on_logout=None):
        self.root = root
        self.current_user = current_user
        self.on_logout = on_logout

        # Kết nối bộ quản lý dữ liệu
        self.task_manager = task_manager
        self.project_manager = project_manager

        self.root.title("Kanban - Quản lý công việc")
        self.root.geometry("1440x860")
        self.root.minsize(1120, 700)
        self.root.configure(bg="#E9E8F8")

        self.search_var = tk.StringVar()
        self.selected_project_id = None   # None = tất cả dự án
        self.view = "board"               # "board" hoặc "overview"
        self._refresh_pending = False

        self.create_menubar()
        self.create_header()
        self.create_workspace()

        # Bấm nút đóng cửa sổ (X) cũng phải hỏi xác nhận như menu Thoát
        self.root.protocol("WM_DELETE_WINDOW", self.confirm_exit)

        # Con lăn chuột: Windows/macOS dùng <MouseWheel>, Linux dùng Button-4/5
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)
        self.root.bind_all("<Button-4>", self._on_mousewheel)
        self.root.bind_all("<Button-5>", self._on_mousewheel)

        self.show_board()

    # -----------------------------------------------------
    # TIỆN ÍCH CHUNG
    # -----------------------------------------------------

    def can(self, permission):
        """Người dùng hiện tại có quyền `permission` không (dùng has_permission)."""
        return self.current_user is None or auth_manager.has_permission(permission)

    @property
    def username(self):
        return self.current_user.username if self.current_user else "khach"

    def log(self, action):
        """Ghi nhật ký hoạt động; lỗi ghi log không làm hỏng thao tác chính."""
        try:
            activity_log.write(self.username, action)
        except (ValueError, OSError):
            pass

    def on_data_changed(self, action=None):
        """Gọi sau mỗi lần thêm/sửa/xóa/chuyển: ghi log rồi vẽ lại."""
        if action:
            self.log(action)
        self.schedule_refresh()

    def schedule_refresh(self):
        """Vẽ lại sau khi sự kiện hiện tại kết thúc (an toàn khi thẻ tự hủy)."""
        if not self._refresh_pending:
            self._refresh_pending = True
            self.root.after_idle(self._do_scheduled_refresh)

    def _do_scheduled_refresh(self):
        self._refresh_pending = False
        if self.root.winfo_exists() and self.content.winfo_exists():
            self.refresh()

    # -----------------------------------------------------
    # THANH MENU: Tệp / Dự án / Tài khoản / Trợ giúp
    # -----------------------------------------------------

    def create_menubar(self):
        menubar = tk.Menu(self.root, tearoff=0)

        def state(permission):
            # Không có quyền thì làm mờ mục menu (khóa)
            return "normal" if self.can(permission) else "disabled"

        file_menu = tk.Menu(menubar, tearoff=0)
        export_menu = tk.Menu(file_menu, tearoff=0)
        export_menu.add_command(label="CSV", command=self.export_csv)
        export_menu.add_command(label="JSON", command=self.export_json)
        export_menu.add_command(label="Báo cáo tổng hợp TXT", command=self.export_txt)
        file_menu.add_cascade(label="Xuất báo cáo", menu=export_menu)
        file_menu.add_command(
            label="Sao lưu dữ liệu", command=self.backup_data,
            state=state("data.backup")
        )
        file_menu.add_command(
            label="Khôi phục từ bản sao lưu", command=self.restore_data,
            state=state("data.restore")
        )
        file_menu.add_command(
            label="Xem nhật ký thay đổi", command=self.show_activity_log,
            state=state("log.view")
        )
        file_menu.add_separator()
        file_menu.add_command(label="Thoát", command=self.confirm_exit)
        menubar.add_cascade(label="Tệp", menu=file_menu)

        project_menu = tk.Menu(menubar, tearoff=0)
        project_menu.add_command(
            label="Tạo dự án mới", command=self.add_project,
            state=state("project.manage")
        )
        project_menu.add_command(label="Danh sách dự án", command=self.show_projects)
        project_menu.add_command(label="Tổng quan", command=self.show_overview)
        project_menu.add_command(label="Bảng Kanban", command=self.show_board)
        menubar.add_cascade(label="Dự án", menu=project_menu)

        account_menu = tk.Menu(menubar, tearoff=0)
        account_menu.add_command(
            label="Đổi mật khẩu", command=self.change_password_dialog,
            state="normal" if self.current_user else "disabled"
        )
        account_menu.add_command(
            label="Quản lý tài khoản", command=self.manage_accounts,
            state=state("user.manage")
        )
        account_menu.add_separator()
        account_menu.add_command(label="Đăng xuất", command=self.logout)
        menubar.add_cascade(label="Tài khoản", menu=account_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Hướng dẫn nhanh", command=self.show_help)
        help_menu.add_command(label="Giới thiệu", command=self.show_about)
        menubar.add_cascade(label="Trợ giúp", menu=help_menu)

        self.root.config(menu=menubar)
        self.menubar = menubar

    def confirm_exit(self):
        if messagebox.askyesno(
            "Thoát", "Bạn có chắc muốn thoát?", parent=self.root
        ):
            self.root.destroy()

    def backup_data(self):
        if not self.can("data.backup"):
            messagebox.showwarning("Không có quyền", "Chỉ Admin được sao lưu.", parent=self.root)
            return
        storages = (task_storage, project_storage, user_storage, log_storage)
        done = sum(1 for storage in storages if storage.backup())
        self.log("Sao lưu dữ liệu")
        messagebox.showinfo(
            "Sao lưu",
            f"Đã sao lưu {done}/{len(storages)} tệp dữ liệu vào:\n{BACKUP_DIR}",
            parent=self.root
        )

    def restore_data(self):
        """Khôi phục công việc, dự án, tài khoản từ bản sao lưu gần nhất (chỉ Admin)."""
        if not self.can("data.restore"):
            messagebox.showwarning("Không có quyền", "Chỉ Admin được khôi phục dữ liệu.", parent=self.root)
            return
        if not messagebox.askyesno(
            "Khôi phục dữ liệu",
            "Dữ liệu hiện tại sẽ được thay bằng bản sao lưu gần nhất.\nBạn có chắc chắn muốn tiếp tục?",
            parent=self.root
        ):
            return

        restored = 0
        for storage, reload in (
            (task_storage, self.task_manager.reload),
            (project_storage, self.project_manager.reload),
            (user_storage, auth_manager.reload),
        ):
            if storage.restore():
                restored += 1
            reload()

        if restored == 0:
            messagebox.showinfo(
                "Khôi phục dữ liệu",
                "Chưa có bản sao lưu nào. Hãy dùng Tệp > Sao lưu dữ liệu trước.",
                parent=self.root
            )
            return

        self.log("Khôi phục dữ liệu từ bản sao lưu")
        messagebox.showinfo("Khôi phục dữ liệu", f"Đã khôi phục {restored}/3 tệp dữ liệu.", parent=self.root)

        if auth_manager.current_user is None:       # tài khoản đang dùng không còn trong bản sao lưu
            messagebox.showinfo("Đăng nhập lại", "Vui lòng đăng nhập lại.", parent=self.root)
            if self.on_logout:
                self.on_logout()
            return

        self.refresh_project_list()
        self.refresh()

    def show_activity_log(self):
        """Cửa sổ xem nhật ký thay đổi: ai làm gì lúc nào (chỉ Admin)."""
        if not self.can("log.view"):
            messagebox.showwarning("Không có quyền", "Chỉ Admin được xem nhật ký.", parent=self.root)
            return

        win = tk.Toplevel(self.root)
        win.title("Nhật ký thay đổi")
        center_window(win, self.root, 760, 480)
        win.minsize(560, 320)
        win.configure(bg="white")
        win.transient(self.root)

        tk.Label(win, text="Nhật ký thay đổi", bg="white", fg=COLORS["text"],
                 font=(FONT_DISPLAY, 17, "bold")).pack(anchor="w", padx=20, pady=(16, 8))

        buttons = tk.Frame(win, bg="white")
        buttons.pack(side="bottom", fill="x", padx=20, pady=12)
        count_label = tk.Label(buttons, text="", bg="white", fg=COLORS["muted"])
        count_label.pack(side="left")
        tk.Button(buttons, text="Đóng", command=win.destroy, bg="#F0F1FB",
                  fg=COLORS["muted"], relief="flat", padx=14, pady=7).pack(side="right")

        wrap = tk.Frame(win, bg="white")
        wrap.pack(fill="both", expand=True, padx=20)
        tree = ttk.Treeview(wrap, columns=("time", "user", "action"), show="headings")
        for key, label, width in (("time", "Thời gian", 150), ("user", "Người dùng", 120),
                                  ("action", "Thao tác", 440)):
            tree.heading(key, text=label)
            tree.column(key, width=width, minwidth=80, anchor="w")
        ybar = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=ybar.set)
        tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        wrap.rowconfigure(0, weight=1)
        wrap.columnconfigure(0, weight=1)

        logs = [x for x in activity_log.get_all() if isinstance(x, dict)]
        for item in reversed(logs):                 # mới nhất ở trên cùng
            tree.insert("", "end", values=(
                item.get("time", ""), item.get("user", ""), item.get("action", "")))
        count_label.config(text=f"{len(logs)} dòng nhật ký")

    def show_help(self):
        messagebox.showinfo(
            "Hướng dẫn nhanh",
            "• Thêm công việc: nút \"+ Thêm công việc\".\n"
            "• Đổi cột: bấm ◀ / ▶ trên thẻ, hoặc kéo thả thẻ sang cột khác.\n"
            "• Sửa: nháy đúp vào thẻ.\n"
            "• Xem dạng bảng: nút \"Danh sách\".",
            parent=self.root
        )

    def show_about(self):
        messagebox.showinfo(
            "Giới thiệu",
            f"{config.APP_NAME}\nPhiên bản {config.APP_VERSION}",
            parent=self.root
        )

    def manage_accounts(self):
        """Cửa sổ quản lý tài khoản (chỉ Admin): xem, đổi vai trò, xóa."""
        if not self.can("user.manage"):
            messagebox.showwarning("Không có quyền", "Chỉ Admin được quản lý tài khoản.", parent=self.root)
            return

        win = tk.Toplevel(self.root)
        win.title("Quản lý tài khoản")
        center_window(win, self.root, 720, 460)
        win.minsize(600, 360)
        win.configure(bg="white")
        win.transient(self.root)
        win.grab_set()

        tk.Label(win, text="Quản lý tài khoản", bg="white", fg=COLORS["text"],
                 font=(FONT_DISPLAY, 17, "bold")).pack(anchor="w", padx=20, pady=(16, 8))

        buttons = tk.Frame(win, bg="white")
        buttons.pack(side="bottom", fill="x", padx=20, pady=12)

        wrap = tk.Frame(win, bg="white")
        wrap.pack(fill="both", expand=True, padx=20)
        columns = ("username", "full_name", "email", "role", "state")
        tree = ttk.Treeview(wrap, columns=columns, show="headings", selectmode="browse")
        for key, label, width in (("username", "Tên đăng nhập", 130),
                                  ("full_name", "Họ tên", 170),
                                  ("email", "Email", 220),
                                  ("role", "Vai trò", 90),
                                  ("state", "Trạng thái", 90)):
            tree.heading(key, text=label)
            tree.column(key, width=width, minwidth=70, anchor="w")
        ybar = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=ybar.set)
        tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        wrap.rowconfigure(0, weight=1)
        wrap.columnconfigure(0, weight=1)

        def load():
            tree.delete(*tree.get_children())
            for user in auth_manager.get_all_users():
                tree.insert("", "end", iid=user.username, values=(
                    user.username, user.full_name, user.email, user.role,
                    "Đã khóa" if user.locked else "Hoạt động"))

        def selected():
            picked = tree.selection()
            if not picked:
                messagebox.showinfo("Chưa chọn", "Hãy chọn một tài khoản trong danh sách.", parent=win)
                return None
            return picked[0]

        def toggle_role():
            username = selected()
            if not username:
                return
            user = auth_manager.get_user(username)
            new_role = "user" if user.role == "admin" else "admin"
            ok, message = auth_manager.change_role(username, new_role)
            (messagebox.showinfo if ok else messagebox.showerror)("Đổi vai trò", message, parent=win)
            load()

        def toggle_lock():
            username = selected()
            if not username:
                return
            user = auth_manager.get_user(username)
            ok, message = auth_manager.set_locked(username, not user.locked)
            (messagebox.showinfo if ok else messagebox.showerror)("Khóa tài khoản", message, parent=win)
            load()
            if tree.exists(username):          # giữ nguyên dòng đang chọn để bấm tiếp được
                tree.selection_set(username)

        def delete():
            username = selected()
            if not username:
                return
            if not messagebox.askyesno("Xác nhận xóa", f"Xóa tài khoản '{username}'?", parent=win):
                return
            ok, message = auth_manager.delete_user(username)
            if ok:
                # dọn dữ liệu liên quan: việc của người này về "chưa phân công", gỡ khỏi dự án
                moved = task_manager.unassign_user(username)
                self.project_manager.remove_member_everywhere(username)
                if moved:
                    message += f"\n{moved} công việc của tài khoản này đã chuyển về 'chưa phân công'."
                self.on_data_changed(f"Xóa tài khoản {username}")
            (messagebox.showinfo if ok else messagebox.showerror)("Xóa tài khoản", message, parent=win)
            load()

        tk.Button(buttons, text="Đổi vai trò (Admin ⇄ User)", command=toggle_role,
                  bg="#EEF0FF", fg=COLORS["blue"], relief="flat", padx=12, pady=7
                  ).pack(side="left")
        tk.Button(buttons, text="Khóa / Mở khóa", command=toggle_lock,
                  bg="#FFF2D9", fg=COLORS["text"], relief="flat", padx=12, pady=7
                  ).pack(side="left", padx=(8, 0))
        tk.Button(buttons, text="Xóa tài khoản", command=delete,
                  bg=COLORS["red_light"], fg=COLORS["red"], relief="flat", padx=12, pady=7
                  ).pack(side="left", padx=8)
        tk.Button(buttons, text="Đóng", command=win.destroy,
                  bg="#F0F1FB", fg=COLORS["muted"], relief="flat", padx=12, pady=7
                  ).pack(side="right")
        load()

    # -----------------------------------------------------
    # THANH ĐIỀU HƯỚNG
    # -----------------------------------------------------

    def create_header(self):
        header = tk.Frame(
            self.root,
            bg="white",
            height=78,
            highlightbackground="#E6E5F2",
            highlightthickness=1
        )
        header.pack(fill="x")
        header.pack_propagate(False)
        self.header = header

        brand = tk.Frame(header, bg="white")
        brand.pack(side="left", padx=25)

        tk.Label(
            brand,
            text="KANBAN",
            bg="white",
            fg="#7180C9",
            font=(FONT_DISPLAY, 23, "bold")
        ).pack(anchor="w")

        user_name = self.current_user.full_name if self.current_user else "bạn"

        tk.Label(
            brand,
            text=f"Xin chào, {user_name}! 👋",
            bg="white",
            fg="#8993C8",
            font=(FONT_BODY, 9, "bold")
        ).pack(anchor="w")

        tk.Label(
            header,
            text="Quản lý công việc",
            bg="white",
            fg=COLORS["text"],
            font=(FONT_BODY, 11)
        ).pack(side="left", padx=18)

        # Nút đổi mật khẩu và đăng xuất
        if self.current_user is not None:
            tk.Button(
                header,
                text="Đổi mật khẩu",
                bg="#F0F1FB",
                fg=COLORS["blue"],
                activebackground="#E5E8FC",
                activeforeground=COLORS["blue"],
                relief="flat",
                cursor="hand2",
                font=(FONT_BODY, 9, "bold"),
                command=self.change_password_dialog,
                padx=12,
                pady=6
            ).pack(side="right", padx=(8, 0))

            tk.Button(
                header,
                text="Đăng xuất",
                bg="#F0F1FB",
                fg=COLORS["muted"],
                activebackground=COLORS["red_light"],
                activeforeground=COLORS["red"],
                relief="flat",
                cursor="hand2",
                font=(FONT_BODY, 9, "bold"),
                command=self.logout,
                padx=12,
                pady=6
            ).pack(side="right", padx=(8, 25))

        role_text = "ADMIN" if (
            self.current_user and self.current_user.is_admin()
        ) else "WORKSPACE"

        tk.Label(
            header,
            text=role_text,
            bg="#EEF0FF",
            fg=COLORS["blue"],
            font=(FONT_BODY, 9, "bold"),
            padx=12,
            pady=6
        ).pack(side="right", padx=(25 if self.current_user is None else 0, 0))

    # -----------------------------------------------------
    # KHU VỰC LÀM VIỆC
    # -----------------------------------------------------

    def create_workspace(self):
        workspace = tk.Frame(
            self.root,
            bg="#DCEFEA",
            highlightbackground="#FFFFFF",
            highlightthickness=1
        )
        workspace.pack(fill="both", expand=True, padx=30, pady=22)
        self.workspace = workspace

        self.create_sidebar(workspace)

        self.content = tk.Frame(workspace, bg="#FBFAFF")
        self.content.pack(side="left", fill="both", expand=True, padx=(15, 0))

        self.create_toolbar()
        self.create_project_info()
        # Giữ các label thông tin dự án để những chức năng hiện có vẫn cập nhật được,
        # nhưng ẩn banner riêng để dành diện tích cho bảng Kanban.
        self.project_info.pack_forget()
        self.create_statistics()
        self.create_board()
        self.create_chart()

    # -----------------------------------------------------
    # SIDEBAR
    # -----------------------------------------------------

    def create_sidebar(self, parent):
        sidebar = tk.Frame(parent, bg="#F0EEFB", width=205)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        self.nav_buttons = {}
        self.active_nav = "board"

        tk.Label(
            sidebar,
            text="MENU",
            bg="#F0EEFB",
            fg=COLORS["muted"],
            font=(FONT_BODY, 9, "bold")
        ).pack(anchor="w", padx=18, pady=(22, 12))

        self.sidebar_button(sidebar, "▦   Tổng quan", self.show_overview, key="overview")
        self.sidebar_button(sidebar, "▤   Bảng công việc", self.show_board, key="board")
        self.sidebar_button(sidebar, "▧   Dự án", self.show_projects, key="projects")

        tk.Frame(sidebar, bg=COLORS["border"], height=1).pack(fill="x", padx=15, pady=18)

        tk.Label(
            sidebar,
            text="DỰ ÁN CỦA BẠN",
            bg="#F0EEFB",
            fg=COLORS["muted"],
            font=(FONT_BODY, 8, "bold")
        ).pack(anchor="w", padx=18, pady=5)

        self.project_list = tk.Frame(sidebar, bg="#F0EEFB")
        self.project_list.pack(fill="x", padx=10)

        if self.can("project.manage"):
            tk.Button(
                sidebar,
                text="+ Tạo dự án mới",
                bg="#E8EAFE",
                fg=COLORS["blue"],
                relief="flat",
                cursor="hand2",
                command=self.add_project
            ).pack(fill="x", padx=12, pady=15, ipady=7)

    def sidebar_button(self, parent, text, command, key=None):
        active = key == self.active_nav
        button = tk.Button(
            parent,
            text=text,
            bg="#E5E8FC" if active else "#F0EEFB",
            fg=COLORS["blue"] if active else COLORS["text"],
            activebackground="#E5E8FC",
            activeforeground=COLORS["blue"],
            relief="flat",
            anchor="w",
            font=(FONT_BODY, 10, "bold" if active else "normal"),
            cursor="hand2",
            command=command,
            padx=14,
            pady=11,
            bd=0,
            highlightthickness=0
        )
        button.pack(fill="x", padx=9, pady=3)
        if key:
            self.nav_buttons[key] = button
        button.bind("<Enter>", lambda _e, b=button: b.configure(
            bg="#E5E8FC", fg=COLORS["blue"]
        ))
        button.bind("<Leave>", lambda _e, b=button, k=key: self._restore_nav_button(b, k))
        return button

    def _restore_nav_button(self, button, key):
        active = key == self.active_nav
        button.configure(
            bg="#E5E8FC" if active else "#F0EEFB",
            fg=COLORS["blue"] if active else COLORS["text"],
            font=(FONT_BODY, 10, "bold" if active else "normal")
        )

    def set_active_nav(self, key):
        self.active_nav = key
        for button_key, button in self.nav_buttons.items():
            self._restore_nav_button(button, button_key)

    # -----------------------------------------------------
    # THANH CÔNG CỤ
    # -----------------------------------------------------

    def create_toolbar(self):
        toolbar = tk.Frame(self.content, bg="white")
        toolbar.pack(fill="x", pady=(15, 10))

        left = tk.Frame(toolbar, bg="white")
        left.pack(side="left")

        tk.Label(
            left,
            text="Không gian làm việc",
            bg="white",
            fg=COLORS["text"],
            font=(FONT_DISPLAY, 20, "bold")
        ).pack(anchor="w")

        tk.Label(
            left,
            text="Theo dõi và quản lý tiến độ công việc · kéo thả thẻ để đổi trạng thái",
            bg="white",
            fg=COLORS["muted"],
            font=(FONT_BODY, 9)
        ).pack(anchor="w", pady=4)

        right = tk.Frame(toolbar, bg="white")
        right.pack(side="right")

        tk.Button(
            right,
            text="☷ Danh sách",
            bg="#EEF0FF",
            fg=COLORS["blue"],
            activebackground="#E5E8FC",
            relief="flat",
            cursor="hand2",
            font=(FONT_BODY, 9, "bold"),
            command=self.show_task_table,
            padx=10,
            pady=9
        ).pack(side="right", padx=(8, 0))

        # Nút thêm công việc - hiển thị cho mọi người dùng
        tk.Button(
            right,
            text="+ Thêm công việc",
            bg=COLORS["blue"],
            fg="white",
            activebackground="#5D72C8",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            font=(FONT_BODY, 9, "bold"),
            command=self.add_task,
            padx=12,
            pady=9
        ).pack(side="right", padx=(8, 0))

        # Các chức năng bổ sung được gom vào menu để không thay đổi bố cục chính.
        utility_menu = tk.Menubutton(
            right,
            text="Tiện ích ▾",
            bg="#F0F1FB",
            fg=COLORS["text"],
            activebackground="#E5E8FC",
            relief="flat",
            cursor="hand2",
            font=(FONT_BODY, 9, "bold"),
            padx=10,
            pady=9
        )
        utility_menu.pack(side="right", padx=(8, 0))
        utility_menu.menu = tk.Menu(utility_menu, tearoff=0)
        utility_menu.configure(menu=utility_menu.menu)
        if self.can("data.import"):
            utility_menu.menu.add_command(
                label="Cập nhật dữ liệu từ API", command=self.import_api_tasks
            )
            utility_menu.menu.add_command(
                label="Tạo dữ liệu mẫu", command=self.add_sample_tasks
            )
            utility_menu.menu.add_separator()
        utility_menu.menu.add_command(label="Xuất báo cáo CSV", command=self.export_csv)
        utility_menu.menu.add_command(label="Xuất dữ liệu JSON", command=self.export_json)
        utility_menu.menu.add_command(label="Xuất báo cáo tổng hợp TXT", command=self.export_txt)

        search = tk.Frame(
            right,
            bg="#F0F1FB",
            highlightbackground="#E6E5F2",
            highlightthickness=1
        )
        search.pack(side="right")

        tk.Label(
            search,
            text="⌕",
            bg="#F0F1FB",
            fg=COLORS["muted"],
            font=(FONT_BODY, 14)
        ).pack(side="left", padx=7)

        tk.Entry(
            search,
            textvariable=self.search_var,
            bg="#F0F1FB",
            fg=COLORS["text"],
            relief="flat",
            width=19,
            font=(FONT_BODY, 9)
        ).pack(side="left", ipady=8, padx=5)

        self.search_var.trace_add("write", lambda *_: self.refresh())



    # -----------------------------------------------------
    # THÔNG TIN DỰ ÁN
    # -----------------------------------------------------

    def create_project_info(self):
        info = RoundedPanel(self.content, bg="#F2EFFB", radius=18, padding=2)
        info.pack(fill="x", pady=8)
        self.project_info = info

        self.project_title = tk.Label(
            info.body,
            text="Tất cả công việc",
            bg="#F2EFFB",
            fg=COLORS["text"],
            font=(FONT_DISPLAY, 15, "bold")
        )
        self.project_title.pack(anchor="w", padx=15, pady=(12, 3))

        self.project_description = tk.Label(
            info.body,
            text="Quản lý các công việc trong không gian làm việc",
            bg="#F2EFFB",
            fg=COLORS["muted"],
            font=(FONT_BODY, 9)
        )
        self.project_description.pack(anchor="w", padx=15, pady=(0, 12))

    
    # -----------------------------------------------------
    # THỐNG KÊ
    # -----------------------------------------------------

    def create_statistics(self):
        stats_frame = tk.Frame(self.content, bg="#FBFAFF")
        stats_frame.pack(fill="x", pady=(3, 8))

        self.stat_labels = {}

        items = [
            ("total", "Tổng công việc", "✦", COLORS["blue"], "#EEF0FF"),
            ("todo", "Cần làm", "○", COLORS["yellow"], "#FFF2D9"),
            ("doing", "Đang làm", "◷", "#7186D8", "#EEF0FF"),
            ("done", "Hoàn thành", "✓", COLORS["green"], "#E0F4ED"),
            ("overdue", "Quá hạn", "!", COLORS["red"], "#FCE8ED")
        ]

        for index, (key, title, symbol, color, tint) in enumerate(items):
            stats_frame.grid_columnconfigure(index, weight=1, uniform="stats")

            card = RoundedPanel(
                stats_frame,
                bg="white",
                radius=16,
                padding=2
            )
            card.grid(
                row=0,
                column=index,
                sticky="nsew",
                padx=5,
                pady=3
            )

            card.configure(cursor="hand2")

            top = tk.Frame(card.body, bg="white")
            top.pack(fill="x", padx=10, pady=(10, 3))

            icon_label = tk.Label(
                top,
                text=symbol,
                bg=tint,
                fg=color,
                font=(FONT_BODY, 11, "bold"),
                width=3,
                pady=4,
                cursor="hand2"
            )
            icon_label.pack(side="left")

            title_label = tk.Label(
                top,
                text=title,
                bg="white",
                fg=COLORS["muted"],
                font=(FONT_BODY, 9, "bold"),
                cursor="hand2"
            )
            title_label.pack(side="left", padx=6)

            count_label = tk.Label(
                card.body,
                text="0",
                bg="white",
                fg=color,
                font=(FONT_DISPLAY, 21, "bold"),
                cursor="hand2"
            )
            count_label.pack(anchor="w", padx=12, pady=(0, 9))

            self.stat_labels[key] = count_label

            # Nhấn vào bất kỳ vị trí nào trên thẻ đều mở danh sách
            for widget in (card, card.body, top, icon_label,
                           title_label, count_label):
                widget.bind(
                    "<Button-1>",
                    lambda event, k=key: self.show_filtered_tasks(k)
                )
                widget.configure(cursor="hand2")

    def show_filtered_tasks(self, filter_key=None):
        """Hiển thị danh sách công việc theo thẻ thống kê."""

        titles = {
            "total": "Tất cả công việc",
            "todo": "Danh sách công việc cần làm",
            "doing": "Danh sách công việc đang thực hiện",
            "done": "Danh sách công việc đã hoàn thành",
            "overdue": "Danh sách công việc quá hạn",
            None: "Danh sách công việc"
        }

        tasks = self.get_visible_tasks()

        if filter_key == "todo":
            tasks = [t for t in tasks if t.status == "todo"]
        elif filter_key == "doing":
            tasks = [t for t in tasks if t.status == "doing"]
        elif filter_key == "done":
            tasks = [t for t in tasks if t.status == "done"]
        elif filter_key == "overdue":
            tasks = [t for t in tasks if t.is_overdue()]

        window = tk.Toplevel(self.root)
        window.title(titles.get(filter_key, "Danh sách công việc"))
        center_window(window, self.root, 1100, 600)
        window.minsize(800, 450)
        window.configure(bg="#FBFAFF")

        heading = tk.Frame(window, bg="#FBFAFF")
        heading.pack(fill="x", padx=22, pady=(18, 10))

        tk.Label(
            heading,
            text=titles.get(filter_key, "Danh sách công việc"),
            bg="#FBFAFF",
            fg=COLORS["text"],
            font=(FONT_DISPLAY, 17, "bold")
        ).pack(anchor="w")

        tk.Label(
            heading,
            text=f"Tìm thấy {len(tasks)} công việc",
            bg="#FBFAFF",
            fg=COLORS["muted"],
            font=(FONT_BODY, 9)
        ).pack(anchor="w", pady=(4, 0))

        table_wrap = tk.Frame(window, bg="white")
        table_wrap.pack(
            fill="both",
            expand=True,
            padx=22,
            pady=(5, 20)
        )

        columns = (
            "id", "title", "project", "assignee",
            "status", "priority", "due_date"
        )

        tree = ttk.Treeview(
            table_wrap,
            columns=columns,
            show="headings"
        )

        headers = {
            "id": ("Mã công việc", 100),
            "title": ("Tên công việc", 260),
            "project": ("Dự án", 160),
            "assignee": ("Người phụ trách", 145),
            "status": ("Trạng thái", 125),
            "priority": ("Mức ưu tiên", 110),
            "due_date": ("Hạn chót", 110)
        }

        for key, (label, width) in headers.items():
            tree.heading(key, text=label)
            tree.column(key, width=width, minwidth=70, anchor="w")

        ybar = ttk.Scrollbar(
            table_wrap,
            orient="vertical",
            command=tree.yview
        )
        xbar = ttk.Scrollbar(
            table_wrap,
            orient="horizontal",
            command=tree.xview
        )

        tree.configure(
            yscrollcommand=ybar.set,
            xscrollcommand=xbar.set
        )

        tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")

        table_wrap.rowconfigure(0, weight=1)
        table_wrap.columnconfigure(0, weight=1)

        for index, task in enumerate(tasks):
            project = self.project_manager.get_by_id(task.project_id)

            tree.insert(
                "",
                "end",
                iid=f"task_{index}",
                values=(
                    task.id,
                    task.title,
                    project.name if project else "(Không còn dự án)",
                    task.assignee or "—",
                    STATUSES.get(task.status, task.status),
                    PRIORITIES.get(task.priority, task.priority),
                    task.due_date or "—"
                )
            )

        if not tasks:
            tk.Label(
                table_wrap,
                text="Không có công việc nào thuộc danh mục này.",
                bg="white",
                fg=COLORS["muted"],
                font=(FONT_BODY, 10)
            ).place(relx=0.5, rely=0.5, anchor="center")


    def create_board(self):
        board = tk.Frame(self.content, bg="#FBFAFF")
        self.board = board

        self.columns = {}
        settings = [
            ("todo", "CẦN LÀM"),
            ("doing", "ĐANG THỰC HIỆN"),
            ("done", "HOÀN THÀNH")
        ]

        for status, title in settings:
            shell = RoundedPanel(board, bg="#EDF0FA", radius=18, padding=2)
            shell.pack(side="left", fill="both", expand=True, padx=4, pady=2)
            column = shell.body
            palette = STATUS_STYLES[status]

            tk.Frame(column, bg=palette["accent"], height=4).pack(fill="x")

            heading = tk.Frame(column, bg="#EDF0FA")
            heading.pack(fill="x", padx=12, pady=(9, 7))

            title_group = tk.Frame(heading, bg="#EDF0FA")
            title_group.pack(side="left")

            tk.Label(
                title_group, text=palette["icon"], bg=palette["tint"],
                fg=palette["accent"], font=(FONT_BODY, 11, "bold"),
                width=3, pady=3
            ).pack(side="left", padx=(0, 9))

            tk.Label(
                title_group, text=title, bg="#EDF0FA",
                fg=COLORS["text"], font=(FONT_DISPLAY, 12, "bold")
            ).pack(side="left")

            count = tk.Label(
                heading, text="0", bg=palette["tint"],
                fg=palette["accent"], font=(FONT_BODY, 9, "bold"),
                padx=9, pady=4
            )
            count.pack(side="right")

            body_area = tk.Frame(column, bg="#EDF0FA")
            body_area.pack(fill="both", expand=True, padx=(5, 4), pady=(0, 5))

            canvas = tk.Canvas(
                body_area, bg="#EDF0FA", highlightthickness=0,
                bd=0, yscrollincrement=24
            )
            scrollbar = HoverScrollbar(body_area, command=canvas.yview, bg="#EDF0FA")
            inner = tk.Frame(canvas, bg="#EDF0FA")
            window_id = canvas.create_window((0, 0), window=inner, anchor="nw")

            inner.bind(
                "<Configure>",
                lambda event, c=canvas: c.configure(scrollregion=c.bbox("all"))
            )
            canvas.bind(
                "<Configure>",
                lambda event, c=canvas, w=window_id: c.itemconfigure(w, width=event.width)
            )
            canvas.configure(yscrollcommand=scrollbar.set)

            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y", padx=(1, 0))

            self.columns[status] = {
                "frame": inner,
                "count": count,
                "canvas": canvas,
                "scrollbar": scrollbar,
                "shell": shell
            }
    def _on_mousewheel(self, event):
        #"""Cuộn cột Kanban theo vị trí con trỏ chuột."""

        x = event.x_root
        y = event.y_root
        target_canvas = None

        for column in self.columns.values():
            canvas = column["canvas"]

            if not canvas.winfo_ismapped():
                continue

            left = canvas.winfo_rootx()
            top = canvas.winfo_rooty()
            right = left + canvas.winfo_width()
            bottom = top + canvas.winfo_height()

            if left <= x <= right and top <= y <= bottom:
                target_canvas = canvas
                break

        if target_canvas is None:
            return "break"

        if getattr(event, "num", None) == 4:
            direction = -1
            units = 3
        elif getattr(event, "num", None) == 5:
            direction = 1
            units = 3
        else:
            delta = getattr(event, "delta", 0)

            if delta == 0:
                return "break"

            direction = -1 if delta > 0 else 1
            units = max(1, round(abs(delta) / 120 * 3))

        target_canvas.yview_scroll(direction * units, "units")
        return "break"



    # ---- hỗ trợ kéo thả ----

    def column_at(self, x_root, y_root):
        """Trả về trạng thái của cột đang nằm dưới tọa độ màn hình (hoặc None)."""
        if not self.board.winfo_ismapped():
            return None

        for status, column in self.columns.items():
            shell = column["shell"]
            left, top = shell.winfo_rootx(), shell.winfo_rooty()
            if (left <= x_root <= left + shell.winfo_width()
                    and top <= y_root <= top + shell.winfo_height()):
                return status
        return None

    def highlight_column(self, status):
        for key, column in self.columns.items():
            color = STATUS_STYLES[key]["accent"] if key == status else None
            column["shell"].set_outline(color)

    # -----------------------------------------------------
    # BIỂU ĐỒ (trang Tổng quan)
    # -----------------------------------------------------

    def create_chart(self):
        self.chart = StatsChart(self.content)

    def _show_view(self, view):
        self.view = view
        self.board.pack_forget()
        self.chart.pack_forget()

        if view == "overview":
            self.chart.pack(fill="both", expand=True, padx=5, pady=(8, 4))
        else:
            self.board.pack(fill="both", expand=True, pady=(3, 0))

    # -----------------------------------------------------
    # CẬP NHẬT GIAO DIỆN
    # -----------------------------------------------------

    
    def show_task_table(self):
        """Hiển thị danh sách công việc dạng bảng, có chức năng tìm kiếm và lọc."""
        window = tk.Toplevel(self.root)
        window.title("Danh sách công việc")
        center_window(window, self.root, 1100, 650)
        window.minsize(850, 500)
        window.configure(bg="white")

        # =========================
        # TIÊU ĐỀ
        # =========================
        heading = tk.Frame(window, bg="white")
        heading.pack(fill="x", padx=20, pady=(16, 10))

        tk.Label(
            heading,
            text="Danh sách công việc",
            bg="white",
            fg=COLORS["text"],
            font=(FONT_DISPLAY, 17, "bold")
        ).pack(side="left")

        # =========================
        # KHU VỰC BỘ LỌC
        # =========================
        filter_frame = tk.Frame(
            window,
            bg="#F7F7FC",
            highlightbackground=COLORS["border"],
            highlightthickness=1
        )
        filter_frame.pack(fill="x", padx=20, pady=(0, 12))

        # Dữ liệu công việc và dự án
        all_tasks = self.task_manager.get_all()
        projects = self.project_manager.get_all()

        project_options = {
            f"{project.id} - {project.name}": project.id
            for project in projects
        }

        assignees = sorted({
            task.assignee.strip()
            for task in all_tasks
            if task.assignee and task.assignee.strip()
        }, key=str.casefold)

        labels = sorted({
            label for task in all_tasks for label in task.labels
        }, key=str.casefold)

        # Các kiểu sắp xếp: nhãn hiển thị -> (trường, đảo chiều)
        sort_options = {
            "Mặc định (theo mã)": ("id", False),
            "Hạn chót gần nhất": ("due_date", False),
            "Ưu tiên cao trước": ("priority", False),
            "Trạng thái": ("status", False),
            "Tên A → Z": ("title", False),
            "Người phụ trách": ("assignee", False),
        }

        # Biến lưu giá trị bộ lọc
        search_var = tk.StringVar()
        label_var = tk.StringVar(value="Tất cả nhãn")
        sort_var = tk.StringVar(value="Mặc định (theo mã)")
        project_var = tk.StringVar(value="Tất cả dự án")
        assignee_var = tk.StringVar(value="Tất cả người phụ trách")
        status_var = tk.StringVar(value="Tất cả trạng thái")
        priority_var = tk.StringVar(value="Tất cả độ ưu tiên")

        # Dòng 1: Tìm kiếm
        search_row = tk.Frame(filter_frame, bg="#F7F7FC")
        search_row.pack(fill="x", padx=12, pady=(12, 7))

        tk.Label(
            search_row,
            text="Tìm kiếm:",
            bg="#F7F7FC",
            fg=COLORS["text"],
            font=(FONT_BODY, 9, "bold")
        ).pack(side="left", padx=(0, 8))

        search_entry = tk.Entry(
            search_row,
            textvariable=search_var,
            font=(FONT_BODY, 10),
            relief="solid",
            bd=1,
            bg="white"
        )
        search_entry.pack(side="left", fill="x", expand=True, ipady=6)

        # Dòng 2: Các bộ lọc
        filter_row = tk.Frame(filter_frame, bg="#F7F7FC")
        filter_row.pack(fill="x", padx=12, pady=(5, 7))

        def create_filter(parent, label, variable, values, width=20):
            group = tk.Frame(parent, bg="#F7F7FC")
            group.pack(side="left", fill="x", expand=True, padx=(0, 8))

            tk.Label(
                group,
                text=label,
                bg="#F7F7FC",
                fg=COLORS["text"],
                font=(FONT_BODY, 8, "bold")
            ).pack(anchor="w", pady=(0, 4))

            combo = ttk.Combobox(
                group,
                textvariable=variable,
                values=values,
                state="readonly",
                width=width
            )
            combo.pack(fill="x")
            return combo

        project_combo = create_filter(
            filter_row,
            "Dự án",
            project_var,
            ["Tất cả dự án"] + list(project_options.keys())
        )

        assignee_combo = create_filter(
            filter_row,
            "Người phụ trách",
            assignee_var,
            ["Tất cả người phụ trách"] + assignees
        )

        status_combo = create_filter(
            filter_row,
            "Trạng thái",
            status_var,
            ["Tất cả trạng thái"] + list(STATUSES.values())
        )

        priority_combo = create_filter(
            filter_row,
            "Độ ưu tiên",
            priority_var,
            ["Tất cả độ ưu tiên"] + list(PRIORITIES.values())
        )

        # Nút xóa bộ lọc
        clear_button = tk.Button(
            filter_row,
            text="Xóa bộ lọc",
            bg="#FCE8ED",
            fg=COLORS["red"],
            activebackground="#F8DDE4",
            relief="flat",
            cursor="hand2",
            font=(FONT_BODY, 9, "bold"),
            command=lambda: clear_filters(),
            padx=12,
            pady=7
        )
        clear_button.pack(side="right", padx=(3, 0), pady=(17, 0))

        # Dòng 3: lọc theo nhãn và sắp xếp
        extra_row = tk.Frame(filter_frame, bg="#F7F7FC")
        extra_row.pack(fill="x", padx=12, pady=(0, 12))

        label_combo = create_filter(
            extra_row, "Nhãn", label_var, ["Tất cả nhãn"] + labels
        )
        sort_combo = create_filter(
            extra_row, "Sắp xếp theo", sort_var, list(sort_options.keys())
        )

        # =========================
        # BẢNG DANH SÁCH CÔNG VIỆC
        # =========================
        table_wrap = tk.Frame(window, bg="white")
        table_wrap.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=(0, 10)
        )

        columns = (
            "id",
            "title",
            "project",
            "assignee",
            "status",
            "priority",
            "due_date"
        )

        tree = ttk.Treeview(
            table_wrap,
            columns=columns,
            show="headings",
            height=18
        )

        headers = {
            "id": ("Mã", 75),
            "title": ("Tên công việc", 250),
            "project": ("Dự án", 170),
            "assignee": ("Người phụ trách", 145),
            "status": ("Trạng thái", 120),
            "priority": ("Độ ưu tiên", 100),
            "due_date": ("Hạn chót", 110)
        }

        for key, (label, width) in headers.items():
            tree.heading(key, text=label)
            tree.column(
                key,
                width=width,
                minwidth=65,
                anchor="w"
            )

        ybar = ttk.Scrollbar(
            table_wrap,
            orient="vertical",
            command=tree.yview
        )

        xbar = ttk.Scrollbar(
            table_wrap,
            orient="horizontal",
            command=tree.xview
        )

        tree.configure(
            yscrollcommand=ybar.set,
            xscrollcommand=xbar.set
        )

        tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")

        table_wrap.rowconfigure(0, weight=1)
        table_wrap.columnconfigure(0, weight=1)

        # Tô màu dòng: quá hạn (đỏ) được ưu tiên hơn màu theo mức ưu tiên
        tree.tag_configure("overdue", background=COLORS["red_light"], foreground=COLORS["red"])
        tree.tag_configure("high", foreground=COLORS["red"])
        tree.tag_configure("medium", foreground=COLORS["yellow"])
        tree.tag_configure("low", foreground=COLORS["green"])

        # Dòng thông báo khi tìm không ra kết quả
        empty_label = tk.Label(
            tree, text="Không tìm thấy kết quả", bg="white",
            fg=COLORS["muted"], font=(FONT_BODY, 12, "bold")
        )

        # Nút Sửa / Xóa: chỉ bật khi đã chọn một dòng (<<TreeviewSelect>>)
        def refresh_all(action=None):
            self.on_data_changed(action)
            apply_filters()

        def selected_task():
            picked = tree.selection()
            return self.task_manager.get_by_id(picked[0]) if picked else None

        def edit_selected(_event=None):
            task = selected_task()
            if task:
                TaskForm(window, refresh_all, task)

        def delete_selected():
            task = selected_task()
            if not task:
                return
            if not auth_manager.can_delete_task(task):
                messagebox.showwarning(
                    "Không có quyền",
                    "Bạn chỉ được xóa công việc do chính mình tạo.",
                    parent=window
                )
                return
            if not messagebox.askyesno(
                "Xác nhận xóa", f"Bạn có muốn xóa công việc '{task.title}'?",
                parent=window
            ):
                return
            try:
                self.task_manager.delete_task(task.id)
                refresh_all(f"Xóa công việc {task.id}")
            except (ValueError, OSError) as error:
                messagebox.showerror("Lỗi", str(error), parent=window)

        def comment_selected():
            task = selected_task()
            if task:
                CommentDialog(window, task, refresh_all)

        delete_button = tk.Button(
            heading, text="Xóa", state="disabled", command=delete_selected,
            bg=COLORS["red_light"], fg=COLORS["red"], relief="flat",
            cursor="hand2", font=(FONT_BODY, 9, "bold"), padx=14, pady=6
        )
        delete_button.pack(side="right", padx=(6, 0))
        edit_button = tk.Button(
            heading, text="Sửa", state="disabled", command=edit_selected,
            bg="#EEF0FF", fg=COLORS["blue"], relief="flat",
            cursor="hand2", font=(FONT_BODY, 9, "bold"), padx=14, pady=6
        )
        edit_button.pack(side="right")
        comment_button = tk.Button(
            heading, text="Bình luận", state="disabled", command=comment_selected,
            bg="#F0F1FB", fg=COLORS["muted"], relief="flat",
            cursor="hand2", font=(FONT_BODY, 9, "bold"), padx=14, pady=6
        )
        comment_button.pack(side="right", padx=(0, 6))

        def on_select(_event=None):
            state = "normal" if tree.selection() else "disabled"
            edit_button.config(state=state)
            delete_button.config(state=state)
            comment_button.config(state=state)

        tree.bind("<<TreeviewSelect>>", on_select)
        tree.bind("<Double-Button-1>", edit_selected)

        # =========================
        # CẬP NHẬT DỮ LIỆU THEO BỘ LỌC
        # =========================
        result_label = tk.Label(
            window,
            text="",
            bg="white",
            fg=COLORS["muted"],
            font=(FONT_BODY, 9)
        )
        result_label.pack(anchor="w", padx=22, pady=(0, 12))

        def apply_filters(*args):
            keyword = search_var.get().strip().casefold()
            selected_project = project_var.get()
            selected_assignee = assignee_var.get()
            selected_status = status_var.get()
            selected_priority = priority_var.get()

            # Lọc / sắp xếp nghiệp vụ nằm trong TaskManager; giao diện chỉ đổi nhãn hiển thị -> mã
            tasks = self.task_manager.get_all()
            status_key = next((k for k, v in STATUSES.items() if v == selected_status), "")
            priority_key = next((k for k, v in PRIORITIES.items() if v == selected_priority), "")
            matched = self.task_manager.find(
                keyword=keyword,
                assignee="" if selected_assignee == "Tất cả người phụ trách" else selected_assignee,
                status=status_key,
                priority=priority_key,
                label="" if label_var.get() == "Tất cả nhãn" else label_var.get(),
                project_id=(project_options.get(selected_project, "")
                            if selected_project != "Tất cả dự án" else ""),
            )
            sort_field, sort_reverse = sort_options.get(sort_var.get(), ("id", False))
            matched = self.task_manager.sort_tasks(matched, sort_field, sort_reverse)

            filtered_tasks = []
            for task in matched:
                project = self.project_manager.get_by_id(task.project_id)
                project_name = (
                    f"{task.project_id} - {project.name}"
                    if project else "(Không còn dự án)"
                )
                filtered_tasks.append((task, project_name))

            # Xóa dữ liệu cũ trên bảng
            for item in tree.get_children():
                tree.delete(item)

            # Hiển thị dữ liệu sau khi lọc
            for task, project_name in filtered_tasks:
                tree.insert(
                    "",
                    "end",
                    iid=str(task.id),
                    tags=(("overdue",) if task.is_overdue() else (task.priority,)),
                    values=(
                        task.id,
                        task.title,
                        project_name,
                        task.assignee or "—",
                        STATUSES.get(task.status, task.status),
                        PRIORITIES.get(task.priority, task.priority),
                        task.due_date or "—"
                    )
                )

            result_label.config(
                text=f"Hiển thị {len(filtered_tasks)} / {len(tasks)} công việc"
            )
            on_select()
            if filtered_tasks:
                empty_label.place_forget()
            else:
                empty_label.place(relx=0.5, rely=0.4, anchor="center")

        # =========================
        # XÓA TOÀN BỘ BỘ LỌC
        # =========================
        def clear_filters():
            search_var.set("")
            project_var.set("Tất cả dự án")
            assignee_var.set("Tất cả người phụ trách")
            status_var.set("Tất cả trạng thái")
            priority_var.set("Tất cả độ ưu tiên")
            label_var.set("Tất cả nhãn")
            sort_var.set("Mặc định (theo mã)")
            apply_filters()

        # Gõ chữ đến đâu lọc đến đó
        search_entry.bind("<KeyRelease>", apply_filters)

        # Tự động lọc khi thay đổi Combobox
        for combo in (
            project_combo,
            assignee_combo,
            status_combo,
            priority_combo,
            label_combo,
            sort_combo
        ):
            combo.bind("<<ComboboxSelected>>", apply_filters)

        # Hiển thị dữ liệu lần đầu
        apply_filters()
        search_entry.focus_set()


    def get_visible_tasks(self):
        """Công việc theo dự án đang chọn và từ khóa tìm kiếm (logic nằm ở TaskManager.find)."""
        return self.task_manager.find(
            keyword=self.search_var.get(),
            project_id=self.selected_project_id or ""
        )

    def refresh(self):
        tasks = self.get_visible_tasks()

        stats = self.task_manager.statistics(tasks)

        for key, label in self.stat_labels.items():
            label.config(text=str(stats[key]))

        priority_counts = {
            key: sum(1 for t in tasks if t.priority == key)
            for key in PRIORITIES
        }
        self.chart.update_statistics(stats, priority_counts)

        for status in STATUSES:
            column = self.columns[status]
            frame = column["frame"]

            for widget in frame.winfo_children():
                widget.destroy()

            status_tasks = [task for task in tasks if task.status == status]
            column["count"].config(text=str(len(status_tasks)))

            for task in status_tasks:
                TaskCard(frame, task, self)

            if not status_tasks:
                self.show_empty_state(frame, status)

            column["canvas"].yview_moveto(0)

        self.refresh_project_list()

    def show_empty_state(self, parent, status):
        """Hiển thị trạng thái rỗng có chủ đích, tránh cảm giác cột bị bỏ trống."""
        empty_info = {
            "todo": ("○", "Chưa có việc cần làm", "Các công việc mới sẽ xuất hiện tại đây."),
            "doing": ("◷", "Chưa có việc đang làm", "Kéo một thẻ vào đây khi bắt đầu làm."),
            "done": ("✓", "Chưa có việc hoàn thành", "Những việc đã xong sẽ được lưu ở đây.")
        }
        symbol, title, subtitle = empty_info.get(
            status, ("✦", "Chưa có công việc", "Công việc sẽ xuất hiện tại đây.")
        )
        palette = STATUS_STYLES.get(status, {"tint": "#EEF0FF", "accent": COLORS["blue"]})

        wrap = tk.Frame(parent, bg="#EDF0FA")
        wrap.pack(fill="x", pady=(45, 18), padx=12)

        tk.Label(
            wrap, text=symbol, bg=palette["tint"], fg=palette["accent"],
            font=(FONT_DISPLAY, 19, "bold"), width=3, pady=8
        ).pack(pady=(0, 12))

        tk.Label(
            wrap, text=title, bg="#EDF0FA", fg=COLORS["text"],
            font=(FONT_BODY, 10, "bold")
        ).pack()

        tk.Label(
            wrap, text=subtitle, bg="#EDF0FA", fg=COLORS["muted"],
            font=(FONT_BODY, 8), wraplength=250, justify="center"
        ).pack(pady=(5, 0))

    # -----------------------------------------------------
    # DANH SÁCH DỰ ÁN
    # -----------------------------------------------------

    def refresh_project_list(self):
        for widget in self.project_list.winfo_children():
            widget.destroy()

        projects = self.project_manager.get_all()
        if not projects:
            tk.Label(
                self.project_list, text="Chưa có dự án", bg="#F0EEFB",
                fg=COLORS["muted"], font=(FONT_BODY, 9)
            ).pack(anchor="w", padx=10, pady=8)
            return

        for project in projects:
            selected = project.id == self.selected_project_id
            item = tk.Frame(self.project_list, bg="#E5E8FC" if selected else "#F0EEFB")
            item.pack(fill="x", pady=2)
            tk.Button(
                item, text=f"▸  {project.name}",
                bg="#E5E8FC" if selected else "#F0EEFB",
                fg=COLORS["blue"] if selected else COLORS["text"],
                font=(FONT_BODY, 9, "bold" if selected else "normal"),
                relief="flat", anchor="w", cursor="hand2",
                command=lambda p=project: self.root.after_idle(lambda: self.select_project(p)),
                padx=8, pady=7
            ).pack(side="left", fill="x", expand=True)
            if self.can("project.manage"):
                tk.Button(
                    item, text="✎", width=3, bg="#F0EEFB", fg=COLORS["blue"],
                    relief="flat", cursor="hand2",
                    command=lambda p=project: self.edit_project(p)
                ).pack(side="left", padx=(2, 0))
                tk.Button(
                    item, text="×", width=3, bg="#FCEBEC", fg="#B5474D",
                    relief="flat", cursor="hand2",
                    command=lambda p=project: self.delete_project(p)
                ).pack(side="left", padx=(2, 3))

    def edit_project(self, project):
        if not self.can("project.manage"):
            messagebox.showwarning("Không có quyền", "Chỉ Admin được sửa dự án.", parent=self.root)
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Sửa dự án")
        center_window(dialog, self.root, 400, 520)
        dialog.resizable(False, False)
        dialog.configure(bg="white")
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="Cập nhật dự án", bg="white", fg=COLORS["text"],
                 font=(FONT_BODY, 16, "bold")).pack(pady=20)
        name_var = tk.StringVar(value=project.name)
        description_var = tk.StringVar(value=project.description or "")
        tk.Label(dialog, text="Tên dự án", bg="white", fg=COLORS["text"]).pack(anchor="w", padx=25)
        name_entry = tk.Entry(dialog, textvariable=name_var, font=(FONT_BODY, 10))
        name_entry.pack(fill="x", padx=25, pady=7, ipady=5)
        tk.Label(dialog, text="Mô tả dự án", bg="white", fg=COLORS["text"]).pack(anchor="w", padx=25)
        tk.Entry(dialog, textvariable=description_var, font=(FONT_BODY, 10)).pack(
            fill="x", padx=25, pady=7, ipady=5
        )

        # Thành viên dự án: Listbox chọn nhiều tài khoản
        tk.Label(dialog, text="Thành viên dự án (giữ Ctrl để chọn nhiều)", bg="white",
                 fg=COLORS["text"]).pack(anchor="w", padx=25, pady=(6, 0))
        usernames = sorted((u.username for u in auth_manager.get_all_users()), key=str.casefold)
        member_list = tk.Listbox(dialog, selectmode="multiple", exportselection=False,
                                 height=6, font=(FONT_BODY, 10), relief="solid", bd=1)
        member_list.pack(fill="x", padx=25, pady=7)
        for index, username in enumerate(usernames):
            member_list.insert("end", username)
            if username in project.members:
                member_list.selection_set(index)

        def save_changes():
            try:
                if not self.project_manager.update_project(
                    project.id, name=name_var.get(), description=description_var.get().strip()
                ):
                    raise ValueError("Không tìm thấy dự án cần cập nhật.")
                chosen = {usernames[i] for i in member_list.curselection()}
                for username in chosen - set(project.members):
                    self.project_manager.add_member(project.id, username)
                for username in set(project.members) - chosen:
                    self.project_manager.remove_member(project.id, username)
                dialog.destroy()
                if self.selected_project_id == project.id:
                    self.project_title.config(text=name_var.get().strip())
                    self.project_description.config(text=description_var.get().strip() or "Các công việc thuộc dự án")
                self.on_data_changed(f"Cập nhật dự án {project.id}")
                messagebox.showinfo("Thành công", "Đã cập nhật dự án.", parent=self.root)
            except (ValueError, OSError) as error:
                messagebox.showerror("Lỗi", str(error), parent=dialog)

        tk.Button(dialog, text="Lưu thay đổi", bg=COLORS["blue"], fg="white",
                  relief="flat", cursor="hand2", command=save_changes, pady=9).pack(
            fill="x", padx=25, pady=15
        )
        dialog.bind("<Return>", lambda _e: save_changes())
        dialog.bind("<Escape>", lambda _e: dialog.destroy())
        name_entry.focus_set()

    def delete_project(self, project):
        if not self.can("project.manage"):
            messagebox.showwarning("Không có quyền", "Chỉ Admin được xóa dự án.", parent=self.root)
            return
        # Dự án còn công việc: hỏi có xóa luôn không để tránh công việc mồ côi.
        related_tasks = [t for t in self.task_manager.get_all() if t.project_id == project.id]
        if related_tasks:
            if not messagebox.askyesno(
                "Dự án còn công việc",
                f'Dự án "{project.name}" còn {len(related_tasks)} công việc.\n'
                "Xóa dự án sẽ xóa luôn các công việc này.\nBạn có muốn tiếp tục?",
                parent=self.root
            ):
                return
        elif not messagebox.askyesno(
            "Xác nhận xóa", f'Bạn chắc chắn muốn xóa dự án "{project.name}"?\n'
            "Thao tác này không thể hoàn tác.", parent=self.root
        ):
            return
        try:
            if not self.project_manager.delete_project(project.id):
                raise ValueError("Không tìm thấy dự án cần xóa.")
            if related_tasks:
                self.task_manager.delete_by_project(project.id)
            if self.selected_project_id == project.id:
                self.selected_project_id = None
                self.project_title.config(text="Danh sách dự án")
                self.project_description.config(text="Chọn một dự án ở thanh bên để xem công việc")
            self.on_data_changed(f"Xóa dự án {project.id}")
            messagebox.showinfo("Thành công", "Đã xóa dự án.", parent=self.root)
        except (ValueError, OSError) as error:
            messagebox.showerror("Lỗi", str(error), parent=self.root)

    def select_project(self, project):
        self.selected_project_id = project.id
        self.set_active_nav("projects")
        self.project_title.config(text=project.name)
        self.project_description.config(
            text=project.description or "Các công việc thuộc dự án"
        )
        self._show_view("board")
        self.refresh()

    # -----------------------------------------------------
    # CÁC CHỨC NĂNG MENU
    # -----------------------------------------------------

    def show_overview(self):
        self.selected_project_id = None
        self.set_active_nav("overview")
        self.project_title.config(text="Tổng quan")
        self.project_description.config(
            text="Biểu đồ tổng hợp toàn bộ công việc trong hệ thống"
        )
        self._show_view("overview")
        self.refresh()

    def show_board(self):
        self.selected_project_id = None
        self.set_active_nav("board")
        self.project_title.config(text="Bảng công việc")
        self.project_description.config(
            text="Theo dõi công việc theo từng trạng thái — kéo thả thẻ giữa các cột"
        )
        self._show_view("board")
        self.refresh()

    def show_projects(self):
        self.selected_project_id = None
        self.set_active_nav("projects")
        self.project_title.config(text="Danh sách dự án")
        count = len(self.project_manager.get_all())
        self.project_description.config(
            text=f"Đang quản lý {count} dự án — chọn một dự án ở thanh bên để lọc công việc"
        )
        self._show_view("board")
        self.refresh()

    # -----------------------------------------------------
    # TIỆN ÍCH BỔ SUNG: API, DỮ LIỆU MẪU, XUẤT BÁO CÁO
    # -----------------------------------------------------

    def _utility_project_id(self):
        """Lấy dự án đang chọn; không tự ý nhập dữ liệu vào một dự án bất kỳ."""
        if self.selected_project_id:
            return self.selected_project_id
        projects = self.project_manager.get_all()
        if len(projects) == 1:
            return projects[0].id
        messagebox.showwarning(
            "Chọn dự án", "Vui lòng chọn một dự án ở thanh bên trước khi nhập dữ liệu.",
            parent=self.root
        )
        return None

    def import_api_tasks(self):
        if not self.can("data.import"):
            messagebox.showwarning("Không có quyền", "Chỉ Admin được cập nhật dữ liệu từ API.", parent=self.root)
            return
        project_id = self._utility_project_id()
        if not project_id:
            return
        try:
            imported = 0
            skipped = 0
            for item in api_service.fetch():
                # Tránh nhập trùng bản ghi API đã có trong cùng dự án.
                exists = any(
                    task.project_id == project_id
                    and task.description == item.get("description")
                    and task.title == item.get("title")
                    for task in self.task_manager.get_all()
                )
                if exists:
                    skipped += 1
                    continue
                self.task_manager.add_task(project_id, created_by=self.username, **item)
                imported += 1
            source = "API trực tuyến" if api_service.last_source == "api" else "bộ nhớ đệm (cache)"
            self.on_data_changed(f"Nhập {imported} công việc từ {source}")
            messagebox.showinfo(
                "Cập nhật hoàn tất",
                f"Nguồn dữ liệu: {source}\nĐã thêm: {imported} công việc\nBỏ qua trùng lặp: {skipped}",
                parent=self.root
            )
        except (ValueError, OSError, TypeError) as error:
            messagebox.showerror("Không thể cập nhật dữ liệu", str(error), parent=self.root)

    def add_sample_tasks(self):
        if not self.can("data.import"):
            messagebox.showwarning("Không có quyền", "Chỉ Admin được tạo dữ liệu mẫu.", parent=self.root)
            return
        project_id = self._utility_project_id()
        if not project_id:
            return
        amount = simpledialog.askinteger(
            "Tạo dữ liệu mẫu", "Bạn muốn tạo bao nhiêu công việc mẫu?",
            parent=self.root, minvalue=1, maxvalue=100, initialvalue=config.SAMPLE_TASK_COUNT
        )
        if amount is None:
            return
        try:
            items = sample_data_generator.generate_tasks(amount, project_ids=[project_id])
            for item in items:
                data = dict(item)
                data.pop("project_id", None)
                self.task_manager.add_task(project_id, **data)
            self.on_data_changed(f"Tạo thêm {amount} công việc mẫu")
            messagebox.showinfo("Thành công", f"Đã thêm {amount} công việc mẫu vào dự án.", parent=self.root)
        except (ValueError, OSError, TypeError) as error:
            messagebox.showerror("Không thể tạo dữ liệu mẫu", str(error), parent=self.root)

    def export_csv(self):
        self._export_tasks("csv")

    def export_json(self):
        self._export_tasks("json")

    def export_txt(self):
        self._export_tasks("txt")

    def _export_tasks(self, file_type):
        tasks = self.get_visible_tasks()
        if not tasks:
            messagebox.showinfo("Chưa có dữ liệu", "Không có công việc để xuất.", parent=self.root)
            return
        file_path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Lưu báo cáo công việc",
            defaultextension=f".{file_type}",
            filetypes=[(f"Tệp {file_type.upper()}", f"*.{file_type}")],
            initialfile=f"bao_cao_kanban.{file_type}"
        )
        if not file_path:
            return
        try:
            if file_type == "csv":
                saved_path = report_exporter.export_csv(tasks, file_path)
            elif file_type == "json":
                saved_path = report_exporter.export_json(tasks, file_path)
            else:
                stats = {
                    "total": len(tasks),
                    "todo": sum(1 for task in tasks if task.status == "todo"),
                    "doing": sum(1 for task in tasks if task.status == "doing"),
                    "done": sum(1 for task in tasks if task.status == "done"),
                    "overdue": sum(1 for task in tasks if task.is_overdue()),
                }
                saved_path = report_exporter.export_summary_text(stats, file_path)
            messagebox.showinfo("Xuất thành công", f"Đã lưu {len(tasks)} công việc tại:\n{saved_path}", parent=self.root)
        except (OSError, ValueError, TypeError) as error:
            messagebox.showerror("Lỗi xuất báo cáo", str(error), parent=self.root)

    def change_password_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Đổi mật khẩu")
        center_window(dialog, self.root, 390, 280)
        dialog.resizable(False, False)
        dialog.configure(bg="white")
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="Đổi mật khẩu", bg="white", fg=COLORS["text"],
                 font=(FONT_DISPLAY, 17, "bold")).pack(pady=(20, 15))
        old_var, new_var, confirm_var = tk.StringVar(), tk.StringVar(), tk.StringVar()
        for label, variable in (("Mật khẩu hiện tại", old_var),
                                ("Mật khẩu mới", new_var),
                                ("Nhập lại mật khẩu mới", confirm_var)):
            tk.Label(dialog, text=label, bg="white", fg=COLORS["text"]).pack(anchor="w", padx=25)
            tk.Entry(dialog, textvariable=variable, show="•").pack(fill="x", padx=25, pady=(4, 9), ipady=4)

        def save_password():
            if new_var.get() != confirm_var.get():
                messagebox.showerror("Không khớp", "Mật khẩu mới nhập lại không trùng khớp.", parent=dialog)
                return
            success, message = auth_manager.change_password(old_var.get(), new_var.get())
            if success:
                messagebox.showinfo("Thành công", message, parent=dialog)
                dialog.destroy()
            else:
                messagebox.showerror("Không thể đổi mật khẩu", message, parent=dialog)

        tk.Button(dialog, text="Lưu mật khẩu", command=save_password,
                  bg=COLORS["blue"], fg="white", relief="flat", cursor="hand2",
                  pady=8).pack(fill="x", padx=25, pady=(5, 15))

    # -----------------------------------------------------
    # THÊM CÔNG VIỆC
    # -----------------------------------------------------

    def add_task(self):
        if not self.project_manager.get_all():
            messagebox.showinfo(
                "Thông báo",
                "Bạn cần tạo dự án trước khi thêm công việc.",
                parent=self.root
            )
            self.add_project()
            return

        TaskForm(
            self.root,
            self.on_data_changed,
            default_project_id=self.selected_project_id
        )

    # -----------------------------------------------------
    # TẠO DỰ ÁN
    # -----------------------------------------------------

    def add_project(self):
        if not self.can("project.manage"):
            messagebox.showwarning("Không có quyền", "Chỉ Admin được tạo dự án.", parent=self.root)
            return
        dialog = tk.Toplevel(self.root)

        dialog.title("Tạo dự án mới")
        center_window(dialog, self.root, 400, 280)
        dialog.resizable(False, False)
        dialog.configure(bg="white")
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(
            dialog,
            text="Tạo dự án mới",
            bg="white",
            fg=COLORS["text"],
            font=(FONT_BODY, 16, "bold")
        ).pack(pady=20)

        name_var = tk.StringVar()
        description_var = tk.StringVar()

        tk.Label(dialog, text="Tên dự án", bg="white", fg=COLORS["text"]).pack(anchor="w", padx=25)

        name_entry = tk.Entry(dialog, textvariable=name_var, font=(FONT_BODY, 10))
        name_entry.pack(fill="x", padx=25, pady=7, ipady=5)

        tk.Label(dialog, text="Mô tả dự án", bg="white", fg=COLORS["text"]).pack(anchor="w", padx=25)

        tk.Entry(
            dialog, textvariable=description_var, font=(FONT_BODY, 10)
        ).pack(fill="x", padx=25, pady=7, ipady=5)

        def save_project():
            try:
                project = self.project_manager.add_project(
                    name_var.get(),
                    description_var.get().strip()
                )

                messagebox.showinfo(
                    "Thành công",
                    f"Đã tạo dự án: {project.name}",
                    parent=dialog
                )

                dialog.destroy()
                self.on_data_changed(f"Tạo dự án {project.id}")

            except (ValueError, OSError) as error:
                messagebox.showerror("Lỗi", str(error), parent=dialog)

        tk.Button(
            dialog,
            text="Lưu dự án",
            bg=COLORS["blue"],
            fg="white",
            relief="flat",
            cursor="hand2",
            command=save_project,
            pady=9
        ).pack(fill="x", padx=25, pady=15)

        dialog.bind("<Return>", lambda _e: save_project())
        dialog.bind("<Escape>", lambda _e: dialog.destroy())
        name_entry.focus_set()

    # -----------------------------------------------------
    # ĐĂNG XUẤT
    # -----------------------------------------------------

    def logout(self):
        if not messagebox.askyesno(
            "Đăng xuất", "Bạn có muốn đăng xuất?", parent=self.root
        ):
            return

        auth_manager.logout()

        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.root.unbind_all(sequence)

        if self.on_logout:
            self.on_logout()


# =========================================================
# CHẠY CHƯƠNG TRÌNH
# =========================================================

def show_login(root):
    clear_window(root)
    root.config(menu="")                      # màn hình đăng nhập không có menu
    root.protocol("WM_DELETE_WINDOW", root.destroy)
    LoginWindow(root, auth_manager, on_success=lambda user: open_main(root, user))


def open_main(root, user):
    clear_window(root)
    MainWindow(root, user, on_logout=lambda: show_login(root))


def main():
    args = EnvInfo.parse_args(sys.argv[1:])
    if args.info:                 # python main.py --info: in thông tin môi trường rồi thoát
        print(EnvInfo.format_info())
        return

    root = tk.Tk()
    setup_theme(root)
    show_login(root)
    root.mainloop()


if __name__ == "__main__":
    main()

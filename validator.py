import re
from datetime import datetime


class Validator:
    """Kiểm tra dữ liệu nhập bằng Regex."""

    USERNAME_RE = re.compile(r"[a-zA-Z0-9_]{3,20}")
    EMAIL_RE = re.compile(r"[\w.-]+@[\w.-]+\.[a-zA-Z]{2,}")
    TASK_ID_RE = re.compile(r"T\d{3,}")
    DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")

    @staticmethod
    def not_empty(value):
        return bool(value and str(value).strip())

    @staticmethod
    def is_valid_username(username):
        return isinstance(username, str) and bool(Validator.USERNAME_RE.fullmatch(username))

    @staticmethod
    def is_valid_email(email):
        return isinstance(email, str) and bool(Validator.EMAIL_RE.fullmatch(email))

    @staticmethod
    def is_valid_task_id(text):
        return isinstance(text, str) and bool(Validator.TASK_ID_RE.fullmatch(text))

    @staticmethod
    def is_valid_date(text):
        """Regex kiểm tra dạng YYYY-MM-DD; strptime kiểm tra ngày có thật (vd 2026-02-31)."""
        if not isinstance(text, str) or not Validator.DATE_RE.fullmatch(text):
            return False
        try:
            datetime.strptime(text, "%Y-%m-%d")
            return True
        except ValueError:
            return False

    @staticmethod
    def max_length(value, limit):
        return isinstance(value, str) and len(value.strip()) <= limit

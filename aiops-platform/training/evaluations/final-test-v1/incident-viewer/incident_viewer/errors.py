"""Lỗi có mã cố định; `app.py` đổi thành `{"code": ..., "message": ...}`."""

from __future__ import annotations


class ViewerError(Exception):
    status = 500

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class NotFoundError(ViewerError):
    status = 404


class DataError(ViewerError):
    """File kết quả thiếu, hỏng hoặc không đúng cấu trúc."""

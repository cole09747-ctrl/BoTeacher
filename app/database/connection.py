"""Quản lý kết nối cơ sở dữ liệu SQLite."""

import os
import sqlite3
from app.config import DB_PATH, DATA_DIR


class DatabaseConnection:
    """Quản lý kết nối đến cơ sở dữ liệu SQLite (Singleton).

    Chỉ tạo MỘT kết nối duy nhất trong toàn bộ ứng dụng.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._connection = None
        return cls._instance

    def connect(self):
        """Mở kết nối đến database. Tạo thư mục data/ nếu chưa có."""
        os.makedirs(DATA_DIR, exist_ok=True)
        self._connection = sqlite3.connect(DB_PATH)
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.row_factory = sqlite3.Row
        return self._connection

    def get_connection(self):
        """Lấy kết nối hiện tại hoặc tạo mới."""
        if self._connection is None:
            self.connect()
        return self._connection

    def close(self):
        """Đóng kết nối."""
        if self._connection:
            self._connection.close()
            self._connection = None


def get_db():
    """Hàm tiện ích: lấy kết nối database."""
    return DatabaseConnection().get_connection()

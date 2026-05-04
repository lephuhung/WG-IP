import sqlite3
import os
from datetime import datetime, timedelta

class Database:
    def __init__(self, db_path="data/vpn_sessions.db"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    chat_id TEXT PRIMARY KEY,
                    peer_ip TEXT UNIQUE,
                    public_key TEXT,
                    start_time TIMESTAMP,
                    expiry_time TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    chat_id TEXT PRIMARY KEY,
                    is_active INTEGER DEFAULT 0,
                    username TEXT
                )
            """)
            conn.commit()

    def is_user_active(self, chat_id):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT is_active FROM users WHERE chat_id = ?", (chat_id,))
            row = cursor.fetchone()
            return row[0] == 1 if row else False

    def approve_user(self, chat_id, username="Unknown"):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("INSERT OR REPLACE INTO users (chat_id, is_active, username) VALUES (?, 1, ?)", (chat_id, username))
            conn.commit()

    def add_user_request(self, chat_id, username):
        """Lưu lại user mới để Admin dễ dàng duyệt"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("INSERT OR IGNORE INTO users (chat_id, is_active, username) VALUES (?, 0, ?)", (chat_id, username))
            conn.commit()

    def add_session(self, chat_id, peer_ip, public_key, duration_minutes=10):
        start_time = datetime.now()
        expiry_time = start_time + timedelta(minutes=duration_minutes)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO sessions (chat_id, peer_ip, public_key, start_time, expiry_time)
                VALUES (?, ?, ?, ?, ?)
            """, (chat_id, peer_ip, public_key, start_time, expiry_time))
            conn.commit()

    def get_session_by_ip(self, peer_ip):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT chat_id FROM sessions WHERE peer_ip = ?", (peer_ip,))
            row = cursor.fetchone()
            return row[0] if row else None

    def get_expired_sessions(self):
        now = datetime.now()
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT chat_id, peer_ip, public_key FROM sessions WHERE expiry_time <= ?", (now,))
            return cursor.fetchall()

    def get_all_active_ips(self):
        """Lấy danh sách các IP đang được cấp phát để tránh trùng lặp"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT peer_ip FROM sessions")
            return [row[0] for row in cursor.fetchall()]

    def remove_session(self, chat_id):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM sessions WHERE chat_id = ?", (chat_id,))
            conn.commit()

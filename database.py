import sqlite3
from datetime import datetime


def init_db():
    conn = sqlite3.connect('requests.db')
    cursor = conn.cursor()

    # Таблица заявок
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cabinet_number TEXT NOT NULL,
            problem_type TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT DEFAULT 'НОВАЯ',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Таблица истории изменений
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS status_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id INTEGER NOT NULL,
            old_status TEXT,
            new_status TEXT NOT NULL,
            changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            changed_by TEXT DEFAULT 'system',
            FOREIGN KEY (request_id) REFERENCES requests (id) ON DELETE CASCADE
        )
    ''')

    conn.commit()
    conn.close()


def get_db_connection():
    """Возвращает соединение с базой данных"""
    conn = sqlite3.connect('requests.db')
    conn.row_factory = sqlite3.Row
    return conn


if __name__ == '__main__':
    init_db()
    print("База данных создана с таблицей истории изменений!")
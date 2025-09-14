from flask import Flask, request, jsonify
import sqlite3
from flask_cors import CORS
import traceback
import socket

app = Flask(__name__)
CORS(app)


def init_db():
    """Инициализация базы данных"""
    conn = sqlite3.connect('requests.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cabinet_number TEXT NOT NULL,
            problem_type TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT DEFAULT 'НОВАЯ'
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS status_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id INTEGER NOT NULL,
            old_status TEXT,
            new_status TEXT NOT NULL,
            changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            changed_by TEXT DEFAULT 'system'
        )
    ''')

    conn.commit()
    conn.close()
    print("База данных инициализирована")


def get_db_connection():
    return sqlite3.connect('requests.db')


@app.route('/')
def index():
    return jsonify({"status": "ok", "message": "Server is running"})


@app.route('/add_request', methods=['POST'])
def add_request():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400

        print("Received data:", data)

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO requests (cabinet_number, problem_type, description)
            VALUES (?, ?, ?)
        ''', (data.get('cabinet'), data.get('problem_type'), data.get('description')))

        request_id = cursor.lastrowid

        cursor.execute('''
            INSERT INTO status_history (request_id, old_status, new_status, changed_by)
            VALUES (?, ?, ?, ?)
        ''', (request_id, None, 'НОВАЯ', 'client'))

        conn.commit()
        conn.close()

        return jsonify({"message": "Заявка принята!", "id": request_id})

    except Exception as e:
        print("Error in add_request:", str(e))
        return jsonify({"error": str(e)}), 500


@app.route('/get_requests', methods=['GET'])
def get_requests():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, cabinet_number, problem_type, description, status FROM requests ORDER BY id DESC')
        requests = cursor.fetchall()
        conn.close()

        requests_list = []
        for req in requests:
            requests_list.append({
                'id': req[0],
                'cabinet_number': req[1],
                'problem_type': req[2],
                'description': req[3],
                'status': req[4]
            })
        return jsonify(requests_list)

    except Exception as e:
        print("Error in get_requests:", str(e))
        return jsonify({"error": str(e)}), 500


@app.route('/get_history/<int:request_id>', methods=['GET'])
def get_history(request_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT old_status, new_status, changed_at, changed_by
            FROM status_history
            WHERE request_id = ?
            ORDER BY changed_at DESC
        ''', (request_id,))

        history = cursor.fetchall()
        conn.close()

        history_list = []
        for record in history:
            history_list.append({
                'old_status': record[0] or "—",
                'new_status': record[1],
                'changed_at': record[2],
                'changed_by': record[3]
            })
        return jsonify(history_list)

    except Exception as e:
        print("Error in get_history:", str(e))
        return jsonify({"error": str(e)}), 500


@app.route('/update_status/<int:request_id>', methods=['POST'])
def update_status(request_id):
    try:
        data = request.get_json()
        new_status = data.get('status')
        changed_by = data.get('changed_by', 'admin')

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT status FROM requests WHERE id = ?', (request_id,))
        result = cursor.fetchone()
        current_status = result[0] if result else None

        cursor.execute('UPDATE requests SET status = ? WHERE id = ?', (new_status, request_id))

        cursor.execute('''
            INSERT INTO status_history (request_id, old_status, new_status, changed_by)
            VALUES (?, ?, ?, ?)
        ''', (request_id, current_status, new_status, changed_by))

        conn.commit()
        conn.close()

        return jsonify({"message": "Статус обновлен!"})

    except Exception as e:
        print("Error in update_status:", str(e))
        return jsonify({"error": str(e)}), 500


@app.route('/delete_request/<int:request_id>', methods=['DELETE'])
def delete_request(request_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM requests WHERE id = ?', (request_id,))
        conn.commit()
        conn.close()
        return jsonify({"message": "Заявка удалена!"})

    except Exception as e:
        print("Error in delete_request:", str(e))
        return jsonify({"error": str(e)}), 500


@app.route('/reset_ids', methods=['POST'])
def reset_ids():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM requests')
        cursor.execute('DELETE FROM status_history')
        cursor.execute('DELETE FROM sqlite_sequence WHERE name IN ("requests", "status_history")')

        conn.commit()
        conn.close()

        return jsonify({"message": "ID заявок обнулены! Все данные удалены."})

    except Exception as e:
        print("Error in reset_ids:", str(e))
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    init_db()
    print("=" * 60)
    print("🚀 СЕРВЕР ЗАПУЩЕН!")
    print("=" * 60)
    print("Локальный доступ: http://127.0.0.1:5000")
    print("Сетевой доступ:   http://192.168.0.5:5000")
    print("=" * 60)
    print("Для подключения с ноутбука используйте адрес: 192.168.0.5")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)
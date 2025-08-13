# app.py
from flask import Flask, render_template, request, jsonify
import csv
import os
from datetime import datetime
import pandas as pd
import sqlite3
from threading import Thread

app = Flask(__name__)
DB_FILE = 'database.db'
LOG_FILE = 'usage_log.csv'

def get_db_connection():
    # check_same_thread=False is needed because we are using threads
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

# Initialize database
def init_db():
    if not os.path.exists(DB_FILE):
        conn = get_db_connection()
        conn.execute('CREATE TABLE tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT NOT NULL, done BOOLEAN NOT NULL)')
        conn.commit()
        conn.close()

@app.route('/')
def index():
    # Read tasks
    conn = get_db_connection()
    tasks = conn.execute('SELECT * FROM tasks ORDER BY id').fetchall()
    conn.close()

    # Read app usage
    usage_data = []
    if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 0:
        try:
            # Using pandas to read csv, which is more robust
            df = pd.read_csv(LOG_FILE)
            usage_data = df.to_dict('records')
        except Exception as e:
            print(f"Error reading or processing usage_log.csv: {e}")
            usage_data = []

    # Aggregate daily usage per app
    df = pd.DataFrame(usage_data)
    if not df.empty and all(col in df.columns for col in ['app', 'start_time', 'duration_sec']):
        try:
            df['start_time'] = pd.to_datetime(df['start_time'])
            df['duration_sec'] = pd.to_numeric(df['duration_sec'])
            df['date'] = df['start_time'].dt.date
            today = datetime.now().date()
            daily = df[df['date'] == today]
            app_usage = daily.groupby('app')['duration_sec'].sum() / 60  # to minutes
            apps = app_usage.index.tolist()
            durations = app_usage.round(2).tolist()
        except Exception as e:
            print(f"Error aggregating usage data: {e}")
            apps, durations = [], []
    else:
        apps, durations = [], []

    return render_template('index.html', tasks=tasks, apps=apps, durations=durations)

# Add task
@app.route('/add_task', methods=['POST'])
def add_task():
    task_content = request.json.get('task')
    if task_content:
        conn = get_db_connection()
        conn.execute('INSERT INTO tasks (content, done) VALUES (?, ?)', (task_content, False))
        conn.commit()
        conn.close()
    return jsonify(success=True)

# Delete task
@app.route('/delete_task/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
    conn.commit()
    conn.close()
    return jsonify(success=True)

# Toggle task completion
@app.route('/toggle_task/<int:task_id>', methods=['POST'])
def toggle_task(task_id):
    conn = get_db_connection()
    task = conn.execute('SELECT done FROM tasks WHERE id = ?', (task_id,)).fetchone()
    if task:
        new_status = not task['done']
        conn.execute('UPDATE tasks SET done = ? WHERE id = ?', (new_status, task_id))
        conn.commit()
    conn.close()
    return jsonify(success=True)

if __name__ == '__main__':
    init_db()
    # Run tracker in a background thread
    # Importing here to avoid circular dependencies if tracker were to import app
    from tracker import track_usage
    tracker_thread = Thread(target=track_usage, daemon=True)
    tracker_thread.start()
    app.run(port=5000, debug=False)

from flask import Flask, render_template_string, request, jsonify
import sqlite3
import os

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), 'tasks.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        text TEXT NOT NULL,
        completed INTEGER DEFAULT 0
    )''')
    conn.commit()
    conn.close()

def get_tasks():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT id, text, completed FROM tasks ORDER BY id')
    tasks = [{'id': row[0], 'text': row[1], 'completed': bool(row[2])} for row in c.fetchall()]
    conn.close()
    return tasks

def add_task(text):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('INSERT INTO tasks (text, completed) VALUES (?, 0)', (text,))
    conn.commit()
    conn.close()

def toggle_task(task_id, completed):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('UPDATE tasks SET completed = ? WHERE id = ?', (1 if completed else 0, task_id))
    conn.commit()
    conn.close()

def delete_completed():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('DELETE FROM tasks WHERE completed = 1')
    conn.commit()
    conn.close()

HTML = '''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Todo App</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { background: #1a1f2e; color: #eee; font-family: Arial, sans-serif; padding: 20px; }
        .container { max-width: 600px; margin: 0 auto; background: #252d3d; border-radius: 8px; padding: 20px; }
        h1 { color: #64b5f6; margin-bottom: 20px; text-align: center; }
        .input-group { display: flex; gap: 10px; margin-bottom: 20px; }
        input { flex: 1; padding: 10px; border: 1px solid #444; background: #34495e; color: #fff; border-radius: 4px; }
        button { padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; }
        .add-btn { background: #27ae60; color: white; }
        .add-btn:hover { background: #2ecc71; }
        .clear-btn { width: 100%; background: #e74c3c; color: white; margin-top: 10px; }
        .clear-btn:hover { background: #c0392b; }
        #tasks { margin-bottom: 10px; }
        .task { display: flex; align-items: center; padding: 12px; background: #2d3748; border-radius: 4px; margin-bottom: 8px; }
        .task.done { opacity: 0.6; }
        .task.done span { text-decoration: line-through; }
        .task input { width: 18px; height: 18px; margin-right: 10px; cursor: pointer; }
        .task span { flex: 1; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Persistent Todo List</h1>
        <div class="input-group">
            <input type="text" id="taskInput" placeholder="Add a new task..." autofocus>
            <button class="add-btn" onclick="addTask()">Add</button>
        </div>
        <div id="tasks"></div>
        <button class="clear-btn" onclick="clearDone()">Clear Completed</button>
    </div>
    <script>
        async function loadTasks() {
            const res = await fetch('/api/tasks');
            const tasks = await res.json();
            const taskDiv = document.getElementById('tasks');
            taskDiv.innerHTML = '';
            tasks.forEach(task => {
                const el = document.createElement('div');
                el.className = 'task' + (task.completed ? ' done' : '');
                el.innerHTML = '<input type="checkbox" ' + (task.completed ? 'checked' : '') + ' onchange="toggle(' + task.id + ', this.checked)"><span>' + escapeHtml(task.text) + '</span>';
                taskDiv.appendChild(el);
            });
        }
        async function addTask() {
            const input = document.getElementById('taskInput');
            const text = input.value.trim();
            if (!text) return;
            await fetch('/api/add', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({text})
            });
            input.value = '';
            loadTasks();
        }
        async function toggle(id, done) {
            await fetch('/api/toggle/' + id, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({completed: done})
            });
            loadTasks();
        }
        async function clearDone() {
            await fetch('/api/clear', {method: 'POST'});
            loadTasks();
        }
        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }
        loadTasks();
    </script>
</body>
</html>'''

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/api/tasks')
def api_tasks():
    return jsonify(get_tasks())

@app.route('/api/add', methods=['POST'])
def api_add():
    data = request.json
    if data and data.get('text'):
        add_task(data['text'])
    return jsonify({'ok': True})

@app.route('/api/toggle/<int:task_id>', methods=['POST'])
def api_toggle(task_id):
    data = request.json
    if data:
        toggle_task(task_id, data.get('completed', False))
    return jsonify({'ok': True})

@app.route('/api/clear', methods=['POST'])
def api_clear():
    delete_completed()
    return jsonify({'ok': True})

if __name__ == '__main__':
    init_db()
    print('Starting server on http://127.0.0.1:5000')
    app.run(host='127.0.0.1', port=5000, debug=False)

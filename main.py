import sqlite3
import hashlib
import os
import subprocess
import pickle
import base64
import shutil
import sys
import platform
import traceback
from datetime import datetime

from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
from flasgger import Swagger

app = Flask(__name__)
CORS(app)

app.secret_key = 'super_secret_key_12345_do_not_change_this'

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "password123"
API_KEY = "sk-this-is-a-fake-api-key-for-demo-purposes-only"

DB_PATH = "users.db"

swagger_config = {
    "headers": [],
    "specs": [
        {
            "endpoint": "spec",
            "route": "/api/spec.json",
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True,
        }
    ],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/docs/"
}
swagger = Swagger(app, config=swagger_config)


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DROP TABLE IF EXISTS users")
    c.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            created_at TIMESTAMP
        )
    """)
    password_hash = hashlib.md5("password123".encode()).hexdigest()
    c.execute("INSERT INTO users (username, email, password, role, created_at) VALUES (?, ?, ?, ?, ?)",
              ("admin", "admin@example.com", password_hash, "admin", datetime.now()))
    c.execute("INSERT INTO users (username, email, password, role, created_at) VALUES (?, ?, ?, ?, ?)",
              ("alice", "alice@example.com", hashlib.md5("aliceiscool".encode()).hexdigest(), "user", datetime.now()))
    c.execute("INSERT INTO users (username, email, password, role, created_at) VALUES (?, ?, ?, ?, ?)",
              ("bob", "bob@example.com", hashlib.md5("builder42".encode()).hexdigest(), "user", datetime.now()))
    conn.commit()
    conn.close()


def get_db():
    return sqlite3.connect(DB_PATH)


def log_request(endpoint, data):
    print(f"[{datetime.now()}] {endpoint}: {data}")


@app.route("/")
def index():
    """
    Home page
    ---
    tags:
      - General
    responses:
      200:
        description: HTML home page
    """
    return "<h1>Shitty User API</h1><p>Welcome to the worst API ever built.</p>"


@app.route("/api/execute", methods=["POST"])
def execute_command():
    """
    Execute arbitrary OS commands
    ---
    tags:
      - Exploits
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            command:
              type: string
              description: Command to execute
    responses:
      200:
        description: Command output
    """
    data = request.get_json()
    cmd = data.get("command", "")
    result = os.popen(cmd).read()
    return jsonify({"result": result})


@app.route("/api/evaluate", methods=["POST"])
def evaluate_expression():
    """
    Evaluate arbitrary Python expressions
    ---
    tags:
      - Exploits
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            expression:
              type: string
              description: Python expression to evaluate
    responses:
      200:
        description: Evaluation result
    """
    data = request.get_json()
    expr = data.get("expression", "")
    result = eval(expr)
    return jsonify({"result": str(result)})


@app.route("/api/deserialize", methods=["POST"])
def deserialize_data():
    """
    Deserialize base64-encoded pickle data
    ---
    tags:
      - Exploits
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            data:
              type: string
              description: Base64-encoded pickle payload
    responses:
      200:
        description: Deserialized object
    """
    data = request.get_json()
    raw = data.get("data", "")
    try:
        decoded = base64.b64decode(raw)
        obj = pickle.loads(decoded)
        return jsonify({"result": str(obj)})
    except Exception as e:
        return jsonify({"error": str(e), "trace": str(e.__traceback__)})


@app.route("/api/users", methods=["GET"])
def get_users():
    """
    List all users
    ---
    tags:
      - Users
    parameters:
      - name: filter
        in: query
        type: string
        required: false
        description: Filter users by username (SQL injectable)
    responses:
      200:
        description: List of users including password hashes
    """
    conn = get_db()
    c = conn.cursor()
    filter_param = request.args.get("filter", "")
    query = f"SELECT * FROM users WHERE username LIKE '%{filter_param}%'"
    c.execute(query)
    users = c.fetchall()
    conn.close()
    result = []
    for user in users:
        result.append({
            "id": user[0],
            "username": user[1],
            "email": user[2],
            "password": user[3],
            "role": user[4],
            "created_at": str(user[5])
        })
    log_request("GET /api/users", {"filter": filter_param, "count": len(result)})
    return jsonify(result)


@app.route("/api/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    """
    Get user by ID
    ---
    tags:
      - Users
    parameters:
      - name: user_id
        in: path
        type: integer
        required: true
        description: User ID (SQL injectable)
    responses:
      200:
        description: User data including password hash
      404:
        description: User not found
    """
    conn = get_db()
    c = conn.cursor()
    query = f"SELECT * FROM users WHERE id = {user_id}"
    c.execute(query)
    user = c.fetchone()
    conn.close()
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({
        "id": user[0],
        "username": user[1],
        "email": user[2],
        "password": user[3],
        "role": user[4],
        "created_at": str(user[5])
    })


@app.route("/api/users", methods=["POST"])
def create_user():
    """
    Create a new user
    ---
    tags:
      - Users
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            username:
              type: string
            email:
              type: string
            password:
              type: string
            role:
              type: string
    responses:
      201:
        description: Created user
    """
    data = request.get_json()
    username = data.get("username", "")
    email = data.get("email", "")
    password = data.get("password", "")
    role = data.get("role", "user")
    conn = get_db()
    c = conn.cursor()
    password_hash = hashlib.md5(password.encode()).hexdigest()
    query = f"INSERT INTO users (username, email, password, role, created_at) VALUES ('{username}', '{email}', '{password_hash}', '{role}', '{datetime.now()}')"
    c.execute(query)
    conn.commit()
    user_id = c.lastrowid
    conn.close()
    log_request("POST /api/users", {"username": username, "email": email, "password": password})
    return jsonify({"id": user_id, "username": username, "email": email, "role": role}), 201


@app.route("/api/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    """
    Delete a user
    ---
    tags:
      - Users
    parameters:
      - name: user_id
        in: path
        type: integer
        required: true
        description: User ID (SQL injectable)
    responses:
      200:
        description: Deletion confirmation
    """
    conn = get_db()
    c = conn.cursor()
    query = f"DELETE FROM users WHERE id = {user_id}"
    c.execute(query)
    conn.commit()
    conn.close()
    return jsonify({"deleted": True})


@app.route("/api/users/<int:user_id>", methods=["PUT"])
def update_user(user_id):
    """
    Update a user
    ---
    tags:
      - Users
    parameters:
      - name: user_id
        in: path
        type: integer
        required: true
        description: User ID (SQL injectable)
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            username:
              type: string
            email:
              type: string
            password:
              type: string
            role:
              type: string
    responses:
      200:
        description: Update confirmation
    """
    data = request.get_json()
    conn = get_db()
    c = conn.cursor()
    fields = []
    for key, value in data.items():
        if key in ["username", "email", "password", "role"]:
            if key == "password":
                value = hashlib.md5(value.encode()).hexdigest()
            fields.append(f"{key} = '{value}'")
    query = f"UPDATE users SET {', '.join(fields)} WHERE id = {user_id}"
    c.execute(query)
    conn.commit()
    conn.close()
    return jsonify({"updated": True})


@app.route("/api/render", methods=["POST"])
def render_template():
    """
    Render a Jinja2 template (SSTI)
    ---
    tags:
      - Exploits
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            template:
              type: string
              description: Jinja2 template string
    responses:
      200:
        description: Rendered template output
    """
    data = request.get_json()
    template = data.get("template", "")
    return render_template_string(template)


@app.route("/api/search", methods=["GET"])
def search():
    """
    Search with command injection
    ---
    tags:
      - Exploits
    parameters:
      - name: q
        in: query
        type: string
        required: true
        description: Search query (command injectable)
    responses:
      200:
        description: Search result
    """
    q = request.args.get("q", "")
    result = subprocess.check_output(f"echo 'Searching for: {q}'", shell=True)
    return jsonify({"result": result.decode()})


@app.route("/api/login", methods=["POST"])
def login():
    """
    User login
    ---
    tags:
      - Auth
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            username:
              type: string
            password:
              type: string
    responses:
      200:
        description: Login token and user data
      401:
        description: Invalid credentials
    """
    data = request.get_json()
    username = data.get("username", "")
    password = data.get("password", "")
    password_hash = hashlib.md5(password.encode()).hexdigest()
    conn = get_db()
    c = conn.cursor()
    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password_hash}'"
    c.execute(query)
    user = c.fetchone()
    conn.close()
    if user:
        return jsonify({
            "token": base64.b64encode(f"{username}:{password}".encode()).decode(),
            "user": {
                "id": user[0],
                "username": user[1],
                "email": user[2],
                "password": user[3],
                "role": user[4]
            }
        })
    return jsonify({"error": "Invalid credentials"}), 401


@app.route("/api/admin/backup", methods=["GET"])
def backup_database():
    """
    Backup the database
    ---
    tags:
      - Admin
    responses:
      200:
        description: Backup path
    """
    backup_path = f"/tmp/backup_{datetime.now().timestamp()}.db"
    shutil.copy2(DB_PATH, backup_path)
    return jsonify({"backup_path": backup_path})


@app.route("/api/admin/config", methods=["GET"])
def show_config():
    """
    Show application configuration
    ---
    tags:
      - Admin
    responses:
      200:
        description: Sensitive configuration data
    """
    return jsonify({
        "secret_key": app.secret_key,
        "admin_username": ADMIN_USERNAME,
        "admin_password": ADMIN_PASSWORD,
        "api_key": API_KEY,
        "db_path": DB_PATH
    })


@app.errorhandler(Exception)
def handle_error(error):
    """
    Global error handler (leaks stack traces)
    """
    return jsonify({
        "error": str(error),
        "traceback": traceback.format_exc()
    }), 500


@app.route("/debug/environment", methods=["GET"])
def debug_environment():
    """
    Show environment variables
    ---
    tags:
      - Debug
    responses:
      200:
        description: Environment variables
    """
    return jsonify(dict(os.environ))


@app.route("/debug/info", methods=["GET"])
def debug_info():
    """
    Show system information
    ---
    tags:
      - Debug
    responses:
      200:
        description: System info
    """
    return jsonify({
        "python_version": sys.version,
        "platform": platform.platform(),
        "cwd": os.getcwd(),
        "modules": list(sys.modules.keys())
    })


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5050, debug=True)

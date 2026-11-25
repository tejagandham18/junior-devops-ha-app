
import os

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS

load_dotenv()

app = Flask(__name__)

CORS(app, resources={
    r"/todos*": {"origins": "http://localhost:8081"}
})


# Connect Flask to PostgreSQL
def get_db_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5433"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        row_factory=dict_row
    )


@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to Junior DevOps HA Application!",
        "application": "Todo App",
        "status": "Running"
    })


@app.route("/health")
def health():
    try:
        with get_db_connection() as conn:
            conn.execute("SELECT 1")

        return jsonify({
            "status": "healthy",
            "database": "connected"
        }), 200

    except psycopg.Error:
        return jsonify({
            "status": "unhealthy",
            "database": "disconnected"
        }), 503


# CREATE a new Todo
@app.route("/todos", methods=["POST"])
def create_todo():
    data = request.get_json()

    if not data or not isinstance(data.get("task"), str) or not data["task"].strip():
        return jsonify({"error": "Task is required"}), 400

    with get_db_connection() as conn:
        todo = conn.execute(
            """
            INSERT INTO todos (task)
            VALUES (%s)
            RETURNING id, task, completed
            """,
            (data["task"].strip(),)
        ).fetchone()

    return jsonify({
        "message": "Todo created successfully",
        "todo": todo
    }), 201


# READ all Todo tasks
@app.route("/todos", methods=["GET"])
def get_todos():
    with get_db_connection() as conn:
        todos = conn.execute(
            """
            SELECT id, task, completed
            FROM todos
            ORDER BY id
            """
        ).fetchall()

    return jsonify({"todos": todos}), 200


# UPDATE an existing Todo
@app.route("/todos/<int:todo_id>", methods=["PUT"])
def update_todo(todo_id):
    data = request.get_json()

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data"}), 400

    if "task" not in data and "completed" not in data:
        return jsonify({"error": "No fields provided to update"}), 400

    if "task" in data:
        if not isinstance(data["task"], str) or not data["task"].strip():
            return jsonify({"error": "Task cannot be empty"}), 400

    if "completed" in data and not isinstance(data["completed"], bool):
        return jsonify({"error": "Completed must be true or false"}), 400

    with get_db_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM todos WHERE id = %s",
            (todo_id,)
        ).fetchone()

        if existing is None:
            return jsonify({"error": "Todo not found"}), 404

        updated = conn.execute(
            """
            UPDATE todos
            SET task = COALESCE(%s, task),
                completed = COALESCE(%s, completed)
            WHERE id = %s
            RETURNING id, task, completed
            """,
            (
                data.get("task").strip() if "task" in data else None,
                data.get("completed"),
                todo_id
            )
        ).fetchone()

    return jsonify({
        "message": "Todo updated successfully",
        "todo": updated
    }), 200


# DELETE an existing Todo
@app.route("/todos/<int:todo_id>", methods=["DELETE"])
def delete_todo(todo_id):
    with get_db_connection() as conn:
        deleted = conn.execute(
            """
            DELETE FROM todos
            WHERE id = %s
            RETURNING id
            """,
            (todo_id,)
        ).fetchone()

    if deleted is None:
        return jsonify({"error": "Todo not found"}), 404

    return jsonify({
        "message": "Todo deleted successfully"
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)

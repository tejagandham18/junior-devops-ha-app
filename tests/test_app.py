
import sys
from pathlib import Path
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app import app


class TestBackend(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    # 1. Home endpoint
    def test_home_endpoint(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "Running")
        self.assertEqual(response.json["application"], "Todo App")

    # 2. Health endpoint
    @patch("app.get_db_connection")
    def test_health_endpoint(self, mock_db):
        mock_db.return_value.__enter__.return_value = MagicMock()

        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "healthy")
        self.assertEqual(response.json["database"], "connected")

    # 3. Health endpoint when database is unavailable
    @patch("app.get_db_connection")
    def test_health_database_failure(self, mock_db):
        import psycopg
        mock_db.side_effect = psycopg.OperationalError("Database unavailable")

        response = self.client.get("/health")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["status"], "unhealthy")

    # 4. Get all todos
    @patch("app.get_db_connection")
    def test_get_todos(self, mock_db):
        mock_conn = MagicMock()
        mock_conn.execute.return_value.fetchall.return_value = [
            {"id": 1, "task": "Test task", "completed": False}
        ]
        mock_db.return_value.__enter__.return_value = mock_conn

        response = self.client.get("/todos")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json["todos"]), 1)

    # 5. Create a todo
    @patch("app.get_db_connection")
    def test_create_todo(self, mock_db):
        mock_conn = MagicMock()
        mock_conn.execute.return_value.fetchone.return_value = {
            "id": 2, "task": "Learn CI/CD", "completed": False
        }
        mock_db.return_value.__enter__.return_value = mock_conn

        response = self.client.post(
            "/todos",
            json={"task": "Learn CI/CD"}
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["todo"]["task"], "Learn CI/CD")

    # 6. Reject empty todo
    def test_create_todo_without_task(self):
        response = self.client.post("/todos", json={"task": ""})

        self.assertEqual(response.status_code, 400)

    # 7. Update a todo
    @patch("app.get_db_connection")
    def test_update_todo(self, mock_db):
        mock_conn = MagicMock()
        mock_conn.execute.side_effect = [
            MagicMock(fetchone=MagicMock(return_value={"id": 1})),
            MagicMock(fetchone=MagicMock(return_value={
                "id": 1, "task": "Updated task", "completed": True
            }))
        ]
        mock_db.return_value.__enter__.return_value = mock_conn

        response = self.client.put(
            "/todos/1",
            json={"task": "Updated task", "completed": True}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["todo"]["task"], "Updated task")

    # 8. Update a nonexistent todo
    @patch("app.get_db_connection")
    def test_update_nonexistent_todo(self, mock_db):
        mock_conn = MagicMock()
        mock_conn.execute.return_value.fetchone.return_value = None
        mock_db.return_value.__enter__.return_value = mock_conn

        response = self.client.put("/todos/999", json={"completed": True})

        self.assertEqual(response.status_code, 404)

    # 9. Delete a todo
    @patch("app.get_db_connection")
    def test_delete_todo(self, mock_db):
        mock_conn = MagicMock()
        mock_conn.execute.return_value.fetchone.return_value = {"id": 1}
        mock_db.return_value.__enter__.return_value = mock_conn

        response = self.client.delete("/todos/1")

        self.assertEqual(response.status_code, 200)

    # 10. Delete a nonexistent todo
    @patch("app.get_db_connection")
    def test_delete_nonexistent_todo(self, mock_db):
        mock_conn = MagicMock()
        mock_conn.execute.return_value.fetchone.return_value = None
        mock_db.return_value.__enter__.return_value = mock_conn

        response = self.client.delete("/todos/999")

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()

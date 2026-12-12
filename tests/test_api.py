import os
from unittest.mock import patch
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from app.main import create_app

SAMPLE = {"title": "Wi-Fi isn't working", "description": "Lab 3 cannot connect."}


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = str(Path(self.temp.name, "test.db"))
        self.app = create_app(database_url="", sqlite_path=self.path)

    def test_home_health_and_readiness(self):
        with TestClient(self.app) as c:
            self.assertIn("<title>FixDesk</title>", c.get("/").text)
            self.assertEqual(c.get("/health").json(), {"status": "ok"})
            self.assertEqual(c.get("/ready").json(), {"status": "ready"})
            
    def test_version_returns_build_id(self):
        with patch.dict(os.environ, {"FIXDESK_VERSION": "test-build"}):
            with TestClient(self.app) as c:    
                self.assertEqual(c.get("/version").json(), {"version": "test-build"})        

    def test_ticket_flow(self):
        with TestClient(self.app) as c:
            self.assertEqual(c.get("/api/tickets").json(), [])
            created = c.post("/api/tickets", json=SAMPLE)
            self.assertEqual(created.status_code, 201)
            ticket = created.json()
            self.assertEqual(ticket["status"], "open")
            route = f"/api/tickets/{ticket['id']}/status"
            for state in ["in_progress", "resolved"]:
                response = c.patch(route, json={"status": state})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["status"], state)
            self.assertEqual(c.get("/api/tickets").json()[0]["status"], "resolved")

    def test_skip_status_is_rejected(self):
        with TestClient(self.app) as c:
            ticket = c.post("/api/tickets", json=SAMPLE).json()
            route = f"/api/tickets/{ticket['id']}/status"
            self.assertEqual(c.patch(route, json={"status": "resolved"}).status_code, 409)

    def test_invalid_input_and_unknown_ticket(self):
        with TestClient(self.app) as c:
            self.assertEqual(c.post("/api/tickets", json={"title": "  ", "description": "Lab 3"}).status_code, 422)
            self.assertEqual(c.patch("/api/tickets/999/status", json={"status": "in_progress"}).status_code, 404)

    def test_ticket_survives_app_restart(self):
        with TestClient(self.app) as c:
            ticket = c.post("/api/tickets", json=SAMPLE).json()
        with TestClient(create_app(database_url="", sqlite_path=self.path)) as c:
            self.assertEqual(c.get("/api/tickets").json()[0]["id"], ticket["id"])

    def test_readiness_changes_when_table_unavailable(self):
        with TestClient(self.app) as c:
            os.remove(self.path)
            self.assertEqual(c.get("/health").status_code, 200)
            self.assertEqual(c.get("/ready").status_code, 503)

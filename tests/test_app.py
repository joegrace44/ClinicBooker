# Security tests for the secure version. Run from the project folder with: pytest
import os
import sqlite3
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as clinic


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(clinic, "DB", str(tmp_path / "test.db"))
    clinic.init_db()
    return clinic.app.test_client()


def login(client, username, password="password123", register=True):
    if register:
        client.post("/register", data={"username": username, "password": password})
    return client.post("/login", data={"username": username, "password": password})


def test_t01_password_is_hashed(client):
    login(client, "alice")
    stored = sqlite3.connect(clinic.DB).execute("SELECT password FROM users WHERE username='alice'").fetchone()[0]
    assert stored != "password123"


def test_t02_sql_injection_in_search_returns_nothing(client):
    login(client, "alice")
    page = client.get("/?q=zzz' OR 1=1 --").get_data(as_text=True)
    assert "No doctors found" in page


def test_t03_reflected_xss_is_escaped(client):
    login(client, "alice")
    page = client.get('/?q=<script>alert("XSS")</script>').get_data(as_text=True)
    assert "<script>alert" not in page
    assert "Invalid search" in page


def test_t03b_xss_is_escaped_even_if_validation_is_bypassed(client):
    # Defence in depth: the template still escapes anything that gets through
    login(client, "alice")
    page = client.get("/?q=O'Brien").get_data(as_text=True)
    assert "O&#39;Brien" in page


def test_t04_stored_xss_is_escaped_on_admin_page(client):
    login(client, "alice")
    client.post("/book", data={"doctor_id": "1", "reason": '<script>alert("XSS")</script>'})
    admin = clinic.app.test_client()
    login(admin, "admin", "admin123", register=False)
    page = admin.get("/admin").get_data(as_text=True)
    assert "<script>alert" not in page


def test_t05_cannot_view_another_patients_appointment(client):
    login(client, "alice")
    client.post("/book", data={"doctor_id": "1", "reason": "Check-up"})
    other = clinic.app.test_client()
    login(other, "mallory")
    assert other.get("/appointment/1").status_code == 404


def test_t06_csp_header_is_set(client):
    login(client, "alice")
    assert client.get("/").headers["Content-Security-Policy"] == "default-src 'self'"

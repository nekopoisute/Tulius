# tests/backend/test_api.py
import pytest
import os

os.environ["SIE_DB_PATH"] = "/tmp/test_sie.db"

from backend.main import app
from fastapi.testclient import TestClient

client = TestClient(app)

def setup_function():
    from backend.database import init_db
    try:
        os.remove("/tmp/test_sie.db")
    except FileNotFoundError:
        pass
    init_db()

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}

def test_create_and_list_tags():
    r = client.post("/tags/", json={"name": "测试标签", "color": "#ff0000"})
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "测试标签"
    assert data["created_by"] == "user"

    r2 = client.get("/tags/")
    names = [t["name"] for t in r2.json()]
    assert "测试标签" in names

def test_duplicate_tag_returns_409():
    client.post("/tags/", json={"name": "重复标签"})
    r = client.post("/tags/", json={"name": "重复标签"})
    assert r.status_code == 409

def test_list_images_empty():
    r = client.get("/images/")
    assert r.status_code == 200
    assert r.json() == []

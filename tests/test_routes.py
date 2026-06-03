import pytest
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_get_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_get_metrics():
    response = client.get("/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "cpu_percent" in data
    assert "memory_percent" in data

def test_post_server_no_auth():
    payload = {"name": "test-server", "host": "127.0.0.1", "port": 8080}
    response = client.post("/servers", json=payload)
    assert response.status_code == 403

def test_post_server_with_auth():
    payload = {"name": "test-server", "host": "127.0.0.1", "port": 8080}
    headers = {"X-API-Key": "ops-secret"}
    response = client.post("/servers", json=payload, headers=headers)
    assert response.status_code == 201
    
    data = response.json()
    assert data["id"] == 1
    assert data["status"] == "unknown"
    
    get_response = client.get("/servers")
    assert get_response.status_code == 200
    assert len(get_response.json()) == 1

def test_get_nonexistent_server():
    response = client.get("/servers/999")
    assert response.status_code == 404
import pytest
from fastapi.testclient import TestClient
from eventora.app import create_app

@pytest.fixture
def app(tmp_path):
    return create_app(tmp_path / 'test.sqlite3', 'test-secret-' + 'x'*48)

@pytest.fixture
def client(app):
    with TestClient(app) as client:
        yield client

def register(client, email='buyer@example.com', password='StrongPass123!'):
    return client.post('/api/auth/register', json={'email': email, 'password': password})

def login(client, email='buyer@example.com', password='StrongPass123!'):
    response = client.post('/api/auth/login', json={'email': email, 'password': password})
    assert response.status_code == 200, response.text
    return {'Authorization': 'Bearer ' + response.json()['access_token']}

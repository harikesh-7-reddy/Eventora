from .conftest import register, login


def test_register_and_login(client):
    result = register(client)
    assert result.status_code == 201
    assert result.json()['role'] == 'customer'
    assert 'password_hash' not in result.json()
    assert login(client)['Authorization'].startswith('Bearer ')


def test_duplicate_email_case_insensitive(client):
    assert register(client).status_code == 201
    assert register(client, 'BUYER@example.com').status_code == 409


def test_invalid_login_and_registration(client):
    assert register(client).status_code == 201
    assert client.post('/api/auth/login',json={'email':'buyer@example.com','password':'incorrect'}).status_code == 401
    assert register(client,'bad','x').status_code == 422


def test_no_self_assigned_admin(client):
    result = client.post('/api/auth/register',json={'email':'bad@example.com','password':'StrongPass123!','role':'admin'})
    assert result.status_code == 422


def test_protected_endpoint_requires_valid_token(client):
    assert client.get('/api/events').status_code == 401
    assert client.get('/api/events',headers={'Authorization':'Bearer not-a-token'}).status_code == 401

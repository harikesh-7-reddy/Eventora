"""Additional acceptance and regression tests for the Eventora kata.

All databases are temporary pytest fixtures; no live data is used.
These tests were added after the original implementation, not as original TDD.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier

import jwt
import pytest

from .conftest import register, login
from .test_events import EVENT, admin_headers, make_event
from .test_bookings import book, seats

SECRET = 'test-secret-' + 'x' * 48  # Matches the disposable app fixture only.


@pytest.fixture
def accounts(app, client):
    admin = admin_headers(app, client)
    assert register(client).status_code == 201
    assert register(client, 'other@example.com').status_code == 201
    return admin, login(client), login(client, 'other@example.com')


@pytest.mark.parametrize('method,path,body', [
    ('GET', '/api/events', None),
    ('GET', '/api/events/search', None),
    ('POST', '/api/events', EVENT),
    ('PUT', '/api/events/1', EVENT),
    ('DELETE', '/api/events/1', None),
    ('POST', '/api/events/1/book', {'tickets': 1}),
    ('POST', '/api/events/1/add-seats', {'seats': 1}),
    ('POST', '/api/events/1/remove-seats', {'seats': 1}),
    ('GET', '/api/bookings/me', None),
    ('POST', '/api/bookings/1/cancel', None),
])
def test_every_protected_route_requires_authentication(client, method, path, body):
    for headers in ({}, {'Authorization': 'Bearer invalid'}):
        result = client.request(method, path, headers=headers, json=body)
        assert result.status_code == 401, result.text
        assert result.json()['detail']


@pytest.mark.parametrize('variant', ['expired', 'wrong_signature', 'wrong_issuer', 'missing_exp'])
def test_jwt_validation(client, variant):
    user = register(client).json()
    now = datetime.now(timezone.utc)
    payload = {'sub': str(user['id']), 'iat': now-timedelta(hours=1),
               'exp': now+timedelta(hours=1), 'iss': 'eventora'}
    secret = SECRET
    if variant == 'expired':
        payload['exp'] = now-timedelta(minutes=1)
    elif variant == 'wrong_signature':
        secret = 'another-test-secret-' + 'z'*40
    elif variant == 'wrong_issuer':
        payload['iss'] = 'another-app'
    else:
        del payload['exp']
    token = jwt.encode(payload, secret, algorithm='HS256')
    result = client.get('/api/events', headers={'Authorization': 'Bearer '+token})
    assert result.status_code == 401, result.text


def test_password_is_hashed_and_not_returned(app, client):
    result = register(client)
    assert result.status_code == 201
    assert set(result.json()) == {'id', 'email', 'role'}
    with app.state.db.connect() as conn:
        row = conn.execute('SELECT password_hash FROM users').fetchone()
        assert row['password_hash'].startswith('$argon2')
        assert 'StrongPass123!' not in row['password_hash']
    response = client.post('/api/auth/login', json={'email':'buyer@example.com','password':'StrongPass123!'})
    assert response.status_code == 200
    assert set(response.json()['user']) == {'id', 'email', 'role'}


def test_event_fields_and_unique_ids(client, accounts):
    admin, buyer, _ = accounts
    first = make_event(client, admin)
    second = make_event(client, admin, event_code='SECOND')
    assert first['id'] != second['id']
    assert {'id','event_code','name','venue','category','starts_at','ticket_price','seats_available'} <= first.keys()
    for key in ['event_code','name','venue','category','starts_at','ticket_price','seats_available']:
        payload = EVENT.copy(); payload.pop(key)
        result = client.post('/api/events', headers=admin, json=payload)
        assert result.status_code == 422, (key, result.text)
    assert len(client.get('/api/events', headers=buyer).json()) == 2


def test_duplicate_update_does_not_change_original(client, accounts):
    admin, buyer, _ = accounts
    first = make_event(client, admin)
    second = make_event(client, admin, event_code='SECOND', name='Original')
    response = client.put(f"/api/events/{second['id']}", headers=admin,
                          json=EVENT | {'event_code': first['event_code'].lower(), 'name':'Unwanted'})
    assert response.status_code == 409
    assert 'code' in response.json()['detail'].lower()
    events = client.get('/api/events', headers=buyer).json()
    assert next(e for e in events if e['id']==second['id']) == second


def test_date_filters_independent_and_inclusive(client, accounts):
    admin, buyer, _ = accounts
    first = make_event(client, admin, starts_at='2035-06-01T12:00:00Z')
    last = make_event(client, admin, event_code='LAST', starts_at='2035-06-02T12:00:00Z')
    make_event(client, admin, event_code='OUTSIDE', starts_at='2035-06-03T12:00:00Z')
    params = {'from_date':'2035-06-01T12:00:00Z','to_date':'2035-06-02T12:00:00Z'}
    response = client.get('/api/events/search', headers=buyer, params=params)
    assert response.status_code == 200
    assert [e['id'] for e in response.json()] == [first['id'],last['id']]
    assert client.get('/api/events/search',headers=buyer,params={'from_date':params['to_date'],'to_date':params['from_date']}).status_code == 422


def test_combined_search_and_empty_result(client, accounts):
    admin, buyer, _ = accounts
    match = make_event(client, admin, ticket_price='0')
    make_event(client, admin, event_code='EXPENSIVE', ticket_price='500')
    make_event(client, admin, event_code='OTHER', category='sports', ticket_price='0')
    filters = {'name':'music','venue':'city','category':'concert','min_price':'0','max_price':'0'}
    response = client.get('/api/events/search', headers=buyer, params=filters)
    assert response.status_code == 200
    assert [e['id'] for e in response.json()] == [match['id']]
    assert client.get('/api/events/search', headers=buyer, params={'name':'no-such-event'}).json() == []


def test_missing_event_and_booking_return_not_found(client, accounts):
    admin, buyer, _ = accounts
    for method, path, headers, payload in [
        ('PUT','/api/events/99999',admin,EVENT),
        ('DELETE','/api/events/99999',admin,None),
        ('POST','/api/events/99999/add-seats',admin,{'seats':1}),
        ('POST','/api/events/99999/remove-seats',admin,{'seats':1}),
        ('POST','/api/events/99999/book',buyer,{'tickets':1}),
        ('POST','/api/bookings/99999/cancel',buyer,None),
    ]:
        response = client.request(method,path,headers=headers,json=payload)
        assert response.status_code == 404, response.text
        assert response.json()['detail']


def test_empty_and_extra_booking_payloads_are_rejected(client, accounts):
    admin, buyer, _ = accounts
    event = make_event(client, admin)
    for body in [{}, {'tickets':1,'total_price':0}, {'tickets':1,'user_id':999}]:
        response = client.post(f"/api/events/{event['id']}/book", headers=buyer,json=body)
        assert response.status_code == 422, response.text
    assert seats(client,buyer,event) == 5
    assert client.get('/api/bookings/me',headers=buyer).json() == []


def test_exact_money_calculation(client, accounts):
    admin, buyer, _ = accounts
    event = make_event(client,admin,ticket_price='0.10')
    response = book(client,buyer,event,3)
    assert response.status_code == 201, response.text
    assert response.json()['total_price'] == '0.30'


def test_two_customers_compete_for_exactly_one_ticket(client, accounts):
    admin, buyer, other = accounts
    event = make_event(client,admin,seats_available=1,ticket_price='100')
    ready = Barrier(2,timeout=10)
    def purchase(headers):
        ready.wait()
        return book(client,headers,event,1)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(purchase,[buyer,other]))
    assert sorted(r.status_code for r in results) == [201,409]
    assert seats(client,admin,event) == 0
    bookings = sum((client.get('/api/bookings/me',headers=h).json() for h in (buyer,other)),[])
    assert len(bookings) == 1
    assert bookings[0]['tickets'] == 1 and bookings[0]['total_price'] == '100.00'
    assert bookings[0]['status'] == 'confirmed'


def test_admin_cannot_cancel_another_users_booking(client, accounts):
    admin,buyer,_ = accounts
    event = make_event(client,admin)
    booking = book(client,buyer,event,2).json()
    result = client.post(f"/api/bookings/{booking['id']}/cancel",headers=admin)
    assert result.status_code == 403
    assert seats(client,admin,event) == 3
    assert client.get('/api/bookings/me',headers=buyer).json()[0]['status'] == 'confirmed'


def test_concurrent_duplicate_event_creation(client, accounts):
    admin,_,_ = accounts
    ready = Barrier(2,timeout=10)
    def create(_):
        ready.wait()
        return client.post('/api/events',headers=admin,json=EVENT)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(create,range(2)))
    assert sorted(r.status_code for r in results) == [201,409]
    assert len(client.get('/api/events',headers=admin).json()) == 1


def test_add_seats_to_sold_out_event(client, accounts):
    admin,buyer,_ = accounts
    event=make_event(client,admin,seats_available=0)
    assert book(client,buyer,event,1).status_code == 409
    response=client.post(f"/api/events/{event['id']}/add-seats",headers=admin,json={'seats':2})
    assert response.status_code == 200 and response.json()['seats_available'] == 2
    assert book(client,buyer,event,2).status_code == 201
    assert seats(client,buyer,event) == 0

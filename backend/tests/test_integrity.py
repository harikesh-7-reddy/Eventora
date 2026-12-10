from datetime import datetime, timezone
from .conftest import register, login
from .test_events import admin_headers, make_event, EVENT
from .test_bookings import book, seats
from eventora.app import create_app
from fastapi.testclient import TestClient


def test_edit_event_details_does_not_overwrite_stock(app,client):
    admin=admin_headers(app,client); event=make_event(client,admin)
    register(client); buyer=login(client)
    assert book(client,buyer,event,2).status_code==201
    payload=EVENT|{'name':'Updated title'}; payload.pop('seats_available')
    result=client.put(f"/api/events/{event['id']}",headers=admin,json=payload)
    assert result.status_code==200, result.text
    assert seats(client,buyer,event)==3


def test_failed_booking_insert_rolls_back_inventory(app,client):
    admin=admin_headers(app,client); event=make_event(client,admin)
    register(client); buyer=login(client)
    with app.state.db.connect(write=True) as conn:
        conn.execute("CREATE TRIGGER fail_booking BEFORE INSERT ON bookings BEGIN SELECT RAISE(ABORT,'simulated failure'); END")
    with TestClient(app,raise_server_exceptions=False) as failing:
        response=book(failing,buyer,event,2)
        assert response.status_code==500
    assert seats(client,buyer,event)==5
    assert client.get('/api/bookings/me',headers=buyer).json()==[]


def test_database_persists_across_app_instances(tmp_path):
    path=tmp_path/'persist.sqlite3'; secret='s'*40
    app=create_app(path,secret)
    with TestClient(app) as client:
        admin=admin_headers(app,client); event=make_event(client,admin)
        register(client); buyer=login(client); assert book(client,buyer,event,2).status_code==201
    with TestClient(create_app(path,secret)) as restarted:
        assert seats(restarted,buyer,event)==3
        assert len(restarted.get('/api/bookings/me',headers=buyer).json())==1


def test_event_start_boundary(tmp_path):
    now=datetime(2035,6,1,18,tzinfo=timezone.utc)
    app=create_app(tmp_path/'clock.sqlite3','s'*40,clock=lambda:now)
    with TestClient(app) as client:
        admin=admin_headers(app,client); event=make_event(client,admin)
        register(client); buyer=login(client)
        assert client.get('/api/events',headers=buyer).json()==[]
        assert book(client,buyer,event,1).status_code==409

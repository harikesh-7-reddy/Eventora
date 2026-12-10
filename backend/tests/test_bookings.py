from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import pytest
from .conftest import register, login
from .test_events import admin_headers, make_event, EVENT

@pytest.fixture
def setup(app,client):
    admin=admin_headers(app,client); event=make_event(client,admin)
    register(client); buyer=login(client)
    register(client,'other@example.com'); other=login(client,'other@example.com')
    return admin,buyer,other,event

def book(client,headers,event,tickets=2):
    return client.post(f"/api/events/{event['id']}/book",headers=headers,json={'tickets':tickets})

def seats(client,headers,event):
    return next(e['seats_available'] for e in client.get('/api/events',headers=headers).json() if e['id']==event['id'])

def test_booking_persists_price_and_user(client,setup):
    admin,buyer,other,event=setup
    result=book(client,buyer,event)
    assert result.status_code==201, result.text
    booking=result.json(); assert booking['tickets']==2 and booking['total_price']=='1999.00' and booking['status']=='confirmed'
    assert booking['event_id']==event['id'] and booking['booked_at'] and booking['user_id']
    assert seats(client,buyer,event)==3
    assert client.put(f"/api/events/{event['id']}",headers=admin,json=EVENT|{'ticket_price':'1.00','seats_available':3}).status_code==200
    assert client.get('/api/bookings/me',headers=buyer).json()[0]['total_price']=='1999.00'
    assert client.get('/api/bookings/me',headers=other).json()==[]

@pytest.mark.parametrize('quantity',[0,-1,1.5,True,'2',None,6])
def test_invalid_quantity_does_not_change_inventory(client,setup,quantity):
    _,buyer,_,event=setup
    result=book(client,buyer,event,quantity)
    assert result.status_code in (409,422), result.text
    assert seats(client,buyer,event)==5
    assert client.get('/api/bookings/me',headers=buyer).json()==[]

def test_sold_out_and_past_event(client,setup):
    admin,buyer,_,event=setup
    assert book(client,buyer,event,5).status_code==201
    assert book(client,buyer,event,1).status_code==409
    assert seats(client,buyer,event)==0
    past=make_event(client,admin,event_code='PAST',starts_at='2000-01-01T00:00:00Z')
    assert book(client,buyer,past,1).status_code==409
    assert book(client,buyer,{'id':99999},1).status_code==404

def test_cancellation_owner_and_double_cancel(client,setup):
    _,buyer,other,event=setup; booking=book(client,buyer,event).json()
    url=f"/api/bookings/{booking['id']}/cancel"
    assert client.post(url,headers=other).status_code==403
    assert seats(client,buyer,event)==3
    result=client.post(url,headers=buyer)
    assert result.status_code==200 and result.json()['status']=='cancelled'
    assert seats(client,buyer,event)==5
    assert client.post(url,headers=buyer).status_code==409
    assert seats(client,buyer,event)==5

def test_cancel_after_start(client,setup):
    admin,buyer,_,event=setup; booking=book(client,buyer,event).json()
    assert client.put(f"/api/events/{event['id']}",headers=admin,json=EVENT|{'starts_at':'2000-01-01T00:00:00Z','seats_available':3}).status_code==200
    assert client.post(f"/api/bookings/{booking['id']}/cancel",headers=buyer).status_code==409
    assert client.get('/api/bookings/me',headers=buyer).json()[0]['status']=='confirmed'

def test_parallel_booking_never_oversells(client,setup):
    _,buyer,other,event=setup
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda headers:book(client,headers,event,4),[buyer,other]))
    assert sorted(r.status_code for r in results)==[201,409]
    assert seats(client,buyer,event)==1

def test_parallel_cancellation_restores_once(client,setup):
    _,buyer,_,event=setup; booking=book(client,buyer,event).json(); url=f"/api/bookings/{booking['id']}/cancel"
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:client.post(url,headers=buyer),range(2)))
    assert sorted(r.status_code for r in results)==[200,409]
    assert seats(client,buyer,event)==5

def test_deleted_event_retains_booking_history(client,setup):
    admin,buyer,_,event=setup; booking=book(client,buyer,event).json()
    assert client.delete(f"/api/events/{event['id']}",headers=admin).status_code==204
    assert book(client,buyer,event,1).status_code==404
    assert client.get('/api/bookings/me',headers=buyer).json()[0]['event_deleted'] is True
    assert client.post(f"/api/bookings/{booking['id']}/cancel",headers=buyer).status_code==200

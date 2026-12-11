"""Capacity reductions must preserve confirmed bookings and atomic inventory."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from .conftest import register, login
from .test_events import admin_headers, make_event
from .test_bookings import book, seats


@pytest.fixture
def capacity(app, client):
    admin = admin_headers(app, client)
    event = make_event(client, admin)
    register(client)
    return admin, login(client), event


def remove(client, headers, event, quantity):
    return client.post(f"/api/events/{event['id']}/remove-seats", headers=headers,
                       json={'seats': quantity})


def test_remove_only_unbooked_seats_and_restore_cancelled_tickets(client, capacity):
    admin, buyer, event = capacity
    booking = book(client, buyer, event, 2).json()
    response = remove(client, admin, event, 3)
    assert response.status_code == 200, response.text
    assert response.json()['seats_available'] == 0
    assert remove(client, admin, event, 1).status_code == 409
    assert client.get('/api/bookings/me', headers=buyer).json()[0] == booking
    assert client.post(f"/api/bookings/{booking['id']}/cancel", headers=buyer).status_code == 200
    assert seats(client, admin, event) == 2


@pytest.mark.parametrize('quantity', [0, -1, 1.5, True, '2', None, 10000001])
def test_invalid_removal_leaves_inventory_unchanged(client, capacity, quantity):
    admin, _, event = capacity
    assert remove(client, admin, event, quantity).status_code == 422
    assert seats(client, admin, event) == 5


def test_removal_requires_admin_and_existing_event(client, capacity):
    admin, buyer, event = capacity
    assert remove(client, buyer, event, 1).status_code == 403
    assert remove(client, {}, event, 1).status_code == 401
    assert remove(client, admin, {'id': 99999}, 1).status_code == 404
    assert seats(client, admin, event) == 5
    assert client.delete(f"/api/events/{event['id']}", headers=admin).status_code == 204
    assert remove(client, admin, event, 1).status_code == 404


def test_over_removal_does_not_change_inventory(client, capacity):
    admin, _, event = capacity
    response = remove(client, admin, event, 6)
    assert response.status_code == 409
    assert 'available' in response.json()['detail'].lower()
    assert seats(client, admin, event) == 5


def test_booking_and_removal_compete_for_last_seat(client, capacity):
    admin, buyer, _ = capacity
    event = make_event(client, admin, event_code='LAST', seats_available=1)
    ready = Barrier(2, timeout=5)

    def purchase():
        ready.wait()
        return book(client, buyer, event, 1)

    def reduce_capacity():
        ready.wait()
        return remove(client, admin, event, 1)

    with ThreadPoolExecutor(max_workers=2) as pool:
        purchase_job = pool.submit(purchase)
        removal_job = pool.submit(reduce_capacity)
        purchase_result, removal_result = purchase_job.result(), removal_job.result()
    assert (purchase_result.status_code, removal_result.status_code) in [(201, 409), (409, 200)]
    assert seats(client, admin, event) == 0
    bookings = client.get('/api/bookings/me', headers=buyer).json()
    assert len(bookings) == (1 if purchase_result.status_code == 201 else 0)


def test_parallel_removals_cannot_make_inventory_negative(client, capacity):
    admin, _, event = capacity
    ready = Barrier(2, timeout=5)

    def reduce_capacity(_):
        ready.wait()
        return remove(client, admin, event, 4)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(reduce_capacity, range(2)))
    assert sorted(r.status_code for r in results) == [200, 409]
    assert seats(client, admin, event) == 1

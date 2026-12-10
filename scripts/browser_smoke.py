"""Run a browser smoke test on a disposable database and the built SPA.

Start a test server with seeded demo events and create an administrator and
customer, then set EVENTORA_BROWSER_URL, EVENTORA_ADMIN_EMAIL,
EVENTORA_CUSTOMER_EMAIL and EVENTORA_BROWSER_PASSWORD before running.
This script modifies the disposable test database; do not use production data.
Requires Playwright and its Chromium browser (see README).
"""
import os
from playwright.sync_api import sync_playwright, expect

URL = os.environ.get('EVENTORA_BROWSER_URL', 'http://127.0.0.1:8000')
PASSWORD = os.environ['EVENTORA_BROWSER_PASSWORD']
ADMIN = os.environ['EVENTORA_ADMIN_EMAIL']
CUSTOMER = os.environ['EVENTORA_CUSTOMER_EMAIL']


def sign_in(page, email):
    page.get_by_label('Email address').fill(email)
    page.get_by_label('Password', exact=True).fill(PASSWORD)
    page.get_by_role('button', name='Sign in', exact=True).click()
    expect(page.get_by_role('heading', name='Indie Nights Live')).to_be_visible()


def run():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={'width': 1280, 'height': 960})
        page.on('dialog', lambda dialog: dialog.accept())
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(URL)
        sign_in(page, CUSTOMER)
        page.get_by_label('Event name', exact=True).fill('Indie')
        page.get_by_role('button', name='Search events').click()
        expect(page.get_by_text('1 event', exact=True)).to_be_visible()
        page.get_by_role('button', name='Book tickets', exact=True).click()
        page.get_by_label('Number of tickets').fill('2')
        page.get_by_role('button', name='Confirm booking').click()
        expect(page.get_by_text('confirmed! View it', exact=False)).to_be_visible()
        page.get_by_role('button', name='My bookings').click()
        booking = page.get_by_role('button', name='Cancel booking', exact=True).first
        expect(booking).to_be_enabled()
        booking.click()
        expect(page.get_by_text('Booking cancelled. Seats have been returned.')).to_be_visible()
        page.get_by_role('button', name='Sign out').click()
        sign_in(page, ADMIN)
        page.get_by_role('button', name='Admin', exact=True).click()
        expect(page.get_by_role('heading', name='Manage events')).to_be_visible()
        assert not errors, errors
        browser.close()
        print('Browser smoke passed.')


if __name__ == '__main__':
    run()

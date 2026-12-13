"""Optional real-browser acceptance checks, using an isolated server and database.
Run from the project root after building frontend: python scripts/regression_browser.py
Requires playwright and its Chromium browser. Never points at the running demo app.
"""
import secrets
import socket
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from eventora.app import create_app
from fastapi.staticfiles import StaticFiles
import uvicorn
from playwright.sync_api import sync_playwright, expect

PASSWORD = 'DisposableTestPass123!'
ADMIN = 'qa-admin@example.com'
CUSTOMER = 'qa-customer@example.com'
NAME = 'Regression Concert'


def credentials(page, email):
    page.get_by_label('Email address').fill(email)
    page.get_by_label('Password', exact=True).fill(PASSWORD)


def nav(page, name):
    page.get_by_role('button', name=name, exact=True).click()


def card(page, name):
    return page.locator('article').filter(has=page.get_by_role('heading', name=name, exact=True))


def run_browser(url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(viewport={'width':1280,'height':900})
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('dialog', lambda dialog: dialog.accept())
            page.goto(url)
            credentials(page, ADMIN)
            nav(page, 'Sign in')
            expect(page.get_by_role('heading',name='Upcoming events')).to_be_visible()
            nav(page,'Admin')
            expect(page.get_by_role('heading',name='Manage events')).to_be_visible()
            # Admin: create, edit, add, remove and reject over-removal.
            page.get_by_label('Event code', exact=True).fill('QA-001')
            page.get_by_label('Event name', exact=True).fill(NAME)
            page.get_by_label('Venue', exact=True).fill('QA Hall')
            page.locator('form.admin-form select').select_option('concert')
            page.get_by_label('Start date and time').fill((datetime.now()+timedelta(days=10)).strftime('%Y-%m-%dT%H:%M'))
            page.get_by_label('Ticket price (INR)').fill('100')
            page.get_by_label('Available seats', exact=True).fill('2')
            nav(page,'Create event')
            expect(card(page,NAME)).to_contain_text('2 seats available')
            card(page,NAME).get_by_role('button',name='Edit',exact=True).click()
            page.get_by_label('Ticket price (INR)').fill('125')
            nav(page,'Save changes')
            expect(card(page,NAME)).to_contain_text('₹125.00')
            adjust = page.get_by_label(f'Seat adjustment for {NAME}')
            adjust.fill('3')
            card(page,NAME).get_by_role('button',name='Add seats',exact=True).click()
            expect(card(page,NAME)).to_contain_text('5 seats available')
            adjust.fill('4')
            card(page,NAME).get_by_role('button',name='Remove seats',exact=True).click()
            expect(card(page,NAME)).to_contain_text('1 seats available')
            adjust.fill('2')
            card(page,NAME).get_by_role('button',name='Remove seats',exact=True).click()
            expect(page.get_by_role('alert')).to_contain_text('Cannot remove more seats')
            expect(card(page,NAME)).to_contain_text('1 seats available')
            print('PASS: admin creation, editing, capacity changes and over-removal rejection')
            nav(page,'Sign out')
            # Customer: register through UI, search, validate, book, cancel.
            nav(page,'Create an account')
            credentials(page,CUSTOMER)
            nav(page,'Create account')
            expect(page.get_by_role('heading',name='Upcoming events')).to_be_visible()
            expect(page.get_by_role('button',name='Admin',exact=True)).to_have_count(0)
            page.get_by_label('Event name',exact=True).fill('Regression')
            page.get_by_label('Venue',exact=True).fill('QA Hall')
            page.locator('form.filter-panel select').select_option('concert')
            page.get_by_text('More filters: dates and price',exact=True).click()
            page.get_by_label('Min price',exact=True).fill('125')
            page.get_by_label('Max price',exact=True).fill('125')
            nav(page,'Search events')
            expect(card(page,NAME)).to_be_visible()
            card(page,NAME).get_by_role('button',name='Book tickets',exact=True).click()
            page.get_by_label('Number of tickets').fill('2')
            expect(page.get_by_role('button',name='Confirm booking')).to_be_disabled()
            page.get_by_label('Number of tickets').fill('1')
            nav(page,'Confirm booking')
            expect(card(page,NAME).get_by_role('button',name='Sold out')).to_be_disabled()
            nav(page,'My bookings')
            expect(card(page,NAME)).to_contain_text('confirmed')
            expect(card(page,NAME)).to_contain_text('₹125.00')
            card(page,NAME).get_by_role('button',name='Cancel booking').click()
            expect(card(page,NAME).get_by_role('button',name='Cancelled',exact=True)).to_be_disabled()
            nav(page,'Explore events')
            expect(card(page,NAME).get_by_role('button',name='Book tickets')).to_be_enabled()
            page.reload()
            expect(card(page,NAME)).to_contain_text('1 seats left')
            print('PASS: customer registration, filters, quantity validation, booking, sold out, cancellation and refresh')
            # Mobile width smoke; this is not a full accessibility or design audit.
            page.set_viewport_size({'width':390,'height':844})
            expect(card(page,NAME)).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'Horizontal overflow on mobile'
            page.set_viewport_size({'width':1280,'height':900})
            print('PASS: mobile viewport overflow check')
            nav(page,'Sign out')
            credentials(page,ADMIN)
            nav(page,'Sign in')
            nav(page,'Admin')
            card(page,NAME).get_by_role('button',name='Delete',exact=True).click()
            expect(page.get_by_text('No upcoming events. Create your first event above.', exact=True)).to_be_visible()
            expect(card(page,NAME)).to_have_count(0)
            assert not errors, errors
            print('PASS: deletion and no uncaught browser errors')
        finally:
            browser.close()


def main():
    dist = ROOT / 'frontend' / 'dist'
    if not (dist / 'index.html').is_file():
        raise SystemExit('Build frontend first: cd frontend; npm run build')
    with tempfile.TemporaryDirectory(prefix='eventora-browser-') as temp:
        app = create_app(Path(temp)/'browser.sqlite3',secrets.token_urlsafe(48))
        app.state.auth.create_user(ADMIN,PASSWORD,'admin')
        app.mount('/',StaticFiles(directory=dist,html=True),name='frontend')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            sock.listen(128)
            port = sock.getsockname()[1]
            server = uvicorn.Server(uvicorn.Config(app,log_level='warning',lifespan='on'))
            worker = threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True)
            worker.start()
            try:
                deadline = time.monotonic()+15
                while not server.started and worker.is_alive() and time.monotonic()<deadline:
                    time.sleep(.05)
                if not server.started:
                    raise RuntimeError('Isolated test server did not start')
                run_browser(f'http://127.0.0.1:{port}')
            finally:
                server.should_exit=True
                worker.join(timeout=15)
                if worker.is_alive():
                    raise RuntimeError('Isolated test server did not shut down')


if __name__ == '__main__':
    main()

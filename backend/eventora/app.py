"""HTTP boundary: validation, authorization and route wiring."""
from pathlib import Path
import os
from fastapi import FastAPI, Depends, Response
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from .auth import AuthService
from .db import Database
from .errors import DomainError
from .schemas import Register, Login, EventInput, EventUpdate, SeatInput, Money, BookingInput
from .events import EventService, utc_now
from .bookings import BookingService
from pydantic import AwareDatetime


def create_app(db_path, secret, clock=None):
    if len(secret) < 32:
        raise ValueError('EVENTORA_SECRET must contain at least 32 characters.')
    app = FastAPI(title='Eventora API',version='1.0.0')
    db = Database(db_path)
    auth = AuthService(db,secret)
    app.state.db, app.state.auth = db, auth
    event_service = EventService(db,clock or utc_now)
    booking_service = BookingService(db,clock or utc_now)
    bearer = HTTPBearer(auto_error=False)

    @app.exception_handler(DomainError)
    async def domain_error(request, exc):
        return JSONResponse(status_code=exc.status,content={'detail':str(exc)},headers={'WWW-Authenticate':'Bearer'} if exc.status==401 else None)

    def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
        if not credentials:
            raise DomainError(401,'Authentication required.')
        return auth.current_user(credentials.credentials)

    def admin(user=Depends(current_user)):
        if user['role']!='admin':
            raise DomainError(403,'Administrator access required.')
        return user

    @app.post('/api/auth/register',status_code=201)
    def register(body:Register):
        return auth.create_user(body.email,body.password)

    @app.post('/api/auth/login')
    def login(body:Login):
        return auth.login(body.email,body.password)

    @app.get('/api/events')
    def events(user=Depends(current_user)):
        return event_service.list()

    @app.get('/api/events/search')
    def search(name:str|None=None,venue:str|None=None,category:str|None=None,from_date:AwareDatetime|None=None,to_date:AwareDatetime|None=None,min_price:Money|None=None,max_price:Money|None=None,user=Depends(current_user)):
        return event_service.list(name,venue,category,from_date,to_date,min_price,max_price)

    @app.post('/api/events',status_code=201)
    def create_event(body:EventInput,user=Depends(admin)):
        return event_service.create(body)

    @app.put('/api/events/{event_id}')
    def update_event(event_id:int,body:EventUpdate,user=Depends(admin)):
        return event_service.update(event_id,body)

    @app.delete('/api/events/{event_id}',status_code=204)
    def delete_event(event_id:int,user=Depends(admin)):
        event_service.delete(event_id)
        return Response(status_code=204)

    @app.post('/api/events/{event_id}/add-seats')
    def add_seats(event_id:int,body:SeatInput,user=Depends(admin)):
        return event_service.add_seats(event_id,body.seats)

    @app.post('/api/events/{event_id}/remove-seats')
    def remove_seats(event_id:int,body:SeatInput,user=Depends(admin)):
        return event_service.remove_seats(event_id,body.seats)

    @app.post('/api/events/{event_id}/book',status_code=201)
    def book(event_id:int,body:BookingInput,user=Depends(current_user)):
        return booking_service.book(user['id'],event_id,body.tickets)

    @app.get('/api/bookings/me')
    def my_bookings(user=Depends(current_user)):
        return booking_service.mine(user['id'])

    @app.post('/api/bookings/{booking_id}/cancel')
    def cancel(booking_id:int,user=Depends(current_user)):
        return booking_service.cancel(user['id'],booking_id)

    return app


def from_env():
    secret = os.environ.get('EVENTORA_SECRET','')
    app = create_app(os.environ.get('EVENTORA_DB','data/eventora.sqlite3'),secret)
    frontend = Path(__file__).resolve().parents[2] / 'frontend' / 'dist'
    if frontend.is_dir():
        app.mount('/',StaticFiles(directory=frontend,html=True),name='frontend')
    return app

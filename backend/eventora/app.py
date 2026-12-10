"""HTTP boundary: validation, authorization and route wiring."""
from pathlib import Path
import os
from fastapi import FastAPI, Depends
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from .auth import AuthService
from .db import Database
from .errors import DomainError
from .schemas import Register, Login


def create_app(db_path, secret, clock=None):
    if len(secret) < 32:
        raise ValueError('EVENTORA_SECRET must contain at least 32 characters.')
    app = FastAPI(title='Eventora API',version='1.0.0')
    db = Database(db_path)
    auth = AuthService(db,secret)
    app.state.db, app.state.auth = db, auth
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
        return []

    return app


def from_env():
    secret = os.environ.get('EVENTORA_SECRET','')
    app = create_app(os.environ.get('EVENTORA_DB','data/eventora.sqlite3'),secret)
    frontend = Path(__file__).resolve().parents[2] / 'frontend' / 'dist'
    if frontend.is_dir():
        app.mount('/',StaticFiles(directory=frontend,html=True),name='frontend')
    return app

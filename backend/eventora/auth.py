"""Password hashing, account creation and JWT validation."""
import sqlite3
from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from .errors import DomainError

hasher = PasswordHasher()
# Verify against a dummy hash for unknown accounts as well.
DUMMY_HASH = hasher.hash('not-a-real-password')

class AuthService:
    def __init__(self, db, secret):
        self.db, self.secret = db, secret

    def create_user(self, email, password, role='customer'):
        email = email.strip().lower()
        hashed = hasher.hash(password)
        try:
            with self.db.connect(write=True) as conn:
                cur = conn.execute('INSERT INTO users(email,password_hash,role) VALUES (?,?,?)', (email,hashed,role))
                return {'id':cur.lastrowid,'email':email,'role':role}
        except sqlite3.IntegrityError as exc:
            raise DomainError(409, 'An account with this email already exists.') from exc

    def login(self, email, password):
        with self.db.connect() as conn:
            user = conn.execute('SELECT * FROM users WHERE email=?', (email.strip().lower(),)).fetchone()
        try:
            valid = hasher.verify(user['password_hash'] if user else DUMMY_HASH, password)
        except VerificationError:
            valid = False
        if not user or not valid:
            raise DomainError(401, 'Invalid email or password.')
        now = datetime.now(timezone.utc)
        token = jwt.encode({'sub':str(user['id']),'iat':now,'exp':now+timedelta(hours=2),'iss':'eventora'}, self.secret, algorithm='HS256')
        return {'access_token':token,'token_type':'bearer','user':{'id':user['id'],'email':user['email'],'role':user['role']}}

    def current_user(self, token):
        try:
            claims = jwt.decode(token,self.secret,algorithms=['HS256'],issuer='eventora',options={'require':['exp','sub','iat','iss']})
            user_id = int(claims['sub'])
        except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
            raise DomainError(401,'Invalid or expired session. Please sign in again.') from exc
        with self.db.connect() as conn:
            user = conn.execute('SELECT id,email,role FROM users WHERE id=?',(user_id,)).fetchone()
        if not user:
            raise DomainError(401,'Account no longer exists.')
        return dict(user)

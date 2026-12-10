"""Explicit local administrator provisioning and optional fictional sample events."""
import argparse
import getpass
import os
from datetime import timedelta
from .auth import AuthService
from .db import Database
from .events import EventService, utc_now
from .schemas import Register, EventInput
from .errors import DomainError


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    admin=sub.add_parser('create-admin'); admin.add_argument('email')
    sub.add_parser('seed-demo')
    args=parser.parse_args()
    db=Database(os.environ.get('EVENTORA_DB','data/eventora.sqlite3'))
    if args.command=='create-admin':
        password=getpass.getpass('Administrator password (8+ characters): ')
        if password!=getpass.getpass('Confirm password: '):
            parser.error('Passwords do not match.')
        validated=Register(email=args.email,password=password)
        try:
            user=AuthService(db,'unused-for-provisioning').create_user(validated.email,validated.password,'admin')
        except DomainError as exc:
            parser.error(str(exc))
        print(f"Created administrator {user['email']}")
    else:
        events=EventService(db)
        samples=[('DEMO-MUSIC','Indie Nights Live','The Foundry','concert','899.00',42,7),('DEMO-TECH','Future Makers Summit','Convention Centre','conference','499.00',120,9),('DEMO-SPORT','City Premier League','Metro Arena','sports','699.00',0,12),('DEMO-STAGE','Stories After Dark','Studio Theatre','theatre','350.00',25,15),('DEMO-ART','Weekend Design Lab','Creative Hub','workshop','299.00',18,18),('DEMO-MUSIC2','Acoustic Sunday','Riverside Stage','concert','549.00',80,21)]
        for code,name,venue,category,price,seats,days in samples:
            body=EventInput(event_code=code,name=name,venue=venue,category=category,ticket_price=price,seats_available=seats,starts_at=utc_now()+timedelta(days=days))
            try: events.create(body)
            except DomainError as exc:
                if exc.status!=409: raise
        print('Fictional demo events seeded (existing codes skipped).')

if __name__=='__main__': main()

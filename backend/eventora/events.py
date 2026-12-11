"""Event queries and administrator operations. Prices are integer minor units."""
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal
from .errors import DomainError


def utc_now():
    return datetime.now(timezone.utc)


def event_has_started(event, now):
    return event['starts_at'] <= utc_text(now)


def utc_text(value):
    return value.astimezone(timezone.utc).isoformat(timespec='microseconds')


def money(cents):
    return f'{Decimal(cents)/100:.2f}'


def event_view(row):
    result = dict(row)
    result['ticket_price'] = money(result.pop('price_cents'))
    result.pop('deleted',None)
    return result


def get_event(conn, event_id, include_deleted=False):
    sql = 'SELECT * FROM events WHERE id=?' + ('' if include_deleted else ' AND deleted=0')
    row = conn.execute(sql,(event_id,)).fetchone()
    if row is None:
        raise DomainError(404,'Event not found.')
    return row


class EventService:
    def __init__(self, db, clock=utc_now):
        self.db, self.clock = db, clock

    @staticmethod
    def values(body):
        return (body.event_code.upper(),body.name,body.venue,body.category.lower(),utc_text(body.starts_at),int(body.ticket_price*100))

    def create(self,body):
        try:
            with self.db.connect(write=True) as conn:
                cur=conn.execute('INSERT INTO events(event_code,name,venue,category,starts_at,price_cents,seats_available) VALUES (?,?,?,?,?,?,?)',self.values(body)+(body.seats_available,))
                return event_view(get_event(conn,cur.lastrowid))
        except sqlite3.IntegrityError as exc:
            raise DomainError(409,'Event code already exists.') from exc

    def update(self,event_id,body):
        try:
            with self.db.connect(write=True) as conn:
                existing = get_event(conn,event_id)
                seats = existing['seats_available'] if body.seats_available is None else body.seats_available
                conn.execute('UPDATE events SET event_code=?,name=?,venue=?,category=?,starts_at=?,price_cents=?,seats_available=? WHERE id=?',self.values(body)+(seats,event_id,))
                return event_view(get_event(conn,event_id))
        except sqlite3.IntegrityError as exc:
            raise DomainError(409,'Event code already exists.') from exc

    def delete(self,event_id):
        # Retain historical bookings and reserve the event code permanently.
        with self.db.connect(write=True) as conn:
            get_event(conn,event_id)
            conn.execute('UPDATE events SET deleted=1 WHERE id=?',(event_id,))

    def add_seats(self,event_id,seats):
        with self.db.connect(write=True) as conn:
            event=get_event(conn,event_id)
            if event['seats_available']+seats>10000000:
                raise DomainError(422,'Available seats cannot exceed 10,000,000.')
            conn.execute('UPDATE events SET seats_available=seats_available+? WHERE id=?',(seats,event_id))
            return event_view(get_event(conn,event_id))

    def remove_seats(self,event_id,seats):
        with self.db.connect(write=True) as conn:
            event = get_event(conn,event_id)
            if seats > event['seats_available']:
                raise DomainError(409,'Not enough available seats to remove. Confirmed bookings cannot be removed.')
            conn.execute('UPDATE events SET seats_available=seats_available-? WHERE id=?',(seats,event_id))
            return event_view(get_event(conn,event_id))

    def list(self,name=None,venue=None,category=None,from_date=None,to_date=None,min_price=None,max_price=None):
        if from_date and to_date and from_date>to_date:
            raise DomainError(422,'Start date must be before end date.')
        if min_price is not None and max_price is not None and min_price>max_price:
            raise DomainError(422,'Minimum price must not exceed maximum price.')
        conditions=['deleted=0','starts_at>?']; params=[utc_text(self.clock())]
        for field,value in [('name',name),('venue',venue)]:
            if value:
                conditions.append(f'instr(lower({field}),lower(?))>0'); params.append(value.strip())
        if category:
            conditions.append('category=?'); params.append(category.strip().lower())
        for field,operator,value in [('starts_at','>=',utc_text(from_date) if from_date else None),('starts_at','<=',utc_text(to_date) if to_date else None),('price_cents','>=',int(min_price*100) if min_price is not None else None),('price_cents','<=',int(max_price*100) if max_price is not None else None)]:
            if value is not None:
                conditions.append(f'{field}{operator}?'); params.append(value)
        with self.db.connect() as conn:
            rows=conn.execute('SELECT * FROM events WHERE '+' AND '.join(conditions)+' ORDER BY starts_at,id',params).fetchall()
            return [event_view(row) for row in rows]

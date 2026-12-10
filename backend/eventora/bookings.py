"""Atomic inventory and booking operations; all state changes share one transaction."""
from .errors import DomainError
from .events import get_event, money, utc_now, utc_text, event_has_started

BOOKING_QUERY = '''SELECT b.*,e.name AS event_name,e.event_code,e.venue,e.starts_at,e.deleted AS event_deleted
FROM bookings b JOIN events e ON e.id=b.event_id'''


def booking_view(row):
    result = dict(row)
    result['total_price'] = money(result.pop('total_cents'))
    result['event_deleted'] = bool(result['event_deleted'])
    return result


def get_booking(conn,booking_id):
    row=conn.execute(BOOKING_QUERY+' WHERE b.id=?',(booking_id,)).fetchone()
    if row is None:
        raise DomainError(404,'Booking not found.')
    return row


class BookingService:
    def __init__(self,db,clock=utc_now):
        self.db,self.clock=db,clock

    def book(self,user_id,event_id,tickets):
        with self.db.connect(write=True) as conn:
            event=get_event(conn,event_id)
            now=self.clock()
            if event_has_started(event,now):
                raise DomainError(409,'This event has already started.')
            if tickets<1 or tickets>event['seats_available']:
                raise DomainError(409,'Not enough seats available for this booking.')
            conn.execute('UPDATE events SET seats_available=seats_available-? WHERE id=?',(tickets,event_id))
            cur=conn.execute('INSERT INTO bookings(user_id,event_id,tickets,total_cents,booked_at,status) VALUES (?,?,?,?,?,?)',(user_id,event_id,tickets,event['price_cents']*tickets,utc_text(now),'confirmed'))
            return booking_view(get_booking(conn,cur.lastrowid))

    def mine(self,user_id):
        with self.db.connect() as conn:
            rows=conn.execute(BOOKING_QUERY+' WHERE b.user_id=? ORDER BY b.booked_at DESC,b.id DESC',(user_id,)).fetchall()
            return [booking_view(row) for row in rows]

    def cancel(self,user_id,booking_id):
        with self.db.connect(write=True) as conn:
            booking=get_booking(conn,booking_id)
            if booking['user_id']!=user_id:
                raise DomainError(403,'Only the booking owner can cancel it.')
            if booking['status']!='confirmed':
                raise DomainError(409,'Booking is already cancelled.')
            if event_has_started(booking,self.clock()):
                raise DomainError(409,'Cancellation is unavailable after the event starts.')
            conn.execute('UPDATE bookings SET status=? WHERE id=?',('cancelled',booking_id))
            conn.execute('UPDATE events SET seats_available=seats_available+? WHERE id=?',(booking['tickets'],booking['event_id']))
            return booking_view(get_booking(conn,booking_id))

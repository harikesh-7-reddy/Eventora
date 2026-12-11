import { canBook, canCancel, validQuantity, queryString, toLocalInput, localToIso, currency, displayDate } from './helpers.mjs';
const h = React.createElement;
const categories = ['concert', 'conference', 'sports', 'theatre', 'workshop', 'other'];
const emptyFilters = { name: '', venue: '', category: '', from_date: '', to_date: '', min_price: '', max_price: '' };
const newEvent = { event_code: '', name: '', venue: '', category: 'concert', starts_at: '', ticket_price: '', seats_available: '' };
function loadSession() {
    try {
        return JSON.parse(sessionStorage.getItem('eventora-session') || 'null');
    }
    catch {
        return null;
    }
}
function detailMessage(detail) {
    if (Array.isArray(detail))
        return detail.map(e => `${e.loc.slice(1).join(' ')}: ${e.msg}`).join('; ');
    return typeof detail === 'string' ? detail : 'Something went wrong. Please try again.';
}
async function request(path, token, method = 'GET', body) {
    const response = await fetch('/api' + path, { method, headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}) }, ...(body !== undefined ? { body: JSON.stringify(body) } : {}) });
    if (response.status === 204)
        return null;
    const data = await response.json();
    if (!response.ok) {
        const error = new Error(detailMessage(data.detail));
        error.status = response.status;
        throw error;
    }
    return data;
}
const Button = ({ children, className = '', ...props }) => h('button', { ...props, className: `btn ${className}` }, children);
function Field({ label, options, ...props }) {
    return h('label', { className: 'field' },
        h('span', null, label),
        options ? h('select', props, ...options.map(([value, text]) => h('option', { key: value, value }, text))) : h('input', props));
}
function Brand() {
    return h('div', { className: 'brand' },
        h('span', { className: 'brand-icon', 'aria-hidden': 'true' }, '✳'),
        h('span', null, 'eventora', h('span', { className: 'brand-dot' }, '.')));
}
function Poster({ event }) {
    const cat = categories.includes(event.category) ? event.category : 'other';
    const symbols = { concert: '♫', conference: '✳', sports: '↗', theatre: '◈', workshop: '✦', other: '✧' };
    return h('div', { className: `poster poster-${cat}` },
        h('span', { className: 'poster-tag' }, event.category.toUpperCase()),
        h('div', { className: 'poster-orbit', 'aria-hidden': 'true' }),
        h('span', { className: 'poster-symbol', 'aria-hidden': 'true' }, symbols[cat]),
        h('span', { className: 'poster-code' }, event.event_code));
}
function EventCard({ event, onBook, now }) {
    const available = canBook(event, now);
    return h('article', { className: 'event-card' },
        h(Poster, { event }),
        h('div', { className: 'event-body' },
            h('div', { className: 'flex items-center justify-between gap-2' },
                h('span', { className: 'eyebrow' }, event.category),
                h('span', { className: event.seats_available === 0 ? 'stock sold' : 'stock' },
                    event.seats_available === 0 ? 'Sold out' : `${event.seats_available} seats left`)),
            h('h3', null, event.name),
            h('p', { className: 'event-detail' }, '◷  ', displayDate(event.starts_at)),
            h('p', { className: 'event-detail' }, '⌖  ', event.venue),
            h('div', { className: 'card-bottom flex items-center justify-between gap-3' },
                h('div', null, h('span', { className: 'price' }, currency(event.ticket_price)), h('div', { className: 'muted text-xs' }, 'per ticket')),
                h(Button, { onClick: () => onBook(event), disabled: !available },
                    available ? 'Book tickets' : event.seats_available === 0 ? 'Sold out' : 'Event started'))));
}
function Filters({ values, onChange, onSubmit, onReset }) {
    const field = (key, label, placeholder, type = 'text') => h(Field, { key, label, type, placeholder, value: values[key], onChange: e => onChange(key, e.target.value), ...(type === 'number' ? { min: '0', step: '0.01' } : {}) });
    return h('form', { className: 'filter-panel', onSubmit },
        h('div', { className: 'grid gap-3 md:grid-cols-3' },
            field('name', 'Event name', 'Search events'),
            field('venue', 'Venue', 'Any location'),
            h(Field, { label: 'Category', value: values.category, onChange: e => onChange('category', e.target.value), options: [['', 'All categories'], ...categories.map(c => [c, c[0].toUpperCase() + c.slice(1)])] })),
        h('details', { className: 'advanced' },
            h('summary', null, 'More filters: dates and price'),
            h('div', { className: 'grid gap-3 sm:grid-cols-2 lg:grid-cols-4' },
                field('from_date', 'From', '', 'datetime-local'),
                field('to_date', 'To', '', 'datetime-local'),
                field('min_price', 'Min price', '0', 'number'),
                field('max_price', 'Max price', 'Any', 'number'))),
        h('div', { className: 'flex gap-2 justify-end' },
            h(Button, { type: 'button', className: 'secondary', onClick: onReset }, 'Clear'),
            h(Button, { type: 'submit' }, 'Search events')));
}
function BookingDialog({ event, quantity, onChange, onClose, onSubmit, busy, now }) {
    return h('div', { className: 'overlay' },
        h('section', { role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Book tickets', className: 'dialog' },
            h('div', { className: 'flex justify-between items-start' },
                h('div', null, h('p', { className: 'eyebrow' }, 'RESERVE YOUR SPOT'), h('h2', null, event.name)),
                h(Button, { className: 'secondary icon-btn', onClick: onClose, disabled: busy, 'aria-label': 'Close booking' }, '×')),
            h('p', { className: 'muted' }, `${displayDate(event.starts_at)} · ${event.venue}`),
            h('form', { onSubmit },
                h(Field, { label: 'Number of tickets', type: 'number', min: 1, max: event.seats_available, step: 1, required: true, value: quantity, onChange: e => onChange(e.target.value) }),
                h('div', { className: 'total' },
                    h('span', null, 'Total'),
                    h('strong', null, currency((validQuantity(quantity, event.seats_available) ? Number(quantity) : 0) * Number(event.ticket_price)))),
                h('p', { className: 'muted text-sm' }, 'No payment is collected in this kata. Your booking is confirmed immediately.'),
                h(Button, { type: 'submit', className: 'w-full', disabled: busy || !canBook(event, now) || !validQuantity(quantity, event.seats_available) },
                    busy ? 'Booking…' : 'Confirm booking'))));
}
function AuthForm({ mode, onSwitch, onSubmit, busy }) {
    return h('main', { className: 'auth-layout' },
        h('div', { className: 'auth-visual' },
            h('p', { className: 'hero-kicker' }, 'YOUR NEXT GREAT EXPERIENCE'),
            h('h1', null, 'The good stuff', h('br'), h('em', null, 'happens live.')),
            h('p', null, 'Discover events that make life memorable. One place to explore, book and manage your tickets.'),
            h('div', { className: 'auth-art', 'aria-hidden': 'true' }, '✳')),
        h('section', { className: 'auth-card' },
            h('p', { className: 'eyebrow' }, 'WELCOME TO EVENTORA'),
            h('h2', null, mode === 'register' ? 'Create your account' : 'Welcome back'),
            h('p', { className: 'muted' },
                mode === 'register' ? 'Start exploring events near you.' : 'Sign in to explore and manage your bookings.'),
            h('form', { key: mode, onSubmit },
                h(Field, { label: 'Email address', name: 'email', type: 'email', placeholder: 'you@example.com', autoComplete: 'email', required: true }),
                h(Field, { label: 'Password', name: 'password', type: 'password', minLength: mode === 'register' ? 8 : 1, maxLength: 128, autoComplete: mode === 'register' ? 'new-password' : 'current-password', required: true, placeholder: 'Enter your password' }),
                h(Button, { type: 'submit', className: 'w-full', disabled: busy },
                    busy ? 'Please wait…' : mode === 'register' ? 'Create account' : 'Sign in')),
            h('p', { className: 'auth-switch' },
                mode === 'register' ? 'Already have an account? ' : 'New here? ',
                h('button', { className: 'text-link', onClick: onSwitch }, mode === 'register' ? 'Sign in' : 'Create an account'))));
}
function MyBookings({ bookings, onCancel, now, busy }) {
    return h('section', { className: 'section' },
        h('p', { className: 'eyebrow' }, 'YOUR EXPERIENCES'),
        h('h1', { className: 'page-heading' }, 'My bookings'),
        h('p', { className: 'muted' }, 'View your tickets and manage upcoming plans.'),
        bookings.length ? h('div', { className: 'booking-list' },
            ...bookings.map(b => h('article', { className: 'booking-row', key: b.id },
                h('div', { className: 'ticket-icon', 'aria-hidden': 'true' }, '✳'),
                h('div', { className: 'booking-main' },
                    h('div', { className: 'flex items-center gap-2 flex-wrap' },
                        h('h3', null, b.event_name),
                        h('span', { className: `status ${b.status}` }, b.status)),
                    h('p', { className: 'muted' }, `${displayDate(b.starts_at)} · ${b.venue}`),
                    h('p', { className: 'muted text-sm' },
                        `Booking #${b.id} · ${b.tickets} ticket${b.tickets === 1 ? '' : 's'} · Booked ${displayDate(b.booked_at)}`),
                    b.event_deleted && h('p', { className: 'muted text-sm' }, 'Event removed from listings.')),
                h('div', { className: 'booking-action' },
                    h('strong', null, currency(b.total_price)),
                    h(Button, { className: 'secondary', disabled: busy || !canCancel(b, now), onClick: () => onCancel(b) },
                        b.status === 'cancelled' ? 'Cancelled' : 'Cancel booking'))))) : h('div', { className: 'empty' }, h('h3', null, 'No bookings yet'), h('p', null, 'Your next great experience is waiting.')));
}
function EventForm({ draft, editing, onChange, onSubmit, onReset, busy }) {
    const field = (key, label, type = 'text', extra = {}) => h(Field, { key, label, type, required: true, value: draft[key], onChange: e => onChange(key, e.target.value), ...extra });
    return h('form', { className: 'admin-form', onSubmit },
        h('h2', null, editing ? 'Edit event' : 'Create an event'),
        h('p', { className: 'muted text-sm' },
            editing ? 'Seat inventory is managed separately to avoid overwriting recent bookings.' : 'Publish a new event for customers to discover.'),
        h('div', { className: 'grid gap-3 md:grid-cols-2' },
            field('event_code', 'Event code', 'text', { pattern: '[A-Za-z0-9_-]+', maxLength: 64 }),
            field('name', 'Event name', 'text', { maxLength: 150 }),
            field('venue', 'Venue', 'text', { maxLength: 150 }),
            h(Field, { label: 'Category', value: draft.category, onChange: e => onChange('category', e.target.value), options: categories.map(c => [c, c]) }),
            field('starts_at', 'Start date and time', 'datetime-local'),
            field('ticket_price', 'Ticket price (INR)', 'number', { min: 0, step: '0.01', max: 10000000 }),
            !editing && field('seats_available', 'Available seats', 'number', { min: 0, max: 10000000, step: 1 })),
        h('div', { className: 'flex gap-2 flex-wrap' },
            h(Button, { type: 'submit', disabled: busy }, editing ? 'Save changes' : 'Create event'),
            editing && h(Button, { type: 'button', className: 'secondary', onClick: onReset, disabled: busy }, 'Cancel edit')));
}
function Admin({ events, draft, editing, onChange, onSubmit, onReset, onEdit, onDelete, onChangeSeats, busy }) {
    return h('section', { className: 'section' },
        h('p', { className: 'eyebrow' }, 'ADMINISTRATION'),
        h('h1', { className: 'page-heading' }, 'Manage events'),
        h('p', { className: 'muted' }, 'Create events, update details and manage capacity.'),
        h(EventForm, { draft, editing, onChange, onSubmit, onReset, busy }),
        h('h2', { className: 'subheading' }, 'Upcoming events'),
        events.length ? h('div', { className: 'admin-list' },
            ...events.map(e => h('article', { key: e.id, className: 'admin-row' },
                h('div', { className: 'booking-main' },
                    h('p', { className: 'eyebrow' }, e.event_code),
                    h('h3', null, e.name),
                    h('p', { className: 'muted text-sm' },
                        `${displayDate(e.starts_at)} · ${e.seats_available} seats available · ${currency(e.ticket_price)}`)),
                h('div', { className: 'flex flex-wrap gap-2' },
                    h(Button, { className: 'secondary', onClick: () => onEdit(e), disabled: busy }, 'Edit'),
                    h('form', { className: 'seat-form', onSubmit: ev => {
                        ev.preventDefault();
                        const form = ev.currentTarget;
                        const operation = ev.nativeEvent.submitter?.value === 'remove' ? 'remove' : 'add';
                        onChangeSeats(e, form.elements.seats.value, operation).then(ok => {
                            if (ok) form.reset();
                        });
                    } },
                        h('input', { name: 'seats', type: 'number', min: 1, max: 10000000, step: 1, required: true, placeholder: 'Seats', 'aria-label': `Seat adjustment for ${e.name}` }),
                        h(Button, { type: 'submit', value: 'add', className: 'secondary', disabled: busy }, 'Add seats'),
                        h(Button, { type: 'submit', value: 'remove', className: 'secondary', disabled: busy || e.seats_available === 0 }, 'Remove seats')),
                    h(Button, { className: 'danger', onClick: () => onDelete(e), disabled: busy }, 'Delete'))))) : h('div', { className: 'empty' }, 'No upcoming events. Create your first event above.'));
}
class App extends React.Component {
    constructor(props) {
        super(props);
        this.state = { session: loadSession(), mode: 'login', page: 'events', events: [], bookings: [], filters: { ...emptyFilters }, draft: { ...newEvent }, editing: null, bookingEvent: null, quantity: '1', busy: false, loading: false, notice: null, now: Date.now() };
        this.loadId = 0;
        this.lock = false;
    }
    componentDidMount() {
        this.timer = setInterval(() => this.setState({ now: Date.now() }), 1000);
        if (this.state.session)
            this.loadPage('events');
    }
    componentWillUnmount() {
        clearInterval(this.timer);
    }
    token() {
        return this.state.session?.access_token;
    }
    notify(text, type = 'success') {
        this.setState({ notice: { text, type } });
    }
    signOut() {
        this.loadId++;
        sessionStorage.removeItem('eventora-session');
        this.setState({ session: null, mode: 'login', events: [], bookings: [], bookingEvent: null, notice: null, loading: false, draft: { ...newEvent }, editing: null });
    }
    error(error) {
        if (error.status === 401 && this.state.session) {
            this.signOut();
            this.notify('Your session expired. Please sign in again.', 'error');
        }
        else
            this.notify(error.message, 'error');
    }
    async action(fn) {
        if (this.lock)
            return false;
        this.lock = true;
        this.setState({ busy: true, notice: null });
        try {
            await fn();
            return true;
        }
        catch (error) {
            this.error(error);
            return false;
        }
        finally {
            this.lock = false;
            this.setState({ busy: false });
        }
    }
    async loadPage(page = this.state.page, filters = this.state.filters) {
        const id = ++this.loadId;
        this.setState({ page, loading: true });
        try {
            if (page === 'bookings') {
                const bookings = await request('/bookings/me', this.token());
                if (id === this.loadId)
                    this.setState({ bookings });
            }
            else {
                const params = { ...filters };
                for (const key of ['from_date', 'to_date'])
                    if (params[key])
                        params[key] = localToIso(params[key]);
                const query = page === 'admin' ? '' : queryString(params);
                const events = await request('/events' + (query ? '/search?' + query : ''), this.token());
                if (id === this.loadId)
                    this.setState({ events });
            }
        }
        catch (error) {
            if (id === this.loadId)
                this.error(error);
        }
        finally {
            if (id === this.loadId)
                this.setState({ loading: false });
        }
    }
    authenticate(event) {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        const data = { email: form.get('email'), password: form.get('password') };
        this.action(async () => {
            if (this.state.mode === 'register')
                await request('/auth/register', null, 'POST', data);
            const session = await request('/auth/login', null, 'POST', data);
            sessionStorage.setItem('eventora-session', JSON.stringify(session));
            this.setState({ session, page: 'events', filters: { ...emptyFilters } }, () => this.loadPage('events'));
            this.notify('Signed in successfully.');
        });
    }
    changeFilter(key, value) {
        this.setState(s => ({ filters: { ...s.filters, [key]: value } }));
    }
    changeDraft(key, value) {
        this.setState(s => ({ draft: { ...s.draft, [key]: value } }));
    }
    search(event) {
        event.preventDefault();
        this.loadPage('events');
    }
    openBooking(event) {
        this.setState({ bookingEvent: event, quantity: '1', notice: null });
    }
    confirmBooking(event) {
        event.preventDefault();
        const e = this.state.bookingEvent;
        const q = this.state.quantity;
        if (!validQuantity(q, e.seats_available))
            return;
        this.action(async () => {
            const booking = await request(`/events/${e.id}/book`, this.token(), 'POST', { tickets: Number(q) });
            this.setState({ bookingEvent: null });
            this.notify(`Booking #${booking.id} confirmed! View it in My bookings.`);
            await this.loadPage('events');
        }).then(ok => {
            if (!ok && this.state.session) {
                this.setState({ bookingEvent: null });
                this.loadPage('events');
            }
        });
    }
    cancelBooking(booking) {
        if (!window.confirm(`Cancel booking #${booking.id} for ${booking.event_name}?`))
            return;
        this.action(async () => {
            await request(`/bookings/${booking.id}/cancel`, this.token(), 'POST');
            this.notify('Booking cancelled. Seats have been returned.');
            await this.loadPage('bookings');
        });
    }
    resetDraft() {
        this.setState({ editing: null, draft: { ...newEvent } });
    }
    editEvent(e) {
        this.setState({ editing: e.id, draft: { event_code: e.event_code, name: e.name, venue: e.venue, category: e.category, starts_at: toLocalInput(e.starts_at), ticket_price: e.ticket_price, seats_available: String(e.seats_available) } });
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }
    saveEvent(event) {
        event.preventDefault();
        const { draft, editing } = this.state;
        this.action(async () => {
            const body = { ...draft, starts_at: localToIso(draft.starts_at) };
            if (editing)
                delete body.seats_available;
            else
                body.seats_available = Number(body.seats_available);
            await request(editing ? `/events/${editing}` : '/events', this.token(), editing ? 'PUT' : 'POST', body);
            this.resetDraft();
            this.notify(editing ? 'Event updated.' : 'Event created.');
            await this.loadPage('admin');
        });
    }
    deleteEvent(e) {
        if (!window.confirm(`Remove ${e.name} from listings? Existing booking history is preserved.`))
            return;
        this.action(async () => {
            await request(`/events/${e.id}`, this.token(), 'DELETE');
            if (this.state.editing === e.id)
                this.resetDraft();
            this.notify('Event removed.');
            await this.loadPage('admin');
        });
    }
    changeSeats(event, value, operation) {
        const removing = operation === 'remove';
        if (!validQuantity(value, 10000000)) {
            this.notify('Enter a positive whole number of seats.', 'error');
            return Promise.resolve(false);
        }
        if (removing && Number(value) > event.seats_available) {
            this.notify('Cannot remove more seats than are currently available.', 'error');
            return Promise.resolve(false);
        }
        if (removing && !window.confirm(`Remove ${value} available seat(s) from ${event.name}? Confirmed bookings will not change.`))
            return Promise.resolve(false);
        return this.action(async () => {
            await request(`/events/${event.id}/${removing ? 'remove-seats' : 'add-seats'}`, this.token(), 'POST', { seats: Number(value) });
            this.notify(removing ? 'Seats removed.' : 'Seats added.');
            await this.loadPage('admin');
        }).then(async ok => {
            // Refresh if another customer changed inventory while this page was open.
            if (!ok && this.state.session) await this.loadPage('admin');
            return ok;
        });
    }
    render() {
        const s = this.state;
        const nav = (page, label) => h('button', { key: page, className: `nav-link ${s.page === page ? 'active' : ''}`, onClick: () => this.loadPage(page), disabled: s.busy, 'aria-current': s.page === page ? 'page' : undefined },
            label);
        return h('div', { className: 'app-shell' },
            h('header', { className: 'site-header' },
                h('div', { className: 'header-inner' },
                    h(Brand),
                    s.session && h('nav', { className: 'nav' },
                        nav('events', 'Explore events'),
                        nav('bookings', 'My bookings'),
                        s.session.user.role === 'admin' && nav('admin', 'Admin')),
                    s.session ? h('div', { className: 'account' },
                        h('span', { className: 'account-role' }, s.session.user.role === 'admin' ? 'Admin' : 'Member'),
                        h(Button, { className: 'secondary', onClick: () => this.signOut(), disabled: s.busy }, 'Sign out')) : h('span', { className: 'header-note' }, 'Find your next experience.'))),
            s.notice && h('div', { role: s.notice.type === 'error' ? 'alert' : 'status', className: `notice ${s.notice.type}` },
                h('span', null, s.notice.text),
                h('button', { 'aria-label': 'Dismiss message', onClick: () => this.setState({ notice: null }) }, '×')),
            !s.session ? h(AuthForm, { mode: s.mode, busy: s.busy, onSwitch: () => this.setState({ mode: s.mode === 'login' ? 'register' : 'login', notice: null }), onSubmit: e => this.authenticate(e) }) : h('main', { className: 'main' },
                s.page === 'events' ? h('div', null,
                    h('section', { className: 'hero' },
                        h('div', { className: 'hero-copy' },
                            h('p', { className: 'hero-kicker' }, 'MAKE MOMENTS MATTER'),
                            h('h1', null, 'Find your next', h('br'), h('em', null, 'great experience.')),
                            h('p', null, 'From live music to game days and everything in between.')),
                        h('div', { className: 'hero-art', 'aria-hidden': 'true' },
                            h('div', { className: 'hero-orbit' }),
                            h('div', { className: 'hero-ticket' }, '✳', h('span', null, 'ADMIT ONE')))),
                    h(Filters, { values: s.filters, onChange: (key, value) => this.changeFilter(key, value), onSubmit: e => this.search(e), onReset: () => this.setState({ filters: { ...emptyFilters } }, () => this.loadPage('events')) }),
                    h('section', { className: 'events-section' },
                        h('div', { className: 'section-title flex justify-between items-end gap-3' },
                            h('div', null, h('p', { className: 'eyebrow' }, 'DISCOVER'), h('h2', null, 'Upcoming events')),
                            h('span', { className: 'muted text-sm' }, `${s.events.length} event${s.events.length === 1 ? '' : 's'}`)),
                        s.loading ? h('p', { className: 'empty', role: 'status' }, 'Loading events…') : s.events.length ? h('div', { className: 'grid gap-5 sm:grid-cols-2 lg:grid-cols-3' },
                            ...s.events.map(e => h(EventCard, { key: e.id, event: e, now: s.now, onBook: e => this.openBooking(e) }))) : h('div', { className: 'empty' }, h('h3', null, 'No events found'), h('p', null, 'Try clearing your filters or check back later.')))) : s.page === 'bookings' ? s.loading ? h('p', { className: 'empty' }, 'Loading bookings…') : h(MyBookings, { bookings: s.bookings, now: s.now, busy: s.busy, onCancel: b => this.cancelBooking(b) }) : s.loading ? h('p', { className: 'empty' }, 'Loading events…') : h(Admin, { events: s.events, draft: s.draft, editing: s.editing, busy: s.busy, onChange: (k, v) => this.changeDraft(k, v), onSubmit: e => this.saveEvent(e), onReset: () => this.resetDraft(), onEdit: e => this.editEvent(e), onDelete: e => this.deleteEvent(e), onChangeSeats: (e, v, operation) => this.changeSeats(e, v, operation) })),
            s.bookingEvent && h(BookingDialog, { event: s.bookingEvent, quantity: s.quantity, now: s.now, busy: s.busy, onChange: quantity => this.setState({ quantity }), onClose: () => this.setState({ bookingEvent: null }), onSubmit: e => this.confirmBooking(e) }),
            h('footer', { className: 'footer' }, h(Brand), h('span', null, 'Eventora · Event Ticket Booking System')));
    }
}
const root = document.getElementById('root');
if (ReactDOM.createRoot)
    ReactDOM.createRoot(root).render(h(App));
else
    ReactDOM.render(h(App), root);

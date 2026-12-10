export const canBook = (event, now = Date.now()) => !event.event_deleted && event.seats_available > 0 && Date.parse(event.starts_at) > now;
export const canCancel = (booking, now = Date.now()) => booking.status === 'confirmed' && Date.parse(booking.starts_at) > now;
export const validQuantity = (value, max) => /^\d+$/.test(String(value)) && Number.isSafeInteger(Number(value)) && Number(value) >= 1 && Number(value) <= max;
export function queryString(filters) {
    return new URLSearchParams(Object.entries(filters).filter(([, value]) => value !== '' && value !== null && value !== undefined)).toString();
}
export function toLocalInput(iso) {
    const date = new Date(iso);
    return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}
export const localToIso = value => new Date(value).toISOString();
export const currency = amount => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 2 }).format(Number(amount));
export const displayDate = iso => new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(iso));

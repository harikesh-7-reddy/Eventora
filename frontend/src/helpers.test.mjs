import test from 'node:test';
import assert from 'node:assert/strict';
import {canBook, canCancel, validQuantity, queryString, toLocalInput, localToIso} from './helpers.mjs';
const now = Date.parse('2035-01-01T12:00:00Z');
const event = {starts_at:'2035-01-01T13:00:00Z',seats_available:2};
test('booking unavailable for sold out, started, or removed events',()=>{
  assert.equal(canBook(event,now),true);
  assert.equal(canBook({...event,seats_available:0},now),false);
  assert.equal(canBook({...event,starts_at:new Date(now).toISOString()},now),false);
  assert.equal(canBook({...event,event_deleted:true},now),false);
});
test('only confirmed future bookings may cancel',()=>{
  assert.equal(canCancel({...event,status:'confirmed'},now),true);
  assert.equal(canCancel({...event,status:'cancelled'},now),false);
  assert.equal(canCancel({...event,status:'confirmed',starts_at:new Date(now).toISOString()},now),false);
});
test('quantity rejects blanks, fractional numbers and overflow',()=>{
  for (const v of ['', '0', '-1','1.5','2.0','3','1e0']) assert.equal(validQuantity(v,2),false);
  assert.equal(validQuantity('2',2),true);
});
test('search keeps zero prices and encodes text',()=>{
  assert.equal(queryString({name:'rock & roll',venue:'',min_price:'0'}),'name=rock+%26+roll&min_price=0');
});
test('local date input round trips to UTC',()=>{
  const date='2035-01-01T12:30:00.000Z';
  assert.equal(localToIso(toLocalInput(date)),date);
});

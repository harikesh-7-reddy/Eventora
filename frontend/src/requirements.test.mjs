import test from 'node:test';
import assert from 'node:assert/strict';
import { canBook, canCancel, validQuantity, queryString, localToIso, currency } from './helpers.mjs';
const now = Date.parse('2035-01-01T12:00:00Z');
const event = {starts_at:'2035-01-01T12:00:00.001Z', seats_available:1};
test('last seat and exact start boundary',()=>{
  assert.equal(canBook(event,now),true);
  assert.equal(canBook(event,now+1),false);
  assert.equal(canBook({...event,seats_available:0},now),false);
});
test('cancellation closes at exact start and requires confirmed status',()=>{
  assert.equal(canCancel({...event,status:'confirmed'},now),true);
  assert.equal(canCancel({...event,status:'confirmed'},now+1),false);
  assert.equal(canCancel({...event,status:'cancelled'},now),false);
});
test('quantity permits exact stock but not unsafe or invalid values',()=>{
  assert.equal(validQuantity('1',1),true);
  for(const value of ['2','-1','0','1.5','1e0',' ','NaN','Infinity','9007199254740993']){
    assert.equal(validQuantity(value,1),false,value);
  }
});
test('all event filters survive encoding without losing zero prices',()=>{
  const filters={name:'Rock & Roll',venue:'City Hall',category:'concert',from_date:'2035-01-01T00:00:00Z',to_date:'2035-01-02T00:00:00Z',min_price:'0',max_price:'99.50'};
  assert.deepEqual(Object.fromEntries(new URLSearchParams(queryString(filters))),filters);
});
test('INR display preserves decimal prices',()=>{
  assert.equal(currency('100.05'),'₹100.05');
  assert.equal(currency(0),'₹0.00');
});

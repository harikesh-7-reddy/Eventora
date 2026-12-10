from .conftest import register, login

EVENT = {'event_code':'MUSIC-01','name':'Music Festival','venue':'City Hall','category':'concert','starts_at':'2035-06-01T18:00:00Z','ticket_price':'999.50','seats_available':5}

def admin_headers(app, client):
    app.state.auth.create_user('admin@example.com','StrongPass123!','admin')
    return login(client,'admin@example.com')

def make_event(client, headers, **changes):
    result = client.post('/api/events',headers=headers,json=EVENT | changes)
    assert result.status_code == 201, result.text
    return result.json()

def test_admin_crud_and_unique_code(app,client):
    admin=admin_headers(app,client)
    event=make_event(client,admin)
    assert client.post('/api/events',headers=admin,json=EVENT|{'event_code':'music-01'}).status_code==409
    second=make_event(client,admin,event_code='MUSIC-02')
    assert client.put(f"/api/events/{second['id']}",headers=admin,json=EVENT).status_code==409
    updated=client.put(f"/api/events/{event['id']}",headers=admin,json=EVENT|{'name':'New name'})
    assert updated.status_code==200 and updated.json()['name']=='New name'
    assert client.delete(f"/api/events/{event['id']}",headers=admin).status_code==204
    assert [e['id'] for e in client.get('/api/events',headers=admin).json()]==[second['id']]

def test_search_and_upcoming(app,client):
    admin=admin_headers(app,client)
    event=make_event(client,admin)
    make_event(client,admin,event_code='SPORTS-01',name='Cricket',venue='Arena',category='sports',ticket_price='100')
    make_event(client,admin,event_code='PAST-01',starts_at='2000-01-01T00:00:00Z')
    register(client); buyer=login(client)
    assert len(client.get('/api/events',headers=buyer).json())==2
    for query in [{'name':'festival'},{'venue':'city'},{'category':'concert'},{'min_price':'500','max_price':'1000'},{'from_date':'2035-06-01T00:00:00Z','to_date':'2035-06-02T00:00:00Z','category':'concert'}]:
        result=client.get('/api/events/search',headers=buyer,params=query)
        assert result.status_code==200 and [e['id'] for e in result.json()]==[event['id']], result.text
    assert client.get('/api/events/search',headers=buyer,params={'min_price':100,'max_price':1}).status_code==422

def test_customer_cannot_manage_events(app,client):
    admin=admin_headers(app,client); event=make_event(client,admin)
    register(client); buyer=login(client); url=f"/api/events/{event['id']}"
    for method,path,payload in [('post','/api/events',EVENT),('put',url,EVENT),('delete',url,None),('post',url+'/add-seats',{'seats':1})]:
        result=client.request(method,path,headers=buyer,json=payload)
        assert result.status_code==403

def test_add_seats_validation(app,client):
    admin=admin_headers(app,client); event=make_event(client,admin); url=f"/api/events/{event['id']}/add-seats"
    for bad in [0,-1,1.5,True,'2']:
        assert client.post(url,headers=admin,json={'seats':bad}).status_code==422
    result=client.post(url,headers=admin,json={'seats':3})
    assert result.status_code==200 and result.json()['seats_available']==8

def test_event_field_validation(app,client):
    admin=admin_headers(app,client)
    for changes in [{'event_code':''},{'ticket_price':'1.001'},{'ticket_price':'-1'},{'seats_available':-1},{'starts_at':'2035-01-01T00:00:00'}]:
        assert client.post('/api/events',headers=admin,json=EVENT|changes).status_code==422

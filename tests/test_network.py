import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from backend.store import Store, Error
from backend import network
from server import App


class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.app=App(Path(self.tmp.name)/'test.db')
        self.s=self.app.store
        self.users=[]
        for n,role in [('alice','retailer'),('bob','supplier'),('carol','retailer')]:
            self.users.append(self.s.register(dict(email=n+'@example.com',password='Network-test-pass!',role=role,
                name=n,address='Kopargaon',lat=19.885,lon=74.4762,phone='+91 00000 00000')))
        self.a,self.b,self.c=self.users
        for u,q in [(self.a,20),(self.b,10),(self.c,0)]:
            self.s.save_inventory(u,dict(good_id=1,quantity=q,unit_price=50,daily_demand=3,lead_days=2))

    def tearDown(self):self.tmp.cleanup()
    def quantity(self,u):return next(i['quantity'] for i in self.s.inventory(u['id']) if i['good_id']==1)
    def request(self,sender=None,recipient=None,q=6,key='request-key-12345'):
        return network.create_request(self.s,sender or self.a,dict(recipient_id=(recipient or self.b)['id'],
            good_id=1,quantity=q,note='Need stock this week',request_key=key))['request']
    def action(self,u,r,action):return network.transition(self.s,u,dict(request_id=r['id'],action=action))

    def test_directory_all_roles_contacts_zero_stock_no_private_sales(self):
        result=network.directory(self.s,self.a,{})
        self.assertEqual(result['center']['label'],'Kopargaon')
        self.assertEqual(len(result['businesses']),3)
        self.assertEqual({b['role'] for b in result['businesses']},{'retailer','supplier'})
        for b in result['businesses']:
            self.assertIn('email',b);self.assertIn('phone',b)
            self.assertNotIn('password_hash',b);self.assertNotIn('salt',b)
            self.assertNotIn('daily_demand',b['stock'][0])
        self.assertEqual(next(b for b in result['businesses'] if b['id']==self.c['id'])['stock'][0]['quantity'],0)
        self.assertEqual(len(network.directory(self.s,self.a,{'role':['supplier']})['businesses']),1)
        self.assertEqual(len(network.directory(self.s,self.a,{'good_id':['2']})['businesses']),0)

    def test_directory_contacts_update_and_radius(self):
        self.s.profile(self.b['id'],dict(name='Bob',address='New address',lat=0,lon=0,phone='+91 11111 11111'))
        self.assertEqual(network.business(self.s,self.b['id'])['phone'],'+91 11111 11111')
        self.assertEqual(len(network.directory(self.s,self.a,{'radius_km':['10']})['businesses']),2)

    def test_chat_only_participants_can_read(self):
        network.send_message(self.s,self.a,dict(peer_id=self.b['id'],body='Hello Bob'))
        self.assertEqual(len(network.messages(self.s,self.b,self.a['id'])['messages']),1)
        self.assertEqual(network.messages(self.s,self.c,self.b['id'])['messages'],[])
        self.assertEqual(network.messages(self.s,self.c,self.a['id'])['messages'],[])
        self.assertEqual(network.threads(self.s,self.c)['threads'],[])
        self.assertEqual(network.threads(self.s,self.b)['threads'][0]['unread'],1)
        network.mark_read(self.s,self.b,dict(peer_id=self.a['id'],last_id=99999))
        self.assertEqual(network.threads(self.s,self.b)['threads'][0]['unread'],0)
        network.send_message(self.s,self.a,dict(peer_id=self.b['id'],body='Next message'))
        self.assertEqual(network.threads(self.s,self.b)['threads'][0]['unread'],1)

    def test_chat_validation(self):
        for peer,body in [(self.a['id'],'self'),(999,'missing'),(self.b['id'],' '),(self.b['id'],'a'*2001)]:
            with self.assertRaises(Error):network.send_message(self.s,self.a,dict(peer_id=peer,body=body))

    def test_request_lifecycle_and_receipt_exactly_once(self):
        r=self.request()
        self.assertEqual(self.quantity(self.b),10)
        self.action(self.b,r,'accept');self.assertEqual(self.quantity(self.b),4)
        self.action(self.b,r,'accept');self.assertEqual(self.quantity(self.b),4)
        self.assertEqual(network.business(self.s,self.b['id'])['stock'][0]['quantity'],4)
        self.action(self.a,r,'receive');self.assertEqual(self.quantity(self.a),26)
        self.action(self.a,r,'receive');self.assertEqual(self.quantity(self.a),26)
        self.assertEqual(len(network.requests(self.s,self.a)['requests'][0]['events']),3)
        with self.assertRaises(Error):self.action(self.a,r,'cancel')

    def test_cancel_releases_reserved_stock_once(self):
        r=self.request();self.action(self.b,r,'accept');self.action(self.a,r,'cancel')
        self.assertEqual(self.quantity(self.b),10)
        self.action(self.a,r,'cancel');self.assertEqual(self.quantity(self.b),10)
        self.assertEqual(self.quantity(self.a),20)

    def test_decline_and_pending_cancel_leave_stock_unchanged(self):
        r=self.request();self.action(self.b,r,'decline');self.assertEqual(self.quantity(self.b),10)
        r=self.request(key='second-request-123');self.action(self.a,r,'cancel');self.assertEqual(self.quantity(self.b),10)

    def test_duplicate_request_and_changed_payload(self):
        a=self.request();b=self.request();self.assertEqual(a['id'],b['id'])
        with self.assertRaises(Error):self.request(q=3)
        self.assertEqual(len(network.requests(self.s,self.a)['requests']),1)

    def test_request_access_and_transitions(self):
        r=self.request()
        for u,action in [(self.a,'accept'),(self.a,'decline'),(self.b,'cancel'),(self.c,'accept'),(self.c,'cancel'),(self.a,'receive')]:
            with self.assertRaises(Error):self.action(u,r,action)
        self.assertEqual(network.requests(self.s,self.c)['requests'],[])
        self.action(self.b,r,'accept')
        with self.assertRaises(Error):self.action(self.b,r,'receive')
        with self.assertRaises(Error):self.action(self.b,r,'decline')

    def test_concurrent_acceptance_cannot_over_reserve(self):
        r1=self.request();r2=self.request(sender=self.c,key='carol-request-123')
        def accept(r):
            try:self.action(self.b,r,'accept');return True
            except Error:return False
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(accept,[r1,r2]))
        self.assertEqual(sum(results),1)
        self.assertEqual(self.quantity(self.b),4)

    def test_retailer_stock_can_be_requested_by_supplier(self):
        r=self.request(sender=self.b,recipient=self.a,q=5)
        self.action(self.a,r,'accept');self.action(self.b,r,'receive')
        self.assertEqual(self.quantity(self.a),15);self.assertEqual(self.quantity(self.b),15)

    def test_new_good_received_uses_quote_and_zero_demand(self):
        self.s.delete_inventory(self.c['id'],1)
        r=self.request(sender=self.c);self.action(self.b,r,'accept');self.action(self.c,r,'receive')
        item=self.s.inventory(self.c['id'])[0]
        self.assertEqual((item['quantity'],item['unit_price'],item['daily_demand']),(6,50,0))

    def test_reserved_listing_cannot_be_deleted(self):
        r=self.request();self.action(self.b,r,'accept')
        with self.assertRaises(Error):self.s.delete_inventory(self.b['id'],1)
        self.action(self.a,r,'cancel');self.s.delete_inventory(self.b['id'],1)
        self.assertEqual(self.s.inventory(self.b['id']),[])

    def test_shared_data_and_messages_persist(self):
        r=self.request();network.send_message(self.s,self.a,dict(peer_id=self.b['id'],body='TR request sent'))
        another=Store(self.s.path)
        self.assertEqual(network.requests(another,self.b)['requests'][0]['id'],r['id'])
        self.assertEqual(network.messages(another,self.b,self.a['id'])['messages'][0]['body'],'TR request sent')

    def test_api_network_requires_authentication_and_scopes_requests(self):
        with self.assertRaises(Error):self.app.dispatch('GET','/api/network',{},'')
        user,token=self.s.login('alice@example.com','Network-test-pass!')
        data,_=self.app.dispatch('GET','/api/network',{},token)
        self.assertEqual(len(data['businesses']),3)
        request,_=self.app.dispatch('POST','/api/requests',dict(sender_id=self.c['id'],recipient_id=self.b['id'],good_id=1,quantity=2,note='',request_key='api-request-1234'),token)
        self.assertEqual(request['request']['sender_id'],user['id'])

if __name__=='__main__':unittest.main()

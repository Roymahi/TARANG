import tempfile
import unittest
from pathlib import Path
from server import App
from backend import network, logistics, visibility
from backend.store import Error

class VisibilityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.app=App(Path(self.tmp.name)/'test.db',demo=True)
        self.store=self.app.store
        self.owner,_=self.store.login('supplier@tarang.demo','TarangDemo123!')
        self.viewer,self.token=self.store.login('retailer@tarang.demo','TarangDemo123!')

    def tearDown(self):self.tmp.cleanup()

    def test_private_stock_hidden_across_read_paths_and_request(self):
        visibility.update(self.store,self.owner,dict(mode='private'))
        self.assertEqual(network.business(self.store,self.owner['id'],self.viewer)['stock'],[])
        self.assertTrue(network.business(self.store,self.owner['id'],self.viewer)['stock_hidden'])
        self.assertTrue(network.business(self.store,self.owner['id'],self.owner)['stock'])
        directory=network.directory(self.store,self.viewer,{})
        self.assertFalse(next(b for b in directory['businesses'] if b['id']==self.owner['id'])['stock'])
        self.assertNotIn(self.owner['id'],[s['user_id'] for s in logistics.graph(self.store,self.viewer)['stocks']])
        self.assertNotIn(self.owner['id'],[s['supplier_id'] for s in self.store.suppliers(self.viewer,1,2000)])
        self.assertFalse(network.messages(self.store,self.viewer,self.owner['id'])['peer']['stock'])
        with self.assertRaises(Error) as e:
            network.create_request(self.store,self.viewer,dict(recipient_id=self.owner['id'],good_id=1,quantity=1,note='',request_key='privacy-test-12345'))
        self.assertEqual(e.exception.status,403)

    def test_selected_audience_and_authenticated_ownership(self):
        result=visibility.update(self.store,self.owner,dict(mode='selected',selected=[self.viewer['id']]))
        self.assertEqual([b['id'] for b in result['businesses'] if b['can_view']],[self.viewer['id']])
        self.assertTrue(network.business(self.store,self.owner['id'],self.viewer)['stock'])
        self.app.dispatch('PUT','/api/visibility',dict(mode='private',user_id=self.owner['id']),self.token)
        self.assertEqual(visibility.audience(self.store,self.owner)['mode'],'selected')
        visibility.update(self.store,self.owner,dict(mode='selected',selected=[]))
        self.assertFalse(network.business(self.store,self.owner['id'],self.viewer)['stock'])

    def test_invalid_audience_does_not_change_policy(self):
        with self.assertRaises(Error):visibility.update(self.store,self.owner,dict(mode='selected',selected=[999999]))
        self.assertEqual(visibility.audience(self.store,self.owner)['mode'],'all')

    def test_revoked_access_blocks_saved_scenario(self):
        r=logistics.run_scenario(self.store,self.viewer,dict(target_id=self.viewer['id'],good_id=1,duration=10,daily_demand=84))
        for p in [r['healthy'],r['disrupted'],*r['plans']]:
            for shipment in p['shipments']:
                visibility.update(self.store,{'id':shipment['source_id']},dict(mode='private'))
        with self.assertRaises(Error) as e:logistics.get_run(self.store,self.viewer,r['id'])
        self.assertEqual(e.exception.status,403)

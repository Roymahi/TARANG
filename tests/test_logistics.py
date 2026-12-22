import copy
import tempfile
import unittest
from pathlib import Path
from backend import logistics
from backend.store import Error
from server import App


def graph():
    nodes=[dict(id=i,name=n,role=r,lat=19.885,lon=74.4762) for i,n,r in [(1,'Source','producer'),(2,'Warehouse','warehouse'),(3,'Shop','retailer'),(4,'Carrier','transporter'),(5,'Other source','supplier')]]
    links=[]
    def link(i,o,d,days=1,km=10,cap=100):
        links.append(dict(id=i,owner_id=4,name=f'R{i}',origin_id=o,destination_id=d,distance_km=km,transit_days=days,
            capacity_kg=cap,base_cost=10,per_km=1,fuel_share=.5,carbon_factor=.2,enabled=1,carrier='Carrier'))
    link(1,1,3);link(2,1,2);link(3,2,3);link(4,5,3,2,25)
    stocks=[dict(user_id=i,good_id=1,quantity=q,unit_price=p,lead_days=1,name='Goods',unit='piece',mass_kg=1) for i,q,p in [(1,100,10),(2,20,12),(3,20,50),(5,100,15)]]
    return dict(nodes=nodes,links=links,stocks=stocks)


def config(**kwargs):
    return logistics.scenario_input(dict(target_id=3,good_id=1,duration=6,daily_demand=10,**kwargs))


class TwinMathTests(unittest.TestCase):
    def test_buyer_recovery_does_not_depend_on_listed_price(self):
        g=graph()
        g['nodes'][2]['role']='buyer'
        cfg=config(closed_links=[1],closure_days=6,objective='sales')
        priced=logistics.simulate_network(g,cfg)
        g['stocks'][2]['unit_price']=0
        unpriced=logistics.simulate_network(g,cfg)
        self.assertEqual([p['id'] for p in priced['plans']], [p['id'] for p in unpriced['plans']])
        self.assertLess(unpriced['plans'][0]['missing'],unpriced['disrupted']['missing'])


    def test_healthy_route_fulfils_demand(self):
        r=logistics.simulate_network(graph(),config())
        self.assertEqual(r['healthy']['missing'],0)
        self.assertEqual(r['healthy']['shipments'][0]['source_id'],1)
        self.assertEqual(r['healthy']['shipments'][0]['arrival_day'],2)

    def test_road_closure_causes_loss_and_recovery_reroutes(self):
        r=logistics.simulate_network(graph(),config(closed_links=[1],closure_days=6))
        self.assertGreater(r['disrupted']['missing'],0)
        recovery=next(p for p in r['plans'] if p['id']=='reroute')
        self.assertLess(recovery['missing'],r['disrupted']['missing'])
        self.assertTrue(all(leg['link_id']!=1 for s in recovery['shipments'] for leg in s['legs']))

    def test_warehouse_transfer_and_switch_sources_are_real(self):
        r=logistics.simulate_network(graph(),config(closed_links=[1],closure_days=6))
        wh=next(p for p in r['plans'] if p['id']=='warehouse')
        self.assertEqual(wh['shipments'][0]['source_role'],'warehouse')
        self.assertEqual(sum(s['quantity'] for s in wh['shipments']),20)
        switch=next(p for p in r['plans'] if p['id']=='switch')
        self.assertTrue(all(s['source_id']!=1 for s in switch['shipments']))

    def test_fuel_shock_changes_transport_cost_only(self):
        a=logistics.simulate_network(graph(),config())['disrupted']
        b=logistics.simulate_network(graph(),config(fuel_percent=100))['disrupted']
        self.assertEqual(a['missing'],b['missing'])
        self.assertAlmostEqual(b['cost']-a['cost'],sum(s['transport_cost'] for s in a['shipments'])*.5)
        self.assertAlmostEqual(a['carbon_kg'],b['carbon_kg'])

    def test_demand_spike_increases_wait_shortage(self):
        a=logistics.simulate_network(graph(),config())
        b=logistics.simulate_network(graph(),config(demand_percent=30))
        wait=lambda r:next(p for p in r['plans'] if p['id']=='wait')
        self.assertGreater(wait(b)['missing'],wait(a)['missing'])
        self.assertEqual(wait(b)['daily_demand'],13)

    def test_weather_reduces_capacity_and_adds_arrival_delay(self):
        r=logistics.simulate_network(graph(),config(weather_delay=3,weather_capacity_loss=50))
        self.assertGreater(r['disrupted']['missing'],r['healthy']['missing'])
        self.assertTrue(all(s['arrival_day']>=5 for s in r['disrupted']['shipments']))
        for p in r['plans']:
            ledger={}
            for s in p['shipments']:
                for leg in s['legs']:
                    key=(leg['link_id'],leg['departure_day']);ledger[key]=ledger.get(key,0)+s['quantity']
            self.assertTrue(all(weight<=50 for weight in ledger.values()))

    def test_specific_weather_area_does_not_change_unaffected_path(self):
        a=logistics.simulate_network(graph(),config())['disrupted']
        b=logistics.simulate_network(graph(),config(weather_links=[4],weather_delay=4,weather_capacity_loss=100))['disrupted']
        self.assertEqual(a['days'],b['days'])

    def test_inventory_shortage_reduces_opening_stock(self):
        r=logistics.simulate_network(graph(),config(stock_loss_percent=50))
        self.assertEqual(r['disrupted']['opening_stock'],10)
        self.assertEqual(r['healthy']['opening_stock'],20)

    def test_capacity_is_shared_across_split_shipments(self):
        g=graph()
        for link in g['links']:link['capacity_kg']=5
        r=logistics.simulate_network(g,config())
        self.assertTrue(len(r['healthy']['shipments'])>1)
        for p in r['plans']:
            ledger={};supply={}
            for s in p['shipments']:
                supply[s['source_id']]=supply.get(s['source_id'],0)+s['quantity']
                for leg in s['legs']:
                    key=(leg['link_id'],leg['departure_day']);ledger[key]=ledger.get(key,0)+s['quantity']
            for (edge,_),quantity in ledger.items():
                self.assertLessEqual(quantity,next(e['capacity_kg'] for e in g['links'] if e['id']==edge))
            for source,quantity in supply.items():self.assertLessEqual(quantity,next(s['quantity'] for s in g['stocks'] if s['user_id']==source))
            self.assertAlmostEqual(p['opening_stock']+sum(s['quantity'] for s in p['shipments'])-sum(d['sold'] for d in p['days']),p['days'][-1]['stock'])

    def test_warehouse_shutdown_blocks_transshipment(self):
        r=logistics.simulate_network(graph(),config(unavailable_nodes=[2],closed_links=[1],closure_days=6))
        for p in r['plans']:
            for s in p['shipments']:
                self.assertNotEqual(s['source_id'],2)
                for leg in s['legs']:self.assertNotIn(2,(leg['origin_id'],leg['destination_id']))

    def test_closure_can_be_waited_out(self):
        r=logistics.simulate_network(graph(),config(closed_links=[1],closure_days=2))
        self.assertTrue(all(s['legs'][0]['departure_day']>=3 for s in r['disrupted']['shipments']))

    def test_fully_blocked_network_does_not_invent_shipments(self):
        r=logistics.simulate_network(graph(),config(closed_links=[1,2,3,4],closure_days=30))
        self.assertTrue(all(not p['shipments'] for p in r['plans']))
        self.assertTrue(all(p['missing']==40 for p in r['plans']))

    def test_configuration_rejects_invalid_values(self):
        for kw in [dict(demand_percent=-1),dict(weather_delay=11),dict(fuel_percent=float('nan')),dict(closed_links=['1']),dict(objective='invented')]:
            with self.assertRaises(Error):config(**kw)
        with self.assertRaises(Error):logistics.simulate_network(graph(),config(closed_links=[999]))
        with self.assertRaises(Error):logistics.simulate_network(graph(),config(unavailable_nodes=[3]))


class TwinServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.app=App(Path(self.tmp.name)/'db.sqlite3');self.s=self.app.store
        self.users={}
        for role in logistics.ROLES:
            self.users[role]=self.s.register(dict(email=role+'@example.com',password='Role-test-password',name=role,role=role,address='Kopargaon',lat=19.885,lon=74.4762))
        self.carrier=self.users['transporter'];self.shop=self.users['retailer'];self.source=self.users['producer']
        self.s.save_inventory(self.shop,dict(good_id=1,quantity=20,unit_price=50,daily_demand=10))
        self.s.save_inventory(self.source,dict(good_id=1,quantity=100,unit_price=10,lead_days=1))
        self.link=dict(name='Direct road',origin_id=self.source['id'],destination_id=self.shop['id'],distance_km=10,transit_days=1,
                       capacity_kg=100,base_cost=10,per_km=1,fuel_share=.5,carbon_factor=.2,enabled=1)
    def tearDown(self):self.tmp.cleanup()

    def test_roles_survive_login_and_database_reopen(self):
        for role in logistics.ROLES:
            user,_=self.s.login(role+'@example.com','Role-test-password')
            self.assertEqual(user['role'],role)
            self.assertEqual(logistics.dashboard(self.s,user)['role'],role)

    def test_only_carrier_manages_own_links(self):
        with self.assertRaises(Error):logistics.save_link(self.s,self.shop,self.link)
        rid=logistics.save_link(self.s,self.carrier,self.link)['id']
        other=self.s.register(dict(email='other@example.com',password='Role-test-password',name='Other',role='transporter',address='Kopargaon',lat=19.88,lon=74.48))
        with self.assertRaises(Error):logistics.save_link(self.s,other,dict(self.link,id=rid))
        logistics.save_link(self.s,self.carrier,dict(self.link,id=rid,enabled=0))
        self.assertEqual(logistics.graph(self.s)['links'][0]['enabled'],0)

    def test_saved_scenarios_private_and_non_mutating(self):
        logistics.save_link(self.s,self.carrier,self.link)
        before=self.s.inventory(self.source['id'])
        r=logistics.run_scenario(self.s,self.shop,dict(target_id=self.shop['id'],good_id=1,duration=6,daily_demand=10,name='Check'))
        self.assertEqual(logistics.get_run(self.s,self.shop,r['id'])['name'],'Check')
        with self.assertRaises(Error):logistics.get_run(self.s,self.source,r['id'])
        self.assertEqual(self.s.inventory(self.source['id']),before)
        self.assertEqual(logistics.dashboard(self.s,self.shop)['recent_runs'][0]['id'],r['id'])
        self.assertNotIn('daily_demand',logistics.graph(self.s)['stocks'][0])

    def test_supplier_search_includes_producers_and_warehouses_not_transporters(self):
        self.s.save_inventory(self.users['warehouse'],dict(good_id=1,quantity=10,unit_price=12,lead_days=1))
        self.s.save_inventory(self.carrier,dict(good_id=1,quantity=10,unit_price=12,lead_days=1))
        ids={s['supplier_id'] for s in self.s.suppliers(self.shop,1,100)}
        self.assertIn(self.source['id'],ids);self.assertIn(self.users['warehouse']['id'],ids);self.assertNotIn(self.carrier['id'],ids)

if __name__=='__main__':unittest.main()

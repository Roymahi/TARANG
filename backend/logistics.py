"""Transport network and scenario simulations. Explicit, bounded path/dispatch search."""
import json
import math
import time
from collections import defaultdict
from .store import Error, num, text
from .planner import simulate
from .visibility import allowed

ROLES=('retailer','supplier','producer','warehouse','transporter','buyer')


def init(store):
    with store.connect() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS transport_links (
            id INTEGER PRIMARY KEY,owner_id INTEGER NOT NULL REFERENCES users(id),name TEXT NOT NULL,
            origin_id INTEGER NOT NULL REFERENCES users(id),destination_id INTEGER NOT NULL REFERENCES users(id),
            distance_km REAL NOT NULL,transit_days INTEGER NOT NULL,capacity_kg REAL NOT NULL,
            base_cost REAL NOT NULL,per_km REAL NOT NULL,fuel_share REAL NOT NULL,carbon_factor REAL NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 1,updated_at INTEGER NOT NULL, CHECK(origin_id!=destination_id));
        CREATE TABLE IF NOT EXISTS scenario_runs (
            id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),name TEXT NOT NULL,
            input_json TEXT NOT NULL,result_json TEXT NOT NULL,created_at INTEGER NOT NULL);
        ''')


def graph(store,user=None):
    with store.connect() as db:
        nodes=[dict(r) for r in db.execute("SELECT id,name,COALESCE(NULLIF(business_type,''),role) AS role,lat,lon FROM users ORDER BY name")]
        links=[dict(r) for r in db.execute('''SELECT l.*,u.name AS carrier,o.name AS origin,d.name AS destination
            FROM transport_links l JOIN users u ON u.id=l.owner_id JOIN users o ON o.id=l.origin_id
            JOIN users d ON d.id=l.destination_id ORDER BY l.name''')]
        stocks=[dict(r) for r in db.execute('''SELECT i.user_id,i.good_id,i.quantity,i.unit_price,i.lead_days,g.name,g.unit,g.mass_kg
            FROM inventory i JOIN goods g ON g.id=i.good_id ORDER BY g.name''')]
        if user is not None:stocks=[s for s in stocks if allowed(db,s['user_id'],user['id'])]
    return {'nodes':nodes,'links':links,'stocks':stocks}


def save_link(store,user,data):
    if user['role']!='transporter':raise Error('Only transporters can manage transport links.',403)
    fields=(text(data.get('name'),'Link name'),num(data.get('origin_id'),'Origin',1,100000000,True),
            num(data.get('destination_id'),'Destination',1,100000000,True),
            num(data.get('distance_km'),'Distance (km)',.1,10000),num(data.get('transit_days'),'Travel days',1,30,True),
            num(data.get('capacity_kg'),'Dispatch capacity (kg/day)',.01,10000000),
            num(data.get('base_cost'),'Base charge',0,1000000),num(data.get('per_km'),'Charge per km',0,10000),
            num(data.get('fuel_share',.4),'Fuel share',0,1),num(data.get('carbon_factor',.18),'Freight emissions factor',.001,10),
            num(data.get('enabled',1),'Availability',0,1,True),int(time.time()))
    if fields[1]==fields[2]:raise Error('Origin and destination must be different businesses.')
    with store.connect() as db:
        if db.execute('SELECT COUNT(*) AS n FROM users WHERE id IN (?,?)',fields[1:3]).fetchone()['n']!=2:
            raise Error('Choose valid origin and destination businesses.')
        if data.get('id'):
            rid=num(data['id'],'Link',1,100000000,True)
            changed=db.execute('''UPDATE transport_links SET name=?,origin_id=?,destination_id=?,distance_km=?,transit_days=?,
                capacity_kg=?,base_cost=?,per_km=?,fuel_share=?,carbon_factor=?,enabled=?,updated_at=? WHERE id=? AND owner_id=?''',(*fields,rid,user['id'])).rowcount
            if not changed:raise Error('You can only edit your own transport links.',403)
        else:
            rid=db.execute('''INSERT INTO transport_links(name,origin_id,destination_id,distance_km,transit_days,capacity_kg,
                base_cost,per_km,fuel_share,carbon_factor,enabled,updated_at,owner_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)''',(*fields,user['id'])).lastrowid
    return {'id':rid}


def dashboard(store,user):
    inventory=store.inventory(user['id'])
    with store.connect() as db:
        incoming=db.execute("SELECT COUNT(*) n FROM stock_requests WHERE recipient_id=? AND status='pending'",(user['id'],)).fetchone()['n']
        arriving=db.execute("SELECT COALESCE(SUM(quantity),0) n FROM stock_requests WHERE sender_id=? AND status='accepted'",(user['id'],)).fetchone()['n']
        reserved=db.execute("SELECT COALESCE(SUM(quantity),0) n FROM stock_requests WHERE recipient_id=? AND status='accepted'",(user['id'],)).fetchone()['n']
        links=[dict(r) for r in db.execute('SELECT * FROM transport_links WHERE owner_id=?',(user['id'],))]
        runs=[dict(r) for r in db.execute('SELECT id,name,created_at FROM scenario_runs WHERE user_id=? ORDER BY id DESC LIMIT 8',(user['id'],))]
    low=[i for i in inventory if i['daily_demand']>0 and i['quantity']/i['daily_demand']<5]
    return {'role':user['role'],'goods_count':len(inventory),'low_stock':low,'incoming_requests':incoming,
            'arriving_units':arriving,'reserved_units':reserved,'links':links,'recent_runs':runs,
            'inventory':inventory}


def scenario_input(data):
    out={key:num(data.get(key,default),label,lo,hi,integer) for key,default,label,lo,hi,integer in [
        ('target_id',None,'Business',1,100000000,True),('good_id',None,'Good',1,100000000,True),
        ('duration',10,'Horizon',1,30,True),('daily_demand',None,'Expected demand',.1,1000000,False),
        ('demand_percent',0,'Demand increase',0,200,False),('fuel_percent',0,'Fuel increase',0,300,False),
        ('weather_delay',0,'Weather delay',0,10,True),('weather_capacity_loss',0,'Weather capacity reduction',0,100,False),
        ('stock_loss_percent',0,'Inventory shortage',0,100,False),('closure_days',10,'Closure days',1,30,True)]}
    for key in ('closed_links','weather_links','unavailable_nodes'):
        ids=data.get(key,[])
        if not isinstance(ids,list) or len(ids)>100 or any(type(i)!=int or i<1 for i in ids):raise Error('Invalid disruption selection.')
        out[key]=list(set(ids))
    out['objective']=data.get('objective','balanced')
    if out['objective'] not in ('balanced','cost','sales','carbon'):raise Error('Invalid planning preference.')
    return out


def paths_to_target(links,origin,target,blocked,max_paths=12):
    adjacency=defaultdict(list)
    for e in links:
        if e['enabled'] and e['origin_id'] not in blocked and e['destination_id'] not in blocked:
            adjacency[e['origin_id']].append(e)
    # Breadth-first simple paths: 3 legs, bounded expansion. No invented road edges.
    queue=[(origin,[],{origin})];found=[];expanded=0
    while queue and len(found)<max_paths and expanded<1000:
        node,path,seen=queue.pop(0);expanded+=1
        for edge in sorted(adjacency[node],key=lambda e:e['id']):
            nxt=edge['destination_id']
            if nxt in seen:continue
            route=path+[edge]
            if nxt==target:found.append(route)
            elif len(route)<3:queue.append((nxt,route,seen|{nxt}))
    return found


def simulate_network(graph_data, config):
    nodes={n['id']:n for n in graph_data['nodes']}
    if config['target_id'] not in nodes:raise Error('Business not found.',404)
    item=next((s for s in graph_data['stocks'] if s['user_id']==config['target_id'] and s['good_id']==config['good_id']),None)
    if not item:raise Error('The selected business has not listed this good.',404)
    edge_ids={e['id'] for e in graph_data['links']}
    if not set(config['closed_links']+config['weather_links'])<=edge_ids or not set(config['unavailable_nodes'])<=set(nodes):
        raise Error('A selected link or business no longer exists.')
    if config['target_id'] in config['unavailable_nodes']:raise Error('Choose a disrupted source or warehouse, not the receiving business.')
    sources=[s for s in graph_data['stocks'] if s['good_id']==item['good_id'] and s['quantity']>0 and s['user_id']!=config['target_id']
             and nodes[s['user_id']]['role'] in ('supplier','producer','warehouse','retailer')]
    links=graph_data['links'];horizon=config['duration'];mass=item['mass_kg']
    def build_options(cfg):
        options=[]
        for s in sources:
            if s['user_id'] in cfg['unavailable_nodes']:continue
            for path in paths_to_target(links,s['user_id'],config['target_id'],set(cfg['unavailable_nodes'])):
                options.append({'source':s,'path':path})
        return options
    normal={**config,'demand_percent':0,'fuel_percent':0,'weather_delay':0,'weather_capacity_loss':0,'stock_loss_percent':0,
            'closed_links':[],'unavailable_nodes':[]}
    normal_options=build_options(normal);options=build_options(config)
    def run(choices,cfg,strategy):
        daily=cfg['daily_demand']*(1+cfg['demand_percent']/100)
        opening=math.floor(item['quantity']*(1-cfg['stock_loss_percent']/100))
        source_remaining={s['user_id']:s['quantity'] for s in sources}
        ledger=defaultdict(float);shipments=[]
        # A dispatch consumes a link's kg/day capacity on entry, not on every travel day.
        def candidate(option,depart):
            s=option['source'];path=option['path'];day=depart;legs=[];capacity=source_remaining[s['user_id']]
            for edge in path:
                if edge['id'] in cfg['closed_links']:day=max(day,cfg['closure_days']+1)
                weather=(not cfg['weather_links'] or edge['id'] in cfg['weather_links'])
                factor=1-cfg['weather_capacity_loss']/100 if weather else 1
                free=edge['capacity_kg']*factor-ledger[(edge['id'],day)]
                capacity=min(capacity,math.floor(max(0,free)/mass+1e-9))
                arrival=day+edge['transit_days']+(cfg['weather_delay'] if weather else 0)
                legs.append({'link_id':edge['id'],'name':edge['name'],'carrier':edge['carrier'],
                             'origin_id':edge['origin_id'],'destination_id':edge['destination_id'],
                             'departure_day':day,'arrival_day':arrival,'distance_km':edge['distance_km']})
                day=arrival
            if day>horizon or capacity<1:return None
            useful=remaining_by_day[day]
            amount=min(capacity,useful)
            if amount<=0:return None
            transport=sum((e['base_cost']+e['distance_km']*e['per_km'])*(1+e['fuel_share']*cfg['fuel_percent']/100) for e in path)
            carbon=sum(amount*mass/1000*e['distance_km']*e['carbon_factor'] for e in path)
            cost=amount*s['unit_price']+transport
            return {'source_id':s['user_id'],'source_name':nodes[s['user_id']]['name'],'source_role':nodes[s['user_id']]['role'],
                    'quantity':amount,'arrival_day':day,'legs':legs,'cost':round(cost,2),'transport_cost':round(transport,2),
                    'carbon_kg':carbon,'distance_km':sum(e['distance_km'] for e in path)}
        # Schedule multiple dispatches across days, sharing both source stock and link capacity.
        limited=False
        for _ in range(240):
            previous=simulate(opening,daily,item['unit_price'],horizon,[{'lead_days':v['arrival_day'],'quantity':v['quantity']} for v in shipments])
            remaining_by_day={day:math.ceil(sum(d['shortfall'] for d in previous['days'] if d['day']>=day)-1e-9) for day in range(1,horizon+1)}
            candidates=[]
            for option in choices:
                for departure in range(1,horizon+1):
                    c=candidate(option,departure)
                    if c:candidates.append(c)
            if not candidates:break
            keys={'cost':lambda c:(c['cost']/c['quantity'],c['arrival_day']),
                  'fast':lambda c:(c['arrival_day'],c['cost']/c['quantity']),
                  'carbon':lambda c:(round(c['carbon_kg']/c['quantity'],9),c['arrival_day']),
                  'balanced':lambda c:(c['arrival_day']+c['cost']/c['quantity']/100,c['carbon_kg'])}
            best=min(candidates,key=keys[strategy]);shipments.append(best)
            source_remaining[best['source_id']]-=best['quantity']
            for leg in best['legs']:ledger[(leg['link_id'],leg['departure_day'])]+=best['quantity']*mass
        else:limited=True
        daily_result=simulate(opening,daily,item['unit_price'],horizon,[{'lead_days':s['arrival_day'],'quantity':s['quantity']} for s in shipments])
        return {**daily_result,'shipments':shipments,'cost':round(sum(s['cost'] for s in shipments),2),
                'carbon_kg':round(sum(s['carbon_kg'] for s in shipments),4),'opening_stock':opening,
                'daily_demand':daily,'delayed_days':sum(d['shortfall']>0 for d in daily_result['days']),
                'search_limited':limited}
    healthy=run(normal_options,normal,'cost')
    planned_signatures={(s['source_id'],tuple(l['link_id'] for l in s['legs'])) for s in healthy['shipments']}
    fixed=[o for o in options if (o['source']['user_id'],tuple(e['id'] for e in o['path'])) in planned_signatures]
    existing=run(fixed,config,'cost')
    plans=[]
    def add(key,title,result):plans.append({'id':key,'name':title,**result})
    add('existing','Keep planned routes',existing)
    add('wait','Use stock and wait',run([],config,'cost'))
    for key,title,style in [('reroute','Reroute and combine deliveries','balanced'),('cost','Lower-cost recovery','cost'),
                             ('fast','Meet demand first','fast'),('carbon','Lower-emission recovery','carbon')]:
        add(key,title,run(options,config,style))
    add('warehouse','Transfer warehouse stock',run([o for o in options if nodes[o['source']['user_id']]['role']=='warehouse'],config,'fast'))
    primary={s['source_id'] for s in healthy['shipments']}
    add('switch','Switch supply sources',run([o for o in options if o['source']['user_id'] not in primary],config,'fast'))
    weights={'balanced':(.3,.55,.15),'cost':(1,0,0),'sales':(.05,.95,0),'carbon':(.05,.65,.3)}[config['objective']]
    maxima=[max(1,max(p[k] for p in plans)) for k in ('cost','missing','carbon_kg')]
    for p in plans:
        p['score']=sum(w*p[k]/m for w,k,m in zip(weights,('cost','missing','carbon_kg'),maxima))
        p['revenue_protected']=round(existing['revenue_at_risk']-p['revenue_at_risk'],2)
    plans.sort(key=lambda p:(p['score'],p['cost'],p['id']))
    return {'config':config,'target':nodes[config['target_id']],'good':item,'healthy':healthy,'disrupted':existing,'plans':plans,
            'eligible_paths':len(options),'network':{'nodes':graph_data['nodes'],'links':graph_data['links']},'generated_at':int(time.time()),'assumptions':[
                'Links and travel times are entered by transporters; map lines show network connections, not verified road geometry.',
                'All sources have finite current stock; no production or regular replenishment is invented during the horizon.',
                'Listed available stock is ready to dispatch on day 1; travel days are added for each link. Arrivals precede that day’s demand.',
                'Capacity is dispatch weight per link per departure day, shared across split shipments within a candidate.',
                'Closures start on day 1. A shipment may wait until the link reopens. Weather adds time and reduces dispatch capacity.',
                'Fuel increases affect only each link’s stated fuel share. Carbon uses listed mass, route kilometres and carrier factors.',
                'Baseline is a lower-cost plan without the selected disruptions; disrupted baseline keeps its original source/route choices.',
                'Up to 12 simple paths per source, 3 legs per path, 240 dispatches per candidate. Heuristic comparison, not a global optimum.',
                'A run examines one good and one receiving business. Other forecasts do not reserve transport capacity. Real stock reservations remain separate.',
                'Weather and fuel settings are user-entered stress tests, not live forecasts or prices.',
                'Recovery ranking uses unmet quantity, cost and emissions. Listed-price exposure is not a buyer’s lost operating revenue.']}


def run_scenario(store,user,data):
    cfg=scenario_input(data)
    result=simulate_network(graph(store,user),cfg)
    name=text(data.get('name','Regional disruption check'),'Scenario name',100)
    with store.connect() as db:
        rid=db.execute('INSERT INTO scenario_runs(user_id,name,input_json,result_json,created_at) VALUES(?,?,?,?,?)',
                       (user['id'],name,json.dumps(cfg),json.dumps(result),int(time.time()))).lastrowid
    return {'id':rid,'name':name,**result}


def get_run(store,user,rid):
    with store.connect() as db:
        row=db.execute('SELECT * FROM scenario_runs WHERE id=? AND user_id=?',(rid,user['id'])).fetchone()
        if not row:raise Error('Scenario not found.',404)
        result=json.loads(row['result_json'])
        owners={result['target']['id']}
        for plan in [result['healthy'],result['disrupted'],*result['plans']]:
            owners.update(s['source_id'] for s in plan['shipments'])
        if any(not allowed(db,owner,user['id']) for owner in owners):
            raise Error('Stock access has changed. Run a new scenario with currently visible goods.',403)
        return {'id':row['id'],'name':row['name'],**result}


def seed(store):
    definitions=[('producer','producer','Godavari Producers',19.901,74.468),('warehouse','warehouse','Kopargaon Warehouse',19.894,74.492),
                 ('transporter','transporter','Godavari Transport',19.884,74.486),('buyer','buyer','Kopargaon Industrial Buyer',19.878,74.474)]
    for login,role,name,lat,lon in definitions:
        with store.connect() as db:exists=db.execute('SELECT id FROM users WHERE email=?',(login+'@tarang.demo',)).fetchone()
        if exists:continue
        u=store.register(dict(email=login+'@tarang.demo',password='TarangDemo123!',role=role,name=name,address='Kopargaon (sample location)',lat=lat,lon=lon),demo=True)
        if role!='transporter':
            store.save_inventory(u,dict(good_id=1,quantity=600 if role=='producer' else 160 if role=='warehouse' else 120,
                unit_price=45 if role=='producer' else 42 if role=='warehouse' else 810,daily_demand=40 if role=='buyer' else 0,lead_days=1))
    with store.connect() as db:
        users={r['email'].split('@')[0]:dict(r) for r in db.execute("SELECT * FROM users WHERE demo=1")}
        if db.execute('SELECT 1 FROM transport_links WHERE owner_id=?',(users['transporter']['id'],)).fetchone():return
    owner=store.public_user(users['transporter'])
    definitions=[('supplier','retailer','R1 · Direct market road',4,1,60,100,10),
                 ('supplier','warehouse','R2 · Warehouse approach',7,1,200,80,8),
                 ('warehouse','retailer','R3 · Warehouse bypass',8,1,200,80,8),
                 ('producer','retailer','R4 · Producer bypass',16,2,150,160,8),
                 ('chakan','retailer','R5 · North supply road',12,2,100,120,8),
                 ('producer','warehouse','R6 · Storage transfer',10,1,200,100,8),
                 ('warehouse','buyer','R7 · Industrial delivery',9,1,200,100,8),
                 ('supplier','grocer','R8 · Grocery delivery',5,1,500,80,8),
                 ('producer','buyer','R9 · Direct buyer road',12,2,150,120,8)]
    for origin,dest,name,km,days,cap,base,rate in definitions:
        save_link(store,owner,dict(name=name,origin_id=users[origin]['id'],destination_id=users[dest]['id'],distance_km=km,
             transit_days=days,capacity_kg=cap,base_cost=base,per_km=rate,fuel_share=.45,carbon_factor=.18,enabled=1))

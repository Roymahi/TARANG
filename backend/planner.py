"""Daily stock simulation and bounded supplier-plan comparison (no third-party dependencies)."""
import math


def distance_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2-p1)/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(math.radians(lon2-lon1)/2)**2
    return 6371.0088 * 2 * math.asin(min(1, math.sqrt(a)))


def simulate(stock, daily, price, duration, shipments=()):
    days = [{'day': 0, 'stock': stock, 'arrivals': 0, 'sold': 0, 'shortfall': 0, 'revenue_at_risk': 0}]
    missed = 0
    for day in range(1, duration+1):
        arrivals = sum(s['quantity'] for s in shipments if s['lead_days'] == day)
        stock += arrivals
        sold = min(stock, daily)
        stock -= sold
        shortfall = daily - sold
        missed += shortfall
        days.append({'day': day, 'stock': round(stock, 4), 'arrivals': arrivals, 'sold': round(sold, 4),
                     'shortfall': round(shortfall, 4), 'revenue_at_risk': round(missed*price, 2)})
    return {'days': days, 'missing': round(missed, 4), 'revenue_at_risk': round(missed*price, 2),
            'first_shortage_day': next((d['day'] for d in days if d['shortfall'] > 0), None)}


def plan_recovery(item, suppliers, duration, demand_percent, objective):
    daily = item['daily_demand'] * (1+demand_percent/100)
    baseline = simulate(item['quantity'], daily, item['unit_price'], duration)
    needed = max(0, math.ceil(daily*duration-item['quantity']))
    eligible = [s for s in suppliers if s['quantity'] > 0 and s['lead_days'] <= duration]
    # Each candidate uses real available quantities, never more than the horizon's gap.
    def allocate(ordered):
        remaining = needed
        shipments = []
        for s in ordered:
            amount = min(s['quantity'], remaining)
            if amount <= 0:
                break
            # Do not buy stock that cannot be sold after it arrives within this horizon.
            used = simulate(item['quantity'], daily, item['unit_price'], duration, shipments)
            remaining_sales = sum(d['shortfall'] for d in used['days'] if d['day'] >= s['lead_days'])
            amount = min(amount, math.ceil(remaining_sales))
            if amount <= 0:
                continue
            shipping = s['delivery_fee'] + s['distance_km']*s['delivery_per_km']
            shipments.append({**s, 'quantity': amount, 'available_quantity': s['quantity'],
                              'goods_cost': round(amount*s['unit_price'], 2), 'delivery_cost': round(shipping, 2),
                              'carbon_kg': round(amount*item['mass_kg']/1000*s['distance_km']*0.18, 3)})
            remaining -= amount
        return shipments

    candidates = [('wait', 'Wait for regular deliveries', [])]
    for s in eligible:
        candidates.append((f"supplier-{s['supplier_id']}", f"Buy from {s['name']}", allocate([s])))
    landed = lambda s: s['unit_price']+(s['delivery_fee']+s['distance_km']*s['delivery_per_km'])/max(1,min(needed,s['quantity']))
    for key, name, sorter in [('nearby','Combine nearby suppliers',lambda s:(s['distance_km'],s['lead_days'])),
                              ('value','Combine lower-cost suppliers',landed),
                              ('fast','Combine earlier deliveries',lambda s:(s['lead_days'],landed(s)))]:
        candidates.append((key,name,allocate(sorted(eligible,key=sorter))))
    rows, seen = [], set()
    for key, name, shipments in candidates:
        signature = tuple(sorted((s['supplier_id'],s['quantity']) for s in shipments))
        if signature in seen:
            continue
        seen.add(signature)
        result = simulate(item['quantity'],daily,item['unit_price'],duration,shipments)
        cost = round(sum(s['goods_cost']+s['delivery_cost'] for s in shipments),2)
        carbon = round(sum(s['carbon_kg'] for s in shipments),3)
        rows.append({'id':key,'name':name,'shipments':shipments,'cost':cost,'carbon_kg':carbon,
                     'revenue_protected':round(baseline['revenue_at_risk']-result['revenue_at_risk'],2),**result})
    weights = {'balanced':(.3,.55,.15),'cost':(1,0,0),'sales':(.05,.95,0),'carbon':(.05,.65,.3)}[objective]
    max_cost = max(1,max(r['cost'] for r in rows))
    max_carbon = max(.001,max(r['carbon_kg'] for r in rows))
    max_risk = max(1,baseline['revenue_at_risk'])
    for r in rows:
        r['score'] = sum(w*v for w,v in zip(weights,[r['cost']/max_cost,r['revenue_at_risk']/max_risk,r['carbon_kg']/max_carbon]))
    rows.sort(key=lambda r:(r['score'],r['cost'],r['id']))
    return {'baseline':baseline,'plans':rows,'daily_demand':daily,'duration':duration,
            'needed':needed,'eligible_suppliers':len(eligible),'objective':objective,
            'weights':dict(zip(['cost','sales_risk','carbon'],weights))}

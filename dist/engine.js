export const defaults = {inventory:420, consumption:84, unitRevenue:810, reserve:160, duration:10};
export const plans = [
 {id:'none',name:'Do nothing',detail:'Wait for the primary supplier to resume.',quantity:0,arrival:0,transfer:0,cost:0,carbon:0},
 {id:'express',name:'Express shipment',detail:'Air freight 420 bearings; available on day 1.',quantity:420,arrival:1,transfer:0,cost:78000,carbon:480},
 {id:'secondary',name:'Supplier C',detail:'Procure 420 bearings by road; available on day 2.',quantity:420,arrival:2,transfer:0,cost:31000,carbon:170},
 {id:'balanced',name:'Supplier D + stock transfer',detail:'Transfer 160 bearings on day 1. Receive 260 from Supplier D on day 3 via route R7.',quantity:260,arrival:3,transfer:160,cost:18420,carbon:92}
];
export function simulate(input={},plan=plans[0]) {
 const cfg={...defaults,...input};
 for(const key of Object.keys(defaults)) if(!Number.isFinite(cfg[key])||cfg[key]<0) throw Error(`Invalid ${key}`);
 if(cfg.unitRevenue<=0||cfg.consumption<=0||cfg.duration<1||cfg.duration>30||!Number.isInteger(cfg.duration)) throw Error('Use a duration of 1–30 whole days and positive consumption and unit revenue.');
 let stock=cfg.inventory,missing=0,downtime=0;const days=[{day:0,stock,shortfall:0,revenue:0,downtime:0}];
 for(let day=1;day<=cfg.duration;day++){
  if(day===1) stock+=Math.min(plan.transfer,cfg.reserve);
  if(day===plan.arrival) stock+=plan.quantity;
  const made=Math.min(stock,cfg.consumption),shortfall=cfg.consumption-made;
  stock-=made;missing+=shortfall;downtime+=shortfall/cfg.consumption;
  days.push({day,stock,shortfall,revenue:missing*cfg.unitRevenue,downtime});
 }
 return {days,revenue:missing*cfg.unitRevenue,downtime,orders:Math.ceil(missing/60),cost:plan.cost,carbon:plan.carbon,missing};
}
export function optimize(input,objective='balanced'){
 const baseline=simulate(input);
 const rows=plans.map(plan=>({...plan,...simulate(input,plan),saved:baseline.revenue-simulate(input,plan).revenue}));
 const maxCarbon=Math.max(...rows.map(r=>r.carbon),1), maxCost=Math.max(...rows.map(r=>r.cost),1),maxLoss=Math.max(baseline.revenue,1);
 const weights={balanced:[.3,.55,.15],cost:[1,0,0],speed:[.05,.95,0],carbon:[.05,.65,.3]}[objective]||[.3,.55,.15];
 for(const r of rows) r.score=weights[0]*r.cost/maxCost+weights[1]*r.revenue/maxLoss+weights[2]*r.carbon/maxCarbon;
 return rows.sort((a,b)=>a.score-b.score);
}

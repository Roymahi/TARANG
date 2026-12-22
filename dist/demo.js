export const DEMO_ACCOUNTS = [
 {id:'retailer',name:'Kopargaon Hardware',role:'Retailer',action:'Check your stock',symbol:'▦'},
 {id:'supplier',name:'Kopargaon Wholesale',role:'Supplier',action:'Update available stock',symbol:'▣'},
 {id:'producer',name:'Godavari Producers',role:'Producer',action:'Manage ready stock',symbol:'◈'},
 {id:'warehouse',name:'Regional warehouse',role:'Warehouse',action:'Manage warehouse stock',symbol:'▤'},
 {id:'transporter',name:'Godavari Transport',role:'Transporter',action:'Manage transport links',symbol:'⇄'},
 {id:'buyer',name:'Regional buyer',role:'Buyer',action:'Plan incoming stock',symbol:'◎'},
 {id:'grocer',name:'Asha Grocery',role:'Retailer',action:'Check your stock',symbol:'▦'},
];
export function demoCards(){return `<div class="demo-grid">${DEMO_ACCOUNTS.map(a=>`<button type="button" class="demo-card" data-demo="${a.id}"><span class="demo-icon" aria-hidden="true">${a.symbol}</span><span><small>${a.role}</small><strong data-no-i18n>${a.name}</strong><span>${a.action}</span></span><span aria-hidden="true">↗</span></button>`).join('')}</div>`;}

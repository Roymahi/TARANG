import test from 'node:test';
import assert from 'node:assert/strict';
import {project,unproject} from '../dist/map.js';
test('map coordinates round-trip for retailer and supplier locations',()=>{
  for(const [lat,lon] of [[18.52,73.85],[19.076,72.8777],[0,0],[-33.87,151.21],[84,179]]){
    for(const zoom of [2,10,18]){const p=project(lat,lon,zoom),back=unproject(p.x,p.y,zoom);assert.ok(Math.abs(lat-back.lat)<1e-7);assert.ok(Math.abs(lon-back.lon)<1e-7);}
  }
});
test('map projection remains finite at the poles',()=>{for(const lat of [-90,90]){const p=project(lat,0,10);assert.ok(Number.isFinite(p.y));}});

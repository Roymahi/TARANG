// Small Web Mercator map: OSM raster tiles, accessible zoom controls, pan and point selection.
export function project(lat, lon, zoom) {
  const size = 256 * 2 ** zoom;
  const clamped = Math.max(-85.05112878, Math.min(85.05112878, lat));
  const sin = Math.sin(clamped * Math.PI / 180);
  return {x:(lon+180)/360*size, y:(.5-Math.log((1+sin)/(1-sin))/(4*Math.PI))*size};
}
export function unproject(x,y,zoom) {
  const size = 256 * 2 ** zoom;
  return {lat:Math.atan(Math.sinh(Math.PI*(1-2*y/size)))*180/Math.PI, lon:x/size*360-180};
}
export class StockMap {
  constructor(container, {center, points=[], links=[], onPick=null, zoom=10}) {
    this.container=container; this.center=center; this.points=points; this.links=links; this.onPick=onPick; this.zoom=zoom; this.tiles=new Map();
    container.innerHTML='<div class="map-canvas" role="group" aria-label="Supplier locations map. Drag to pan; use plus and minus to zoom."></div><div class="map-controls"><button type="button" aria-label="Zoom in">+</button><button type="button" aria-label="Zoom out">−</button><button type="button" aria-label="Return to your location">⌂</button></div><span class="map-notice" role="status">Loading map tiles…</span><a class="map-attribution" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a>';
    this.canvas=container.querySelector('.map-canvas'); this.home={...center};
    this.notice=container.querySelector('.map-notice');
    const buttons=container.querySelectorAll('.map-controls button');
    buttons[0].onclick=()=>{this.zoom=Math.min(18,this.zoom+1);this.render();};
    buttons[1].onclick=()=>{this.zoom=Math.max(2,this.zoom-1);this.render();};
    buttons[2].onclick=()=>{this.center={...this.home};this.render();};
    this.canvas.onpointerdown=e=>{
      if (e.target.closest('button')) return;
      this.drag={x:e.clientX,y:e.clientY,center:project(this.center.lat,this.center.lon,this.zoom)};
      this.canvas.setPointerCapture(e.pointerId);
    };
    this.canvas.onpointermove=e=>{
      if (!this.drag) return;
      const point=unproject(this.drag.center.x-(e.clientX-this.drag.x),this.drag.center.y-(e.clientY-this.drag.y),this.zoom);
      this.center={lat:Math.max(-85,Math.min(85,point.lat)),lon:((point.lon+180)%360+360)%360-180};
      this.render();
    };
    this.canvas.onpointerup=e=>{
      if (!this.drag) return;
      const clicked=Math.hypot(e.clientX-this.drag.x,e.clientY-this.drag.y)<5;
      this.drag=null;
      if (clicked && this.onPick) {
        const rect=this.canvas.getBoundingClientRect(), center=project(this.center.lat,this.center.lon,this.zoom);
        const point=unproject(center.x+e.clientX-rect.left-rect.width/2,center.y+e.clientY-rect.top-rect.height/2,this.zoom);
        this.onPick({lat:Math.max(-85,Math.min(85,point.lat)),lon:((point.lon+180)%360+360)%360-180});
      }
    };
    this.canvas.onpointercancel=()=>{this.drag=null;};
    this.observer=new ResizeObserver(()=>this.render());this.observer.observe(container);
    this.render();
  }
  setPoints(points) { this.points=points;this.render(); }
  focus(lat,lon) { this.center={lat,lon};this.zoom=Math.max(11,this.zoom);this.render(); }
  destroy() { this.observer.disconnect();this.container.replaceChildren(); }
  render() {
    const width=this.container.clientWidth,height=this.container.clientHeight;
    if (!width || !height) return;
    const center=project(this.center.lat,this.center.lon,this.zoom), left=center.x-width/2, top=center.y-height/2;
    const count=2**this.zoom, fragment=document.createDocumentFragment(), visibleTiles=new Map();
    const zoom=this.zoom;
    // Only tiles in the visible viewport are requested. Browser caching and referrer stay enabled.
    for (let x=Math.floor(left/256);x<=Math.floor((left+width)/256);x++) {
      for (let y=Math.floor(top/256);y<=Math.floor((top+height)/256);y++) {
        if (y<0 || y>=count) continue;
        const key=`${zoom}/${x}/${y}`;
        const tile=this.tiles.get(key)||document.createElement('img');tile.alt='';tile.draggable=false;
        if(!this.tiles.has(key)) tile.src=`https://tile.openstreetmap.org/${zoom}/${((x%count)+count)%count}/${y}.png`;
        visibleTiles.set(key,tile);
        tile.style.cssText=`left:${x*256-left}px;top:${y*256-top}px`;
        tile.onload=()=>{if (this.zoom===zoom) this.notice.textContent='';};
        tile.onerror=()=>{this.notice.textContent='Street tiles unavailable. Locations and distance results still work.';tile.style.visibility='hidden';};
        fragment.append(tile);
      }
    }
    if(this.links.length){
      const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
      svg.setAttribute('class','network-lines');svg.setAttribute('width',width);svg.setAttribute('height',height);
      for(const link of this.links){if(!link.from||!link.to)continue;
        const a=project(link.from.lat,link.from.lon,this.zoom),b=project(link.to.lat,link.to.lon,this.zoom);
        const line=document.createElementNS('http://www.w3.org/2000/svg','line');
        for(const [key,val] of Object.entries({x1:a.x-left,y1:a.y-top,x2:b.x-left,y2:b.y-top,stroke:link.blocked?'#b6533f':link.highlight?'#286548':'#7b8f9c','stroke-width':link.highlight?4:2,'stroke-dasharray':'6 4'}))line.setAttribute(key,val);
        const title=document.createElementNS('http://www.w3.org/2000/svg','title');title.textContent=link.name;line.append(title);svg.append(line);
      }fragment.append(svg);
    }
    for (const point of this.points) {
      const pos=project(point.lat,point.lon,this.zoom);
      const pin=document.createElement('button');pin.type='button';pin.className='map-pin '+(point.kind||'supplier');
      pin.style.cssText=`left:${pos.x-left}px;top:${pos.y-top}px`;
      pin.textContent=point.label;pin.title=point.name;pin.setAttribute('aria-label',point.name);
      pin.onclick=e=>{e.stopPropagation();point.onClick?.();};fragment.append(pin);
    }
    this.tiles=visibleTiles;
    this.canvas.replaceChildren(fragment);
  }
}

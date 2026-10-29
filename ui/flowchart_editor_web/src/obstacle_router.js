// libavoid is the routing engine. This module only adapts node outlines/pins and
// copies the engine's orthogonal polylines; it contains no path-finding fallback.
// https://github.com/Aksem/libavoid-js (LGPL-2.1-or-later)
import { AvoidLib } from 'libavoid-js';
import wasmUrl from 'virtual:libavoid-wasm';
import { ROUTE_CLEARANCE, createSmoothRoute } from './route_geometry';

let loading;
export function loadRoutingEngine() {
  return loading ||= AvoidLib.load(wasmUrl).then(()=>AvoidLib.getInstance());
}

export function portSides(direction) {
  return ['TD','TB'].includes(direction) ? ['top','bottom']
    : direction==='BT' ? ['bottom','top'] : direction==='RL' ? ['right','left'] : ['left','right'];
}

export function nodeOutline(node) {
  const b=node.body, l=node.label || b;
  const left=Math.min(b.x,l.x),right=Math.max(b.x+b.width,l.x+l.width),bottom=Math.max(b.y+b.height,l.y+l.height);
  return {left,top:b.y,right,bottom};
}

function pinBank(A,shape,node,box,side,count,pinClass,pins) {
  // Exclusive pin alternatives let libavoid choose distinct attachment points
  // and their assignment to edges, rather than sorting/routing edges ourselves.
  const b=node.body, directions={top:1,bottom:2,left:4,right:8}; // libavoid ConnDirFlags
  // Measured text bounds can put an exact bottom/right pin a floating-point
  // epsilon outside [0,1]. libavoid rejects that pin rather than clamping it.
  const portion=(value,start,size)=>Math.max(0,Math.min(1,(value-start)/size));
  for(let i=0;i<count;i++) {
    const fraction=(i+1)/(count+1);
    const x=side==='left'?b.x:side==='right'?b.x+b.width:b.x+b.width*fraction;
    const y=side==='top'?b.y:side==='bottom'?box.y+box.height:b.y+b.height*fraction;
    const pin=new A.ShapeConnectionPin(shape,pinClass,portion(x,box.x,box.width),
      portion(y,box.y,box.height),true,0,directions[side]);
    pin.setExclusive(true);pins.push(pin);
  }
}

export class ObstacleRouter {
  constructor(A) {this.A=A;this.signature='';this.routes=new Map();}
  route(scene) {
    const signature=JSON.stringify(scene);
    if(signature===this.signature) return this.routes;
    const A=this.A,r=new A.Router(A.RouterFlag.OrthogonalRouting.value);
    try {
      // The compact layout leaves 8 px between labels; 3 px on each side keeps
      // that passage open while clearing the 2 px rendered stroke.
      const parameters={shapeBufferDistance:ROUTE_CLEARANCE,idealNudgingDistance:12,segmentPenalty:50,
        crossingPenalty:200,fixedSharedPathPenalty:200};
      for(const [key,value] of Object.entries(parameters)) r.setRoutingParameter(A.RoutingParameter[key],value);
      // Keep the symmetric pin bank fixed. Sliding endpoints to flatten a
      // connector makes different-height nodes appear connected by a straight
      // line and destroys the mirrored shape of forks and joins.
      r.setRoutingOption(A.RoutingOption.nudgeOrthogonalSegmentsConnectedToShapes,false);
      for(const key of ['nudgeSharedPathsWithCommonEndPoint',
        'penaliseOrthogonalSharedPathsAtConnEnds']) r.setRoutingOption(A.RoutingOption[key],true);
      const shapes=new Map(),incoming=new Map(),outgoing=new Map(),pins=[];
      for(const edge of scene.edges) {
        incoming.set(edge.to,(incoming.get(edge.to)||0)+1);
        outgoing.set(edge.from,(outgoing.get(edge.from)||0)+1);
      }
      const [input,output]=portSides(scene.direction);
      const shapeFor=box=>{
        const p=new A.Point(box.x,box.y),q=new A.Point(box.x+box.width,box.y+box.height);
        const polygon=new A.Rectangle(p,q),shape=new A.ShapeRef(r,polygon);
        p.delete();q.delete();polygon.delete();return shape;
      };
      for(const node of scene.nodes) {
        const b=node.body,l=node.label||b;
        const label={x:Math.min(b.x,l.x),y:l.y,width:Math.max(b.x+b.width,l.x+l.width)-Math.min(b.x,l.x),height:l.height};
        const parts={body:shapeFor(b),label:shapeFor(label)};
        shapes.set(node.id,parts);
        // libavoid orthogonal routing uses rectangles. Separate body and text
        // obstacles keep body pins on their real boundary, not inside a larger
        // label bounding box. Bottom pins belong below the visible text.
        pinBank(A,input==='bottom'?parts.label:parts.body,node,input==='bottom'?label:b,input,incoming.get(node.id)||0,1,pins);
        pinBank(A,output==='bottom'?parts.label:parts.body,node,output==='bottom'?label:b,output,outgoing.get(node.id)||0,2,pins);
      }
      const connectors=scene.edges.map(edge=>{
        const source=new A.ConnEnd(shapes.get(edge.from)[output==='bottom'?'label':'body'],2);
        const target=new A.ConnEnd(shapes.get(edge.to)[input==='bottom'?'label':'body'],1);
        const connector=new A.ConnRef(r,source,target);source.delete();target.delete();
        return [edge.id,connector];
      });
      r.processTransaction();
      const routes=new Map(connectors.map(([id,connector])=>{
        const route=connector.displayRoute(),points=[];
        for(let i=0;i<route.size();i++) {const point=route.at(i);points.push({x:point.x,y:point.y});point.delete();}
        route.delete();
        if(points.length<2 || points.some((p,i)=>!Number.isFinite(p.x+p.y) || i>0 &&
          Math.abs(p.x-points[i-1].x)>.01 && Math.abs(p.y-points[i-1].y)>.01)) {
          console.error('libavoid could not route connector',JSON.stringify({id,points,scene}));
          throw new Error('无法为当前节点位置生成避障连线，请拉开重叠节点后重试。');
        }
        return [id,points];
      }));
      // Validate the engine output instead of displaying its endpoint-only
      // failure route when overlapping obstacles make routing impossible.
      // This never searches for or substitutes a path.
      const boxes=scene.nodes.flatMap(node=>[node.body,node.label||node.body]);
      for(const points of routes.values()) for(let i=1;i<points.length;i++) {
        const a=points[i-1],b=points[i];
        const blocked=boxes.some(box=>Math.abs(a.x-b.x)<.01
          ? a.x>box.x+.01 && a.x<box.x+box.width-.01 && Math.max(a.y,b.y)>box.y+.01 && Math.min(a.y,b.y)<box.y+box.height-.01
          : a.y>box.y+.01 && a.y<box.y+box.height-.01 && Math.max(a.x,b.x)>box.x+.01 && Math.min(a.x,b.x)<box.x+box.width-.01);
        if(blocked) throw new Error('当前节点位置无法生成连线，请拉开重叠节点后重试。');
      }
      const rendered=new Map([...routes].map(([id,points])=>[id,createSmoothRoute(points,scene.nodes)]));
      this.signature=signature;this.routes=rendered;
      return rendered;
    } finally {r.delete();}
  }
}


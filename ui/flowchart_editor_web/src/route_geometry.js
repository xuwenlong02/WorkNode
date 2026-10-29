// JointJS turns libavoid's route points into a tangent-continuous cubic path.
// Keep this shared by both renderers and by the canvas's stroke hit testing.
import { straight } from '@joint/core/src/connectors/straight.mjs';
import { Curve, Ellipse, Line, Path, Rect } from '@joint/core/src/g/index.mjs';

export const ROUTE_CLEARANCE=3;
// The stock equal-sided cubic cuts radius / 4 toward an inside corner.
// Retain 1 px of the routing clearance for half the visible stroke.
const COMPACT_RADIUS=4*(ROUTE_CLEARANCE-1);

export function createSmoothRoute(points,nodes) {
  // Preserve MarkdownPreview's original symmetric Bezier: aligned endpoints
  // stay straight; turns use equal control handles. Detour only around obstacles.
  const obstacles=nodes.flatMap(({body,label})=>[
    new Ellipse({x:body.x+body.width/2,y:body.y+body.height/2},body.width/2-.01,body.height/2-.01),
    new Rect(label.x+.01,label.y+.01,label.width-.02,label.height-.02),
  ]);
  const start=points[0],end=points.at(-1),first=points[1],last=points.at(-2);
  const horizontal=Math.abs(first.y-start.y)<.001;
  const handle=Math.max(24,Math.abs(horizontal?end.x-start.x:end.y-start.y)/2);
  const native=new Path(new Curve(start,
    {x:start.x+Math.sign(first.x-start.x)*handle,y:start.y+Math.sign(first.y-start.y)*handle},
    {x:end.x+Math.sign(last.x-end.x)*handle,y:end.y+Math.sign(last.y-end.y)*handle},end));
  for(const radius of [null,48,32,COMPACT_RADIUS]) {
    const geometry=radius===null?native:straight(start,end,points.slice(1,-1),{
        cornerType:'cubic',cornerRadius:radius,
        cornerPreserveAspectRatio:radius===COMPACT_RADIUS,precision:3,raw:true,
      });
    const polylines=geometry.toPolylines({precision:4});
    const segments=polylines.flatMap(line=>line.points.slice(1).map((p,i)=>new Line(line.points[i],p)));
    const blocked=obstacles.some(shape=>segments.some(segment=>
      shape.containsPoint(segment.start) || shape.containsPoint(segment.end) || shape.intersectionWithLine(segment)));
    if(!blocked) return {points,geometry};
  }
  throw new Error('当前节点位置无法生成平滑连线，请拉开重叠节点后重试。');
}

export function smoothRoutePath(route,offset={x:0,y:0}) {
  return route?.geometry?.clone().translate(-offset.x,-offset.y).serialize()||'';
}

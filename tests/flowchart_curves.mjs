import assert from 'node:assert/strict';
import test from 'node:test';
import { createSmoothRoute, smoothRoutePath } from '../ui/flowchart_editor_web/src/route_geometry.js';

const points=[{x:0,y:0},{x:100,y:0},{x:100,y:100},{x:200,y:100}];

test('aligned connections stay straight in every direction without artificial bows',()=>{
  for(const [start,end] of [
    [{x:0,y:0},{x:100,y:0}],[{x:100,y:0},{x:0,y:0}],
    [{x:0,y:0},{x:0,y:100}],[{x:0,y:100},{x:0,y:0}],
  ]) {
    const path=createSmoothRoute([start,end],[]).geometry;
    const dx=end.x-start.x,dy=end.y-start.y;
    for(const fraction of [.1,.25,.5,.75,.9]) {
      const point=path.pointAt(fraction);
      assert(Math.abs((point.x-start.x)*dy-(point.y-start.y)*dx)<.001,'Aligned nodes must remain aligned');
    }
    for(const tangent of [path.tangentAt(0).vector(),path.tangentAt(1).vector()]) {
      assert(Math.abs(tangent.x*dy-tangent.y*dx)<.001);
      assert(tangent.x*dx+tangent.y*dy>0);
    }
  }
});

test('ordinary turns use the original symmetric Bezier instead of a rounded staircase',()=>{
  const upper=createSmoothRoute(points,[]).geometry;
  const lower=createSmoothRoute(points.map(p=>({x:p.x,y:-p.y})),[]).geometry;
  assert.equal(upper.segments.length,2,'One move and one cubic span the whole connection');
  for(const fraction of [0,.1,.25,.5,.75,.9,1]) {
    const a=upper.pointAt(fraction),b=lower.pointAt(fraction);
    assert(Math.abs(a.x-b.x)<.001 && Math.abs(a.y+b.y)<.001,'Mirrored branches must have mirrored curves');
    const opposite=upper.pointAt(1-fraction);
    assert(Math.abs(a.x+opposite.x-200)<.001 && Math.abs(a.y+opposite.y-100)<.001,'The two ends of a turn must be symmetric');
  }
});

test('smooth connections retain endpoints, arrow tangents and canvas bounds',()=>{
  for(const transform of [p=>p,p=>({x:p.y,y:p.x}),p=>({x:-p.x,y:p.y}),p=>({x:p.y,y:-p.x})]) {
    const route=createSmoothRoute(points.map(transform),[]),path=route.geometry;
    assert.deepEqual({...path.start},transform(points[0]));
    assert.deepEqual({...path.end},transform(points.at(-1)));
    const first=path.tangentAt(0).vector(),last=path.tangentAt(1).vector();
    const direction=transform({x:1,y:0});
    for(const tangent of [first,last]) {
      assert(Math.abs(tangent.x*direction.y-tangent.y*direction.x)<.001);
      assert(tangent.x*direction.x+tangent.y*direction.y>0);
    }
    const box=path.bbox();
    const xs=route.points.map(p=>p.x),ys=route.points.map(p=>p.y);
    assert(box.x>=Math.min(...xs) && box.x+box.width<=Math.max(...xs));
    assert(box.y>=Math.min(...ys) && box.y+box.height<=Math.max(...ys));
    assert.match(smoothRoutePath(route,{x:20,y:30}),/C/);
    assert.deepEqual({...path.start},transform(points[0]),'SVG offsets must not mutate the world-space curve');
  }
});

test('curves tighten in a narrow passage instead of cutting through a label',()=>{
  const label={x:50,y:3,width:47,height:50};
  const open=createSmoothRoute(points,[]).geometry;
  const restricted=createSmoothRoute(points,[{body:{x:-1000,y:-1000,width:48,height:48},label}]).geometry;
  const inside=point=>point.x>label.x && point.x<label.x+label.width && point.y>label.y && point.y<label.y+label.height;
  let broadCurveBlocked=false;
  for(let distance=0;distance<=open.length();distance+=.25) broadCurveBlocked ||= inside(open.pointAtLength(distance));
  assert(broadCurveBlocked,'The fixture must require the broad curve to tighten');
  for(let distance=0;distance<=restricted.length();distance+=.25) assert(!inside(restricted.pointAtLength(distance)));
  assert.match(restricted.serialize(),/C/,'Tight passages must retain smooth cubic bends');
});

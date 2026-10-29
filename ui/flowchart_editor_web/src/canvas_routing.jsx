// FlowGram adapter for the shared libavoid engine. Rendering and hit testing use
// the same JointJS cubic path, preserving libavoid's chosen pin positions.
import React, { useEffect, useState } from 'react';
import { WorkflowLineRenderData, TransformData, Rectangle } from '@flowgram.ai/free-layout-editor';
import { LINE_OFFSET, LINE_PADDING } from '@flowgram.ai/free-lines-plugin';
import { loadRoutingEngine, ObstacleRouter } from './obstacle_router';
import { smoothRoutePath } from './route_geometry';
import { measureRoutingNode } from './node_measurement';

const routes=new WeakMap(),sessions=new WeakMap(),emptyRoute={points:[]};
const hitContext=document.createElement('canvas').getContext('2d');
export const obstacleLineType='worknode-libavoid';

export class AvoidLineContribution {
  static type=obstacleLineType;
  constructor(entity) {this.entity=entity;}
  get route() {return routes.get(this.entity)||emptyRoute;}
  get points() {return this.route.points;}
  get bounds() {
    const box=this.route.geometry?.bbox();
    return box?new Rectangle(box.x,box.y,box.width,box.height):new Rectangle();
  }
  get path() {const b=this.bounds;return smoothRoutePath(this.route,{x:b.x-LINE_PADDING,y:b.y-LINE_PADDING});}
  get center() {const p=this.points[Math.floor(this.points.length/2)]||{x:0,y:0};return {...p,labelX:p.x-this.bounds.x,labelY:p.y-this.bounds.y};}
  update() {}
  calcDistance(pos) {
    // Browser stroke geometry also handles the line's bends, without a second
    // approximation of the route for picking/dragging its endpoints.
    const path=new Path2D(smoothRoutePath(this.route));
    for(const width of [2,4,8,16]) {
      hitContext.lineWidth=width;
      if(hitContext.isPointInStroke(path,pos.x,pos.y)) return width/2;
    }
    return Infinity;
  }
}

export function AvoidArrow({id,strokeWidth,hide,line}) {
  const points=routes.get(line)?.points;
  if(hide || !points?.length) return null;
  const end=line.reverse?points[0]:points.at(-1),previous=line.reverse?points[1]:points.at(-2);
  const bounds=line.getData(WorkflowLineRenderData).bounds;
  const x=end.x-bounds.x+LINE_PADDING,y=end.y-bounds.y+LINE_PADDING;
  const dx=Math.sign(previous.x-end.x)*LINE_OFFSET,dy=Math.sign(previous.y-end.y)*LINE_OFFSET;
  return <path className="flow-route-arrow" data-route-engine="libavoid" data-flow-source={line.from?.id} data-flow-target={line.to?.id}
    d={`M ${x+dx-dy} ${y+dy+dx} L ${x} ${y} L ${x+dx+dy} ${y+dy-dx}`}
    stroke={`url(#${id})`} strokeWidth={strokeWidth} strokeLinecap="round" fill="none" />;
}

function sceneFor(ctx,direction) {
  const nodes=ctx.document.getAllNodes().map(node=>{
    const {x,y}=node.getData(TransformData).bounds;
    const element=document.querySelector(`[data-flow-node-id="${CSS.escape(node.id)}"]`);
    return measureRoutingNode(node.id,{x,y},element);
  });
  const lines=ctx.document.linesManager.getAllAvailableLines().filter(line=>line.from && line.to && !line.isDrawing);
  return {scene:{nodes,edges:lines.map(line=>({id:line.id,from:line.from.id,to:line.to.id})),direction},lines};
}

export function refreshCanvasRoutes(ctx,direction) {
  if(ctx.document.disposed) return new Set();
  let session=sessions.get(ctx);
  if(!session) {
    session={router:null,disposed:false,subscriptions:[],listened:new Set()};sessions.set(ctx,session);
    loadRoutingEngine().then(A=>{
      if(!session.disposed) {session.router=new ObstacleRouter(A);session.frame=requestAnimationFrame(()=>refreshRoutes(ctx,session));}
    }).catch(()=>notify(ctx,'流程连线加载失败，请重新打开。'));
  }
  session.direction=direction;
  for(const node of ctx.document.getAllNodes()) if(!session.listened.has(node)) {
    session.listened.add(node);
    session.subscriptions.push(node.getData(TransformData).onDataChange(()=>{
      cancelAnimationFrame(session.frame);
      session.frame=requestAnimationFrame(()=>refreshRoutes(ctx,session));
    }));
  }
  return refreshRoutes(ctx,session);
}

function refreshRoutes(ctx,session) {
  const changed=new Set();
  if(session.disposed || ctx.document.disposed || !session.router) return changed;
  const {scene,lines}=sceneFor(ctx,session.direction);
  let computed;
  try {computed=session.router.route(scene);notify(ctx,'');}
  catch(error) {computed=new Map();notify(ctx,error.message);}
  for(const line of lines) {
    const route=computed.get(line.id)||emptyRoute;
    if(routes.get(line)!==route) {
      routes.set(line,route);changed.add(line);
      const data=line.getData(WorkflowLineRenderData);
      data.fullyUpdate({...data.data,version:''});data.update();line.fireRender();
    }
  }
  if(changed.size) ctx.document.linesManager.forceUpdate();
  return changed;
}

function notify(ctx,error) {
  window.dispatchEvent(new CustomEvent('worknode-routing-state',{detail:{ctx,error}}));
}

export function RoutingNotice({ctx}) {
  const [error,setError]=useState('');
  useEffect(()=>{
    const listener=event=>{if(event.detail.ctx===ctx) setError(event.detail.error);};
    window.addEventListener('worknode-routing-state',listener);
    return ()=>window.removeEventListener('worknode-routing-state',listener);
  },[ctx]);
  return error?<div className="routing-notice" role="status">{error}</div>:null;
}

export function disposeCanvasRouting(ctx) {
  const session=sessions.get(ctx);
  if(session) {session.disposed=true;cancelAnimationFrame(session.frame);session.subscriptions.forEach(s=>s.dispose());sessions.delete(ctx);}
}

import React, { useContext, useEffect } from 'react';
import { WorkflowNodeRenderer, WorkflowLineRenderData, TransformData, Rectangle } from '@flowgram.ai/free-layout-editor';
import { ViewContext, statusLabels } from './view_context';
import '../../markdown_assets/flow_nodes.css';
import geometry from '../../../core/md_plugins/flowchart_geometry.json';
import { refreshCanvasRoutes } from './canvas_routing';
import { measureRoutingNode } from './node_measurement';

export { geometry };
Object.entries(geometry).forEach(([key,value]) => document.documentElement.style.setProperty(
  '--flow-' + key.replace(/[A-Z]/g,letter=>'-'+letter.toLowerCase()), value+'px'));

function taskPorts(direction,bottom=geometry.nodeSize+geometry.labelExtra) {
  const size = geometry.nodeSize, middle = size/2;
  const points = {left:{left:0,top:middle},right:{left:size,top:middle},
    top:{left:middle,top:0},bottom:{left:middle,top:bottom}};
  const [input,output] = ['TD','TB'].includes(direction) ? ['top','bottom']
    : direction==='BT' ? ['bottom','top'] : direction==='RL' ? ['right','left'] : ['left','right'];
  return [{type:'input',location:input,locationConfig:points[input]},
    {type:'output',location:output,locationConfig:points[output]}];
}

export function taskRegistry(direction) {
  return {type:'task',meta:{size:{width:geometry.nodeSize,height:geometry.nodeSize},defaultPorts:taskPorts(direction)}};
}

export function nextNodePosition(graph) {
  const vertical = ['TD','TB','BT'].includes(graph.direction), reverse = ['RL','BT'].includes(graph.direction);
  const key = vertical ? 'y' : 'x', sign = reverse ? -1 : 1;
  const positions = graph.nodes.map(node=>node.meta?.position || {x:0,y:0});
  const step = vertical ? geometry.nodeSize+geometry.labelExtra+geometry.verticalGap : geometry.labelWidth+geometry.columnGap;
  const position = {...(positions.at(-1) || {x:0,y:0})};
  position[key] = sign*(Math.max(0,...positions.map(p=>sign*p[key]))+step);
  return position;
}

export function TaskNode({node}) {
  const view = useContext(ViewContext);
  const data = view.graph.nodes.find(n=>n.id===node.id)?.data || node.getExtInfo();
  const status = data.runtime_error ? 'blocked' : data.status || 'pending';
  useEffect(()=>{
    const element=document.querySelector(`[data-flow-node-id="${CSS.escape(node.id)}"]`);
    const body=node.getData(TransformData).bounds;
    const measured=measureRoutingNode(node.id,body,element);
    node.ports.updateAllPorts(taskPorts(view.graph.direction,measured.label.y+measured.label.height-body.y));
  },[node,view.graph.direction,data.name,status]);
  return <WorkflowNodeRenderer node={node} className={'task-node flow-node node-status-' + status}
    portClassName={view.readonly ? 'task-port readonly-port' : 'task-port'}
    portPrimaryColor="var(--accent)" portBackgroundColor="var(--panel)">
    <div className="node-content" data-flow-node-id={node.id} onClick={()=>view.select(node.id)} title={data.body || data.name}>
      <span className="flow-node-circle" aria-hidden="true" />
      <span className="flow-node-title node-title">{data.name}</span>
      <span className="flow-node-status">{statusLabels[status]}{data.local ? ' · 本地' : ''}</span>
    </div>
  </WorkflowNodeRenderer>;
}

export function refreshLineGeometry(ctx, direction='LR') {
  return refreshCanvasRoutes(ctx,direction);
}

export function fitCanvas(ctx) {
  const nodes = ctx.document.getAllNodes();
  if (!nodes.length) return;
  // Hit testing uses the circle; fitting also includes its labels below and beside it.
  const bounds = Rectangle.enlarge(nodes.map(node=>node.getData(TransformData).bounds));
  const sides = (geometry.labelWidth-geometry.nodeSize)/2;
  bounds.x -= sides;
  bounds.width += sides*2;
  bounds.height += geometry.labelExtra;
  const lineBounds=ctx.document.linesManager.getAllAvailableLines()
    .map(line=>line.getData(WorkflowLineRenderData).bounds).filter(bound=>bound.width || bound.height);
  return ctx.playground.config.fitView(Rectangle.enlarge([bounds,...lineBounds]),false,24);
}

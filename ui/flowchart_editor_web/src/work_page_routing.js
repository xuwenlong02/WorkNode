// Markdown work pages use the same libavoid adapter as the editable canvas.
import { loadRoutingEngine, ObstacleRouter, nodeOutline } from './obstacle_router';
import { smoothRoutePath } from './route_geometry';
import { measureRoutingNode } from './node_measurement';
import geometry from '../../../core/md_plugins/flowchart_geometry.json';
import { layoutPositions } from './dagre_layout';

const states=new WeakMap();
const observed=new Set(),resizeObserver=new ResizeObserver(()=>refresh());
let pending=false;

async function routeCanvas(canvas) {
  // Collapsed loop items and hidden node payloads have no measurable geometry.
  // They remain pending until ResizeObserver/toggle reports they are visible.
  if(!canvas.isConnected || !canvas.getBoundingClientRect().width || !canvas.getBoundingClientRect().height) return;
  let state=states.get(canvas);
  if(!state) {state={router:null,signature:'',busy:false};states.set(canvas,state);}
  if(state.busy) return;
  state.busy=true;
  try {
    state.router ||= new ObstacleRouter(await loadRoutingEngine());
    if(!canvas.isConnected || !canvas.getBoundingClientRect().width) return;
    const content=canvas.querySelector(':scope > .flow-route-content'),svg=content?.querySelector(':scope > .flow-edges');
    if(!content || !svg) return;
    const elements=[...content.querySelectorAll(':scope > .flow-node[data-node-id]')];
    if(elements.some(element=>!element.querySelector(':scope > .flow-node-circle')?.getBoundingClientRect().width)) return;
    const paths=[...svg.querySelectorAll('.flow-edge')];
    const direction=canvas.dataset.flowDirection || 'LR';
    const document={direction,nodes:elements.map(element=>({id:element.dataset.nodeId})),
      edges:paths.map(path=>({sourceNodeID:path.dataset.flowSource,targetNodeID:path.dataset.flowTarget}))};
    const layoutSignature=JSON.stringify(document);
    if(canvas.dataset.flowLayout==='dagre' && (layoutSignature!==state.layoutSignature ||
        elements.some((element,index)=>element!==state.layoutElements?.[index]))) {
      const positions=layoutPositions(document);
      elements.forEach(element=>{
        const position=positions.get(element.dataset.nodeId);
        element.style.left=(position.x-(geometry.labelWidth-geometry.nodeSize)/2)+'px';
        element.style.top=position.y+'px';
      });
      state.layoutSignature=layoutSignature;state.layoutElements=elements;
    }
    const origin=content.getBoundingClientRect();
    const nodes=elements.map(element=>{
      const circle=element.querySelector(':scope > .flow-node-circle').getBoundingClientRect(),scale=circle.width/geometry.nodeSize;
      return measureRoutingNode(element.dataset.nodeId,{x:(circle.left-origin.left)/scale,y:(circle.top-origin.top)/scale},element);
    });
    if(!nodes.length) return;
    const scene={nodes,direction,edges:paths.map((path,index)=>({id:String(index),from:path.dataset.flowSource,to:path.dataset.flowTarget}))};
    const signature=JSON.stringify(scene);
    if(signature===state.signature) return;
    const computed=state.router.route(scene);
    paths.forEach((path,index)=>{path.setAttribute('d',smoothRoutePath(computed.get(String(index))));path.dataset.routeEngine='libavoid';});
    const outlines=[...nodes.map(nodeOutline),
      ...[...computed.values()].map(route=>nodeOutline({body:route.geometry.bbox()}))];
    const left=Math.min(...outlines.map(n=>n.left));
    const top=Math.min(...outlines.map(n=>n.top));
    const right=Math.max(...outlines.map(n=>n.right));
    const bottom=Math.max(...outlines.map(n=>n.bottom));
    const pad=geometry.padding;
    svg.setAttribute('width',right-left+pad*2);svg.setAttribute('height',bottom-top+pad*2);
    svg.setAttribute('viewBox',`${left-pad} ${top-pad} ${right-left+pad*2} ${bottom-top+pad*2}`);
    svg.style.left=(left-pad)+'px';svg.style.top=(top-pad)+'px';
    content.style.transform=`translate(${pad-left}px,${pad-top}px)`;
    canvas.style.width=(right-left+pad*2)+'px';canvas.style.height=(bottom-top+pad*2)+'px';
    canvas.dataset.flowRouting='ready';state.signature=signature;
    canvas.parentElement.querySelector(':scope > .flow-route-error')?.remove();
  } catch(error) {
    state.signature='';
    canvas.dataset.flowRouting='error';
    canvas.querySelectorAll(':scope > .flow-route-content > .flow-edges > .flow-edge').forEach(path=>path.setAttribute('d',''));
    let message=canvas.parentElement.querySelector(':scope > .flow-route-error');
    if(!message) {message=document.createElement('p');message.className='flow-route-error';canvas.after(message);}
    const text='连线暂时无法显示，请拉开重叠节点或重新打开流程。';
    // An unchanged error must not cause an endless MutationObserver retry loop.
    if(message.textContent!==text) message.textContent=text;
    console.error('Flow routing:',error);
  } finally {
    state.busy=false;
  }
}

export function refresh() {
  if(pending) return;
  pending=true;
  requestAnimationFrame(()=>{
    pending=false;
    for(const canvas of observed) if(!canvas.isConnected) {resizeObserver.unobserve(canvas);observed.delete(canvas);}
    document.querySelectorAll('.flow-canvas[data-flow-routing]').forEach(canvas=>{
      if(!observed.has(canvas)) {observed.add(canvas);resizeObserver.observe(canvas);}
      routeCanvas(canvas);
    });
  });
}

function observe() {
  const root=document.getElementById('content-container')||document.body;
  new MutationObserver(records=>{
    if(records.some(record=>record.type!=='attributes' || ['open','hidden','data-flow-direction'].includes(record.attributeName) ||
      record.target.matches?.('.flow-node,.flow-node-title,.flow-node-status'))) refresh();
  }).observe(root,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:['style','class','open','hidden','data-flow-direction']});
  root.addEventListener('toggle',refresh,true);
  resizeObserver.observe(root);
  document.fonts?.ready.then(refresh);
  refresh();
}
if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',observe,{once:true});else observe();

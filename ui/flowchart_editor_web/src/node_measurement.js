import geometry from '../../../core/md_plugins/flowchart_geometry.json';

const precise=value=>Math.round(value*1000)/1000;
const rect=value=>Object.fromEntries(Object.entries(value).map(([key,number])=>[key,precise(number)]));

export function measureRoutingNode(id,position,element) {
  const {x,y}=position;
  const body=rect({x,y,width:geometry.nodeSize,height:geometry.nodeSize});
  let label={x:x-(geometry.labelWidth-geometry.nodeSize)/2,y:y+geometry.nodeSize,
    width:geometry.labelWidth,height:geometry.labelExtra};
  if(element) {
    const circle=element.querySelector(':scope > .flow-node-circle').getBoundingClientRect();
    const texts=[...element.querySelectorAll(':scope > .flow-node-title,:scope > .flow-node-status')].map(e=>e.getBoundingClientRect());
    const scale=circle.width/geometry.nodeSize;
    if(scale && texts.length) {
      const left=Math.min(...texts.map(r=>r.left)),top=Math.min(...texts.map(r=>r.top));
      label={x:x+(left-circle.left)/scale,y:y+(top-circle.top)/scale,
        width:(Math.max(...texts.map(r=>r.right))-left)/scale,height:(Math.max(...texts.map(r=>r.bottom))-top)/scale};
    }
  }
  return {id,body,label:rect(label)};
}

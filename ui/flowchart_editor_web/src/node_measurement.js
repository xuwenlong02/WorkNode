import geometry from '../../../core/md_plugins/flowchart_geometry.json';

const precise=value=>Math.round(value*1000)/1000;
const rect=value=>Object.fromEntries(Object.entries(value).map(([key,number])=>[key,precise(number)]));

// FlowGram handles and libavoid connectors share the same two anchors.
export function taskPorts(direction,bottom=geometry.nodeSize+geometry.labelExtra) {
  const size = geometry.nodeSize, middle = size/2;
  const points = {left:{left:0,top:middle},right:{left:size,top:middle},
    top:{left:middle,top:0},bottom:{left:middle,top:bottom}};
  const [input,output] = ['TD','TB'].includes(direction) ? ['top','bottom']
    : direction==='BT' ? ['bottom','top'] : direction==='RL' ? ['right','left'] : ['left','right'];
  return [{type:'input',location:input,locationConfig:points[input]},
    {type:'output',location:output,locationConfig:points[output]}];
}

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

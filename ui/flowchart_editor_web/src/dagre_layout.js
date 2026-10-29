// One layout adapter for the editor, catalogue and Markdown/loop previews.
// Dagre owns ranking, long-edge dummy nodes, crossing reduction and balancing.
import dagre from '@dagrejs/dagre';
import geometry from '../../../core/md_plugins/flowchart_geometry.json' with {type:'json'};
import { verticalRankGap } from './branch_geometry.js';

export function layoutPositions(document, direction=document.direction || 'LR') {
  const vertical = ['TD','TB','BT'].includes(direction);
  const graph = new dagre.graphlib.Graph();
  graph.setGraph({rankdir:direction==='TD'?'TB':direction,ranker:'network-simplex',
    ranksep:vertical ? verticalRankGap(document.edges) : geometry.columnGap,
    nodesep:vertical ? geometry.columnGap : geometry.rowSpacing-geometry.nodeSize-geometry.labelExtra,
    edgesep:geometry.branchGap,marginx:geometry.padding,marginy:geometry.padding});
  for (const node of document.nodes) graph.setNode(node.id,{width:geometry.labelWidth,height:geometry.nodeSize+geometry.labelExtra});
  for (const edge of document.edges) graph.setEdge(edge.sourceNodeID,edge.targetNodeID,{});
  // Leaving align unset selects Dagre's balanced combination of all four
  // alignments, rather than pinning every rank to a single corner.
  dagre.layout(graph);
  return new Map(document.nodes.map(node=>{
    const position = graph.node(node.id);
    return [node.id,{x:position.x-geometry.nodeSize/2,y:position.y-(geometry.nodeSize+geometry.labelExtra)/2}];
  }));
}

export function arrangeDocument(document) {
  if (!document.autoLayout) return document;
  const positions=layoutPositions(document);
  const {autoLayout,...rest}=document;
  return {...rest,nodes:document.nodes.map(node=>({...node,meta:{...node.meta,position:positions.get(node.id)}}))};
}

import geometry from '../../../core/md_plugins/flowchart_geometry.json' with {type:'json'};

export function verticalRankGap(edges) {
  const counts = new Map();
  let degree = 1;
  for (const edge of edges) for (const key of ['out:'+edge.sourceNodeID,'in:'+edge.targetNodeID]) {
    const count = (counts.get(key) || 0)+1;
    counts.set(key,count);
    degree = Math.max(degree,count);
  }
  // Labels consume the bottom of a node. Wide forks need additional space
  // below them so diagonal dependencies don't collapse into a horizontal band.
  return geometry.verticalGap+Math.min(geometry.nodeSize*2,(degree-1)*geometry.branchGap);
}

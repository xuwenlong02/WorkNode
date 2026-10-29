import assert from 'node:assert/strict';
import test from 'node:test';
import { arrangeDocument, layoutPositions } from '../ui/flowchart_editor_web/src/dagre_layout.js';

const graph=(names,pairs,direction='LR')=>({direction,nodes:names.map(id=>({id})),
  edges:pairs.map(([sourceNodeID,targetNodeID])=>({sourceNodeID,targetNodeID}))});

test('forks and joins are centered between equally spaced parallel branches',()=>{
  for(const direction of ['LR','RL','TD','TB','BT']) {
    const document=graph(['start','upper','lower','end'],[['start','upper'],['start','lower'],['upper','end'],['lower','end']],direction);
    const positions=layoutPositions(document),cross=['LR','RL'].includes(direction)?'y':'x';
    const center=(positions.get('upper')[cross]+positions.get('lower')[cross])/2;
    assert.equal(positions.get('start')[cross],center,direction);
    assert.equal(positions.get('end')[cross],center,direction);
    assert.deepEqual(layoutPositions(document),positions,'layout must be deterministic');
  }
});

test('a direct branch reserves space alongside a longer branch instead of flattening every node',()=>{
  for(const direction of ['LR','RL','TD','TB','BT']) {
    const document=graph(['submit','check','publish','test','out'],
      [['submit','check'],['check','publish'],['publish','test'],['test','out'],['check','out']],direction);
    const positions=layoutPositions(document),vertical=['TD','TB','BT'].includes(direction);
    const [rank,cross]=vertical?['y','x']:['x','y'],sign=['RL','BT'].includes(direction)?-1:1;
    assert.equal(positions.get('submit')[cross],positions.get('check')[cross]);
    assert.equal(positions.get('check')[cross],positions.get('out')[cross]);
    assert.equal(positions.get('publish')[cross],positions.get('test')[cross]);
    assert(Math.abs(positions.get('publish')[cross]-positions.get('check')[cross])>=30,direction);
    for(const edge of document.edges) assert(sign*(positions.get(edge.targetNodeID)[rank]-positions.get(edge.sourceNodeID)[rank])>0);
  }
});

test('initial source layout runs once and preserves later manual positions',()=>{
  const document={...graph(['A','B'],[['A','B']]),autoLayout:true};
  const arranged=arrangeDocument(document);
  assert.equal(arranged.autoLayout,undefined);
  assert.equal(document.nodes[0].meta,undefined,'input source must stay untouched');
  arranged.nodes[0].meta.position={x:500,y:-30};
  assert.equal(arrangeDocument(arranged),arranged);
  assert.deepEqual(arranged.nodes[0].meta.position,{x:500,y:-30});
});

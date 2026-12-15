import { FreeOperationType, HistoryService, TransformData } from '@flowgram.ai/free-layout-editor';
import { layoutPositions } from './dagre_layout';

function layoutValue(ctx, direction, feedback) {
  const nodes = ctx.document.getAllNodes();
  const document = ctx.document.toJSON();
  if (feedback) document.edges = document.edges.filter(edge => edge.data?.style !== '-.->');
  const positions = layoutPositions(document,direction);
  const oldValue = nodes.map(node=>{
    const {x,y} = node.getData(TransformData).position;
    return {x,y};
  });
  const value = nodes.map(node=>positions.get(node.id));
  return {ids:nodes.map(node=>node.id),oldValue,value};
}

export function autoLayoutCanvas(ctx, direction, feedback=false) {
  ctx.get(HistoryService).pushOperation({type:FreeOperationType.dragNodes,value:layoutValue(ctx,direction,feedback)});
}

export function changeCanvasDirection(ctx, oldDirection, direction, applyDirection, feedback=false) {
  const history=ctx.get(HistoryService),type='worknode-change-direction';
  if(!history.operationRegistry.getOperationMeta(type)) {
    const positions=history.operationRegistry.getOperationMeta(FreeOperationType.dragNodes);
    // Direction and positions form one undoable edit. Reuse FlowGram's node
    // transform operation rather than maintaining a second history stack.
    history.operationRegistry.registerOperationMeta({
      type,
      inverse:op=>({type,value:{...op.value,direction:op.value.oldDirection,oldDirection:op.value.direction,
        value:op.value.oldValue,oldValue:op.value.value}}),
      apply:(op,source)=>{
        applyDirection(op.value.direction);
        return positions.apply({type:FreeOperationType.dragNodes,value:op.value},source);
      },
      getLabel:()=> '切换布局方向',
    });
  }
  history.pushOperation({type,value:{...layoutValue(ctx,direction,feedback),oldDirection,direction}});
}

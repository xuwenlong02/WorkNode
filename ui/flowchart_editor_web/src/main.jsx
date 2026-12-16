import React, { useContext, useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  EditorRenderer, FreeLayoutEditorProvider,
  useClientContext, HistoryService, LineType,
} from '@flowgram.ai/free-layout-editor';
import { createFreeLinesPlugin } from '@flowgram.ai/free-lines-plugin';
import { createFreeSnapPlugin } from '@flowgram.ai/free-snap-plugin';
import '@flowgram.ai/free-layout-editor/index.css';
import './style.css';

import { ViewContext } from './view_context';
import { geometry, TaskNode, taskRegistry, refreshLineGeometry, fitCanvas, nextNodePosition } from './canvas_presentation';
import { autoLayoutCanvas, changeCanvasDirection } from './auto_layout';
import { arrangeDocument } from './dagre_layout';
import { nodeKinds, writeNode, updateBindings } from './node_execution';
import { TaskInspector } from './task_inspector';
import { AvoidLineContribution, AvoidArrow, obstacleLineType, disposeCanvasRouting, RoutingNotice } from './canvas_routing';

let bridge, activeSnapshot = () => null, activeFit = () => {}, version = 0;
const root = createRoot(document.getElementById('root'));

async function arrangeCanvas(ctx, direction, feedback) {
  autoLayoutCanvas(ctx,direction,feedback);
  // Let React update ports and labels before measuring the new orientation.
  await new Promise(requestAnimationFrame);
  refreshLineGeometry(ctx,direction);
  await fitCanvas(ctx);
}

function EditorTools() {
  const ctx = useClientContext(), view = useContext(ViewContext);
  useEffect(()=>()=>disposeCanvasRouting(ctx),[ctx]);
  useEffect(()=>{
    const frame = requestAnimationFrame(()=>refreshLineGeometry(ctx,view.graph.direction));
    return ()=>cancelAnimationFrame(frame);
  },[ctx,view.graph]);
  const [from, setFrom] = useState(''), [to, setTo] = useState('');
  const [editingEdge, setEditingEdge] = useState(null);
  const [feedback, setFeedback] = useState(false);
  const policy = view.context === 'project-policy';
  const [connectionError, setConnectionError] = useState('');
  const selected = ctx.document.getNode(view.selected);
  const data = view.graph.nodes.find(n => n.id === view.selected)?.data;
  const editing = !view.readonly;
  const change = (key, value) => {
    updateBindings(view.graph,view.selected,key,value,(id,body)=>ctx.document.getNode(id)?.updateExtInfo({body}));
    selected?.updateExtInfo({ [key]:value });
    view.changed(ctx);
  };
  const add = (kind, drop) => {
    const template = nodeKinds[kind];
    const id = 'new-' + crypto.randomUUID();
    let i = 1;
    while (view.graph.nodes.some(n => n.data.name === template.name + i)) i++;
    const position = drop || nextNodePosition(view.graph);
    ctx.document.createWorkflowNode({id, type:'task', meta:{position},
      data:{name:template.name + i, body:writeNode({...template,kind,terminal:'powershell',resources:[]}), source_id:'', status:'pending'}});
    view.select(id); view.changed(ctx);
    if(!drop) requestAnimationFrame(()=>fitCanvas(ctx));
  };
  const dragType = 'application/x-worknode-node';
  const acceptDrop = e => {
    if(editing && e.dataTransfer.types.includes(dragType)) {
      e.preventDefault();
      e.dataTransfer.dropEffect='copy';
    }
  };
  const dropNode = e => {
    const kind=e.dataTransfer.getData(dragType);
    if(!editing || !Object.hasOwn(nodeKinds,kind)) return;
    e.preventDefault();
    const {x,y}=ctx.playground.config.getPosFromMouseEvent(e.nativeEvent);
    // FlowGram anchors new nodes at their top centre.
    add(kind,{x,y:y-geometry.nodeSize/2});
  };
  const connect = () => {
    setConnectionError('');
    const a = ctx.document.getNode(from), b = ctx.document.getNode(to);
    if (!a || !b || a === b) return;
    const editingIndex = editingEdge ? view.graph.edges.findIndex(e=>e.sourceNodeID===editingEdge.from && e.targetNodeID===editingEdge.to) : -1;
    if (editingEdge && editingIndex < 0) {setEditingEdge(null);setConnectionError('原连线已变化，请重新选择。');return;}
    const edges = view.graph.edges.filter((_,i) => i !== editingIndex);
    const dependencies = policy ? edges.filter(e => e.data?.style !== '-.->') : edges;
    const seen = new Set();
    const visit = id => {if(id === from) return true;if(seen.has(id)) return false;seen.add(id);return dependencies.filter(e => e.sourceNodeID === id).some(e => visit(e.targetNodeID));};
    if (!(policy && feedback) && visit(to)) {setConnectionError('这条连线会形成循环依赖。');return;}
    if (edges.some(e => e.sourceNodeID === from && e.targetNodeID === to)) {setConnectionError('这条连线已经存在。');return;}
    if (editingEdge !== null || (policy && feedback)) {
      const original = view.graph.edges[editingIndex];
      const data = policy ? {...original?.data,style:feedback?'-.->':'-->'} : original?.data;
      edges.push({sourceNodeID:from,targetNodeID:to,data});
      ctx.operation.fromJSON({...ctx.document.toJSON(),edges});
      setEditingEdge(null);
      setFeedback(false);
    } else ctx.document.linesManager.createLine({from,to});
    view.changed(ctx);
  };
  const removeEdge = edge => {
    const line = ctx.document.linesManager.getAllLines().find(l => l.from?.id === edge.sourceNodeID && l.to?.id === edge.targetNodeID);
    line?.dispose(); view.changed(ctx);
  };
  if (view.context === 'catalogue') return <div className="workspace catalogue-preview">
    <div className="canvas" aria-label="工作流预览"><EditorRenderer /><RoutingNotice ctx={ctx} /></div>
    <button className="preview-fit" title="缩放以显示全部节点" onClick={() => fitCanvas(ctx)}>适应画布</button>
  </div>;
  return <>
    <div className="tools">
      {editing && <><div className="node-palette" aria-label="拖动节点到画布">
        {Object.entries(nodeKinds).map(([kind,item])=><button key={kind} className={'kind-'+kind}
          draggable title="拖入画布或点击添加" onClick={()=>add(kind)}
          onDragStart={e=>{e.dataTransfer.setData(dragType,kind); e.dataTransfer.effectAllowed='copy';}}>+ {item.label} 节点</button>)}
      </div><button disabled={!selected} onClick={() => {ctx.operation.deleteNode(selected); view.select(''); view.changed(ctx);}}>删除节点</button>
      <button onClick={async () => {await ctx.get(HistoryService).undo();view.changed(ctx);}}>撤销</button>
      <button onClick={async () => {await ctx.get(HistoryService).redo();view.changed(ctx);}}>重做</button></>}
      <button onClick={() => fitCanvas(ctx)}>适应画布</button>
      <button onClick={async () => {await arrangeCanvas(ctx,view.graph.direction,policy);view.changed(ctx);}}>自动布局</button>
      <span className="hint">{policy ? '实线：常规顺序 · 虚线：条件返工' : `依赖决定顺序 · ${view.context === 'loop' ? '同一元素内串行执行' : '串行执行'}`}</span>
    </div>
    <div className="workspace">
      <div className="canvas" aria-label="流程画布" onDragOver={acceptDrop} onDrop={dropNode}><EditorRenderer /><RoutingNotice ctx={ctx} /></div>
      <TaskInspector key={view.selected} data={data} readonly={view.readonly} context={view.context} change={change}>
        {policy && editing && view.editSpec && data && <button onClick={()=>view.editSpec(data.name)}>编辑项目规格</button>}
        {editing && <details className="connection-disclosure"><summary>依赖连线 ({view.graph.edges.length})</summary>
          <div className="connection-form"><strong>连接依赖</strong><label>前置节点<select aria-label="前置节点" value={from} onChange={e => setFrom(e.target.value)}><option value="">请选择</option>{view.graph.nodes.map(n=><option key={n.id} value={n.id}>{n.data.name}</option>)}</select></label>
          <label>后续节点<select aria-label="后续节点" value={to} onChange={e => setTo(e.target.value)}><option value="">请选择</option>{view.graph.nodes.map(n=><option key={n.id} value={n.id}>{n.data.name}</option>)}</select></label>
          {policy && <label>连线类型<select aria-label="连线类型" value={feedback?'feedback':'forward'} onChange={e=>setFeedback(e.target.value==='feedback')}>
            <option value="forward">常规顺序（实线）</option><option value="feedback">返工路径（虚线）</option>
          </select></label>}
          <button disabled={!from || !to || from === to} onClick={connect}>{editingEdge === null ? '添加连线' : '应用连线调整'}</button>
          {editingEdge !== null && <button onClick={() => {setEditingEdge(null);setFeedback(false);}}>取消调整</button>}
          <p className="hint">{policy ? '拖动节点端口可添加实线。' : '也可拖动节点端口连线。'}</p>
          {connectionError && <p role="alert">{connectionError}</p>}</div>
          <div className="edge-list">{view.graph.edges.map((edge,i) => <div key={i}><span>{view.graph.nodes.find(n=>n.id===edge.sourceNodeID)?.data.name} {policy && edge.data?.style==='-.->' ? '⇢' : '→'} {view.graph.nodes.find(n=>n.id===edge.targetNodeID)?.data.name}</span><button aria-label={'调整连线 ' + (i+1)} onClick={() => {setEditingEdge({from:edge.sourceNodeID,to:edge.targetNodeID});setFeedback(edge.data?.style==='-.->');setConnectionError('');setFrom(edge.sourceNodeID);setTo(edge.targetNodeID);}}>调整</button><button aria-label={'删除连线 ' + (i+1)} onClick={() => {removeEdge(edge);setEditingEdge(null);setFeedback(false);}}>删除</button></div>)}</div>
        </details>}
      </TaskInspector>
    </div>
  </>;
}

function App({ document:initial, readonly=false, context='run' }) {
  const editor = useRef(null), timer = useRef(null), metadata = useRef({name:initial.name,direction:initial.direction});
  const [graph, setGraph] = useState(initial), [selected, select] = useState(initial.nodes[0]?.id || '');
  const [name, setName] = useState(initial.name), [direction,setDirection] = useState(initial.direction);
  const snapshot = ctx => ({projectRevision:initial.projectRevision,...metadata.current,...(ctx || editor.current)?.document.toJSON()});
  const changed = ctx => {
    const doc = snapshot(ctx); setGraph(doc);
    clearTimeout(timer.current);
    if(context==='project-policy') bridge?.onChanged(JSON.stringify(doc));
    else timer.current = setTimeout(() => bridge?.onChanged(JSON.stringify(doc)),180);
  };
  const changeDirection = value => {
    if(value===metadata.current.direction) return;
    changeCanvasDirection(editor.current,metadata.current.direction,value,direction=>{
      metadata.current.direction=direction;
      setDirection(direction);
      requestAnimationFrame(()=>{
        const ctx=editor.current;
        if(!ctx || ctx.document.disposed) return;
        refreshLineGeometry(ctx,metadata.current.direction);
        fitCanvas(ctx);
      });
    }, context === 'project-policy');
    changed();
  };
  const props = useMemo(() => ({
    initialData:initial, readonly, background:true, nodeEngine:{enable:false},
    history:{enable:!readonly, enableChangeNode:true},
    nodeRegistries:[taskRegistry(initial.direction)],
    materials:{renderDefaultNode:TaskNode,components:{'arrow-renderer':AvoidArrow}},
    lineColor:{default:'var(--muted)',hovered:'var(--accent)',selected:'var(--accent)'},
    isHideArrowLine:()=>false,
    setLineRenderType:(_ctx,line)=>line.isDrawing?LineType.BEZIER:obstacleLineType,
    setLineClassName:(_ctx,line)=>context === 'project-policy' && line.toJSON().data?.style === '-.->' ? 'project-feedback-edge' : '',
    canAddLine:(_ctx,a,b) => a.node !== b.node && !a.node.lines.allInputNodes.includes(b.node),
    onContentChange:ctx => changed(ctx),
    onAllLayersRendered:ctx => {requestAnimationFrame(() => {refreshLineGeometry(ctx,metadata.current.direction);fitCanvas(ctx);}); setGraph(snapshot(ctx));},
    plugins:() => [createFreeLinesPlugin({defaultLineType:obstacleLineType,contributions:[AvoidLineContribution]}),createFreeSnapPlugin({})],
  }),[]);
  useEffect(() => {
    activeSnapshot = () => snapshot();
    activeFit = () => {if(editor.current){refreshLineGeometry(editor.current,metadata.current.direction);fitCanvas(editor.current);}};
    const runtime = event => setGraph(event.detail);
    window.addEventListener('worknode-runtime',runtime);
    const initialFit = setTimeout(() => activeFit(),100);
    return () => {clearTimeout(initialFit);clearTimeout(timer.current);window.removeEventListener('worknode-runtime',runtime);};
  },[]);
  const contextHint = readonly
    ? (context === 'run' ? '运行视图 · 进度属于当前引用' : '定义预览 · 编辑时可拖动节点和调整接线')
    : (context === 'project-policy' ? '拖入节点开始设计 · 保存后可在笔记中引用' :
        context === 'loop' ? '保存后应用到当前循环的执行区' : '编辑后保存到流程定义');
  return <ViewContext.Provider value={{graph,selected,select,changed,readonly,context,
    editSpec:initial.projectRevision && bridge ? name=>bridge.editSpec(name) : null}}>
    {context !== 'catalogue' && <header><label>{context === 'loop' ? '每项流程名称' : '流程名称'}<input aria-label="流程名称" value={name} readOnly={readonly} onChange={e => {setName(e.target.value);metadata.current.name=e.target.value;changed();}} /></label>
      <label>布局方向<select aria-label="布局方向" value={direction} disabled={readonly} onChange={e => changeDirection(e.target.value)}>{['TD','TB','LR','RL','BT'].map(d=><option key={d}>{d}</option>)}</select></label>
      <span className="hint">{contextHint}</span></header>}
    {name !== initial.name && !readonly && context !== 'loop' && context !== 'project-policy' && <p className="rename-notice">流程改名后，已有 flowref 引用需要同步更新；原有运行记录保留。</p>}
    <FreeLayoutEditorProvider ref={editor} {...props}><EditorTools /></FreeLayoutEditorProvider>
  </ViewContext.Provider>;
}

window.worknodeFlowchart = {
  load(document, readonly=false, palette={}, context='run') {
    Object.entries(palette).forEach(([key,value]) => documentElement().style.setProperty('--'+key,value));
    root.render(<App key={++version} document={arrangeDocument(document)} readonly={readonly} context={context} />);
  },
  snapshot:() => activeSnapshot(),
  fit:() => activeFit(),
  theme(palette) {Object.entries(palette).forEach(([key,value]) => documentElement().style.setProperty('--'+key,value));},
  runtime(document) {
    // Refresh the read-only display without remounting; preserve selection and viewport.
    window.dispatchEvent(new CustomEvent('worknode-runtime',{detail:document}));
  },
};
function documentElement() { return document.documentElement; }
if (window.qt && window.QWebChannel) new window.QWebChannel(window.qt.webChannelTransport, channel => {bridge=channel.objects.flowchartBridge;bridge.ready();});
window.addEventListener('error',event => bridge?.onError(String(event.message)));
window.addEventListener('unhandledrejection',event => bridge?.onError(String(event.reason)));

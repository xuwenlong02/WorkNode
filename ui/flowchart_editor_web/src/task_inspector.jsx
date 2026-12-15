import React, { useEffect, useRef, useState } from 'react';
import { statusLabels } from './view_context';
import { readResources, writeResources } from './node_resources';
import { ResourceEditor } from './resource_editor';

function FullContentEditor({data, readonly, change, close}) {
  const dialog = useRef(null);
  useEffect(()=>{
    dialog.current.showModal();
    dialog.current.querySelector('textarea').focus();
    return ()=>dialog.current?.close();
  },[]);
  return <dialog className="task-content-dialog" ref={dialog} onCancel={close} aria-label="完整任务内容">
    <div className="content-editor-heading"><strong>{data.name} · 任务内容</strong><button onClick={close}>完成</button></div>
    <textarea aria-label="完整任务内容" value={data.body} readOnly={readonly} onChange={e=>change('body',e.target.value)} />
    <p className="hint">内容同步保留在当前流程草稿，关闭后可继续编排。</p>
  </dialog>;
}

export function TaskInspector({data, readonly, context, change, children}) {
  const [expanded, setExpanded] = useState(false);
  const parsed=readResources(data?.body || '');
  const editBody=(key,value)=>change(key,key==='body' && !parsed.error ? writeResources(value,parsed.resources) : value);
  return <aside className="details" aria-label="节点详情">
    {data ? <>
      <label>节点名称<input aria-label="节点名称" value={data.name} readOnly={readonly} onChange={e=>change('name',e.target.value)} /></label>
      <div className="task-content-field">
        <div className="content-editor-heading"><label htmlFor="task-node-content">任务内容</label><button type="button" onClick={()=>setExpanded(true)}>{readonly ? '展开查看' : '展开编辑'}</button></div>
        <textarea id="task-node-content" aria-label="任务内容" value={parsed.body} readOnly={readonly} onChange={e=>editBody('body',e.target.value)} />
        <span className="hint">{Array.from(parsed.body).length} 字</span>
      </div>
      {parsed.error && <p className="notice">{parsed.error}</p>}
      {!parsed.error && (context==='loop' || parsed.resources.length>0) && <ResourceEditor resources={parsed.resources}
        readonly={readonly || context!=='loop'} change={resources=>change('body',writeResources(parsed.body,resources))} />}
      {!readonly && data.source_id && data.name !== data.source_id && <p className="notice">该节点已改名；原运行记录按旧名称保留，调用处进度需要核对。</p>}
      {readonly && context === 'run' && <><p className="status">{data.runtime_error ? '执行失败' : statusLabels[data.status] || '未开始'}</p>
        <label>本次节点结果<pre>{data.runtime_error || data.conclusion || '暂无节点结论。详细分析与文件差异可在原流程卡片查看。'}</pre></label></>}
      {expanded && <FullContentEditor data={{...data,body:parsed.body}} readonly={readonly} change={editBody} close={()=>setExpanded(false)} />}
    </> : <p className="hint">点击节点查看详情；拖动节点调整布局。</p>}
    {children}
  </aside>;
}

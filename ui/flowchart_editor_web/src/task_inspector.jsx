import React, { useEffect, useRef, useState } from 'react';
import { statusLabels } from './view_context';
import { readNode, writeNode, nodeKinds, terminals } from './node_execution';
import { ParameterEditor, ReportHelp, RunDetails } from './parameter_editor';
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

function Options({label, values, value, disabled, onChange}) {
  return <div className="node-options" role="group" aria-label={label}>
    {Object.entries(values).map(([key,item])=><button key={key} type="button" disabled={disabled}
      aria-pressed={key===value} onClick={()=>onChange(key)}>{item.label || item}</button>)}
  </div>;
}

export function TaskInspector({data, readonly, context, change, children}) {
  const textarea=useRef(null);
  const [expanded, setExpanded] = useState(false);
  const parsed=readNode(data?.body || '');
  const editBody=(key,value)=>change('body',parsed.error ? value : writeNode({...parsed,[key]:value}));
  const script=parsed.kind==='script';
  const running=readonly && context==='run';
  return <aside className={"details" + (context==="project-policy" ? " project-inspector" : "")} aria-label="节点详情">
    {data ? <>
      <label>节点名称<input aria-label="节点名称" value={data.name} readOnly={readonly} onChange={e=>change('name',e.target.value)} /></label>
      {!parsed.error && <Options label="节点类型" values={nodeKinds} value={parsed.kind}
        disabled={readonly} onChange={kind=>editBody('kind',kind)} />}
      {!parsed.error && script && <Options label="脚本终端" values={terminals} value={parsed.terminal}
        disabled={readonly} onChange={terminal=>editBody('terminal',terminal)} />}
      <div className="task-content-field">
        <div className="content-editor-heading"><label htmlFor="task-node-content">{script ? '脚本命令' : parsed.kind==='user' ? '手动操作说明' : '任务内容'}</label><button type="button" onClick={()=>setExpanded(true)}>{readonly ? '展开查看' : '展开编辑'}</button></div>
        <textarea ref={textarea} id="task-node-content" aria-label="任务内容" className={script ? "script-body" : ""} placeholder={script ? "直接输入命令，可使用多行脚本" : ""} value={parsed.body} readOnly={readonly} onChange={e=>editBody('body',e.target.value)} />
        <span className="hint">{Array.from(parsed.body).length} 字{parsed.kind==='user' ? ' · 等待用户确认后继续' : script ? ' · 按退出码判断执行结果' : ''}</span>
      </div>
      {parsed.error && <p className="notice">{parsed.error}</p>}
      {running && <>
        <p className="status">{data.runtime_error ? '执行失败' : statusLabels[data.status] || '未开始'}</p>
        {data.runtime_error && <pre role="alert">{data.runtime_error}</pre>}
        <RunDetails task={parsed} data={data}/>
      </>}
      {!parsed.error && !running && <>
        <ParameterEditor task={parsed} readonly={readonly} change={editBody} textarea={textarea}/>
        {!readonly && <ReportHelp task={parsed}/>}
      </>}
      {!parsed.error && (!readonly || parsed.resources.length>0) && <ResourceEditor resources={parsed.resources}
        readonly={readonly} change={resources=>editBody('resources',resources)} />}
      {!readonly && data.source_id && data.name !== data.source_id && <p className="notice">该节点已改名；原运行记录按旧名称保留，调用处进度需要核对。</p>}
      {expanded && <FullContentEditor data={{...data,body:parsed.body}} readonly={readonly} change={editBody} close={()=>setExpanded(false)} />}
    </> : <p className="hint">点击节点查看详情；拖动节点调整布局。</p>}
    {children}
  </aside>;
}

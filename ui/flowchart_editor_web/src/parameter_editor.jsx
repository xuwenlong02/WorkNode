import React, { useContext, useState } from 'react';
import { ViewContext } from './view_context';
import { readNode } from './node_execution';

function upstreamOutputs(graph, selected, policy) {
  const parents=new Map();
  for(const edge of graph.edges) {
    if(policy && edge.data?.style==='-.->') continue;
    if(!parents.has(edge.targetNodeID)) parents.set(edge.targetNodeID,[]);
    parents.get(edge.targetNodeID).push(edge.sourceNodeID);
  }
  const names=new Map(graph.nodes.map(n=>[n.id,n.data]));
  const visited=new Set([selected]), choices=[];
  for(const id of visited) for(const parent of parents.get(id) || []) {
    if(visited.has(parent) || !names.has(parent)) continue;
    visited.add(parent);
    const data=names.get(parent);
    for(const output of readNode(data.body).outputs || []) {
      if(output) choices.push({source:data.name,output});
    }
  }
  return choices;
}

const shellName=/^[A-Za-z_][A-Za-z0-9_]*$/;
const parameterName=/^[_\p{ID_Start}][_\p{ID_Continue}]*$/u;

function variable(task,name) {
  if(task.kind!=='script') return '{{input.'+name+'}}';
  return (task.terminal==='powershell' ? '$env:WN_' : '$WN_')+name;
}

function nextName(names, base) {
  const used=new Set(names.map(n=>n.toLowerCase()));
  let name=base, i=1;
  while(used.has(name.toLowerCase())) name=base+(++i);
  return name;
}

function OutputHelp({task}) {
  if(task.kind==='user') return '用户确认时逐项填写，后续节点可按名称引用。';
  if(task.kind==='ai') return 'AI 按名称返回可供后续节点引用的值。';
  return '脚本最后一行返回 JSON，按参数名取值。';
}

export function ParameterEditor({task,change,readonly,textarea}) {
  const {graph,selected,context}=useContext(ViewContext);
  const [picker,setPicker]=useState(-1);
  const {inputs,outputs}=task;
  if(readonly && !inputs.length && !outputs.length) return null;
  const choices=inputs.length ? upstreamOutputs(graph,selected,context==='project-policy') : [];
  const edit=(i,input)=>change('inputs',inputs.map((v,j)=>j===i ? input : v));
  const insert=name=>{
    const field=textarea.current, token=variable(task,name);
    const offset=field.selectionStart;
    change('body',task.body.slice(0,offset)+token+task.body.slice(field.selectionEnd));
    requestAnimationFrame(()=>{
      field.focus();
      field.setSelectionRange(offset+token.length,offset+token.length);
    });
  };
  const names=inputs.map(item=>item.name);
  const valid=group=>group.every(n=>parameterName.test(n)) &&
    new Set(group.map(n=>n.toLowerCase())).size===group.length;
  return <section className="parameters" aria-label="节点参数">
    <div className="content-editor-heading"><strong>输入参数</strong>
      {!readonly && <button onClick={()=>change('inputs',[...inputs,{name:nextName(names,'input'),value:''}])}>＋ 添加输入</button>}
    </div>
    {!inputs.length && <p className="hint">填写固定值，或引用上游节点的输出。</p>}
    {inputs.map((item,i)=>{
      const bound='source' in item;
      const broken=bound && !choices.some(c=>c.source===item.source && c.output===item.output);
      const bind=choice=>{
        const suggest=/^input\d*$/.test(item.name) && !bound && choice.output &&
          (task.kind!=='script' || shellName.test(choice.output)) && !task.body.includes(variable(task,item.name));
        const name=suggest ? nextName(names.filter((_,j)=>i!==j),choice.output) : item.name;
        edit(i,{name,...choice});
        setPicker(-1);
      };
      return <div className="parameter-box" key={i}>
        <div className="parameter-row">
          <input aria-label={'输入参数 '+(i+1)+' 名称'} value={item.name} placeholder="参数名" readOnly={readonly}
            onChange={e=>edit(i,{...item,name:e.target.value})}/>
          {!readonly && <><button disabled={!item.name} title={variable(task,item.name)} onClick={()=>insert(item.name)}>插入</button>
          <button aria-label={'移除输入 '+(i+1)} onClick={()=>{setPicker(-1);change('inputs',inputs.filter((_,j)=>j!==i));}}>×</button></>}
        </div>
        <div className="parameter-row">
          {!bound && <input aria-label={'输入参数 '+(i+1)+' 固定值'} value={item.value} readOnly={readonly}
            placeholder="固定值" onChange={e=>edit(i,{...item,value:e.target.value})}/>}
          <button className={bound ? 'binding' : ''} disabled={readonly} aria-expanded={picker===i}
            onClick={()=>setPicker(picker===i ? -1 : i)}>{bound ? item.source+' · '+item.output : '引用上游'} ▾</button>
        </div>
        {broken && <p role="alert">引用已失效，请检查上游输出和连线。</p>}
        {picker===i && <div className="binding-picker">
          {bound && <button onClick={()=>bind({value:''})}>改用固定值</button>}
          {choices.map((c,j)=><button key={j} onClick={()=>bind(c)}>{c.source} · {c.output}</button>)}
          {!choices.length && <p className="hint">先给前置节点添加输出，再从该节点连线到这里。</p>}
        </div>}
        <code>{variable(task,item.name)}</code>
      </div>;
    })}
    <div className="content-editor-heading"><strong>输出参数</strong>
      {!readonly && <button onClick={()=>change('outputs',[...outputs,nextName(outputs,'result')])}>＋ 添加输出</button>}
    </div>
    {outputs.map((name,i)=><div className="parameter-row" key={i}>
      <input aria-label={'输出参数 '+(i+1)+' 名称'} value={name} readOnly={readonly} placeholder="参数名"
        onChange={e=>change('outputs',outputs.map((v,j)=>i===j ? e.target.value : v))}/>
      {!readonly && <button aria-label={'移除输出 '+(i+1)} onClick={()=>change('outputs',outputs.filter((_,j)=>j!==i))}>×</button>}
    </div>)}
    <p className="hint">{outputs.length ? <OutputHelp task={task}/> : '按名称提供给后续节点引用。只写报告时可留空。'}</p>
    {(!valid(names) || !valid(outputs)) && <p role="alert">名称可用中文、字母、数字和下划线，不能以数字开头或重名。</p>}
    {task.kind==='script' && names.some(n=>!shellName.test(n)) && <p role="alert">脚本输入名请用英文字母、数字和下划线，上游输出名可以用中文。</p>}
  </section>;
}

function ValueList({label,fields,values}) {
  return <section className="runtime-values">
    <strong>{label}</strong>
    {!fields.length && <span className="hint">未配置</span>}
    {fields.map(item=>{
      const hasValue=Object.hasOwn(values,item.name);
      const value=values[item.name];
      return <div key={item.name}>
        <div className="parameter-key">{item.name}
          {item.source && <span className="hint"> ← {item.source} · {item.output}</span>}
        </div>
        {hasValue ? <pre>{typeof value==='string' && value ? value : JSON.stringify(value,null,2)}</pre> :
          <span className="hint">暂无参数值</span>}
      </div>;
    })}
  </section>;
}

export function RunDetails({task,data}) {
  return <>
    <ValueList label="输入参数" fields={task.inputs || []} values={data.inputs || {}}/>
    <ValueList label="输出参数" fields={(task.outputs || []).map(name=>({name}))} values={data.outputs || {}}/>
    <section className="node-report"><strong>结论报告</strong>
      {data.conclusion ? <pre>{data.conclusion}</pre> : <span className="hint">暂无结论报告</span>}
    </section>
  </>;
}

export function ReportHelp({task}) {
  const fields=Object.fromEntries(task.outputs.map(name=>[name,'…']));
  const sample=task.outputs.length ? {outputs:fields,report:'核对完成'} : {report:'核对完成'};
  return <section className="node-report">
    <strong>结论报告</strong>
    <p className="hint">{task.kind==='ai' ? 'AI 的答复正文单独保存为报告，供查看和复核。' :
      task.kind==='user' ? '确认时可另填报告，记录操作经过和判断依据。' :
      '可在最后一行 JSON 中用 report 附上报告。'}</p>
    {task.kind==='script' && <code>{JSON.stringify(sample)}</code>}
    <p className="hint">报告仅供查看，后续节点只能引用输出参数。</p>
  </section>;
}

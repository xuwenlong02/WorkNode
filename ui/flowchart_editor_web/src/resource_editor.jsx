import React from 'react';

const weekdays=['一','二','三','四','五','六','日'];

export function ResourceEditor({resources, change, readonly=false}) {
  const update=(index,key,value)=>change(resources.map((item,i)=>i===index ? {...item,[key]:value} : item));
  const number=(item,index,key,title,defaultValue=0,min=0)=>
    <label>{title}<input type="number" min={min} step="1" value={item[key] ?? defaultValue}
      disabled={readonly} onChange={event=>update(index,key,Number(event.target.value))} /></label>;
  return <section className="node-resources" aria-label="节点资源">
    <div className="content-editor-heading"><strong>节点资源</strong>{!readonly &&
      <button type="button" onClick={()=>change([...resources,{name:'',capacity:1,units:1}])}>＋ 添加资源</button>}</div>
    {!resources.length && <p className="hint">只在需要设备、账号或共享服务的节点申请资源。其他步骤可继续并行。</p>}
    {resources.map((item,index)=><div className="resource-card" key={index}>
      <div className="content-editor-heading"><span>资源 {index+1}</span>{!readonly &&
        <button type="button" onClick={()=>change(resources.filter((_,i)=>i!==index))}>移除</button>}</div>
      <label>资源名称<input aria-label={`资源 ${index+1} 名称`} placeholder="例如：手机-A、GPU、邮件接口" value={item.name || ''}
        readOnly={readonly} onChange={event=>update(index,'name',event.target.value)} /></label>
      <div className="resource-grid">
        {number(item,index,'capacity','资源总名额',1,1)}
        {number(item,index,'units','本节点占用',1,1)}
      </div>
      <p className="hint">同名资源共享名额；总名额为 1 时互斥。不同循环也按同一名称排队。</p>
      <details><summary>时间与频率限制</summary>
        {number(item,index,'max_hold_seconds','最长占用（秒，0 不限）')}
        {number(item,index,'wait_timeout_seconds','最长等待（秒，0 不限）')}
        <div className="resource-grid">
          {number(item,index,'starts_per_period','窗口内最多使用次数')}
          {number(item,index,'period_seconds','时间窗口（秒）',60,1)}
        </div>
        <p className="hint">次数为 0 时不限频率。限制按节点开始使用资源计算。</p>
        <label>时区<input value={item.timezone || 'Asia/Shanghai'} readOnly={readonly}
          onChange={event=>update(index,'timezone',event.target.value)} /></label>
        {(item.windows || []).map((window,windex)=><div className="resource-window" key={windex}>
          <span className="hint">可用星期</span>
          <div className="resource-days">{weekdays.map((title,day)=><label key={day}>
            <input type="checkbox" checked={(window.days || [0,1,2,3,4,5,6]).includes(day)} disabled={readonly}
              onChange={event=>update(index,'windows',item.windows.map((entry,i)=>i!==windex ? entry : {...entry,
                days:event.target.checked ? [...(entry.days || []),day].sort() : (entry.days || []).filter(d=>d!==day)}))} />{title}
          </label>)}</div>
          <div className="resource-grid">
            <label>开始<input type="time" value={window.start} disabled={readonly} onChange={event=>update(index,'windows',item.windows.map((entry,i)=>i===windex ? {...entry,start:event.target.value} : entry))} /></label>
            <label>结束<input type="time" value={window.end} disabled={readonly} onChange={event=>update(index,'windows',item.windows.map((entry,i)=>i===windex ? {...entry,end:event.target.value} : entry))} /></label>
          </div>
          {!readonly && <button type="button" onClick={()=>update(index,'windows',item.windows.filter((_,i)=>i!==windex))}>删除时段</button>}
        </div>)}
        {!readonly && <button type="button" onClick={()=>update(index,'windows',[...(item.windows || []),{days:[0,1,2,3,4,5,6],start:'18:00',end:'23:00'}])}>＋ 添加可用时段</button>}
        <p className="hint">不添加时段表示全天可用；结束早于开始表示跨午夜。时段结束或占用超时会停止节点，实际结束后才释放资源。</p>
      </details>
    </div>)}
  </section>;
}

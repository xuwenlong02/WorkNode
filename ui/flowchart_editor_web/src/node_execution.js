import { readMetadata, readResources, writeResources } from './node_resources';

export const nodeKinds = {
  ai: {label:'AI', mark:'AI', name:'任务', body:'填写目标、范围和验收标准。'},
  script: {label:'脚本', mark:'>_', name:'脚本', body:''},
  user: {label:'用户', name:'人工确认', body:'请核对结果，完成后确认。'},
};
export const terminals = {powershell:'PowerShell',gitbash:'Git Bash',wsl:'WSL'};

export function readNode(value) {
  const node={kind:'ai',terminal:'powershell',...readResources(value)};
  if(node.error) return {...node,body:value};
  try {
    const [body,params={}]=readMetadata(node.body,'params');
    const {inputs=[],outputs=[]}=params;
    if(Array.isArray(params) || typeof params!=='object' || Object.keys(params).some(k=>!['inputs','outputs'].includes(k)) ||
       !Array.isArray(inputs) || !Array.isArray(outputs) || outputs.some(n=>typeof n!=='string') ||
       inputs.some(item=>typeof item?.name!=='string' || !(typeof item.value==='string' ||
         (typeof item.source==='string' && typeof item.output==='string')))) throw new Error();
    Object.assign(node,{body,inputs,outputs});
  } catch {
    return {...node,body:value,error:'无法读取输入、输出参数，请在源码中修正。'};
  }
  if(!node.body.trimStart().startsWith('<!-- worknode:node')) return node;
  const user=node.body.match(/^\s*<!-- worknode:node user -->(?:\n|$)/);
  if(user) return {...node,kind:'user',body:node.body.slice(user[0].length)};
  const script=node.body.match(/^\s*<!-- worknode:node script (powershell|gitbash|wsl) -->\n(~{3,})text\n([\s\S]*)\n\2$/);
  if(script) return {...node,kind:'script',terminal:script[1],body:script[3]};
  return {...node,body:value,error:'节点类型或脚本格式无效，请在源码中修正。'};
}

export function writeNode({kind,terminal,body,resources,inputs=[],outputs=[]}) {
  if(kind==='user') body='<!-- worknode:node user -->\n'+body;
  if(kind==='script') {
    const fence='~'.repeat(Math.max(2,...Array.from(body.matchAll(/~+/g),m=>m[0].length))+1);
    body='<!-- worknode:node script '+terminal+' -->\n'+fence+'text\n'+body+'\n'+fence;
  }
  if(inputs.length || outputs.length) {
    const json=JSON.stringify({inputs,outputs}).replace(/[<>\u2028\u2029\u0085]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
    body='<!-- worknode:params '+json+' -->\n'+body;
  }
  return writeResources(body,resources);
}

// Follow renames while preserving the logical connection. Never silently rebind a deleted output.
export function updateBindings(graph, selected, key, value, update) {
  const data=graph.nodes.find(node=>node.id===selected)?.data;
  if(!data) return;
  const name=key==='name' ? value : data.name;
  let oldOutput,newOutput;
  if(key==='body') {
    const before=readNode(data.body).outputs, after=readNode(value).outputs;
    if(!before || !after || before.length!==after.length) return;
    const index=before.findIndex((field,i)=>field!==after[i]);
    if(index===-1) return;
    oldOutput=before[index];
    newOutput=after[index];
  } else if(key!=='name') return;
  for(const node of graph.nodes) {
    if(node.id===selected || !node.data.body.includes('worknode:params')) continue;
    const task=readNode(node.data.body);
    if(task.error) continue;
    let changed=false;
    const inputs=task.inputs.map(input=>{
      if(input.source!==data.name || (key==='body' && input.output!==oldOutput)) return input;
      changed=true;
      return {...input,source:name,output:newOutput ?? input.output};
    });
    if(changed) update(node.id,writeNode({...task,inputs}));
  }
}

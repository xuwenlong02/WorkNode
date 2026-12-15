const prefix = '<!-- worknode:resources ';

export function readResources(value='') {
  if(!value.trimStart().startsWith('<!-- worknode:resources')) return {body:value, resources:[], error:''};
  const match=value.match(/^\s*<!-- worknode:resources ([^\r\n]+?) -->[ \t]*(?:\r?\n|$)/);
  try {
    if(!match) throw new Error('资源配置格式不正确');
    const resources=JSON.parse(match[1]);
    if(!Array.isArray(resources)) throw new Error('资源配置应为列表');
    return {body:value.slice(match[0].length),resources,error:''};
  } catch(error) {
    return {body:value,resources:[],error:'无法读取资源配置，请在源码中修正：'+error.message};
  }
}

export function writeResources(body, resources) {
  return resources.length ? prefix+JSON.stringify(resources)+' -->\n'+body : body;
}

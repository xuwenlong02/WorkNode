const prefix = '<!-- worknode:resources ';

export function readMetadata(value, key) {
  if(!value.trimStart().startsWith('<!-- worknode:'+key)) return [value,undefined];
  const match=value.match(/^\s*<!-- worknode:\w+ ([^\r\n]+?) -->[ \t]*(?:\r?\n|$)/);
  if(!match || !match[0].trimStart().startsWith('<!-- worknode:'+key+' ')) throw new Error('配置格式不正确');
  return [value.slice(match[0].length),JSON.parse(match[1])];
}

export function readResources(value='') {
  try {
    const [body,resources=[]]=readMetadata(value,'resources');
    if(!Array.isArray(resources)) throw new Error('资源配置应为列表');
    return {body,resources,error:''};
  } catch(error) {
    return {body:value,resources:[],error:'无法读取资源配置，请在源码中修正：'+error.message};
  }
}

export function writeResources(body, resources) {
  return resources.length ? prefix+JSON.stringify(resources)+' -->\n'+body : body;
}

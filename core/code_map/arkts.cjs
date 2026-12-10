/* Adapt ArkAnalyzer's Scene and call graph; source parsing stays entirely upstream. */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const api = require(path.join(job.runtime, 'node_modules', 'arkanalyzer'));
const selected = new Set(job.files.map(file => path.resolve(file)));
const knownFiles = new Set(job.context.map(file => path.resolve(file)));
const config = new api.SceneConfig({supportFileExts: ['.ets', '.ts', '.tsx', '.js', '.jsx', '.mjs', '.cjs']});
config.buildFromProjectFiles(path.basename(job.workspace), job.workspace, job.context);
const scene = new api.Scene();
scene.buildSceneFromProjectDir(config);
scene.inferTypes();
const nodes = [], edges = [], methods = new Map(), classes = new Map();
const diagnostics = [];
const fileOf = item => path.resolve(item.getDeclaringArkFile().getFilePath());
const signature = item => item.getSignature().toString();
const idOf = item => 'ark:' + fileOf(item) + ':' + signature(item);
const classKind = {0: 'class', 1: 'struct', 2: 'interface', 3: 'enum'};

for (const cls of scene.getClasses()) {
  const file = fileOf(cls);
  if (!selected.has(file) || cls.isAnonymousClass() || cls.isDefaultArkClass()) continue;
  const id = idOf(cls);
  classes.set(signature(cls), id);
  nodes.push({id, label: cls.getName(), kind: classKind[cls.getCategory()] || 'type',
    file, line: Math.max(1, cls.getLine()), column: Math.max(0, cls.getColumn() - 1),
    detail: signature(cls), parent: 'file:' + file});
  for (const field of cls.getFields()) {
    if (field.getName().startsWith('%')) continue;
    const position = field.getOriginPosition();
    nodes.push({id: 'ark:' + file + ':' + signature(field), label: field.getName(), kind: 'field',
      file, line: Math.max(1, position.getLineNo()), column: Math.max(0, position.getColNo() - 1),
      parent: id, detail: field.getType().toString()});
  }
}
for (const method of scene.getMethods()) {
  const file = fileOf(method), cls = method.getDeclaringArkClass();
  if (!selected.has(file) || method.isDefaultArkMethod() || method.isGenerated() ||
      cls.isAnonymousClass() || method.getName().startsWith('%')) continue;
  // ArkUI structs have an implicit constructor that isn't a user source declaration.
  if (cls.getCategory() === 1 && method.getName() === 'constructor') continue;
  const id = idOf(method);
  methods.set(signature(method), id);
  nodes.push({id, label: method.getName(), kind: cls.isDefaultArkClass() ? 'function' : 'method',
    file, line: Math.max(1, method.getLine()), column: Math.max(0, method.getColumn() - 1),
    detail: signature(method), parent: classes.get(signature(cls)) || 'file:' + file});
}
for (const cls of scene.getClasses()) {
  const src = classes.get(signature(cls)), parent = cls.getSuperClass();
  const dst = parent && classes.get(signature(parent));
  if (src && dst) edges.push({src, dst, kind: '继承', count: 1});
}
try {
  const graph = new api.CallGraph(scene);
  new api.CallGraphBuilder(graph, scene).buildCHA4WholeProject();
  for (const edge of graph.getCallEdges()) {
    const caller = graph.getArkMethodByFuncID(edge.getSrcID());
    const callee = graph.getArkMethodByFuncID(edge.getDstID());
    if (!caller || !callee) continue;
    const src = methods.get(signature(caller));
    const targetFile = fileOf(callee);
    const dst = methods.get(signature(callee)) || (knownFiles.has(targetFile) ? 'file:' + targetFile : null);
    if (src && dst && src !== dst) edges.push({src, dst, kind: '调用（CHA）', count: 1});
  }
} catch (error) {
  diagnostics.push('ArkAnalyzer 调用图存在缺口：' + error.message);
}
const parsed = scene.getFiles().filter(file => selected.has(path.resolve(file.getFilePath()))).length;
if (parsed < selected.size) diagnostics.push('ArkAnalyzer 未返回全部所选文件：' + parsed + '/' + selected.size);
for (const node of nodes) node.language = 'arkts';
fs.writeFileSync(job.output, JSON.stringify({nodes, edges, diagnostics, indexed_files: parsed,
  symbols: nodes.length, status: diagnostics.length ? 'partial' : 'indexed'}), 'utf8');

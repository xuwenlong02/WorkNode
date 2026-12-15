"""Verify libavoid inside the actual MarkdownPreview, not just a browser fixture."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

SOURCE='''```flowchart { name: "跨级避障", direction: "LR" }
[] A: 起点
[] B: 中间节点
[] C: 终点
A --> B
B --> C
A --> C
```

```flowref { name: "跨级避障" }
```

```flow_status { name: "跨级避障" }
- [ ] A
- [ ] B
- [ ] C
```
'''

INSPECT='''(()=>{
 const canvases=[...document.querySelectorAll('.flow-canvas')];
 const collisions=[];
 for(const canvas of canvases) {
   const circles=[...canvas.querySelectorAll('.flow-node-circle')].map(e=>e.getBoundingClientRect());
   const labels=[...canvas.querySelectorAll('.flow-node-title,.flow-node-status')].map(e=>e.getBoundingClientRect());
   for(const path of canvas.querySelectorAll('.flow-edge')) {
     const length=path.getTotalLength(),matrix=path.getScreenCTM();
     for(let d=0;d<=length;d+=.75) {
       const p=path.getPointAtLength(d).matrixTransform(matrix);
       if(circles.some(r=>Math.hypot(p.x-r.x-r.width/2,p.y-r.y-r.height/2)<r.width/2-1) ||
          labels.some(r=>p.x>r.left+.5 && p.x<r.right-.5 && p.y>r.top+.5 && p.y<r.bottom-.5)) {
         collisions.push({x:p.x,y:p.y});if(collisions.length>4) break;
       }
     }
   }
 }
 return {states:canvases.map(c=>c.dataset.flowRouting),edges:document.querySelectorAll('[data-route-engine="libavoid"]').length,
   curves:canvases.map(c=>[...c.querySelectorAll('.flow-edge')].filter(p=>/C/.test(p.getAttribute('d')||'')).length),collisions};
})()'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--theme',choices=('light','dark'),default='light')
    parser.add_argument('--source',type=Path,help='Render a flowchart fixture through two independent flowref calls')
    args=parser.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS','--disable-gpu')
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QApplication
    from ui.widgets.markdown_preview import MarkdownPreview
    from ui.widgets.theme import apply_theme
    app=QApplication(['flow-routing-qa'])
    apply_theme(app,args.theme,persist=False)
    preview=MarkdownPreview()
    preview.resize(1000,750)
    preview.show()
    preview.web.page().setVisible(True)
    source=SOURCE
    from core.md_plugins.flowchart_ai import parse_flowchart_fences, build_flow_state_fence
    from core.md_plugins.params import format_fence_info
    if args.source:
        source=args.source.read_text(encoding='utf-8')
        chart=parse_flowchart_fences(source)[0]
        reference='```'+format_fence_info('flowref',dict(name=chart.name))+'\n```'
        reference+='\n'+build_flow_state_fence(chart.name,chart,'')
        source+='\n'+reference
    else:
        reference=SOURCE[SOURCE.index('```flowref'):]
    edge_count=len(parse_flowchart_fences(source)[0].edges)
    preview.set_markdown(source)
    state={'ok':False,'stage':0,'capturing':False}

    def capture():
        preview.grab().save(str(args.output))
        state['stage']=1
        state['capturing']=False
        preview.set_markdown(source+'\n'+reference)

    def inspect(report):
        if state['capturing']:
            return
        state['report']=report
        expected=state['stage']+1
        if not report or report['states']!=['ready']*expected or report['edges']!=edge_count*expected:
            return
        if report['collisions'] or not all(report['curves']):
            print(json.dumps(report,ensure_ascii=False),flush=True);app.exit(1);return
        if state['stage']==0:
            state['capturing']=True
            preview.web.page().setVisible(True)
            QTimer.singleShot(250,capture)
            return
        state['ok']=True
        print('PASS: native MarkdownPreview; smooth cubic routes avoid circles and labels; two independent flow references',flush=True)
        app.exit(0)

    timer=QTimer()
    timer.timeout.connect(lambda:preview.web.page().runJavaScript(INSPECT,inspect))
    timer.start(250)
    QTimer.singleShot(15000,lambda:app.exit(2))
    code=app.exec()
    preview.close()
    from utils.qt_shutdown import dispose_windows
    dispose_windows(app)
    if not state['ok']:
        print(json.dumps(state,ensure_ascii=False),flush=True)
    sys.exit(code if state['ok'] else 1)


if __name__=='__main__':
    main()

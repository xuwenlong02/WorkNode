"""Real WebEngine click/comment/delete/edit QA in a temporary local project."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_OPENGL', 'software')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu --disable-gpu-compositing')

from pathlib import Path
import json
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PyQt6.QtCore import QCoreApplication, QPoint, Qt
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMainWindow

from ui.work_products.doc_page import DocPageWidget
from ui.theme import apply_theme
from utils.qt_shutdown import dispose_windows
from tests.test_work_products_files import FakeRunner, synchronous_document_scan

SOURCE = '''# 文档评审示例

<details open markdown="1">
<summary>SDK 资料依据</summary>
<p>折叠说明，不应占用后面正文的位置。</p>

**SDK 版本**也需要单独核对。

</details>

连接方案应说明使用的协议。
Second source line needs detail.

| 协议 | 用途 |
| --- | --- |
| Bluetooth | 音频 |
| Wi-Fi | 数据 |

- First item
- Second item

```python
first_call()
second_call()
```

## 后面的评审区域

相同的段落内容。

上下文不同，但段落文字可以重复。

相同的段落内容。

- Parent item
    - Nested review item

最后一段正文，意见应留在这里。
'''


def wait_for(test, label):
    for _ in range(150):
        QTest.qWait(20)
        if test():
            return
    raise AssertionError(label)


def js(page, source):
    result = []
    page.preview.web.page().runJavaScript(source, lambda value: result.append(value))
    wait_for(lambda: bool(result), 'JavaScript result')
    return result[0]


def click_text(page, text, occurrence=0):
    point = js(page, '''(function(){
      var nodes=document.createTreeWalker(document.getElementById('content-container'),NodeFilter.SHOW_TEXT),n,found=0;
      while(n=nodes.nextNode()) if(n.textContent.includes(@@TEXT@@)&&!n.parentElement.closest('.wb-review-ui')){
        if(found++!==@@OCCURRENCE@@)continue;
        n.parentElement.scrollIntoView({block:'center'});
        var range=document.createRange(),start=n.textContent.indexOf(@@TEXT@@);range.setStart(n,start);range.setEnd(n,start+@@TEXT@@.length);
        var r=range.getClientRects()[0];return {x:r.left+Math.min(r.width/2,40),y:r.top+r.height/2};
      }return null;
    })()'''.replace('@@TEXT@@', json.dumps(text)).replace('@@OCCURRENCE@@', str(occurrence)))
    assert point, ('Text missing', text)
    QTest.qWait(100)  # Let WebEngine paint the scrolled hit-test region.
    web = page.preview.web
    QTest.mouseClick(web.focusProxy() or web, Qt.MouseButton.LeftButton,
                     pos=QPoint(round(point['x']), round(point['y'])))


def add_note(page, text, body, line, occurrence=0):
    before = len(page.review.comments)
    click_text(page, text, occurrence)
    wait_for(lambda: js(page, "!!document.querySelector('.wb-review-form textarea')"), 'Comment editor: '+text)
    caption = js(page, "document.querySelector('.wb-review-form .wb-review-head').textContent")
    assert f' {line} 行' in caption, (text, line, caption)
    js(page, "document.querySelector('.wb-review-form textarea').value=" + json.dumps(body) +
        ";document.querySelector('.wb-review-form .wb-review-primary').click();")
    wait_for(lambda: len(page.review.comments) == before+1, 'Saved review')
    assert page.review.comments[-1]['anchor']['start'] == line
    note_id = page.review.comments[-1]['id']
    wait_for(lambda: js(page, '!!document.querySelector(\'.wb-review-note[data-review-id="'+note_id+'"]\')'), 'Review card rendered')
    position = js(page, '''(() => {
      const card=document.querySelector('.wb-review-note[data-review-id="@@ID@@"]');
      let target=card.closest('.wb-review-row');
      target=target?target.previousElementSibling:card.closest('li[data-wb-review-start]')||card.previousElementSibling;
      while(target && target.matches('.wb-review-ui,.wb-review-row'))target=target.previousElementSibling;
      return target?[Number(target.dataset.wbReviewStart),Number(target.dataset.wbReviewEnd)]:null;
    })()'''.replace('@@ID@@', note_id))
    assert position and position[0] <= line <= position[1], ('Card moved away from its source', text, line, position)


def main():
    app = QApplication(['document-review-qa'])
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.exists():
        QFontDatabase.addApplicationFont(str(font))
    app.setFont(QFont('Microsoft YaHei', 10))
    output = ROOT / 'docs/validation/document-review'
    output.mkdir(parents=True, exist_ok=True)
    evidence = {}
    with tempfile.TemporaryDirectory(prefix='WorkNode-review-') as folder:
        project = Path(folder)
        document = project / '连接方案.md'
        document.write_text(SOURCE, encoding='utf-8', newline='')
        with patch('ui.work_products.doc_page.run_cpu', return_value=None), \
             patch('ui.work_products.document_loader.run_cpu', synchronous_document_scan):
            host = QMainWindow()
            host.resize(1260, 940)
            page = DocPageWidget('design', ai_runner=FakeRunner())
            host.setCentralWidget(page)
            page.set_project(str(project), '评审示例')
            page._open_file(str(document))
            host.show()
            wait_for(lambda: page.preview._page_ready, 'Preview ready')
            wait_for(lambda: js(page, '!!window.wbReview'), 'Review overlay ready')
            page.review.mode.click()
            QTest.qWait(150)
            lines = SOURCE.splitlines()
            for text, body in (
                ('Second source line', '补充协议版本和异常处理。'),
                ('Bluetooth', '补充蓝牙协议版本。'),
                ('Wi-Fi', '明确是否支持 HTTPS 与 WebSocket。'),
                ('Second item', '给出验收标准。'),
                ('second_call()', '说明这一步的输入与输出。'),
                ('折叠说明', 'HTML 段落的意见留在本段。'),
                ('也需要单独核对', '展开区域中的 Markdown 也要正确定位。'),
                ('Nested review item', '嵌套条目独立评审。'),
                ('最后一段正文', '末尾意见不能跑到上面。'),
            ):
                line = next(i+1 for i,value in enumerate(lines) if text in value)
                add_note(page, text, body, line)
            duplicate = '相同的段落内容。'
            repeated_line = max(i+1 for i,value in enumerate(lines) if value == duplicate)
            add_note(page, duplicate, '只评审第二个相同段落。', repeated_line, occurrence=1)
            saved_count = len(page.review.comments)
            moved = page.review.comments[0]
            js(page, 'document.querySelector(\'.wb-review-note[data-review-id="'+moved['id']+'"] [data-review-action=move]\').click()')
            click_text(page, '最后一段正文')
            destination = next(i+1 for i,value in enumerate(lines) if '最后一段正文' in value)
            wait_for(lambda: next(note for note in page.review.comments if note['id'] == moved['id'])['anchor']['start'] == destination, 'Relocated existing review')
            assert len(page.review.comments) == saved_count
            assert next(note for note in page.review.comments if note['id'] == moved['id'])['body'] == moved['body']
            assert document.read_text('utf-8') == SOURCE
            click_text(page, 'Second source line')
            for theme in ('light', 'dark'):
                apply_theme(app, theme, persist=False)
                QTest.qWait(250)
                host.grab().save(str(output / (theme + '-review.png')))
            js(page, "document.querySelector('.wb-review-form button').click()")
            js(page, "document.querySelector('.wb-review-note [data-review-action=delete]').click()")
            wait_for(lambda: len(page.review.comments) == saved_count-1, 'Deleted review')
            page._open_file(str(document))
            wait_for(lambda: page.preview._page_ready, 'Reopened document')
            wait_for(lambda: js(page, "document.querySelectorAll('.wb-review-note').length==="+str(saved_count-1)), 'Persisted notes')
            page.review.mode.click()
            assert js(page, "document.querySelectorAll('.wb-review-ui').length") == 0
            click_text(page, '最后一段正文')
            wait_for(lambda: js(page, "!!document.querySelector('.wb-editing')"), 'Normal prose editor')
            js(page, "document.execCommand('insertText',false,'EDITED ');var e=document.querySelector('.wb-editing');wbCommitEdit(e.dataset.wbEdit)")
            wait_for(lambda: 'EDITED' in document.read_text('utf-8'), 'Edited document saved')
            actual = document.read_text('utf-8')
            assert '明确是否支持 HTTPS' not in actual and '验收标准' not in actual
            evidence = dict(comments_saved=saved_count, comments_after_delete=saved_count-1,
                            anchors_verified=['paragraph','table','list','nested-list','code','html','details-markdown','repeated-paragraph','document-end'],
                            persisted_after_reopen=True, normal_edit_works=True, comments_not_in_source=True,
                            existing_review_relocated=True, single_ai_entry=page.btn_generate.text() == '✨ AI',
                            real_ai_called=False)
            host.close()
            host.deleteLater()
            QTest.qWait(100)
    (output / 'result.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    dispose_windows(app)
    print(json.dumps(evidence))


if __name__ == '__main__':
    main()

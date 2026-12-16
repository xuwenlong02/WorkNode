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
from ui.widgets.theme import apply_theme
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

<div>不能逐行定位的 HTML 内容</div>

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


def draft_covers(page, line):
    """意见框表头（第 N 行 / 第 N–M 行）盖住源码第 line 行；没有意见框时 False。"""
    import re as _re
    caption = js(page, "document.querySelector('.wb-review-form .wb-review-caption')?.textContent") or ''
    match = _re.search(r'第 (\d+)(?:–(\d+))? 行', caption)
    return bool(match and int(match.group(1)) <= line <= int(match.group(2) or match.group(1)))


def add_note(page, text, body, line, occurrence=0):
    before = len(page.review.comments)
    click_text(page, text, occurrence)
    wait_for(lambda: js(page, "!!document.querySelector('.wb-review-form textarea')"), 'Comment editor: '+text)
    caption = js(page, "document.querySelector('.wb-review-form .wb-review-head').textContent")
    # 2026-11-20 契约：普通点击=整段锚点（AI 拿完整段落上下文），精确范围走框选——
    # 断言点击行落在锚点区间内，且锚点与标题一致。
    import re as _re
    m = _re.search(r'第 (\d+)(?:–(\d+))? 行', caption)
    assert m, caption
    start, end = int(m.group(1)), int(m.group(2) or m.group(1))
    assert start <= line <= end, (text, line, caption)
    js(page, "document.querySelector('.wb-review-form textarea').value=" + json.dumps(body) +
        ";document.querySelector('.wb-review-form .wb-review-primary').click();")
    wait_for(lambda: len(page.review.comments) == before+1, 'Saved review')
    anchor = page.review.comments[-1]['anchor']
    assert anchor['start'] == start and anchor['end'] == end, (anchor, caption)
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


def verify_mode_switches(page, project):
    source = '# Mode switching\n\nFirst paragraph.\n\nSecond paragraph.\n\n```python\nexample()\n```\n'
    for dirty in (False, True):
        page.review.mode.setChecked(False)
        document = project / ('dirty.md' if dirty else 'unchanged.md')
        document.write_text(source, encoding='utf-8', newline='')
        page._open_file(str(document))
        wait_for(lambda: page.preview._page_ready, 'Mode-switch document ready')
        click_text(page, 'Second paragraph.')
        wait_for(lambda: js(page, "!!document.querySelector('.wb-editing')"), 'Editing before review')
        if dirty:
            js(page, '''(() => {
              const el=document.querySelector('.wb-editing'),r=document.createRange(),s=getSelection();
              r.selectNodeContents(el);r.collapse(false);s.removeAllRanges();s.addRange(r);
              document.execCommand('insertText',false,' SAVED BEFORE REVIEW');
            })()''')
        page.review.mode.click()
        wait_for(lambda: js(page, "!document.querySelector('.wb-editing')"), 'Review closes the previous editor')
        actual = document.read_text('utf-8')
        assert ('SAVED BEFORE REVIEW' in actual) == dirty
        assert 'Second paragraph.' in actual
        click_text(page, 'Second paragraph.')
        wait_for(lambda: js(page, "!!document.querySelector('.wb-review-form textarea')"), 'Review editor after prose editing')
        caption = js(page, "document.querySelector('.wb-review-form .wb-review-head').textContent")
        assert '第 5 行' in caption or '第 5–' in caption, caption
        js(page, '''(() => {
          const gap=document.querySelector('[data-wb-prose-gap]');
          gap.focus();wbOpenProse(gap);wbBeginProseEdit(gap,'');
          const code=document.querySelector('pre[data-wb-edit]');
          if(code) wbBeginEdit(code.dataset.wbEdit,'example()');
        })()''')
        assert js(page, "document.querySelectorAll('.wb-editing').length") == 0
        page.review.mode.click()
        click_text(page, 'Second paragraph.')
        wait_for(lambda: js(page, "!!document.querySelector('.wb-editing')"), 'Leaving review restores normal editing')
    return dict(review_after_unchanged_edit=True, review_after_dirty_edit=True,
                pending_document_changes_saved=True, edit_entry_points_disabled_in_review=True)


def verify_footnotes(page, project):
    for index, definition in enumerate(('Source', 'https://example.test/sdk', 'SDK reference details')):
        page.review.mode.setChecked(False)
        source = '# Notes\n\n带脚注的第一段[^sdk]。\n\n带脚注的第二段[^sdk]。\n\n[^sdk]: '+definition+'\n'
        document = project / f'footnote-{index}.md'
        document.write_text(source, encoding='utf-8', newline='')
        page._open_file(str(document))
        wait_for(lambda: page.preview._page_ready, 'Footnote document ready')
        page.review.mode.click()
        add_note(page, '带脚注的第一段', '第一次引用可以评审。', 3)
        add_note(page, '带脚注的第二段', '第二次引用也能评审。', 5)
        assert document.read_text('utf-8') == source
    return dict(footnote_paragraphs_reviewable=True, footnote_format_variants=3)


def verify_selection_anchor(page):
    # 2026-11-20：框选文字 → 精确行区间锚点。程序化建选区 + 合成 mouseup
    # （离屏真实拖选不可靠）；选代码块（DOM 有真实换行，行号可精确映射）。
    before = len(page.review.comments)
    result = js(page, '''(() => {
      const blocks=[...document.querySelectorAll('[data-wb-review-start][data-wb-review-code]')];
      const target=blocks.find(n=>n.textContent.includes('second_call()'));
      if(!target) return 'missing';
      const range=document.createRange();
      range.selectNodeContents(target.querySelector('code')||target);
      const sel=window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      target.dispatchEvent(new MouseEvent('mouseup', {bubbles:true, button:0}));
      return 'ok';
    })()''')
    assert result == 'ok', result
    wait_for(lambda: js(page, "!!document.querySelector('.wb-review-form textarea')"), '框选弹出评审表单')
    caption = js(page, "document.querySelector('.wb-review-form .wb-review-head').textContent")
    import re as _re
    m = _re.search(r'第 (\d+)(?:–(\d+))? 行', caption)
    assert m and m.group(2), '框选应得到行区间锚点: ' + caption
    start, end = int(m.group(1)), int(m.group(2))
    js(page, "document.querySelector('.wb-review-form textarea').value='框选的这段代码要重构'"
             ";document.querySelector('.wb-review-form .wb-review-primary').click();")
    wait_for(lambda: len(page.review.comments) == before+1, '框选意见保存')
    anchor = page.review.comments[-1]['anchor']
    assert (anchor['start'], anchor['end']) == (start, end), (anchor, caption)
    assert 'second_call' in anchor['exact'], '锚点摘录须含所选内容'
    # 残留选区已清空：后续普通点击路径不被吞
    assert js(page, "window.getSelection().isCollapsed"), '框选捕获后选区应清空'
    note_id = page.review.comments[-1]['id']
    wait_for(lambda: js(page, '!!document.querySelector(\'.wb-review-note[data-review-id="'+note_id+'"] [data-review-action=delete]\')'), '框选意见卡片渲染')
    js(page, 'document.querySelector(\'.wb-review-note[data-review-id="'+note_id+'"] [data-review-action=delete]\').click()')
    wait_for(lambda: len(page.review.comments) == before, '框选意见自清理')
    # 卡片随下一次 push 的 renderComments 才消失——等 DOM 收敛，防后续流程点到
    # 陈旧卡片（删除已不存在的 id 会静默报错，计数不动）。
    wait_for(lambda: not js(page, '!!document.querySelector(\'.wb-review-note[data-review-id="'+note_id+'"]\')'), '框选卡片从 DOM 移除')
    return dict(selection_range_anchor=True, selection_cleared_after_capture=True)


def verify_click_extension(page):
    # 范围扩展是显式动作（2026-11-20「点击出框，继续点增加评审范围」保留；2026-11-29 改为
    # 先点意见框里的「扩大范围」）：开启后点击其他块 → 区间取并集、标题实时更新、
    # 覆盖块高亮；草稿文本保留。
    if not page.review.mode.isChecked():
        page.review.mode.click()  # 前序合成流程的异步重载可能翻掉模式（测试序列伪象）
    wait_for(lambda: page.preview._page_ready, '扩展前页面重渲就绪')  # 删除意见触发的整页重渲期间 push 会被跳过
    before = len(page.review.comments)
    click_text(page, 'Second source line')
    wait_for(lambda: js(page, "!!document.querySelector('.wb-review-form textarea')"), '扩展：首次点击出框')
    js(page, "document.querySelector('.wb-review-form textarea').value='跨段评审草稿'")
    js(page, "document.querySelector('.wb-review-form .wb-review-widen').click()")
    click_text(page, '最后一段正文')
    wait_for(lambda: js(page, "document.querySelectorAll('.wb-review-form').length") == 1, '扩展：仍是同一个表单')
    caption = js(page, "document.querySelector('.wb-review-form .wb-review-caption').textContent")
    import re as _re
    m = _re.search(r'(\d+)(?:–(\d+))? 行', caption)
    assert m and m.group(2), '扩展后应为行区间: ' + caption
    start, end = int(m.group(1)), int(m.group(2))
    assert js(page, "!!document.querySelector('.wb-review-range')"), '覆盖块应高亮'
    assert js(page, "document.querySelector('.wb-review-form textarea').value") == '跨段评审草稿', '草稿保留'
    js(page, "document.querySelector('.wb-review-form .wb-review-primary').click()")
    wait_for(lambda: len(page.review.comments) == before+1, '扩展意见保存')
    anchor = page.review.comments[-1]['anchor']
    assert (anchor['start'], anchor['end']) == (start, end), (anchor, caption)
    assert not js(page, "!!document.querySelector('.wb-review-range')"), '提交后高亮清除'
    ext_note = page.review.comments[-1]['id']
    wait_for(lambda: js(page, '!!document.querySelector(\'.wb-review-note[data-review-id="'+ext_note+'"] [data-review-action=delete]\')'), '扩展意见卡片渲染')
    js(page, 'document.querySelector(\'.wb-review-note[data-review-id="'+ext_note+'"] [data-review-action=delete]\').click()')
    wait_for(lambda: len(page.review.comments) == before, '扩展意见自清理')
    wait_for(lambda: not js(page, '!!document.querySelector(\'.wb-review-note[data-review-id="'+ext_note+'"]\')'), '扩展卡片从 DOM 移除')
    return dict(click_extends_range=True, extension_keeps_draft=True)


def verify_form_lifecycle(page):
    click_text(page, 'Second source line')
    wait_for(lambda: js(page, "!!document.querySelector('.wb-review-form textarea')"), 'Initial review form')
    js(page, '''(() => {
      window.reviewOriginalSend=bridge.onDocumentReview;
      bridge.onDocumentReview=function(payload){window.reviewDelayedRequest=JSON.parse(payload);};
      const card=document.querySelector('.wb-review-form');
      card.querySelector('textarea').value='Delayed review';card.querySelector('.wb-review-primary').click();
      card.remove(); // A diagram/preview update can replace an existing DOM region.
    })()''')
    click_text(page, '最后一段正文')
    wait_for(lambda: js(page, "!!document.querySelector('.wb-review-form textarea')"), 'Detached form does not block new reviews')
    js(page, '''(() => {
      const input=document.querySelector('.wb-review-form textarea');input.value='New draft must survive';
      wbReview.feedback(reviewDelayedRequest.request,'');
      bridge.onDocumentReview=reviewOriginalSend;
    })()''')
    assert js(page, "document.querySelector('.wb-review-form textarea')?.value") == 'New draft must survive'
    js(page, "document.querySelector('.wb-review-form .wb-review-cancel').click()")
    return dict(detached_review_form_recovers=True, late_save_feedback_preserves_new_draft=True)


def verify_click_opens_review_there(page):
    # 2026-11-29 用户纠正「无法在文档中间点击，之前都是点击哪里就评审哪里」：
    # 正开着意见框时点别处 = 在那里出新的意见框，视线不被拉回旧表单。
    # 没写内容的草稿跟着最新点击走；写了内容的草稿保留，另开一条。
    before = len(page.review.comments)
    lines = SOURCE.splitlines()
    near = next(i+1 for i, value in enumerate(lines) if 'Second source line' in value)
    far = next(i+1 for i, value in enumerate(lines) if '最后一段正文' in value)
    import re as _re
    click_text(page, 'Second source line')
    wait_for(lambda: js(page, "document.querySelectorAll('.wb-review-form').length") == 1, '点哪里：首次出框')
    click_text(page, '最后一段正文')   # 空草稿：表单跟着最新点击走
    # 点击在页面里是异步处理的：等表头换成末尾段落再读
    wait_for(lambda: draft_covers(page, far), '点哪里：空草稿挪到新位置')
    moved_caption = js(page, "document.querySelector('.wb-review-form .wb-review-caption')?.textContent")
    assert js(page, "document.querySelectorAll('.wb-review-form').length") == 1, moved_caption
    js(page, "document.querySelector('.wb-review-form textarea').value='末尾这条要保留'")
    click_text(page, 'Second source line')   # 已写内容的草稿保留，在点的地方另开一条
    wait_for(lambda: js(page, "document.querySelectorAll('.wb-review-form').length") == 2, '点哪里：第二处出框')
    forms = js(page, '''(() => [...document.querySelectorAll('.wb-review-form')].map(form => ({
        caption: form.querySelector('.wb-review-caption').textContent,
        value: form.querySelector('textarea').value,
        focused: form.querySelector('textarea') === document.activeElement})))()''')
    ranges = [_re.search(r'第 (\d+)(?:–(\d+))? 行', form['caption']) for form in forms]
    assert len(forms) == 2 and all(ranges), forms
    assert all(int(m.group(1)) <= line <= int(m.group(2) or m.group(1)) for m, line in zip(ranges, (near, far))), forms
    assert [form['value'] for form in forms] == ['', '末尾这条要保留'], forms
    assert forms[0]['focused'], '新开的意见框直接可以输入'
    view = js(page, '''(() => {
      const node=[...document.querySelectorAll('[data-wb-review-start]')].find(n => n.textContent.includes('Second source line'));
      const r=node.getBoundingClientRect();return {top:r.top,bottom:r.bottom,inner:innerHeight};})()''')
    assert 0 <= view['top'] and view['bottom'] <= view['inner'], ('视线应留在刚点击的正文', view)
    js(page, "document.querySelectorAll('.wb-review-form .wb-review-cancel').forEach(button => button.click())")
    assert len(page.review.comments) == before
    return dict(click_opens_review_there=True, blank_draft_follows_click=True, typed_draft_kept_beside_new_one=True)


def verify_review_list_jump(page, project, document):
    # 右侧评审列表：范围 / 内容 / 状态同屏；点卡片 → 文档滚到那段并闪烁。
    from ui.work_products.review_workspace import ReviewWorkspace
    workspace = ReviewWorkspace()
    workspace.set_project(str(project))
    workspace.set_current_file(str(document))
    workspace.refresh()
    workspace.show()
    rows = workspace.notes()
    located = [(path, note) for path, note in rows if note.get('location')]
    assert rows and len(located) == len(rows), rows
    path, note = max(located, key=lambda row: row[1]['location'][0])   # 取最靠后的一条，滚动距离明显
    card = workspace.card(path, note['id'])
    start, end = note['location']
    assert card.range_label.text() == (f'第 {start} 行' if start == end else f'第 {start}–{end} 行'), card.range_label.text()
    assert card.body.text() == note['body'] and card.status.text().endswith('未解决')
    jumps = []
    workspace.jump_requested.connect(lambda _path, note: jumps.append(note) or page.review.locate(note))
    js(page, 'window.scrollTo(0,0)')
    QTest.qWait(80)
    QTest.mouseClick(card, Qt.MouseButton.LeftButton, pos=QPoint(card.width()//2, card.height()//2))
    assert len(jumps) == 1 and jumps[0]['id'] == note['id']
    wait_for(lambda: js(page, "!!document.querySelector('.wb-review-flash')"), '列表跳转后目标块闪烁')
    view = js(page, '''(() => {
      const r=document.querySelector('.wb-review-flash').getBoundingClientRect();
      return {top:r.top,bottom:r.bottom,inner:innerHeight,scroll:window.scrollY};})()''')
    assert view['scroll'] > 0 and 0 <= view['top'] and view['bottom'] <= view['inner'] + 1, view
    QTest.qWait(120)
    workspace.grab().save(str(ROOT / 'docs/validation/document-review' / 'review-list.png'))
    workspace.close()
    return dict(review_list_shows_range_content_status=True, review_list_click_jumps=True)


def verify_overlay_resilience(page, project):
    view = page.review.view
    view.TRANSIENT_NOTICE_MS = 0   # 「页面还在加载」这类瞬时状态平时有 2 秒宽限期；这一步断言的是宽限期之后的提示
    try:
        return _overlay_resilience_steps(page, project)
    finally:
        del view.TRANSIENT_NOTICE_MS


def _overlay_resilience_steps(page, project):
    # 2026-11-29 用户两次报「评审模式点了没反应，连十字光标都没有」。真机回放里渲染和
    # 点击链路都正常，能确认的缺口有三处，逐个钉住：
    # ① 预览用 Python-Markdown、评审清单用 markdown-it，两边对 CJK 标点旁的 **强调**、
    #    3 格缩进的嵌套列表处理不同，严格比对会漏掉整段（点上去只出「无法定位」提示）；
    # ② 十字光标只挂在逐字对上的块上，正文包装和插入岛仍是 I 形光标；
    # ③ 页面就绪不一定来自 loadFinished（加载看门狗会直接放行页面；外部图片没回时 loadFinished
    #    迟迟不来），覆盖层不能干等它：直接问页面、没就绪按间隔重试；页面脚本出错时把原因
    #    回传给宿主显示。用户停在别的标签页（Office 的「📎 文件」编辑页）时说清楚去哪点。
    if not page.review.mode.isChecked():
        page.review.mode.click()
    document = project / 'resilience.md'
    document.write_text(
        '# 韧性\n\n'
        'WebRTC 中的**流（Stream）**是音视频轨道的组合；**轨道（Track）**是一条音频或视频轨。\n\n'
        '0. **前置条件**（不满足则做不了）\n'
        '   - 手机系统设置里关闭「旋转锁定」\n'
        '   - demo 必须装重编过的版本\n'
        '1. 选好投屏方式，点「开始共享」\n'
        '   - 左侧「采集画面」出现录屏\n', encoding='utf-8', newline='')
    page._open_file(str(document))
    wait_for(lambda: page.preview._page_ready and js(page, "!!document.querySelector('[data-wb-review-start]')"), 'overlay synced')
    QTest.qWait(150)
    view = page.review.view
    assert view.status and view.status.get('stage') == 'ok' and view.status.get('mapped'), view.status
    assert view.problem is None and '还没有在文档上生效' not in page.review.count.text(), page.review.count.text()
    cursors = js(page, r'''(() => {
      const cursor = selector => { const e = document.querySelector(selector); return e ? getComputedStyle(e).cursor : '(none)'; };
      return {container: cursor('#content-container'), prose: cursor('#content-container [data-wb-prose]'),
              gap: cursor('.wb-prose-gap')};
    })()''')
    assert cursors == dict(container='crosshair', prose='crosshair', gap='crosshair'), cursors
    opened = []
    for text, line in (('是音视频轨道的组合', 3), ('选好投屏方式', 8)):
        QTest.qWait(400)   # let lazy decoration settle so the click lands on the text, not on a neighbour
        for attempt in range(3):
            click_text(page, text)
            for _ in range(40):
                QTest.qWait(50)
                if js(page, "!!document.querySelector('.wb-review-form textarea')"):
                    break
            else:
                # 新文档刚打开时版面还在变，点击可能落到邻块上；收掉顺带弹出的提示再点一次
                js(page, "var p=document.querySelector('.wb-review-error button');if(p)p.click();0")
                continue
            break
        wait_for(lambda: js(page, "!!document.querySelector('.wb-review-form textarea')"), 'Second-chance block opens a review: ' + text)
        wait_for(lambda: draft_covers(page, line), f'Second-chance block covers source line {line}: ' + text)
        got = js(page, "document.querySelector('.wb-review-form .wb-review-caption').textContent")
        opened.append(got)
        js(page, "document.querySelector('.wb-review-form .wb-review-cancel').click()")
        QTest.qWait(150)
    # ③a 页面能用、宿主却还认为没就绪（外部图片迟迟不回 / loadFinished 丢失，要等 15 秒看门狗）：
    #    覆盖层不等宿主的就绪标记，直接问页面——文档已经渲染完就能评审
    page.preview._page_ready = False
    view.push()
    wait_for(lambda: view.status and view.status.get('stage') == 'ok', 'Usable page is reviewed before loadFinished')
    assert view.problem is None, view.problem
    # ③b 页面自己的脚本还没跑完：如实报「还在加载」，就绪后补上（看门狗式放行不发 loadFinished）
    js(page, "window.__wbAppendTarget = window.wbAppendTarget; window.wbAppendTarget = undefined; true")
    page.preview._page_ready = False
    view.push()
    wait_for(lambda: view.status == {'stage': 'not-ready'}, 'Page without its scripts is reported as loading')
    assert '文档页面还在加载' in view.problem, view.problem
    js(page, "window.wbAppendTarget = window.__wbAppendTarget; delete window.__wbAppendTarget; true")
    page.preview._on_web_load_finished(True)
    wait_for(lambda: view.status and view.status.get('stage') == 'ok', 'Overlay follows a readiness release without loadFinished')
    page.preview._page_ready = True
    # ③c 停在别的标签页（Office 文档打开时停在「📎 文件」编辑页）：正文不在眼前，说清楚去哪点
    from PyQt6.QtWidgets import QWidget
    extra = QWidget()
    page.tabs.addTab(extra, '📎 文件')
    page.tabs.setCurrentWidget(extra)
    wait_for(lambda: (page.review.problem or '').startswith('评审要点「📄 文档」页'), 'Hint names the tab to review on')
    assert '现在停在「📎 文件」页' in page.review.problem, page.review.problem
    assert '评审要点「📄 文档」页' in page.review.count.text(), page.review.count.text()
    page.tabs.setCurrentWidget(page.preview)
    wait_for(lambda: page.review.problem is None, 'Back on the document tab: nothing to warn about')
    page.tabs.removeTab(page.tabs.indexOf(extra))
    # ③b 页面脚本出错：原因回到宿主，显示在评审条上；恢复后自愈
    js(page, "window.__reviewSetState = window.wbReview.setState; window.wbReview.setState = function(){ throw new Error('boom-in-page'); }; true")
    try:
        view.push()
        wait_for(lambda: view.status and view.status.get('stage') == 'error', 'Script error reported to the host')
        assert 'boom-in-page' in view.problem, view.problem
        wait_for(lambda: '评审模式还没有在文档上生效' in page.review.count.text(), 'Review bar shows the reason')
    finally:
        js(page, "window.wbReview.setState = window.__reviewSetState; delete window.__reviewSetState; true")
    wait_for(lambda: view.problem is None and '还没有在文档上生效' not in page.review.count.text(), 'Overlay recovers')
    return dict(cjk_emphasis_and_nested_list_reviewable=True, crosshair_covers_document=True,
                overlay_applies_before_load_finished=True, overlay_follows_watchdog_release=True,
                overlay_reports_script_error=True, names_the_tab_to_review_on=True)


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
            click_text(page, '不能逐行定位的 HTML 内容')
            wait_for(lambda: js(page, "!!document.querySelector('.wb-review-error')"), 'Unmapped content hint')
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
            extension_evidence = verify_click_extension(page)
            click_evidence = verify_click_opens_review_there(page)
            form_evidence = verify_form_lifecycle(page)
            selection_evidence = verify_selection_anchor(page)
            click_text(page, 'Second source line')
            wait_for(lambda: js(page, "!!document.querySelector('.wb-review-form textarea')"), 'New review draft')
            js(page, "document.querySelector('.wb-review-form textarea').value='Keep this unsaved review'")
            click_text(page, '最后一段正文')   # 已写内容的草稿保留；点哪里就评审哪里 → 那里另开一条
            wait_for(lambda: js(page, "document.querySelectorAll('.wb-review-form').length") == 2, 'Second draft beside the typed one')
            draft = js(page, "({value:document.querySelector('.wb-review-form textarea')?.value,forms:document.querySelectorAll('.wb-review-form').length})")
            assert draft['value'] == 'Keep this unsaved review' and draft['forms'] == 2, draft
            # 定位不到源码的块：草稿开着时点击也要出提示（挪到点击处），草稿原样保留——不能没反应
            click_text(page, '不能逐行定位的 HTML 内容')
            wait_for(lambda: js(page, "!!document.querySelector('.wb-review-error')"), 'Unmapped click answered while a draft is open')
            draft = js(page, "({value:document.querySelector('.wb-review-form textarea')?.value,forms:document.querySelectorAll('.wb-review-form').length})")
            assert draft['value'] == 'Keep this unsaved review' and draft['forms'] == 2, draft
            js(page, "document.querySelector('.wb-review-error button').click()")
            for theme in ('light', 'dark'):
                apply_theme(app, theme, persist=False)
                QTest.qWait(250)
                click_text(page, '最后一段正文')   # 点在已开草稿的范围内：回到那条草稿，不再新建
                assert js(page, "document.querySelector('.wb-review-form textarea')?.value") == 'Keep this unsaved review'
                assert js(page, "document.querySelectorAll('.wb-review-form').length") == 2
                wait_for(lambda: js(page, '''(() => {
                  const input=[...document.querySelectorAll('.wb-review-form textarea')].pop(),r=input.getBoundingClientRect();
                  return input===document.activeElement && r.top>=0 && r.bottom<=innerHeight;
                })()'''), theme+' review form visible')
                QTest.qWait(100)  # Capture the painted WebEngine frame after scrolling.
                host.grab().save(str(output / (theme + '-review.png')))
            js(page, "document.querySelectorAll('.wb-review-form .wb-review-cancel').forEach(button => button.click())")
            js(page, "document.querySelector('.wb-review-note [data-review-action=delete]').click()")
            wait_for(lambda: len(page.review.comments) == saved_count-1, f'Deleted review (want {saved_count-1}, have {len(page.review.comments)})')
            page._open_file(str(document))
            wait_for(lambda: page.preview._page_ready, 'Reopened document')
            wait_for(lambda: js(page, "document.querySelectorAll('.wb-review-note').length==="+str(saved_count-1)), 'Persisted notes')
            list_evidence = verify_review_list_jump(page, project, document)
            note = page.review.comments[0]
            note_id = note['id']
            selector = '.wb-review-note[data-review-id="' + note_id + '"] .wb-review-status'
            js(page, '(() => {const select=document.querySelector(' + json.dumps(selector) + ');'
               'select.value="done";select.dispatchEvent(new Event("change",{bubbles:true}));})()')
            wait_for(lambda: next(row for row in page.review.comments if row['id'] == note_id)['status'] == 'done', 'Human review acceptance')
            from core.documents.reviews import DocumentReviewStore
            DocumentReviewStore(project).set_status(document, note_id, 'ai_done', conclusion='实际补充协议并验证字段；等待人工验收。')
            page.review.load(str(project), str(document), SOURCE)
            wait_for(lambda: js(page, "Array.from(document.querySelectorAll('.wb-review-conclusion')).some(n=>n.textContent.includes('等待人工验收'))"), 'Review conclusion rendered')
            wait_for(lambda: js(page, 'document.querySelector(' + json.dumps(selector) + ').value==="ai_done"'), 'AI done status rendered')
            js(page, '(() => {const select=document.querySelector(' + json.dumps(selector) + ');'
               'select.value="pending";select.dispatchEvent(new Event("change",{bubbles:true}));})()')
            wait_for(lambda: next(row for row in page.review.comments if row['id'] == note_id)['status'] == 'pending', 'Human reopens review')
            store = DocumentReviewStore(project)
            file_note = store.add_file(document, '核对整体连接流程。', '连接流程章节')
            page.review.load(str(project), str(document), SOURCE)
            file_selector = '.wb-review-note[data-review-id="' + file_note['id'] + '"]'
            wait_for(lambda: js(page, 'document.querySelector(' + json.dumps(file_selector) + ')?.querySelector(".wb-review-head span")?.textContent') == '文件评审 · 连接流程章节', 'File review location rendered')
            assert js(page, 'document.querySelector(' + json.dumps(file_selector) + ').parentElement.querySelector("h3").textContent') == '文件评审'
            store.delete(document, file_note['id'])
            page.review.load(str(project), str(document), SOURCE)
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
                            unmapped_hint_does_not_block_new_review=True, existing_review_draft_visible_and_preserved=True,
                            unmapped_click_answered_with_draft_open=True,
                            real_ai_called=False)
            evidence.update(form_evidence)
            evidence.update(click_evidence)
            evidence.update(list_evidence)
            evidence.update(selection_evidence)
            evidence.update(extension_evidence)
            evidence.update(human_acceptance_and_reopening=True, ai_conclusion_rendered=True,
                            review_status_cycle=['done', 'ai_done', 'pending'], file_review_location_rendered=True)
            evidence.update(verify_mode_switches(page, project))
            evidence.update(verify_footnotes(page, project))
            evidence.update(verify_overlay_resilience(page, project))
            host.close()
            host.deleteLater()
            QTest.qWait(100)
    (output / 'result.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    dispose_windows(app)
    print(json.dumps(evidence))


if __name__ == '__main__':
    main()

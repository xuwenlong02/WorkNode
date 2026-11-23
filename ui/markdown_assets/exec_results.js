// The host owns result state and replays it after each page load.
function onExecStopClick(btn) {
    var block = btn && btn.closest('details.exec-result');
    var jobId = block && block.getAttribute('data-job-id');
    if (bridge && jobId) bridge.onExecStop(jobId);
}

function onExecDeleteClick(btn) {
    var block = btn && btn.closest('details.exec-result');
    if (bridge && block) bridge.onExecDelete(block.getAttribute('data-result-id'));
}

function wbExecRemove(resultId) {
    var block = document.getElementById(resultId);
    if (block && block.matches('details.exec-result')) block.remove();
}

function wbExecResult(resultId, stateClass, statusText, output, pathText, anchorIndex, jobId) {
    if (!resultId) return;
    var block = document.getElementById(resultId);
    if (!block) {
        block = document.createElement('details');
        block.id = resultId;
        block.className = 'exec-result';
        block.setAttribute('data-result-id', resultId);
        block.open = true;
        block.innerHTML = '<summary><span class="exec-status"></span>'
            + '<button type="button" class="exec-stop-btn" title="停止" '
            + 'onclick="event.stopPropagation(); event.preventDefault(); onExecStopClick(this)">⏹</button>'
            + '<button type="button" class="exec-delete-btn" title="删除" '
            + 'onclick="event.stopPropagation(); event.preventDefault(); onExecDeleteClick(this)">🗑</button>'
            + '<span class="exec-path"></span></summary><pre><code></code></pre>';
    }
    var codeEl = typeof anchorIndex === 'number' && document.getElementById('code-' + anchorIndex);
    var anchor = codeEl && codeEl.closest('.collapsible-code-block');
    if (typeof anchorIndex === 'number' && !anchor) return;
    // An expanded lesson keeps results beside the code block inside its body;
    // only folded lesson bodies (tag shortcut buttons in the summary) hoist the
    // result outside so it stays visible. Placement re-runs on every output
    // tick, so toggling the lesson mid-run self-corrects on the next tick.
    var lesson = anchor && anchor.closest('.lesson-block');
    while (lesson) {
        var details = lesson.querySelector(':scope > details');
        if (details && details.open) break;
        anchor = lesson;
        lesson = lesson.parentElement && lesson.parentElement.closest('.lesson-block');
    }
    if (anchor && anchor.parentNode) {
        if (anchor.nextSibling !== block) anchor.parentNode.insertBefore(block, anchor.nextSibling);
    } else if (!block.parentNode) {
        var container = wbAppendTarget('');
        if (container) container.appendChild(block);
    }
    block.setAttribute('data-job-id', jobId || '');
    block.className = 'exec-result ' + stateClass;
    var tag = codeEl && codeEl.getAttribute('data-command-tag');
    block.querySelector('.exec-status').textContent = statusText + (tag ? ' · ' + tag : '');
    block.querySelector('.exec-stop-btn').style.display = jobId ? '' : 'none';
    var deleteBtn = block.querySelector('.exec-delete-btn');
    deleteBtn.disabled = !!jobId;
    deleteBtn.title = jobId ? '停止或执行结束后可删除结果' : '删除此执行结果';
    block.querySelector('.exec-path').textContent = pathText || '';
    block.querySelector('pre code').textContent = output || '';
}

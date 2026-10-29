// Review decisions go to the host; copying only reads the displayed file diff.
function wbChangeAnswerRow(row, accept) {
    if (!row || row.dataset.state !== 'pending') return;
    row.dataset.state = 'answered';
    row.classList.add('answered');
    if (bridge) bridge.onChangeAnswered(row.dataset.changeId, JSON.stringify({accept: !!accept}));
}

function onChangeFileAnswer(button, accept) {
    wbChangeAnswerRow(button.closest('.change-file'), accept);
}

function onChangeFileCopy(event, button) {
    event.preventDefault();
    event.stopPropagation();
    var diff = button.closest('.change-file').querySelector('.chg-diff code');
    if (!diff || button.disabled) return;
    function finish(ok) {
        button.disabled = false;
        button.textContent = ok ? '已复制' : '复制失败';
        button.title = ok ? '已复制该文件的修改差异' : '复制失败，请重试';
        clearTimeout(button.__copyFeedback);
        button.__copyFeedback = setTimeout(function() {
            button.textContent = '复制';
            button.title = '复制该文件的修改差异';
        }, 1800);
    }
    try {
        if (!bridge || typeof bridge.onCopyText !== 'function') return finish(false);
        button.disabled = true;
        bridge.onCopyText(diff.textContent, finish);
    } catch (_) {
        finish(false);
    }
}

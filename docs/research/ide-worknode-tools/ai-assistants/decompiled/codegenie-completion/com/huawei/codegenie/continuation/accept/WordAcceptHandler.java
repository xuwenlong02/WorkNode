/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.editor.Editor
 *  com.intellij.openapi.project.Project
 */
package com.huawei.codegenie.continuation.accept;

import com.huawei.codegenie.continuation.accept.AbstractAcceptEditorAction;
import com.huawei.codegenie.continuation.accept.AcceptHandler;
import com.huawei.codegenie.continuation.accept.AcceptType;
import com.huawei.codegenie.continuation.code.EditorActionUtil;
import com.huawei.codegenie.continuation.model.ContinuationFuture;
import com.huawei.codegenie.continuation.trace.TraceMarker;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.project.Project;

public class WordAcceptHandler
implements AcceptHandler {
    @Override
    public boolean accept(Project project, Editor editor, ContinuationFuture continuationFuture) {
        TraceMarker.markAcceptType(continuationFuture, AcceptType.WORD);
        String retainCode = continuationFuture.getRetainCodeSnippet();
        int editorOffset = editor.getCaretModel().getOffset();
        int nextWordStopOffset = EditorActionUtil.getNextWordStopOffset(retainCode, editor.getHighlighter().createIterator(editorOffset));
        String word = retainCode.subSequence(0, Math.min(Math.max(0, nextWordStopOffset), retainCode.length())).toString();
        AcceptHandler.acceptCode(project, editor, continuationFuture, word);
        return true;
    }

    static class WordAcceptEditorAction
    extends AbstractAcceptEditorAction {
        public WordAcceptEditorAction() {
            super(AcceptType.WORD, "codespirit.applySingleWord.action.text");
        }
    }
}


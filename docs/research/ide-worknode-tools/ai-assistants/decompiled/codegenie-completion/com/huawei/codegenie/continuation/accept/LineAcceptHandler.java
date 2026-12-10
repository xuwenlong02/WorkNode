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
import com.huawei.codegenie.continuation.model.ContinuationFuture;
import com.huawei.codegenie.continuation.trace.TraceMarker;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.project.Project;

public class LineAcceptHandler
implements AcceptHandler {
    @Override
    public boolean accept(Project project, Editor editor, ContinuationFuture continuationFuture) {
        TraceMarker.markAcceptType(continuationFuture, AcceptType.LINE);
        String retainCode = continuationFuture.getRetainCodeSnippet();
        String toAccept = LineAcceptHandler.findNextLineStart(retainCode);
        AcceptHandler.acceptCode(project, editor, continuationFuture, toAccept);
        return true;
    }

    private static String findNextLineStart(String retainCode) {
        char[] charArray = retainCode.toCharArray();
        int nextLineIndex = -1;
        for (int index = 0; index < charArray.length; ++index) {
            if (charArray[index] == '\n') {
                nextLineIndex = index;
            }
            if (nextLineIndex == -1 || index <= nextLineIndex || Character.isWhitespace(charArray[index])) continue;
            return retainCode.substring(0, index);
        }
        return retainCode;
    }

    static class LineAcceptEditorAction
    extends AbstractAcceptEditorAction {
        public LineAcceptEditorAction() {
            super(AcceptType.LINE, "codespirit.applySingleInlay.action.text");
        }
    }
}


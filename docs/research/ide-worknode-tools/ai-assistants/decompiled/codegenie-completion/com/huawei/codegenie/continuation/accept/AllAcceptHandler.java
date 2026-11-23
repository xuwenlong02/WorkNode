/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.command.WriteCommandAction
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.editor.Editor
 *  com.intellij.openapi.editor.ScrollType
 *  com.intellij.openapi.project.Project
 *  com.intellij.psi.PsiDocumentManager
 */
package com.huawei.codegenie.continuation.accept;

import com.huawei.codegenie.continuation.CodeContinuerInlayManager;
import com.huawei.codegenie.continuation.CodeContinuerManager;
import com.huawei.codegenie.continuation.ContinuationFutureUtil;
import com.huawei.codegenie.continuation.DocumentAndCaretHolder;
import com.huawei.codegenie.continuation.accept.AbstractAcceptEditorAction;
import com.huawei.codegenie.continuation.accept.AcceptHandler;
import com.huawei.codegenie.continuation.accept.AcceptType;
import com.huawei.codegenie.continuation.model.ContinuationFuture;
import com.huawei.codegenie.continuation.trace.TraceMarker;
import com.intellij.openapi.command.WriteCommandAction;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.editor.ScrollType;
import com.intellij.openapi.project.Project;
import com.intellij.psi.PsiDocumentManager;
import java.util.List;

public class AllAcceptHandler
implements AcceptHandler {
    @Override
    public boolean accept(Project project, Editor editor, ContinuationFuture continuationFuture) {
        TraceMarker.markAcceptType(continuationFuture, AcceptType.ALL);
        String codeSnippet = continuationFuture.getRetainCodeSnippet();
        List<CodeContinuerInlayManager.EditorInlay> inlay = ContinuationFutureUtil.getInlay(continuationFuture);
        Document document = editor.getDocument();
        int offset = editor.getCaretModel().getOffset();
        CodeContinuerManager manager = CodeContinuerManager.getInstance(project);
        CodeContinuerInlayManager inlayManager = CodeContinuerInlayManager.getInstance(project);
        StringBuilder targetText = new StringBuilder(document.getText());
        for (int i = inlay.size() - 1; i >= 0; --i) {
            CodeContinuerInlayManager.EditorInlay editorInlay = inlay.get(i);
            Object text = String.join((CharSequence)"\n", editorInlay.lines());
            if (editorInlay.type() == CodeContinuerInlayManager.PromptCompletionType.BLOCK && !((String)text).isEmpty()) {
                text = "\n" + (String)text;
            }
            String finalText = text;
            targetText.insert(offset + editorInlay.editorOffset(), finalText);
            inlayManager.invokeInQueue(() -> manager.changeDocument(() -> WriteCommandAction.runWriteCommandAction((Project)project, () -> document.insertString(offset + editorInlay.editorOffset(), (CharSequence)finalText))));
        }
        inlayManager.invokeInQueue(() -> PsiDocumentManager.getInstance((Project)project).commitDocument(document)).invokeInQueue(() -> manager.moveCaret(() -> editor.getCaretModel().moveToOffset(offset + codeSnippet.length()))).invokeInQueue(() -> editor.getScrollingModel().scrollToCaret(ScrollType.MAKE_VISIBLE));
        DocumentAndCaretHolder.setTargetOffset(editor, offset + codeSnippet.length());
        DocumentAndCaretHolder.setTargetText(document, targetText.toString());
        continuationFuture.updateAcceptOffset(codeSnippet.length());
        return true;
    }

    static class AllAcceptEditorAction
    extends AbstractAcceptEditorAction {
        public AllAcceptEditorAction() {
            super(AcceptType.ALL, "codespirit.applyInlays.action.text");
        }
    }
}


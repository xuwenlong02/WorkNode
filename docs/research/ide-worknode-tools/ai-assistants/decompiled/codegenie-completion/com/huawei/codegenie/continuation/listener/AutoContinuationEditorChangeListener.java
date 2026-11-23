/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.ace.language.psi.JavaScriptAsyncMethod
 *  com.huawei.ace.language.psi.JavaScriptBlockStatement
 *  com.huawei.ace.language.psi.JavaScriptIdentifierName
 *  com.huawei.ace.language.psi.JavaScriptMethodDefinition
 *  com.huawei.ace.language.psi.JavaScriptTypes
 *  com.intellij.lang.ASTNode
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.application.ModalityState
 *  com.intellij.openapi.application.ReadAction
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.editor.Editor
 *  com.intellij.openapi.editor.event.DocumentEvent
 *  com.intellij.openapi.editor.event.DocumentListener
 *  com.intellij.openapi.fileEditor.FileEditor
 *  com.intellij.openapi.fileEditor.FileEditorManagerEvent
 *  com.intellij.openapi.fileEditor.FileEditorManagerListener
 *  com.intellij.openapi.fileEditor.TextEditor
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.util.Key
 *  com.intellij.openapi.util.TextRange
 *  com.intellij.patterns.ElementPattern
 *  com.intellij.patterns.PlatformPatterns
 *  com.intellij.patterns.PsiElementPattern$Capture
 *  com.intellij.psi.PsiDocumentManager
 *  com.intellij.psi.PsiElement
 *  com.intellij.psi.PsiFile
 *  com.intellij.psi.PsiWhiteSpace
 *  com.intellij.psi.SmartPointerManager
 *  com.intellij.psi.SmartPsiElementPointer
 *  com.intellij.psi.tree.IElementType
 *  com.intellij.util.Alarm
 *  com.intellij.util.Alarm$ThreadToUse
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  lombok.Generated
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.continuation.listener;

import com.huawei.ace.language.psi.JavaScriptAsyncMethod;
import com.huawei.ace.language.psi.JavaScriptBlockStatement;
import com.huawei.ace.language.psi.JavaScriptIdentifierName;
import com.huawei.ace.language.psi.JavaScriptMethodDefinition;
import com.huawei.ace.language.psi.JavaScriptTypes;
import com.huawei.codegenie.continuation.CodeContinuationUtil;
import com.huawei.codegenie.continuation.CodeContinuerManager;
import com.huawei.codegenie.continuation.ContinuationFutureUtil;
import com.intellij.lang.ASTNode;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.application.ModalityState;
import com.intellij.openapi.application.ReadAction;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.editor.event.DocumentEvent;
import com.intellij.openapi.editor.event.DocumentListener;
import com.intellij.openapi.fileEditor.FileEditor;
import com.intellij.openapi.fileEditor.FileEditorManagerEvent;
import com.intellij.openapi.fileEditor.FileEditorManagerListener;
import com.intellij.openapi.fileEditor.TextEditor;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.util.Key;
import com.intellij.openapi.util.TextRange;
import com.intellij.patterns.ElementPattern;
import com.intellij.patterns.PlatformPatterns;
import com.intellij.patterns.PsiElementPattern;
import com.intellij.psi.PsiDocumentManager;
import com.intellij.psi.PsiElement;
import com.intellij.psi.PsiFile;
import com.intellij.psi.PsiWhiteSpace;
import com.intellij.psi.SmartPointerManager;
import com.intellij.psi.SmartPsiElementPointer;
import com.intellij.psi.tree.IElementType;
import com.intellij.util.Alarm;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.Executor;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.AtomicReference;
import lombok.Generated;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class AutoContinuationEditorChangeListener
implements FileEditorManagerListener {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(AutoContinuationEditorChangeListener.class);
    private static final Key<Disposable> DISPOSABLE_KEY = Key.create((String)"AutoContinuationEditorChangeListener.disposable");

    public void selectionChanged(@NotNull FileEditorManagerEvent event) {
        TextEditor textEditor;
        FileEditor fileEditor;
        if (event == null) {
            AutoContinuationEditorChangeListener.$$$reportNull$$$0(0);
        }
        if ((fileEditor = event.getOldEditor()) instanceof TextEditor) {
            textEditor = (TextEditor)fileEditor;
            this.inactiveEditor(textEditor.getEditor());
        }
        if ((fileEditor = event.getNewEditor()) instanceof TextEditor) {
            textEditor = (TextEditor)fileEditor;
            this.activeEditor(textEditor.getEditor());
        }
    }

    private void activeEditor(Editor editor) {
        Project project = editor.getProject();
        if (project == null) {
            return;
        }
        Disposable disposable = Disposer.newDisposable((Disposable)project);
        ReadAction.nonBlocking(() -> CodeContinuerManager.getInstance(project).isSupport(editor, true)).inSmartMode(project).expireWith(disposable).finishOnUiThread(ModalityState.defaultModalityState(), result -> {
            if (Boolean.FALSE.equals(result) || editor.isDisposed()) {
                Disposer.dispose((Disposable)disposable);
                return;
            }
            Document document = editor.getDocument();
            Optional.ofNullable((Disposable)document.getUserData(DISPOSABLE_KEY)).ifPresent(Disposer::dispose);
            AutoContinuationDocumentListener listener = new AutoContinuationDocumentListener(project, editor, disposable);
            document.putUserData(DISPOSABLE_KEY, (Object)disposable);
            document.addDocumentListener((DocumentListener)listener, disposable);
        }).submit((Executor)AppExecutorUtil.getAppExecutorService());
    }

    private void inactiveEditor(Editor editor) {
        Document document = editor.getDocument();
        Optional.ofNullable((Disposable)document.getUserData(DISPOSABLE_KEY)).ifPresent(Disposer::dispose);
        document.putUserData(DISPOSABLE_KEY, null);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "event", "com/huawei/codegenie/continuation/listener/AutoContinuationEditorChangeListener", "selectionChanged"));
    }

    private static class AutoContinuationDocumentListener
    implements DocumentListener {
        private final Project project;
        private final Editor editor;
        private final Alarm alarm;
        private final Alarm alarmEnter;
        private final AtomicInteger targetOffset = new AtomicInteger(-1);

        public AutoContinuationDocumentListener(Project project, Editor editor, Disposable disposable) {
            this.project = project;
            this.editor = editor;
            this.alarm = new Alarm(Alarm.ThreadToUse.SWING_THREAD, disposable);
            this.alarmEnter = new Alarm(Alarm.ThreadToUse.SWING_THREAD, disposable);
        }

        public void documentChanged(@NotNull DocumentEvent event) {
            if (event == null) {
                AutoContinuationDocumentListener.$$$reportNull$$$0(0);
            }
            this.alarm.cancelAllRequests();
            CodeContinuerManager manager = CodeContinuerManager.getInstance(this.project);
            if (manager.isChangingDocument() || !CodeContinuationUtil.isEnableAutoContinuation() || !CodeContinuationUtil.isInputChange(this.editor, event) || !manager.isNowSupport(this.editor, true)) {
                return;
            }
            if (!this.isWhiteSpace(event)) {
                this.alarm.cancelAllRequests();
                this.alarmEnter.cancelAllRequests();
                this.alarm.addRequest(() -> this.triggerContinuation(manager), CodeContinuationUtil.autoContinuationDelay());
                this.targetOffset.set(this.editor.getCaretModel().getOffset() + event.getNewLength());
            } else if (this.isWhiteSpaceAndContainsLineSplitter(event)) {
                this.alarm.cancelAllRequests();
                this.alarmEnter.cancelAllRequests();
                this.alarmEnter.addRequest(() -> this.triggerContinuationByLine(manager), CodeContinuationUtil.autoContinuationDelay());
            }
        }

        private boolean isWhiteSpace(DocumentEvent event) {
            String newStr = event.getNewFragment().toString();
            return newStr.isBlank();
        }

        private boolean isWhiteSpaceAndContainsLineSplitter(DocumentEvent event) {
            String newStr = event.getNewFragment().toString();
            return newStr.isBlank() && newStr.contains("\n");
        }

        private void triggerContinuationByLine(CodeContinuerManager manager) {
            int offset = this.editor.getCaretModel().getOffset();
            Document document = this.editor.getDocument();
            int lineEndOffset = document.getLineEndOffset(document.getLineNumber(offset));
            int lineStartOffset = document.getLineStartOffset(document.getLineNumber(offset));
            if (!document.getText(TextRange.create((int)lineStartOffset, (int)lineEndOffset)).isBlank()) {
                return;
            }
            if (!manager.isContinuing() && manager.isNowSupport(this.editor, true) && AutoConditions.predicateEnter(this.project, this.editor)) {
                manager.continueCode(this.editor, (project, editor, future) -> ContinuationFutureUtil.setAutoContinuation(future));
            }
        }

        private void triggerContinuation(CodeContinuerManager manager) {
            int offset = this.editor.getCaretModel().getOffset();
            if (!manager.isContinuing() && Objects.equals(offset, this.targetOffset.getAndSet(-1)) && manager.isNowSupport(this.editor, true) && AutoConditions.predicate(this.project, this.editor)) {
                manager.continueCode(this.editor, (project, editor, future) -> ContinuationFutureUtil.setAutoContinuation(future));
            }
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "event", "com/huawei/codegenie/continuation/listener/AutoContinuationEditorChangeListener$AutoContinuationDocumentListener", "documentChanged"));
        }
    }

    private static class PsiElementChangeCondition
    implements AutoCondition {
        private static final PsiElementChangeCondition INSTANCE = new PsiElementChangeCondition();
        private final AtomicReference<SmartPsiElementPointer<PsiElement>> pointer = new AtomicReference();
        private final AtomicBoolean initialized = new AtomicBoolean();
        private final AtomicLong latestTime = new AtomicLong();

        private PsiElementChangeCondition() {
        }

        @Override
        public boolean predicate(Project project, Editor editor, PsiElement current) {
            Integer interval = CodeContinuationUtil.autoContinuationInterval();
            if (interval == null) {
                return false;
            }
            if (this.initialized.compareAndSet(false, true)) {
                CodeContinuerManager.getInstance(project).addFactoryListener((tmpProject, tmpEditor, future) -> future.addChunkListener((tmpFuture, code, complete) -> ReadAction.run(() -> {
                    if (complete) {
                        this.latestTime.set(System.currentTimeMillis());
                        PsiElement currentElement = AutoConditions.currentElement(tmpProject, tmpEditor);
                        this.pointer.set((SmartPsiElementPointer<PsiElement>)(currentElement == null ? null : SmartPointerManager.createPointer((PsiElement)currentElement)));
                    }
                })));
            }
            if (System.currentTimeMillis() - this.latestTime.get() < (long)interval.intValue()) {
                return false;
            }
            PsiElement old = Optional.of(this.pointer).map(AtomicReference::get).map(SmartPsiElementPointer::getElement).orElse(null);
            return old != current;
        }
    }

    private static class InFunctionCondition
    implements AutoCondition {
        private static final InFunctionCondition INSTANCE = new InFunctionCondition();
        private static final PsiElementPattern.Capture<PsiElement> IN_FUNCTION = (PsiElementPattern.Capture)PlatformPatterns.psiElement().withAncestor(50, (ElementPattern)PlatformPatterns.psiElement(JavaScriptBlockStatement.class).withParent((ElementPattern)PlatformPatterns.psiElement().andOr(new ElementPattern[]{PlatformPatterns.psiElement(JavaScriptMethodDefinition.class), PlatformPatterns.psiElement((IElementType)JavaScriptTypes.ARROW_FUNCTION), PlatformPatterns.psiElement(JavaScriptAsyncMethod.class)})));

        private InFunctionCondition() {
        }

        @Override
        public boolean predicate(Project project, Editor editor, PsiElement current) {
            return current != null && IN_FUNCTION.accepts((Object)current);
        }
    }

    private static class KeyWordCondition
    implements AutoCondition {
        private static final Set<String> KEY_WORDS = Set.of("if", "else", "try", "catch", "while", "switch", "case", "default", "new", "await", "for", ".");
        private static final KeyWordCondition INSTANCE = new KeyWordCondition();

        private KeyWordCondition() {
        }

        @Override
        public boolean predicate(Project project, Editor editor, PsiElement element) {
            PsiElement current = element;
            while (current instanceof PsiWhiteSpace) {
                current = current.getPrevSibling();
            }
            return current != null && (KEY_WORDS.contains(current.getText()) || current instanceof JavaScriptIdentifierName || Optional.ofNullable(current.getNode()).map(ASTNode::getElementType).orElse(null) == JavaScriptTypes.IDENTIFIER);
        }
    }

    private static class LanguageCondition
    implements AutoCondition {
        private static final LanguageCondition INSTANCE = new LanguageCondition();

        private LanguageCondition() {
        }

        @Override
        public boolean predicate(Project project, Editor editor, PsiElement currentElement) {
            return CodeContinuationUtil.isArkts(editor);
        }
    }

    private static class CompletionCondition
    implements AutoCondition {
        private static final CompletionCondition INSTANCE = new CompletionCondition();

        private CompletionCondition() {
        }

        @Override
        public boolean predicate(Project project, Editor editor, PsiElement currentElement) {
            return CodeContinuationUtil.autoContinuationWhenComplete() || !CodeContinuationUtil.isLookingUp();
        }
    }

    private static class AutoConditions {
        private static final List<AutoCondition> AUTO_CONDITIONS = List.of(LanguageCondition.INSTANCE, CompletionCondition.INSTANCE, PsiElementChangeCondition.INSTANCE, KeyWordCondition.INSTANCE, InFunctionCondition.INSTANCE);
        private static final List<AutoCondition> AUTO_CONDITIONS_ENTER = List.of(LanguageCondition.INSTANCE, CompletionCondition.INSTANCE, PsiElementChangeCondition.INSTANCE, InFunctionCondition.INSTANCE);

        private AutoConditions() {
        }

        public static boolean predicate(Project project, Editor editor) {
            PsiElement currentElement = AutoConditions.currentElement(project, editor);
            for (AutoCondition autoCondition : AUTO_CONDITIONS) {
                if (autoCondition.predicate(project, editor, currentElement)) continue;
                return false;
            }
            return true;
        }

        public static boolean predicateEnter(Project project, Editor editor) {
            PsiElement currentElement = AutoConditions.currentElement(project, editor);
            for (AutoCondition autoCondition : AUTO_CONDITIONS_ENTER) {
                if (autoCondition.predicate(project, editor, currentElement)) continue;
                return false;
            }
            return true;
        }

        private static PsiElement currentElement(Project project, Editor editor) {
            int offset = editor.getCaretModel().getOffset();
            PsiDocumentManager psiDocumentManager = PsiDocumentManager.getInstance((Project)project);
            PsiFile psiFile = psiDocumentManager.getPsiFile(editor.getDocument());
            return psiFile == null ? null : psiFile.findElementAt(Math.max(0, offset - 1));
        }
    }

    private static interface AutoCondition {
        public boolean predicate(Project var1, Editor var2, PsiElement var3);
    }
}


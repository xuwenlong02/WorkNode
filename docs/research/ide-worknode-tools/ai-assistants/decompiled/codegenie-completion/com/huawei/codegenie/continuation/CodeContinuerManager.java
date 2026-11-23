/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.common.util.concurrent.Uninterruptibles
 *  com.huawei.codegenie.chat.inline.InlineChatService
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.intellij.codeInsight.hint.HintManager
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.Service$Level
 *  com.intellij.openapi.editor.Editor
 *  com.intellij.openapi.progress.ProgressIndicator
 *  com.intellij.openapi.progress.Task$Backgroundable
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Disposer
 *  lombok.Generated
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.continuation;

import com.google.common.util.concurrent.Uninterruptibles;
import com.huawei.codegenie.chat.inline.InlineChatService;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.continuation.ArkTsCodeContinuer;
import com.huawei.codegenie.continuation.CodeContinuationUtil;
import com.huawei.codegenie.continuation.CodeContinuer;
import com.huawei.codegenie.continuation.CodeContinuerInlayManager;
import com.huawei.codegenie.continuation.ContinuationFutureFactory;
import com.huawei.codegenie.continuation.ContinueFutureFactoryListener;
import com.huawei.codegenie.continuation.accept.AcceptType;
import com.huawei.codegenie.continuation.model.CodeType;
import com.huawei.codegenie.continuation.model.ContinuationFuture;
import com.intellij.codeInsight.hint.HintManager;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.progress.ProgressIndicator;
import com.intellij.openapi.progress.Task;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Disposer;
import java.time.Duration;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;
import java.util.function.Function;
import lombok.Generated;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Service(value={Service.Level.PROJECT})
public final class CodeContinuerManager {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(CodeContinuerManager.class);
    private static final Duration TIMEOUT = Duration.ofMinutes(1L);
    private final Map<String, CodeContinuer> codeContinuerMap = new HashMap<String, CodeContinuer>();
    private final Set<SupportCondition> supportConditions = ConcurrentHashMap.newKeySet();
    private final ContinuationFutureFactory continuationFutureFactory;
    private final AtomicBoolean movingCaret = new AtomicBoolean();
    private final AtomicBoolean changingDocument = new AtomicBoolean();
    private final Project project;

    public CodeContinuerManager(Project project) {
        this.project = project;
        this.continuationFutureFactory = new ContinuationFutureFactory();
        ArkTsCodeContinuer arkTSCodeContinuer = new ArkTsCodeContinuer();
        arkTSCodeContinuer.supportLanguageNames().forEach(languageName -> this.codeContinuerMap.put((String)languageName, arkTSCodeContinuer));
        this.supportConditions.add(new InlineChatSupportCondition());
    }

    public static CodeContinuerManager getInstance(Project project) {
        return (CodeContinuerManager)project.getService(CodeContinuerManager.class);
    }

    public void continueCode(Editor editor) {
        this.continueCode(editor, null);
    }

    public void continueCode(Editor editor, ContinueFutureFactoryListener onceFactoryListener) {
        new ContinueTask(this.project, editor, onceFactoryListener).queue();
    }

    public void cancelCurrentContinuation(boolean async, boolean refreshUI) {
        this.continuationFutureFactory.releaseCurrentContinuation(async, !refreshUI ? null : () -> CodeContinuerInlayManager.getInstance(this.project).flushUI());
    }

    public boolean isSupport(Editor editor, boolean silent) {
        boolean isSupport;
        boolean bl = isSupport = CodeContinuationUtil.isSupportEditor(editor) && this.codeContinuerMap.containsKey(CodeContinuationUtil.getDisplayLanguageName(editor));
        if (!isSupport && !silent) {
            ApplicationManager.getApplication().invokeLater(() -> HintManager.getInstance().showErrorHint(editor, I18nBundle.message((String)"code.continuation.unsupported.warning", (Object[])new Object[0])));
        }
        return isSupport;
    }

    public boolean isNowSupport(Editor editor, boolean silent) {
        return CodeContinuationUtil.canContinue(this.project, editor, silent) && this.isSupport(editor, silent) && this.supportConditions.stream().allMatch(supportCondition -> supportCondition.predicate(this.project));
    }

    public boolean isMovingCaret() {
        return this.movingCaret.get();
    }

    public void moveCaret(Runnable runnable) {
        try {
            this.movingCaret.set(true);
            runnable.run();
        }
        finally {
            this.movingCaret.set(false);
        }
    }

    public boolean isChangingDocument() {
        return this.changingDocument.get();
    }

    public void changeDocument(Runnable runnable) {
        try {
            this.changingDocument.set(true);
            runnable.run();
        }
        finally {
            this.changingDocument.set(false);
        }
    }

    public CodeType canAccept(@NotNull Editor editor) {
        if (editor == null) {
            CodeContinuerManager.$$$reportNull$$$0(0);
        }
        CodeContinuerInlayManager inlayManager = CodeContinuerInlayManager.getInstance(this.project);
        if (!(this.isContinuing() && this.isNowSupport(editor, true) && inlayManager.hasInlay())) {
            return CodeType.NONE;
        }
        ContinuationFuture future = this.continuationFutureFactory.getCurrentContinuation();
        String retainCodeSnippet = future.getRetainCodeSnippet();
        if (retainCodeSnippet.isEmpty()) {
            return CodeType.NONE;
        }
        boolean multiLine = retainCodeSnippet.toString().contains("\n");
        return multiLine ? CodeType.MULTI_LINE : CodeType.ONE_LINE;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public boolean acceptCode(@NotNull Editor editor, @NotNull AcceptType type) {
        if (editor == null) {
            CodeContinuerManager.$$$reportNull$$$0(1);
        }
        if (type == null) {
            CodeContinuerManager.$$$reportNull$$$0(2);
        }
        try {
            ContinuationFuture future = this.continuationFutureFactory.getCurrentContinuation();
            boolean canAccept = this.canAccept(editor) != CodeType.NONE;
            boolean bl = canAccept && type.accept(this.project, editor, future);
            return bl;
        }
        finally {
            CodeContinuerInlayManager.getInstance(this.project).flushUI();
        }
    }

    public void addFactoryListener(ContinueFutureFactoryListener factoryListener) {
        this.continuationFutureFactory.addListener(factoryListener);
    }

    public boolean isContinuing() {
        return this.continuationFutureFactory.getCurrentContinuation() != null;
    }

    public <T> T applyFuture(Function<ContinuationFuture, T> function) {
        return Optional.ofNullable(this.continuationFutureFactory.getCurrentContinuation()).map(function).orElse(null);
    }

    private void continueCodeInner(Editor editor, ContinueFutureFactoryListener onceListener) {
        String displayLanguageName = CodeContinuationUtil.getDisplayLanguageName(editor);
        Optional.ofNullable(this.codeContinuerMap.get(displayLanguageName)).ifPresentOrElse(codeContinuer -> {
            this.cancelCurrentContinuation(false, false);
            ContinuationFuture future = this.continuationFutureFactory.createContinuation(this.project, editor, onceListener);
            future.addCompleteListener(tmpFuture -> this.cancelCurrentContinuation(false, false));
            codeContinuer.continueCode(this.project, editor, future);
            CodeContinuerInlayManager.getInstance(this.project).flushUI();
        }, () -> log.warn("not find codeContinuer for {}", (Object)displayLanguageName));
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "editor";
                break;
            }
            case 2: {
                objectArray2 = objectArray3;
                objectArray3[0] = "type";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/continuation/CodeContinuerManager";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "canAccept";
                break;
            }
            case 1: 
            case 2: {
                objectArray = objectArray2;
                objectArray2[2] = "acceptCode";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }

    public static class InlineChatSupportCondition
    implements SupportCondition {
        @Override
        public boolean predicate(Project project) {
            return !InlineChatService.getInstance((Project)project).isInlineChatShown();
        }
    }

    private static class ContinueTask
    extends Task.Backgroundable {
        private final Project project;
        private final Editor editor;
        private final ContinueFutureFactoryListener onceFactoryListener;

        private ContinueTask(Project project, Editor editor, ContinueFutureFactoryListener onceFactoryListener) {
            super(project, I18nBundle.message((String)"code.generation.task.title", (Object[])new Object[0]), true);
            this.project = project;
            this.editor = editor;
            this.onceFactoryListener = onceFactoryListener;
        }

        public void run(@NotNull ProgressIndicator progressIndicator) {
            if (progressIndicator == null) {
                ContinueTask.$$$reportNull$$$0(0);
            }
            CodeContinuerManager manager = CodeContinuerManager.getInstance(this.project);
            CountDownLatch countDownLatch = new CountDownLatch(1);
            Disposable disposable = countDownLatch::countDown;
            AtomicReference continuationFuture = new AtomicReference();
            ContinueFutureFactoryListener awaitListener = (project, tmpEditor, future) -> {
                continuationFuture.set(future);
                future.addCompleteListener(tmpFuture -> Disposer.dispose((Disposable)disposable));
                future.addChunkListener((tmpFuture, code, complete) -> {
                    if (complete) {
                        countDownLatch.countDown();
                    }
                });
            };
            ContinueFutureFactoryListener combineListener = this.onceFactoryListener == null ? awaitListener : this.onceFactoryListener.combineListener(awaitListener);
            manager.continueCodeInner(this.editor, combineListener);
            this.wait(countDownLatch, (ContinuationFuture)((Object)continuationFuture.get()), progressIndicator);
        }

        public void onThrowable(@NotNull Throwable error) {
            if (error == null) {
                ContinueTask.$$$reportNull$$$0(1);
            }
            ApplicationManager.getApplication().invokeLater(() -> HintManager.getInstance().showErrorHint(this.editor, I18nBundle.message((String)"code.generation.request.fail", (Object[])new Object[0])));
        }

        private void wait(CountDownLatch latch, ContinuationFuture future, ProgressIndicator indicator) {
            long start = System.currentTimeMillis();
            while (!Uninterruptibles.awaitUninterruptibly((CountDownLatch)latch, (long)100L, (TimeUnit)TimeUnit.MILLISECONDS)) {
                if (System.currentTimeMillis() - start <= TIMEOUT.toMillis() && !Thread.currentThread().isInterrupted() && !indicator.isCanceled()) continue;
                Optional.ofNullable(future).ifPresent(ContinuationFuture::cancel);
                break;
            }
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            Object[] objectArray;
            Object[] objectArray2;
            Object[] objectArray3 = new Object[3];
            switch (n) {
                default: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "progressIndicator";
                    break;
                }
                case 1: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "error";
                    break;
                }
            }
            objectArray2[1] = "com/huawei/codegenie/continuation/CodeContinuerManager$ContinueTask";
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[2] = "run";
                    break;
                }
                case 1: {
                    objectArray = objectArray2;
                    objectArray2[2] = "onThrowable";
                    break;
                }
            }
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }

    public static interface SupportCondition {
        public boolean predicate(Project var1);
    }
}


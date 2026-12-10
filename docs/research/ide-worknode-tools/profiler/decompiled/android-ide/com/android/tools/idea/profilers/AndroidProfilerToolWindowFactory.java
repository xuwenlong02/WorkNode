/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.tools.idea.concurrency.CoroutineUtilsKt
 *  com.android.tools.idea.flags.StudioFlags
 *  com.android.tools.profilers.taskbased.home.OpenHomeTabListener
 *  com.android.tools.profilers.taskbased.pastrecordings.OpenPastRecordingsTabListener
 *  com.android.tools.profilers.taskbased.task.CreateProfilerTaskTabListener
 *  com.android.tools.profilers.taskbased.task.OpenProfilerTaskTabListener
 *  com.android.tools.profilers.tasks.ProfilerTaskType
 *  com.android.tools.profilers.tasks.args.TaskArgs
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.application.CoroutinesKt
 *  com.intellij.openapi.project.DumbAware
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.wm.ToolWindow
 *  com.intellij.openapi.wm.ToolWindowFactory
 *  com.intellij.openapi.wm.ToolWindowManager
 *  com.intellij.openapi.wm.ex.ToolWindowManagerListener
 *  com.intellij.ui.content.Content
 *  com.intellij.ui.content.ContentFactory
 *  com.intellij.ui.content.ContentManager
 *  com.intellij.util.messages.MessageBus
 *  com.intellij.util.messages.MessageBusConnection
 *  com.intellij.util.messages.Topic
 *  icons.StudioIcons$Shell$ToolWindows
 *  kotlin.Metadata
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.CoroutineContext
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.jvm.JvmField
 *  kotlin.jvm.JvmStatic
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.Dispatchers
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.jetbrains.annotations.VisibleForTesting
 */
package com.android.tools.idea.profilers;

import com.android.tools.idea.concurrency.CoroutineUtilsKt;
import com.android.tools.idea.flags.StudioFlags;
import com.android.tools.idea.profilers.AndroidProfilerToolWindow;
import com.android.tools.idea.profilers.ToolWindowWrapperImpl;
import com.android.tools.profilers.taskbased.home.OpenHomeTabListener;
import com.android.tools.profilers.taskbased.pastrecordings.OpenPastRecordingsTabListener;
import com.android.tools.profilers.taskbased.task.CreateProfilerTaskTabListener;
import com.android.tools.profilers.taskbased.task.OpenProfilerTaskTabListener;
import com.android.tools.profilers.tasks.ProfilerTaskType;
import com.android.tools.profilers.tasks.args.TaskArgs;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.application.CoroutinesKt;
import com.intellij.openapi.project.DumbAware;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.wm.ToolWindow;
import com.intellij.openapi.wm.ToolWindowFactory;
import com.intellij.openapi.wm.ToolWindowManager;
import com.intellij.openapi.wm.ex.ToolWindowManagerListener;
import com.intellij.ui.content.Content;
import com.intellij.ui.content.ContentFactory;
import com.intellij.ui.content.ContentManager;
import com.intellij.util.messages.MessageBus;
import com.intellij.util.messages.MessageBusConnection;
import com.intellij.util.messages.Topic;
import icons.StudioIcons;
import java.util.HashMap;
import java.util.Map;
import javax.swing.JComponent;
import kotlin.Metadata;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.jvm.JvmField;
import kotlin.jvm.JvmStatic;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.Dispatchers;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.jetbrains.annotations.VisibleForTesting;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\u0018\u0000 \f2\u00020\u00012\u00020\u0002:\u0001\fB\u0007\u00a2\u0006\u0004\b\u0003\u0010\u0004J\u0018\u0010\u0005\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\b2\u0006\u0010\t\u001a\u00020\nH\u0016J\u0010\u0010\u000b\u001a\u00020\u00062\u0006\u0010\t\u001a\u00020\nH\u0016\u00a8\u0006\r"}, d2={"Lcom/android/tools/idea/profilers/AndroidProfilerToolWindowFactory;", "Lcom/intellij/openapi/project/DumbAware;", "Lcom/intellij/openapi/wm/ToolWindowFactory;", "<init>", "()V", "createToolWindowContent", "", "project", "Lcom/intellij/openapi/project/Project;", "toolWindow", "Lcom/intellij/openapi/wm/ToolWindow;", "init", "Companion", "intellij.android.profilersAndroid"})
public final class AndroidProfilerToolWindowFactory
implements DumbAware,
ToolWindowFactory {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    public static final String ID = "Android Profiler";
    @NotNull
    private static final String PROFILER_TOOL_WINDOW_TITLE = "Profiler";
    @VisibleForTesting
    @JvmField
    @NotNull
    public static final Map<Project, AndroidProfilerToolWindow> PROJECT_PROFILER_MAP = new HashMap();

    public void createToolWindowContent(@NotNull Project project, @NotNull ToolWindow toolWindow) {
        Intrinsics.checkNotNullParameter((Object)project, (String)"project");
        Intrinsics.checkNotNullParameter((Object)toolWindow, (String)"toolWindow");
        if (((Boolean)StudioFlags.PROFILER_TASK_BASED_UX.get()).booleanValue()) {
            AndroidProfilerToolWindow profilerToolWindow = AndroidProfilerToolWindowFactory.Companion.createProfilerToolWindow(project, toolWindow);
            profilerToolWindow.openHomeTab();
            profilerToolWindow.openPastRecordingsTab();
            profilerToolWindow.openHomeTab();
            toolWindow.setAvailable(true);
            MessageBusConnection messageBusConnection = project.getMessageBus().connect();
            Topic topic = ToolWindowManagerListener.TOPIC;
            Intrinsics.checkNotNullExpressionValue((Object)topic, (String)"TOPIC");
            messageBusConnection.subscribe(topic, (Object)new ToolWindowManagerListener(toolWindow, profilerToolWindow){
                final /* synthetic */ ToolWindow $toolWindow;
                final /* synthetic */ AndroidProfilerToolWindow $profilerToolWindow;
                {
                    this.$toolWindow = $toolWindow;
                    this.$profilerToolWindow = $profilerToolWindow;
                }

                public void toolWindowShown(ToolWindow shownToolWindow) {
                    Intrinsics.checkNotNullParameter((Object)shownToolWindow, (String)"shownToolWindow");
                    if (this.$toolWindow == shownToolWindow && this.$toolWindow.isVisible() && this.$toolWindow.getContentManager().isEmpty()) {
                        this.$profilerToolWindow.openHomeTab();
                        this.$profilerToolWindow.openPastRecordingsTab();
                        this.$profilerToolWindow.openHomeTab();
                    }
                }
            });
            MessageBus messageBus = project.getMessageBus();
            Disposable disposable = toolWindow.getDisposable();
            Intrinsics.checkNotNullExpressionValue((Object)disposable, (String)"getDisposable(...)");
            messageBus.connect(disposable).subscribe(CreateProfilerTaskTabListener.TOPIC, (arg_0, arg_1) -> AndroidProfilerToolWindowFactory.createToolWindowContent$lambda$0(toolWindow, profilerToolWindow, arg_0, arg_1));
            MessageBus messageBus2 = project.getMessageBus();
            Disposable disposable2 = toolWindow.getDisposable();
            Intrinsics.checkNotNullExpressionValue((Object)disposable2, (String)"getDisposable(...)");
            messageBus2.connect(disposable2).subscribe(OpenProfilerTaskTabListener.TOPIC, () -> AndroidProfilerToolWindowFactory.createToolWindowContent$lambda$1(toolWindow, profilerToolWindow));
            MessageBus messageBus3 = project.getMessageBus();
            Disposable disposable3 = toolWindow.getDisposable();
            Intrinsics.checkNotNullExpressionValue((Object)disposable3, (String)"getDisposable(...)");
            messageBus3.connect(disposable3).subscribe(OpenHomeTabListener.TOPIC, () -> AndroidProfilerToolWindowFactory.createToolWindowContent$lambda$2(toolWindow, profilerToolWindow));
            MessageBus messageBus4 = project.getMessageBus();
            Disposable disposable4 = toolWindow.getDisposable();
            Intrinsics.checkNotNullExpressionValue((Object)disposable4, (String)"getDisposable(...)");
            messageBus4.connect(disposable4).subscribe(OpenPastRecordingsTabListener.TOPIC, () -> AndroidProfilerToolWindowFactory.createToolWindowContent$lambda$3(toolWindow, profilerToolWindow));
            Disposer.register((Disposable)((Disposable)project), (Disposable)profilerToolWindow);
            return;
        }
        MessageBusConnection messageBusConnection = project.getMessageBus().connect();
        Topic topic = ToolWindowManagerListener.TOPIC;
        Intrinsics.checkNotNullExpressionValue((Object)topic, (String)"TOPIC");
        messageBusConnection.subscribe(topic, (Object)new ToolWindowManagerListener(project){
            final /* synthetic */ Project $project;
            {
                this.$project = $project;
            }

            public void stateChanged(ToolWindowManager toolWindowManager) {
                Intrinsics.checkNotNullParameter((Object)toolWindowManager, (String)"toolWindowManager");
                ToolWindow toolWindow = toolWindowManager.getToolWindow("Android Profiler");
                if (toolWindow == null) {
                    return;
                }
                ToolWindow window = toolWindow;
                AndroidProfilerToolWindow profilerToolWindow = AndroidProfilerToolWindowFactory.Companion.getProfilerToolWindow(this.$project);
                if (window.isVisible() && profilerToolWindow == null) {
                    com.android.tools.idea.profilers.AndroidProfilerToolWindowFactory$Companion.access$createContent(AndroidProfilerToolWindowFactory.Companion, this.$project, window);
                }
            }
        });
    }

    public void init(@NotNull ToolWindow toolWindow) {
        Intrinsics.checkNotNullParameter((Object)toolWindow, (String)"toolWindow");
        toolWindow.setStripeTitle(PROFILER_TOOL_WINDOW_TITLE);
        toolWindow.setShowStripeButton(true);
    }

    private static final void createToolWindowContent$lambda$0(ToolWindow $toolWindow, AndroidProfilerToolWindow $profilerToolWindow, ProfilerTaskType taskType, TaskArgs args) {
        Intrinsics.checkNotNullParameter((Object)taskType, (String)"taskType");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        Disposable disposable = $toolWindow.getDisposable();
        Intrinsics.checkNotNullExpressionValue((Object)disposable, (String)"getDisposable(...)");
        BuildersKt.launch$default((CoroutineScope)CoroutineUtilsKt.AndroidCoroutineScope$default((Disposable)disposable, null, (int)2, null), null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>($profilerToolWindow, taskType, args, $toolWindow, null){
            int label;
            final /* synthetic */ AndroidProfilerToolWindow $profilerToolWindow;
            final /* synthetic */ ProfilerTaskType $taskType;
            final /* synthetic */ TaskArgs $args;
            final /* synthetic */ ToolWindow $toolWindow;
            {
                this.$profilerToolWindow = $profilerToolWindow;
                this.$taskType = $taskType;
                this.$args = $args;
                this.$toolWindow = $toolWindow;
                super(2, $completion);
            }

            /*
             * WARNING - void declaration
             * Enabled force condition propagation
             * Lifted jumps to return sites
             */
            public final Object invokeSuspend(Object object) {
                Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)object);
                        this.label = 1;
                        Object object3 = BuildersKt.withContext((CoroutineContext)CoroutinesKt.getEDT((Dispatchers)Dispatchers.INSTANCE), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this.$profilerToolWindow, this.$taskType, this.$args, this.$toolWindow, null){
                            int label;
                            final /* synthetic */ AndroidProfilerToolWindow $profilerToolWindow;
                            final /* synthetic */ ProfilerTaskType $taskType;
                            final /* synthetic */ TaskArgs $args;
                            final /* synthetic */ ToolWindow $toolWindow;
                            {
                                this.$profilerToolWindow = $profilerToolWindow;
                                this.$taskType = $taskType;
                                this.$args = $args;
                                this.$toolWindow = $toolWindow;
                                super(2, $completion);
                            }

                            public final Object invokeSuspend(Object object) {
                                IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                switch (this.label) {
                                    case 0: {
                                        ResultKt.throwOnFailure((Object)object);
                                        this.$profilerToolWindow.createTaskTab(this.$taskType, this.$args);
                                        this.$toolWindow.activate(null);
                                        return Unit.INSTANCE;
                                    }
                                }
                                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                            }

                            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                                return (Continuation)new /* invalid duplicate definition of identical inner class */;
                            }

                            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                            }
                        }), (Continuation)((Continuation)this));
                        if (object3 != object2) return Unit.INSTANCE;
                        return object2;
                    }
                    case 1: {
                        void $result;
                        ResultKt.throwOnFailure((Object)$result);
                        Object object3 = $result;
                        return Unit.INSTANCE;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)3, null);
    }

    private static final void createToolWindowContent$lambda$1(ToolWindow $toolWindow, AndroidProfilerToolWindow $profilerToolWindow) {
        Disposable disposable = $toolWindow.getDisposable();
        Intrinsics.checkNotNullExpressionValue((Object)disposable, (String)"getDisposable(...)");
        BuildersKt.launch$default((CoroutineScope)CoroutineUtilsKt.AndroidCoroutineScope$default((Disposable)disposable, null, (int)2, null), null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>($profilerToolWindow, $toolWindow, null){
            int label;
            final /* synthetic */ AndroidProfilerToolWindow $profilerToolWindow;
            final /* synthetic */ ToolWindow $toolWindow;
            {
                this.$profilerToolWindow = $profilerToolWindow;
                this.$toolWindow = $toolWindow;
                super(2, $completion);
            }

            /*
             * WARNING - void declaration
             * Enabled force condition propagation
             * Lifted jumps to return sites
             */
            public final Object invokeSuspend(Object object) {
                Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)object);
                        this.label = 1;
                        Object object3 = BuildersKt.withContext((CoroutineContext)CoroutinesKt.getEDT((Dispatchers)Dispatchers.INSTANCE), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this.$profilerToolWindow, this.$toolWindow, null){
                            int label;
                            final /* synthetic */ AndroidProfilerToolWindow $profilerToolWindow;
                            final /* synthetic */ ToolWindow $toolWindow;
                            {
                                this.$profilerToolWindow = $profilerToolWindow;
                                this.$toolWindow = $toolWindow;
                                super(2, $completion);
                            }

                            public final Object invokeSuspend(Object object) {
                                IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                switch (this.label) {
                                    case 0: {
                                        ResultKt.throwOnFailure((Object)object);
                                        this.$profilerToolWindow.openTaskTab();
                                        this.$toolWindow.activate(null);
                                        return Unit.INSTANCE;
                                    }
                                }
                                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                            }

                            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                                return (Continuation)new /* invalid duplicate definition of identical inner class */;
                            }

                            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                            }
                        }), (Continuation)((Continuation)this));
                        if (object3 != object2) return Unit.INSTANCE;
                        return object2;
                    }
                    case 1: {
                        void $result;
                        ResultKt.throwOnFailure((Object)$result);
                        Object object3 = $result;
                        return Unit.INSTANCE;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)3, null);
    }

    private static final void createToolWindowContent$lambda$2(ToolWindow $toolWindow, AndroidProfilerToolWindow $profilerToolWindow) {
        Disposable disposable = $toolWindow.getDisposable();
        Intrinsics.checkNotNullExpressionValue((Object)disposable, (String)"getDisposable(...)");
        BuildersKt.launch$default((CoroutineScope)CoroutineUtilsKt.AndroidCoroutineScope$default((Disposable)disposable, null, (int)2, null), null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>($profilerToolWindow, $toolWindow, null){
            int label;
            final /* synthetic */ AndroidProfilerToolWindow $profilerToolWindow;
            final /* synthetic */ ToolWindow $toolWindow;
            {
                this.$profilerToolWindow = $profilerToolWindow;
                this.$toolWindow = $toolWindow;
                super(2, $completion);
            }

            /*
             * WARNING - void declaration
             * Enabled force condition propagation
             * Lifted jumps to return sites
             */
            public final Object invokeSuspend(Object object) {
                Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)object);
                        this.label = 1;
                        Object object3 = BuildersKt.withContext((CoroutineContext)CoroutinesKt.getEDT((Dispatchers)Dispatchers.INSTANCE), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this.$profilerToolWindow, this.$toolWindow, null){
                            int label;
                            final /* synthetic */ AndroidProfilerToolWindow $profilerToolWindow;
                            final /* synthetic */ ToolWindow $toolWindow;
                            {
                                this.$profilerToolWindow = $profilerToolWindow;
                                this.$toolWindow = $toolWindow;
                                super(2, $completion);
                            }

                            public final Object invokeSuspend(Object object) {
                                IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                switch (this.label) {
                                    case 0: {
                                        ResultKt.throwOnFailure((Object)object);
                                        this.$profilerToolWindow.openHomeTab();
                                        this.$toolWindow.activate(null);
                                        return Unit.INSTANCE;
                                    }
                                }
                                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                            }

                            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                                return (Continuation)new /* invalid duplicate definition of identical inner class */;
                            }

                            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                            }
                        }), (Continuation)((Continuation)this));
                        if (object3 != object2) return Unit.INSTANCE;
                        return object2;
                    }
                    case 1: {
                        void $result;
                        ResultKt.throwOnFailure((Object)$result);
                        Object object3 = $result;
                        return Unit.INSTANCE;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)3, null);
    }

    private static final void createToolWindowContent$lambda$3(ToolWindow $toolWindow, AndroidProfilerToolWindow $profilerToolWindow) {
        Disposable disposable = $toolWindow.getDisposable();
        Intrinsics.checkNotNullExpressionValue((Object)disposable, (String)"getDisposable(...)");
        BuildersKt.launch$default((CoroutineScope)CoroutineUtilsKt.AndroidCoroutineScope$default((Disposable)disposable, null, (int)2, null), null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>($profilerToolWindow, $toolWindow, null){
            int label;
            final /* synthetic */ AndroidProfilerToolWindow $profilerToolWindow;
            final /* synthetic */ ToolWindow $toolWindow;
            {
                this.$profilerToolWindow = $profilerToolWindow;
                this.$toolWindow = $toolWindow;
                super(2, $completion);
            }

            /*
             * WARNING - void declaration
             * Enabled force condition propagation
             * Lifted jumps to return sites
             */
            public final Object invokeSuspend(Object object) {
                Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)object);
                        this.label = 1;
                        Object object3 = BuildersKt.withContext((CoroutineContext)CoroutinesKt.getEDT((Dispatchers)Dispatchers.INSTANCE), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this.$profilerToolWindow, this.$toolWindow, null){
                            int label;
                            final /* synthetic */ AndroidProfilerToolWindow $profilerToolWindow;
                            final /* synthetic */ ToolWindow $toolWindow;
                            {
                                this.$profilerToolWindow = $profilerToolWindow;
                                this.$toolWindow = $toolWindow;
                                super(2, $completion);
                            }

                            public final Object invokeSuspend(Object object) {
                                IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                switch (this.label) {
                                    case 0: {
                                        ResultKt.throwOnFailure((Object)object);
                                        this.$profilerToolWindow.openPastRecordingsTab();
                                        this.$toolWindow.activate(null);
                                        return Unit.INSTANCE;
                                    }
                                }
                                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                            }

                            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                                return (Continuation)new /* invalid duplicate definition of identical inner class */;
                            }

                            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                            }
                        }), (Continuation)((Continuation)this));
                        if (object3 != object2) return Unit.INSTANCE;
                        return object2;
                    }
                    case 1: {
                        void $result;
                        ResultKt.throwOnFailure((Object)$result);
                        Object object3 = $result;
                        return Unit.INSTANCE;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)3, null);
    }

    @JvmStatic
    @Nullable
    public static final AndroidProfilerToolWindow getProfilerToolWindow(@NotNull Project project) {
        return Companion.getProfilerToolWindow(project);
    }

    @JvmStatic
    public static final boolean isProfilerToolWindowInitialized(@NotNull Project project) {
        return Companion.isProfilerToolWindowInitialized(project);
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000:\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0010%\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0002\b\u0002\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0018\u0010\u000b\u001a\u00020\f2\u0006\u0010\r\u001a\u00020\t2\u0006\u0010\u000e\u001a\u00020\u000fH\u0002J\u0018\u0010\u0010\u001a\u00020\n2\u0006\u0010\r\u001a\u00020\t2\u0006\u0010\u000e\u001a\u00020\u000fH\u0002J\u0012\u0010\u0011\u001a\u0004\u0018\u00010\n2\u0006\u0010\r\u001a\u00020\tH\u0007J\u0010\u0010\u0012\u001a\u00020\u00132\u0006\u0010\r\u001a\u00020\tH\u0007J\u000e\u0010\u0014\u001a\u00020\f2\u0006\u0010\u000e\u001a\u00020\u000fR\u000e\u0010\u0004\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0005X\u0082T\u00a2\u0006\u0002\n\u0000R\u001c\u0010\u0007\u001a\u000e\u0012\u0004\u0012\u00020\t\u0012\u0004\u0012\u00020\n0\b8\u0006X\u0087\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0015"}, d2={"Lcom/android/tools/idea/profilers/AndroidProfilerToolWindowFactory$Companion;", "", "<init>", "()V", "ID", "", "PROFILER_TOOL_WINDOW_TITLE", "PROJECT_PROFILER_MAP", "", "Lcom/intellij/openapi/project/Project;", "Lcom/android/tools/idea/profilers/AndroidProfilerToolWindow;", "createContent", "", "project", "toolWindow", "Lcom/intellij/openapi/wm/ToolWindow;", "createProfilerToolWindow", "getProfilerToolWindow", "isProfilerToolWindowInitialized", "", "removeContent", "intellij.android.profilersAndroid"})
    public static final class Companion {
        private Companion() {
        }

        private final void createContent(Project project, ToolWindow toolWindow) {
            AndroidProfilerToolWindow view = this.createProfilerToolWindow(project, toolWindow);
            ContentFactory contentFactory = ContentFactory.getInstance();
            Content content2 = contentFactory.createContent((JComponent)view.getProfilersPanel(), "", false);
            Intrinsics.checkNotNullExpressionValue((Object)content2, (String)"createContent(...)");
            Content content3 = content2;
            content3.setCloseable(false);
            Disposer.register((Disposable)((Disposable)project), (Disposable)view);
            toolWindow.getContentManager().addContent(content3);
            toolWindow.show(null);
        }

        private final AndroidProfilerToolWindow createProfilerToolWindow(Project project, ToolWindow toolWindow) {
            ToolWindowWrapperImpl wrapper = new ToolWindowWrapperImpl(project, toolWindow);
            AndroidProfilerToolWindow profilerToolWindow = new AndroidProfilerToolWindow(wrapper, project);
            toolWindow.setIcon(StudioIcons.Shell.ToolWindows.ANDROID_PROFILER);
            PROJECT_PROFILER_MAP.put(project, profilerToolWindow);
            Disposer.register((Disposable)profilerToolWindow, () -> Companion.createProfilerToolWindow$lambda$0(project));
            return profilerToolWindow;
        }

        @JvmStatic
        @Nullable
        public final AndroidProfilerToolWindow getProfilerToolWindow(@NotNull Project project) {
            Intrinsics.checkNotNullParameter((Object)project, (String)"project");
            ToolWindow toolWindow = ToolWindowManager.Companion.getInstance(project).getToolWindow(AndroidProfilerToolWindowFactory.ID);
            if (toolWindow == null) {
                return null;
            }
            ToolWindow window = toolWindow;
            ContentManager contentManager = window.getContentManager();
            Intrinsics.checkNotNullExpressionValue((Object)contentManager, (String)"getContentManager(...)");
            ContentManager contentManager2 = contentManager;
            return contentManager2.getContentCount() == 0 ? null : PROJECT_PROFILER_MAP.get(project);
        }

        @JvmStatic
        public final boolean isProfilerToolWindowInitialized(@NotNull Project project) {
            Intrinsics.checkNotNullParameter((Object)project, (String)"project");
            return PROJECT_PROFILER_MAP.containsKey(project);
        }

        public final void removeContent(@NotNull ToolWindow toolWindow) {
            Intrinsics.checkNotNullParameter((Object)toolWindow, (String)"toolWindow");
            if (toolWindow.getContentManager().getContentCount() > 0) {
                toolWindow.getContentManager().removeAllContents(true);
            }
        }

        private static final void createProfilerToolWindow$lambda$0(Project $project) {
            PROJECT_PROFILER_MAP.remove($project);
        }

        public static final /* synthetic */ void access$createContent(Companion $this, Project project, ToolWindow toolWindow) {
            $this.createContent(project, toolWindow);
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}


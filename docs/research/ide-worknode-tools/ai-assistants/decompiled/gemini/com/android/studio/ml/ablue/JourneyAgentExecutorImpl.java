/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.notification.Notification
 *  com.intellij.notification.NotificationGroup
 *  com.intellij.notification.NotificationGroupManager
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.vfs.VirtualFile
 *  kotlin.Metadata
 *  kotlin.NoWhenBranchMatchedException
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.SetsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.CoroutineContext
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineDispatcher
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.Dispatchers
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.ablue;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.StudioGeminiBundle;
import com.android.studio.ml.ablue.JourneyAgentExecutorImpl;
import com.android.studio.ml.ablue.JourneyAgentExecutorImplKt;
import com.android.studio.ml.ablue.JourneyExecutionTool;
import com.android.studio.ml.bot.BotToolWindowService;
import com.android.studio.ml.bot.StudioBotFlags;
import com.android.studio.ml.journeys.run.JourneyAgentExecutor;
import com.android.tools.idea.studiobot.configuration.ContextSharingSettingsProvider;
import com.android.tools.idea.studiobot.prompts.Prompt;
import com.android.tools.idea.studiobot.prompts.PromptBuilder;
import com.android.tools.idea.studiobot.prompts.impl.PromptBuilderImpl;
import com.google.aiplugin.agents.InvocationContext;
import com.google.aiplugin.agents.LlmAgent;
import com.google.aiplugin.agents.PathUtilsKt;
import com.google.aiplugin.agents.Tool;
import com.google.aiplugin.agents.ToolsProvider;
import com.google.aiplugin.agents.prompts.PromptProvider;
import com.google.studiobot.agentsdk.agents.AgentConfigurations;
import com.google.studiobot.datamodel.tools.ToolSetId;
import com.google.studiobot.ui.api.ChatInToolWindowResult;
import com.google.studiobot.ui.api.ChatInteractionService;
import com.google.studiobot.ui.api.ConversationTarget;
import com.intellij.notification.Notification;
import com.intellij.notification.NotificationGroup;
import com.intellij.notification.NotificationGroupManager;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.vfs.VirtualFile;
import java.util.Collection;
import java.util.Iterator;
import java.util.List;
import java.util.Set;
import kotlin.Metadata;
import kotlin.NoWhenBranchMatchedException;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.collections.SetsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineDispatcher;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.Dispatchers;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000L\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0007\b\u0007\u0018\u00002\u00020\u0001B6\u0012\b\b\u0002\u0010\u0002\u001a\u00020\u0003\u0012#\b\u0002\u0010\u0004\u001a\u001d\u0012\u0013\u0012\u00110\u0006\u00a2\u0006\f\b\u0007\u0012\b\b\b\u0012\u0004\b\b(\t\u0012\u0004\u0012\u00020\n0\u0005\u00a2\u0006\u0004\b\u000b\u0010\fJ8\u0010\r\u001a\u00020\u000e2\u0006\u0010\t\u001a\u00020\u00062\u0006\u0010\u000f\u001a\u00020\u00102\f\u0010\u0011\u001a\b\u0012\u0004\u0012\u00020\u00130\u00122\b\u0010\u0014\u001a\u0004\u0018\u00010\u00152\u0006\u0010\u0016\u001a\u00020\u0017H\u0016J0\u0010\u0018\u001a\u00020\u000e2\u0006\u0010\t\u001a\u00020\u00062\f\u0010\u0011\u001a\b\u0012\u0004\u0012\u00020\u00130\u00122\b\u0010\u0014\u001a\u0004\u0018\u00010\u00152\u0006\u0010\u0016\u001a\u00020\u0017H\u0002J8\u0010\u0019\u001a\u00020\u000e2\u0006\u0010\t\u001a\u00020\u00062\u0006\u0010\u001a\u001a\u00020\u00102\f\u0010\u0011\u001a\b\u0012\u0004\u0012\u00020\u00130\u00122\b\u0010\u0014\u001a\u0004\u0018\u00010\u00152\u0006\u0010\u0016\u001a\u00020\u0017H\u0002J \u0010\u001b\u001a\u00020\u000e2\u0006\u0010\t\u001a\u00020\u00062\u0006\u0010\u001c\u001a\u00020\u00132\u0006\u0010\u001d\u001a\u00020\u0013H\u0002R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R)\u0010\u0004\u001a\u001d\u0012\u0013\u0012\u00110\u0006\u00a2\u0006\f\b\u0007\u0012\b\b\b\u0012\u0004\b\b(\t\u0012\u0004\u0012\u00020\n0\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u001e"}, d2={"Lcom/android/studio/ml/ablue/JourneyAgentExecutorImpl;", "Lcom/android/studio/ml/journeys/run/JourneyAgentExecutor;", "mainDispatcher", "Lkotlinx/coroutines/CoroutineDispatcher;", "chatInteractionServiceProvider", "Lkotlin/Function1;", "Lcom/intellij/openapi/project/Project;", "Lkotlin/ParameterName;", "name", "project", "Lcom/google/studiobot/ui/api/ChatInteractionService;", "<init>", "(Lkotlinx/coroutines/CoroutineDispatcher;Lkotlin/jvm/functions/Function1;)V", "execute", "", "scope", "Lkotlinx/coroutines/CoroutineScope;", "actions", "", "", "virtualFile", "Lcom/intellij/openapi/vfs/VirtualFile;", "launchApp", "", "runV1Agent", "runV2Agent", "coroutineScope", "showErrorNotification", "title", "description", "aiplugin.android"})
@StabilityInferred(parameters=0)
@SourceDebugExtension(value={"SMAP\nJourneyAgentExecutorImpl.kt\nKotlin\n*S Kotlin\n*F\n+ 1 JourneyAgentExecutorImpl.kt\ncom/android/studio/ml/ablue/JourneyAgentExecutorImpl\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,167:1\n1#2:168\n*E\n"})
public final class JourneyAgentExecutorImpl
implements JourneyAgentExecutor {
    @NotNull
    private final CoroutineDispatcher mainDispatcher;
    @NotNull
    private final Function1<Project, ChatInteractionService> chatInteractionServiceProvider;
    public static final int $stable = 8;

    public JourneyAgentExecutorImpl(@NotNull CoroutineDispatcher mainDispatcher, @NotNull Function1<? super Project, ? extends ChatInteractionService> chatInteractionServiceProvider) {
        Intrinsics.checkNotNullParameter((Object)mainDispatcher, (String)"mainDispatcher");
        Intrinsics.checkNotNullParameter(chatInteractionServiceProvider, (String)"chatInteractionServiceProvider");
        this.mainDispatcher = mainDispatcher;
        this.chatInteractionServiceProvider = chatInteractionServiceProvider;
    }

    public /* synthetic */ JourneyAgentExecutorImpl(CoroutineDispatcher coroutineDispatcher, Function1 function1, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 1) != 0) {
            coroutineDispatcher = (CoroutineDispatcher)Dispatchers.getMain();
        }
        if ((n & 2) != 0) {
            function1 = JourneyAgentExecutorImpl::_init_$lambda$0;
        }
        this(coroutineDispatcher, (Function1<? super Project, ? extends ChatInteractionService>)function1);
    }

    @Override
    public void execute(@NotNull Project project2, @NotNull CoroutineScope scope, @NotNull List<String> actions, @Nullable VirtualFile virtualFile2, boolean launchApp) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter((Object)scope, (String)"scope");
        Intrinsics.checkNotNullParameter(actions, (String)"actions");
        if (actions.isEmpty()) {
            return;
        }
        if (StudioBotFlags.Companion.getInstance().isV2UiEnabled()) {
            this.runV2Agent(project2, scope, actions, virtualFile2, launchApp);
        } else {
            this.runV1Agent(project2, actions, virtualFile2, launchApp);
        }
    }

    private final void runV1Agent(Project project2, List<String> actions, VirtualFile virtualFile2, boolean launchApp) {
        Object object;
        block3: {
            String stepCount;
            block2: {
                stepCount = actions.size() + " " + StringUtil.pluralize((String)"step", (int)actions.size());
                object = virtualFile2;
                if (object == null) break block2;
                VirtualFile it = object;
                boolean bl = false;
                String string = "Run Journey: " + it.getName() + " (" + stepCount + ")";
                object = string;
                if (string != null) break block3;
            }
            object = "Run Journey (" + stepCount + ")";
        }
        Object displayText = object;
        Set<Tool<?>> set = ToolsProvider.Companion.getTools(project2);
        Set set2 = SetsKt.setOf((Object)new JourneyExecutionTool(null, null, 3, null));
        PromptProvider promptProvider = new PromptProvider(launchApp, actions, virtualFile2, project2){
            final /* synthetic */ boolean $launchApp;
            final /* synthetic */ List<String> $actions;
            final /* synthetic */ VirtualFile $virtualFile;
            final /* synthetic */ Project $project;
            {
                this.$launchApp = $launchApp;
                this.$actions = $actions;
                this.$virtualFile = $virtualFile;
                this.$project = $project;
            }

            /*
             * WARNING - void declaration
             * Enabled aggressive block sorting
             */
            public Object prompt(InvocationContext context2, Continuation<? super Prompt> $completion) {
                boolean usedAnyFiles$iv;
                Prompt prompt$iv;
                void project$iv;
                block10: {
                    boolean bl;
                    boolean bl2;
                    Iterable $this$any$iv$iv;
                    block13: {
                        Project project2 = context2.getProject();
                        boolean bl3 = this.$launchApp;
                        List<String> list = this.$actions;
                        VirtualFile virtualFile2 = this.$virtualFile;
                        Project project3 = this.$project;
                        Object existingPrompt$iv = null;
                        boolean $i$f$buildPrompt = false;
                        PromptBuilderImpl builder$iv = new PromptBuilderImpl((Project)project$iv);
                        PromptBuilderImpl promptBuilderImpl = builder$iv;
                        PromptBuilder $this$prompt_u24lambda_u240 = promptBuilderImpl;
                        boolean bl4 = false;
                        $this$prompt_u24lambda_u240.systemMessage((Function1<? super PromptBuilder.MessageBuilder, Unit>)((Function1)arg_0 -> runV1Agent.1.prompt$lambda$0$0(bl3, arg_0)));
                        $this$prompt_u24lambda_u240.userMessage((Function1<? super PromptBuilder.UserMessageBuilder, Unit>)((Function1)arg_0 -> runV1Agent.1.prompt$lambda$0$1(list, virtualFile2, project3, arg_0)));
                        prompt$iv = promptBuilderImpl.build();
                        $this$any$iv$iv = prompt$iv.getMessages();
                        boolean $i$f$any = false;
                        if (!($this$any$iv$iv instanceof Collection) || !((Collection)$this$any$iv$iv).isEmpty()) break block13;
                        bl2 = false;
                        break block10;
                    }
                    Iterator<T> iterator = $this$any$iv$iv.iterator();
                    do {
                        block18: {
                            block17: {
                                boolean bl5;
                                block12: {
                                    boolean bl6;
                                    boolean $i$f$any;
                                    Iterable $this$any$iv$iv2;
                                    Prompt.Message it$iv;
                                    block11: {
                                        Iterator<T> iterator2;
                                        block16: {
                                            block14: {
                                                block15: {
                                                    if (!iterator.hasNext()) break block14;
                                                    T element$iv$iv = iterator.next();
                                                    it$iv = (Prompt.Message)element$iv$iv;
                                                    boolean bl7 = false;
                                                    $this$any$iv$iv2 = it$iv.getChunks();
                                                    $i$f$any = false;
                                                    if (!($this$any$iv$iv2 instanceof Collection) || !((Collection)$this$any$iv$iv2).isEmpty()) break block15;
                                                    bl6 = false;
                                                    break block11;
                                                }
                                                iterator2 = $this$any$iv$iv2.iterator();
                                                break block16;
                                            }
                                            bl2 = false;
                                            break block10;
                                        }
                                        while (iterator2.hasNext()) {
                                            T element$iv$iv = iterator2.next();
                                            Prompt.Chunk chunk$iv = (Prompt.Chunk)element$iv$iv;
                                            boolean bl8 = false;
                                            boolean bl9 = !chunk$iv.getFilesUsed().isEmpty();
                                            if (!bl9) continue;
                                            bl6 = true;
                                            break block11;
                                        }
                                        bl6 = false;
                                    }
                                    if (bl6) break block17;
                                    if (!(it$iv instanceof Prompt.ContextMessage)) break block18;
                                    $this$any$iv$iv2 = ((Prompt.ContextMessage)it$iv).getFiles();
                                    $i$f$any = false;
                                    if ($this$any$iv$iv2 instanceof Collection && ((Collection)$this$any$iv$iv2).isEmpty()) {
                                        bl5 = false;
                                    } else {
                                        for (T element$iv$iv : $this$any$iv$iv2) {
                                            Prompt.ContextFile file$iv = (Prompt.ContextFile)element$iv$iv;
                                            boolean bl10 = false;
                                            if (!(!file$iv.getAttachedByUser())) continue;
                                            bl5 = true;
                                            break block12;
                                        }
                                        bl5 = false;
                                    }
                                }
                                if (!bl5) break block18;
                            }
                            bl = true;
                            continue;
                        }
                        bl = false;
                    } while (!bl);
                    bl2 = usedAnyFiles$iv = true;
                }
                if (usedAnyFiles$iv && !ContextSharingSettingsProvider.Companion.isContextSharingAllowed((Project)project$iv)) {
                    boolean bl = false;
                    String string = "User has not enabled context sharing. This setting must be checked before building a prompt that used any files as context.";
                    throw new IllegalStateException(string.toString());
                }
                return prompt$iv;
            }

            private static final Unit prompt$lambda$0$0(boolean $launchApp, PromptBuilder.MessageBuilder $this$systemMessage) {
                Intrinsics.checkNotNullParameter((Object)$this$systemMessage, (String)"$this$systemMessage");
                PromptBuilder.MessageBuilder.text$default($this$systemMessage, JourneyAgentExecutorImplKt.access$getJOURNEY_V1_AGENT_PROMPT$p(), CollectionsKt.emptyList(), null, null, 12, null);
                if ($launchApp) {
                    PromptBuilder.MessageBuilder.text$default($this$systemMessage, "Please launch the app first.", CollectionsKt.emptyList(), null, null, 12, null);
                } else {
                    PromptBuilder.MessageBuilder.text$default($this$systemMessage, "Perform the actions on the current running app on the device. DO NOT BUILD OR RUN ANY APPS.", CollectionsKt.emptyList(), null, null, 12, null);
                }
                return Unit.INSTANCE;
            }

            private static final Unit prompt$lambda$0$1(List $actions, VirtualFile $virtualFile, Project $project, PromptBuilder.UserMessageBuilder $this$userMessage) {
                Intrinsics.checkNotNullParameter((Object)$this$userMessage, (String)"$this$userMessage");
                PromptBuilder.MessageBuilder.text$default($this$userMessage, "Run the Journey containing the following actions: " + $actions, SetsKt.setOfNotNull((Object)$virtualFile), null, null, 12, null);
                if ($virtualFile != null) {
                    PromptBuilder.MessageBuilder.text$default($this$userMessage, "The journey is defined in: " + PathUtilsKt.projectRelativePath($virtualFile, $project), CollectionsKt.emptyList(), null, null, 12, null);
                }
                return Unit.INSTANCE;
            }
        };
        BotToolWindowService.runAgentOnPinnedSession$default(BotToolWindowService.Companion.getInstance(project2), new LlmAgent(promptProvider, set, set2, null, false, null, 56, null), (String)displayText, "Journey File Execution.", null, null, null, false, 120, null);
    }

    private final void runV2Agent(Project project2, CoroutineScope coroutineScope, List<String> actions, VirtualFile virtualFile2, boolean launchApp) {
        BuildersKt.launch$default((CoroutineScope)coroutineScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, project2, virtualFile2, actions, launchApp, null){
            int label;
            final /* synthetic */ JourneyAgentExecutorImpl this$0;
            final /* synthetic */ Project $project;
            final /* synthetic */ VirtualFile $virtualFile;
            final /* synthetic */ List<String> $actions;
            final /* synthetic */ boolean $launchApp;
            {
                this.this$0 = $receiver;
                this.$project = $project;
                this.$virtualFile = $virtualFile;
                this.$actions = $actions;
                this.$launchApp = $launchApp;
                super(2, $completion);
            }

            /*
             * Unable to fully structure code
             * Could not resolve type clashes
             */
            public final Object invokeSuspend(Object var1_1) {
                var16_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)var1_1);
                        var3_3 = this.$virtualFile;
                        var4_4 = this.$project;
                        var5_5 /* !! */  = this.$actions;
                        var6_6 = this.$launchApp;
                        $this$invokeSuspend_u24lambda_u240 = var7_7 = new StringBuilder();
                        $i$a$-buildString-JourneyAgentExecutorImpl$runV2Agent$1$query$1 = false;
                        if (var3_3 != null) {
                            $this$invokeSuspend_u24lambda_u240.append("Run the Journey defined in " + PathUtilsKt.projectRelativePath(var3_3, var4_4) + ".").append('\n');
                        } else {
                            $this$invokeSuspend_u24lambda_u240.append("Run the Journey containing the following actions:").append('\n');
                            $this$forEach$iv = var5_5 /* !! */ ;
                            $i$f$forEach = false;
                            for (T element$iv : $this$forEach$iv) {
                                it = (String)element$iv;
                                $i$a$-forEach-JourneyAgentExecutorImpl$runV2Agent$1$query$1$1 = false;
                                $this$invokeSuspend_u24lambda_u240.append("- " + it).append('\n');
                            }
                        }
                        if (!var6_6) {
                            $this$invokeSuspend_u24lambda_u240.append('\n');
                            $this$invokeSuspend_u24lambda_u240.append("Perform the actions on the current running app on the device. DO NOT BUILD OR RUN ANY APPS.").append('\n');
                        }
                        query = var7_7.toString();
                        chatInteractionService = (ChatInteractionService)JourneyAgentExecutorImpl.access$getChatInteractionServiceProvider$p(this.this$0).invoke((Object)this.$project);
                        this.label = 1;
                        v0 = BuildersKt.withContext((CoroutineContext)((CoroutineContext)JourneyAgentExecutorImpl.access$getMainDispatcher$p(this.this$0)), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super ChatInToolWindowResult>, Object>(chatInteractionService, query, null){
                            int label;
                            final /* synthetic */ ChatInteractionService $chatInteractionService;
                            final /* synthetic */ String $query;
                            {
                                this.$chatInteractionService = $chatInteractionService;
                                this.$query = $query;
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
                                        Object object3 = ChatInteractionService.submitQueryInToolWindow$default(this.$chatInteractionService, this.$query, null, null, new ConversationTarget.NewConversation(AgentConfigurations.customAgent$default(AgentConfigurations.INSTANCE, null, SetsKt.plus(ToolSetId.Companion.getDefaultAgentToolList(), (Object)ToolSetId.RUN_JOURNEY), null, false, false, null, null, 125, null), null, 2, null), (Continuation)this, 6, null);
                                        if (object3 != object2) return object3;
                                        return object2;
                                    }
                                    case 1: {
                                        void $result;
                                        ResultKt.throwOnFailure((Object)$result);
                                        Object object3 = $result;
                                        return object3;
                                    }
                                }
                                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                            }

                            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                                return (Continuation)new /* invalid duplicate definition of identical inner class */;
                            }

                            public final Object invoke(CoroutineScope p1, Continuation<? super ChatInToolWindowResult> p2) {
                                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                            }
                        }), (Continuation)((Continuation)this));
                        if (v0 == var16_2) {
                            return var16_2;
                        }
                        ** GOTO lbl42
                    }
                    case 1: {
                        ResultKt.throwOnFailure((Object)$result);
                        v0 = $result;
lbl42:
                        // 2 sources

                        if ((result = (ChatInToolWindowResult)v0) instanceof ChatInToolWindowResult.RequestNotSubmitted) {
                            var5_5 /* !! */  = ((ChatInToolWindowResult.RequestNotSubmitted)result).getReason();
                            if (runV2Agent.WhenMappings.$EnumSwitchMapping$0[var5_5 /* !! */ .ordinal()] == 1) {
                                JourneyAgentExecutorImpl.access$showErrorNotification(this.this$0, this.$project, StudioGeminiBundle.Companion.message("journeys.agent.no.model.error.title", new Object[0]), StudioGeminiBundle.Companion.message("journeys.agent.no.model.error.description", new Object[0]));
                            } else {
                                throw new NoWhenBranchMatchedException();
                            }
                        }
                        return Unit.INSTANCE;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)3, null);
    }

    private final void showErrorNotification(Project project2, String title, String description) {
        block0: {
            Notification notification;
            NotificationGroup notificationGroup = NotificationGroupManager.getInstance().getNotificationGroup("Gemini");
            if (notificationGroup == null || (notification = notificationGroup.createNotification(title, description, NotificationType.ERROR)) == null) break block0;
            notification.notify(project2);
        }
    }

    private static final ChatInteractionService _init_$lambda$0(Project project2) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        return ChatInteractionService.Companion.getInstance(project2);
    }

    public JourneyAgentExecutorImpl() {
        this(null, null, 3, null);
    }

    public static final /* synthetic */ Function1 access$getChatInteractionServiceProvider$p(JourneyAgentExecutorImpl $this) {
        return $this.chatInteractionServiceProvider;
    }

    public static final /* synthetic */ CoroutineDispatcher access$getMainDispatcher$p(JourneyAgentExecutorImpl $this) {
        return $this.mainDispatcher;
    }

    public static final /* synthetic */ void access$showErrorNotification(JourneyAgentExecutorImpl $this, Project project2, String title, String description) {
        $this.showErrorNotification(project2, title, description);
    }
}


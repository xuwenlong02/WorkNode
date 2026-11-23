/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.VirtualFile
 *  kotlin.Metadata
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.designer.compose.preview.agents;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.designer.compose.preview.agents.UiToolsSkillsV1ToolKt;
import com.android.studio.ml.designer.compose.preview.agents.prompts.PromptManager;
import com.android.studio.ml.device.AdbPullToolV1Kt;
import com.android.tools.idea.studiobot.configuration.ContextSharingSettingsProvider;
import com.android.tools.idea.studiobot.prompts.Prompt;
import com.android.tools.idea.studiobot.prompts.PromptBuilder;
import com.android.tools.idea.studiobot.prompts.impl.PromptBuilderImpl;
import com.google.aiplugin.agents.InvocationContext;
import com.google.aiplugin.agents.LlmAgent;
import com.google.aiplugin.agents.ToolsProvider;
import com.google.aiplugin.agents.prompts.PromptProvider;
import com.google.aiplugin.agents.prompts.SystemPrompt;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.VirtualFile;
import java.util.Collection;
import java.util.Iterator;
import kotlin.Metadata;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001e\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0005\b\u0007\u0018\u0000 \u000b2\u00020\u0001:\u0002\n\u000bB#\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\b\b\u0002\u0010\u0004\u001a\u00020\u0005\u0012\b\b\u0002\u0010\u0006\u001a\u00020\u0007\u00a2\u0006\u0004\b\b\u0010\t\u00a8\u0006\f"}, d2={"Lcom/android/studio/ml/designer/compose/preview/agents/GenerateScreenshotTestAgent;", "Lcom/google/aiplugin/agents/LlmAgent;", "project", "Lcom/intellij/openapi/project/Project;", "promptManager", "Lcom/android/studio/ml/designer/compose/preview/agents/prompts/PromptManager;", "outputDirectory", "", "<init>", "(Lcom/intellij/openapi/project/Project;Lcom/android/studio/ml/designer/compose/preview/agents/prompts/PromptManager;Ljava/lang/String;)V", "ScreenshotTestPromptProvider", "Companion", "aiplugin.android"})
@StabilityInferred(parameters=0)
public final class GenerateScreenshotTestAgent
extends LlmAgent {
    @NotNull
    public static final Companion Companion = new Companion(null);
    public static final int $stable = 8;

    public GenerateScreenshotTestAgent(@NotNull Project project2, @NotNull PromptManager promptManager, @NotNull String outputDirectory) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter((Object)promptManager, (String)"promptManager");
        Intrinsics.checkNotNullParameter((Object)outputDirectory, (String)"outputDirectory");
        super(new ScreenshotTestPromptProvider(promptManager, outputDirectory), AdbPullToolV1Kt.withAdbPullToolV1(UiToolsSkillsV1ToolKt.withUiToolsSkillTool$default(ToolsProvider.Companion.getTools(project2), null, 1, null)), null, null, false, null, 60, null);
    }

    public /* synthetic */ GenerateScreenshotTestAgent(Project project2, PromptManager promptManager, String string, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 2) != 0) {
            promptManager = PromptManager.Companion.getInstance();
        }
        if ((n & 4) != 0) {
            string = "screenshots/";
        }
        this(project2, promptManager, string);
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001e\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0016\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\t\u00a8\u0006\n"}, d2={"Lcom/android/studio/ml/designer/compose/preview/agents/GenerateScreenshotTestAgent$Companion;", "", "<init>", "()V", "createUserPrompt", "Lcom/android/tools/idea/studiobot/prompts/Prompt;", "project", "Lcom/intellij/openapi/project/Project;", "xmlFile", "Lcom/intellij/openapi/vfs/VirtualFile;", "aiplugin.android"})
    @SourceDebugExtension(value={"SMAP\nGenerateScreenshotTestAgent.kt\nKotlin\n*S Kotlin\n*F\n+ 1 GenerateScreenshotTestAgent.kt\ncom/android/studio/ml/designer/compose/preview/agents/GenerateScreenshotTestAgent$Companion\n+ 2 PromptBuilder.kt\ncom/android/tools/idea/studiobot/prompts/PromptBuilderKt\n+ 3 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,127:1\n78#2,9:128\n87#2:139\n88#2,12:141\n1807#3,2:137\n1809#3:140\n*S KotlinDebug\n*F\n+ 1 GenerateScreenshotTestAgent.kt\ncom/android/studio/ml/designer/compose/preview/agents/GenerateScreenshotTestAgent$Companion\n*L\n74#1:128,9\n74#1:139\n74#1:141,12\n74#1:137,2\n74#1:140\n*E\n"})
    public static final class Companion {
        private Companion() {
        }

        /*
         * Enabled aggressive block sorting
         */
        @NotNull
        public final Prompt createUserPrompt(@NotNull Project project2, @NotNull VirtualFile xmlFile2) {
            boolean usedAnyFiles$iv;
            Prompt prompt$iv;
            Project project$iv;
            block10: {
                boolean bl;
                boolean bl2;
                Iterable $this$any$iv$iv;
                block13: {
                    Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
                    Intrinsics.checkNotNullParameter((Object)xmlFile2, (String)"xmlFile");
                    project$iv = project2;
                    Object existingPrompt$iv = null;
                    boolean $i$f$buildPrompt = false;
                    PromptBuilderImpl builder$iv = new PromptBuilderImpl(project$iv);
                    PromptBuilderImpl promptBuilderImpl = builder$iv;
                    PromptBuilder $this$createUserPrompt_u24lambda_u240 = promptBuilderImpl;
                    boolean bl3 = false;
                    $this$createUserPrompt_u24lambda_u240.userMessage((Function1<? super PromptBuilder.UserMessageBuilder, Unit>)((Function1)arg_0 -> Companion.createUserPrompt$lambda$0$0(xmlFile2, arg_0)));
                    prompt$iv = promptBuilderImpl.build();
                    $this$any$iv$iv = prompt$iv.getMessages();
                    boolean $i$f$any = false;
                    if (!($this$any$iv$iv instanceof Collection) || !((Collection)$this$any$iv$iv).isEmpty()) break block13;
                    bl2 = false;
                    break block10;
                }
                Iterator iterator = $this$any$iv$iv.iterator();
                do {
                    block18: {
                        block17: {
                            boolean bl4;
                            block12: {
                                boolean bl5;
                                boolean $i$f$any;
                                Iterable $this$any$iv$iv2;
                                Prompt.Message it$iv;
                                block11: {
                                    Iterator iterator2;
                                    block16: {
                                        block14: {
                                            block15: {
                                                if (!iterator.hasNext()) break block14;
                                                Object element$iv$iv = iterator.next();
                                                it$iv = (Prompt.Message)element$iv$iv;
                                                boolean bl6 = false;
                                                $this$any$iv$iv2 = it$iv.getChunks();
                                                $i$f$any = false;
                                                if (!($this$any$iv$iv2 instanceof Collection) || !((Collection)$this$any$iv$iv2).isEmpty()) break block15;
                                                bl5 = false;
                                                break block11;
                                            }
                                            iterator2 = $this$any$iv$iv2.iterator();
                                            break block16;
                                        }
                                        bl2 = false;
                                        break block10;
                                    }
                                    while (iterator2.hasNext()) {
                                        Object element$iv$iv = iterator2.next();
                                        Prompt.Chunk chunk$iv = (Prompt.Chunk)element$iv$iv;
                                        boolean bl7 = false;
                                        boolean bl8 = !chunk$iv.getFilesUsed().isEmpty();
                                        if (!bl8) continue;
                                        bl5 = true;
                                        break block11;
                                    }
                                    bl5 = false;
                                }
                                if (bl5) break block17;
                                if (!(it$iv instanceof Prompt.ContextMessage)) break block18;
                                $this$any$iv$iv2 = ((Prompt.ContextMessage)it$iv).getFiles();
                                $i$f$any = false;
                                if ($this$any$iv$iv2 instanceof Collection && ((Collection)$this$any$iv$iv2).isEmpty()) {
                                    bl4 = false;
                                } else {
                                    for (Object element$iv$iv : $this$any$iv$iv2) {
                                        Prompt.ContextFile file$iv = (Prompt.ContextFile)element$iv$iv;
                                        boolean bl9 = false;
                                        if (!(!file$iv.getAttachedByUser())) continue;
                                        bl4 = true;
                                        break block12;
                                    }
                                    bl4 = false;
                                }
                            }
                            if (!bl4) break block18;
                        }
                        bl = true;
                        continue;
                    }
                    bl = false;
                } while (!bl);
                bl2 = usedAnyFiles$iv = true;
            }
            if (usedAnyFiles$iv && !ContextSharingSettingsProvider.Companion.isContextSharingAllowed(project$iv)) {
                boolean bl = false;
                String string = "User has not enabled context sharing. This setting must be checked before building a prompt that used any files as context.";
                throw new IllegalStateException(string.toString());
            }
            return prompt$iv;
        }

        private static final Unit createUserPrompt$lambda$0$0(VirtualFile $xmlFile, PromptBuilder.UserMessageBuilder $this$userMessage) {
            Intrinsics.checkNotNullParameter((Object)$this$userMessage, (String)"$this$userMessage");
            PromptBuilder.MessageBuilder.text$default($this$userMessage, StringsKt.trimIndent((String)("\n              Capture a representative screenshot of " + $xmlFile.getName() + "\n              ")), CollectionsKt.listOf((Object)$xmlFile), null, null, 12, null);
            return Unit.INSTANCE;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\b\u0002\u0018\u00002\u00020\u0001B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\u0004\b\u0006\u0010\u0007J\u0016\u0010\b\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000bH\u0096@\u00a2\u0006\u0002\u0010\fR\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\r"}, d2={"Lcom/android/studio/ml/designer/compose/preview/agents/GenerateScreenshotTestAgent$ScreenshotTestPromptProvider;", "Lcom/google/aiplugin/agents/prompts/PromptProvider;", "promptManager", "Lcom/android/studio/ml/designer/compose/preview/agents/prompts/PromptManager;", "outputDirectory", "", "<init>", "(Lcom/android/studio/ml/designer/compose/preview/agents/prompts/PromptManager;Ljava/lang/String;)V", "prompt", "Lcom/android/tools/idea/studiobot/prompts/Prompt;", "context", "Lcom/google/aiplugin/agents/InvocationContext;", "(Lcom/google/aiplugin/agents/InvocationContext;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "aiplugin.android"})
    private static final class ScreenshotTestPromptProvider
    implements PromptProvider {
        @NotNull
        private final PromptManager promptManager;
        @NotNull
        private final String outputDirectory;

        public ScreenshotTestPromptProvider(@NotNull PromptManager promptManager, @NotNull String outputDirectory) {
            Intrinsics.checkNotNullParameter((Object)promptManager, (String)"promptManager");
            Intrinsics.checkNotNullParameter((Object)outputDirectory, (String)"outputDirectory");
            this.promptManager = promptManager;
            this.outputDirectory = outputDirectory;
        }

        @Override
        @Nullable
        public Object prompt(@NotNull InvocationContext context2, @NotNull Continuation<? super Prompt> $completion) {
            return new SystemPrompt(context2.getProject()).defaultAgent((Function1<? super PromptBuilder.MessageBuilder, Unit>)((Function1)arg_0 -> ScreenshotTestPromptProvider.prompt$lambda$0(this, arg_0)), $completion);
        }

        private static final Unit prompt$lambda$0(ScreenshotTestPromptProvider this$0, PromptBuilder.MessageBuilder $this$defaultAgent) {
            Intrinsics.checkNotNullParameter((Object)$this$defaultAgent, (String)"$this$defaultAgent");
            String rawPrompt = this$0.promptManager.getPrompt("generate_screenshot_test_rules");
            String formattedPrompt = StringsKt.replace$default((String)rawPrompt, (String)"{{SCREENSHOT_PATH}}", (String)this$0.outputDirectory, (boolean)false, (int)4, null);
            PromptBuilder.MessageBuilder.text$default($this$defaultAgent, formattedPrompt, CollectionsKt.emptyList(), null, null, 12, null);
            return Unit.INSTANCE;
        }
    }
}


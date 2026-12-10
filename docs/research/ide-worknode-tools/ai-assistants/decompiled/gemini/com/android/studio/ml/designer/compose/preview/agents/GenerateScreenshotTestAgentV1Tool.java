/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.openapi.vfs.VfsUtil
 *  com.intellij.openapi.vfs.VirtualFile
 *  kotlin.Metadata
 *  kotlin.coroutines.Continuation
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.coroutines.flow.Flow
 *  org.jetbrains.annotations.NotNull
 */
package com.android.studio.ml.designer.compose.preview.agents;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.designer.compose.preview.agents.GenerateScreenshotTestAgent;
import com.android.studio.ml.designer.compose.preview.agents.GenerateScreenshotTestAgentToolArgs;
import com.android.tools.idea.studiobot.Content;
import com.android.tools.idea.studiobot.prompts.Prompt;
import com.google.aiplugin.agents.AgentTool;
import com.google.aiplugin.agents.AgentToolHandler;
import com.google.aiplugin.agents.InvocationContext;
import com.google.aiplugin.agents.tools.ToolContext;
import com.intellij.openapi.vfs.VfsUtil;
import com.intellij.openapi.vfs.VirtualFile;
import java.nio.file.Path;
import java.nio.file.Paths;
import kotlin.Metadata;
import kotlin.coroutines.Continuation;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.coroutines.flow.Flow;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\b\u0007\u0018\u0000 \u00102\b\u0012\u0004\u0012\u00020\u00020\u0001:\u0001\u0010B\u0007\u00a2\u0006\u0004\b\u0003\u0010\u0004J\u0018\u0010\u000b\u001a\u00020\f2\u0006\u0010\r\u001a\u00020\u000e2\u0006\u0010\u000f\u001a\u00020\u0002H\u0016R\u0014\u0010\u0005\u001a\u00020\u0006X\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0007\u0010\bR\u0014\u0010\t\u001a\u00020\u0006X\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\b\u00a8\u0006\u0011"}, d2={"Lcom/android/studio/ml/designer/compose/preview/agents/GenerateScreenshotTestAgentV1Tool;", "Lcom/google/aiplugin/agents/AgentTool;", "Lcom/android/studio/ml/designer/compose/preview/agents/GenerateScreenshotTestAgentToolArgs;", "<init>", "()V", "name", "", "getName", "()Ljava/lang/String;", "description", "getDescription", "createHandler", "Lcom/google/aiplugin/agents/AgentToolHandler;", "context", "Lcom/google/aiplugin/agents/tools/ToolContext;", "args", "Companion", "aiplugin.android"})
@StabilityInferred(parameters=1)
public final class GenerateScreenshotTestAgentV1Tool
implements AgentTool<GenerateScreenshotTestAgentToolArgs> {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final String name;
    @NotNull
    private final String description;
    public static final int $stable;
    @NotNull
    public static final String TOOL_NAME = "generate_screenshot_test_agent";

    public GenerateScreenshotTestAgentV1Tool() {
        this.name = TOOL_NAME;
        this.description = "Invokes the screenshot test agent to generate a screenshot test, run it on a device, and pull the resulting screenshots to the host. The result contains the paths to the generated screenshots.";
    }

    @Override
    @NotNull
    public String getName() {
        return this.name;
    }

    @Override
    @NotNull
    public String getDescription() {
        return this.description;
    }

    @Override
    @NotNull
    public AgentToolHandler createHandler(@NotNull ToolContext context2, @NotNull GenerateScreenshotTestAgentToolArgs args) {
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        return new AgentToolHandler(args, context2){
            final /* synthetic */ GenerateScreenshotTestAgentToolArgs $args;
            final /* synthetic */ ToolContext $context;
            {
                this.$args = $args;
                this.$context = $context;
            }

            public Object run(InvocationContext invocationContext, Continuation<? super Flow<? extends Content>> $completion) {
                String string;
                VirtualFile xmlFile2;
                block5: {
                    String relativeOutputDir;
                    block4: {
                        VirtualFile virtualFile2 = VfsUtil.findFile((Path)Paths.get(this.$args.getXmlPath(), new String[0]), (boolean)true);
                        if (virtualFile2 == null) {
                            throw new IllegalArgumentException("Layout XML file not found at: " + this.$args.getXmlPath());
                        }
                        xmlFile2 = virtualFile2;
                        relativeOutputDir = this.$args.getOutputDirectory();
                        string = this.$context.getProject().getBasePath();
                        if (string == null) break block4;
                        String it = string;
                        boolean bl = false;
                        String string2 = ((Object)Paths.get(it, new String[0]).resolve(relativeOutputDir)).toString();
                        string = string2;
                        if (string2 != null) break block5;
                    }
                    string = relativeOutputDir;
                }
                String outputDir = string;
                GenerateScreenshotTestAgent agent2 = new GenerateScreenshotTestAgent(this.$context.getProject(), null, outputDir, 2, null);
                Prompt prompt2 = GenerateScreenshotTestAgent.Companion.createUserPrompt(this.$context.getProject(), xmlFile2);
                return agent2.run(invocationContext, prompt2, $completion);
            }
        };
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0012\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003R\u000e\u0010\u0004\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0006"}, d2={"Lcom/android/studio/ml/designer/compose/preview/agents/GenerateScreenshotTestAgentV1Tool$Companion;", "", "<init>", "()V", "TOOL_NAME", "", "aiplugin.android"})
    public static final class Companion {
        private Companion() {
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}


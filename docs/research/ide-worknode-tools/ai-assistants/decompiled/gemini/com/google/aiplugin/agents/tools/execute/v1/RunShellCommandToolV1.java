/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.SystemInfo
 *  com.intellij.openapi.vfs.VfsUtilCore
 *  com.intellij.util.concurrency.annotations.RequiresBackgroundThread
 *  kotlin.Metadata
 *  kotlin.coroutines.Continuation
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.Nls
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.execute.v1;

import com.google.aiplugin.agents.AgentsCoreBundle;
import com.google.aiplugin.agents.BasicToolIcon;
import com.google.aiplugin.agents.Response;
import com.google.aiplugin.agents.Tool;
import com.google.aiplugin.agents.ToolCallMetadata;
import com.google.aiplugin.agents.ToolHandler;
import com.google.aiplugin.agents.permissions.ShellCommandToolMapperV1;
import com.google.aiplugin.agents.tools.ToolArgument;
import com.google.aiplugin.agents.tools.ToolContext;
import com.google.aiplugin.agents.tools.ToolDescription;
import com.google.aiplugin.agents.tools.ToolResult;
import com.google.aiplugin.agents.tools.execute.v1.RestoredRunShellCommandHandler;
import com.google.aiplugin.agents.tools.execute.v1.RunShellCommandArgsV1;
import com.google.aiplugin.agents.tools.execute.v1.RunShellCommandHandler;
import com.google.aiplugin.agents.tools.write.DeleteFileV1Args;
import com.google.aiplugin.agents.tools.write.ReplacementChunkV1Args;
import com.google.aiplugin.agents.tools.write.SingleFileEditHandler;
import com.google.aiplugin.agents.tools.write.WriteFileToolV1Args;
import com.google.studiobot.agentsdk.sandbox.ShellSandboxSettings;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.openapi.vfs.VfsUtilCore;
import com.intellij.util.concurrency.annotations.RequiresBackgroundThread;
import java.io.File;
import java.util.Arrays;
import kotlin.Metadata;
import kotlin.coroutines.Continuation;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.Nls;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000V\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\u0018\u00002\b\u0012\u0004\u0012\u00020\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0003\u0010\u0004J\u0010\u0010\r\u001a\u00020\u00062\u0006\u0010\u000e\u001a\u00020\u0002H\u0017J\u0010\u0010\u000f\u001a\u00020\u00062\u0006\u0010\u000e\u001a\u00020\u0002H\u0017J\b\u0010\u0010\u001a\u00020\u0011H\u0016J\b\u0010\u0012\u001a\u00020\u0013H\u0016J\u0012\u0010\u0014\u001a\u0004\u0018\u00010\u00152\u0006\u0010\u0016\u001a\u00020\u0006H\u0016J\u0018\u0010\u0017\u001a\u00020\u00182\u0006\u0010\u0019\u001a\u00020\u001a2\u0006\u0010\u000e\u001a\u00020\u0002H\u0016J.\u0010\u001b\u001a\u00020\u00182\u0006\u0010\u001c\u001a\u00020\u001d2\u0006\u0010\u000e\u001a\u00020\u00022\u0006\u0010\u001e\u001a\u00020\u001f2\u0006\u0010 \u001a\u00020!H\u0097@\u00a2\u0006\u0002\u0010\"R\u0014\u0010\u0005\u001a\u00020\u0006X\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0007\u0010\bR\u0014\u0010\t\u001a\u00020\nX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000b\u0010\f\u00a8\u0006#"}, d2={"Lcom/google/aiplugin/agents/tools/execute/v1/RunShellCommandToolV1;", "Lcom/google/aiplugin/agents/Tool;", "Lcom/google/aiplugin/agents/tools/execute/v1/RunShellCommandArgsV1;", "<init>", "()V", "name", "", "getName", "()Ljava/lang/String;", "icon", "Lcom/google/aiplugin/agents/BasicToolIcon;", "getIcon", "()Lcom/google/aiplugin/agents/BasicToolIcon;", "getRunningDisplayText", "args", "getCompletedDisplayText", "getToolDescription", "Lcom/google/aiplugin/agents/tools/ToolDescription;", "getToolResult", "Lcom/google/aiplugin/agents/tools/ToolResult;", "getToolArgument", "Lcom/google/aiplugin/agents/tools/ToolArgument;", "argumentName", "createHandler", "Lcom/google/aiplugin/agents/ToolHandler;", "context", "Lcom/google/aiplugin/agents/tools/ToolContext;", "restoreHandler", "project", "Lcom/intellij/openapi/project/Project;", "response", "Lcom/google/aiplugin/agents/Response;", "metadata", "Lcom/google/aiplugin/agents/ToolCallMetadata;", "(Lcom/intellij/openapi/project/Project;Lcom/google/aiplugin/agents/tools/execute/v1/RunShellCommandArgsV1;Lcom/google/aiplugin/agents/Response;Lcom/google/aiplugin/agents/ToolCallMetadata;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "aiplugin.agents.agents-core"})
@SourceDebugExtension(value={"SMAP\nRunShellCommandToolV1.kt\nKotlin\n*S Kotlin\n*F\n+ 1 RunShellCommandToolV1.kt\ncom/google/aiplugin/agents/tools/execute/v1/RunShellCommandToolV1\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,1407:1\n1#2:1408\n*E\n"})
public final class RunShellCommandToolV1
implements Tool<RunShellCommandArgsV1> {
    @NotNull
    private final String name;
    @NotNull
    private final BasicToolIcon icon = BasicToolIcon.SHELL;

    public RunShellCommandToolV1() {
        this.name = "run_shell_command";
    }

    @Override
    @NotNull
    public String getName() {
        return this.name;
    }

    @Override
    @NotNull
    public BasicToolIcon getIcon() {
        return this.icon;
    }

    @Override
    @Nls
    @NotNull
    public String getRunningDisplayText(@NotNull RunShellCommandArgsV1 args) {
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        Object[] objectArray = new Object[]{args.getCommand()};
        return AgentsCoreBundle.message("sml.studiobot.agent.tool.runShellCommand.running", objectArray);
    }

    @Override
    @Nls
    @NotNull
    public String getCompletedDisplayText(@NotNull RunShellCommandArgsV1 args) {
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        Object[] objectArray = new Object[]{args.getCommand()};
        return AgentsCoreBundle.message("sml.studiobot.agent.tool.runShellCommand.completed", objectArray);
    }

    @Override
    @NotNull
    public ToolDescription getToolDescription() {
        String summary = SystemInfo.isWindows ? "Executes a shell command in PowerShell (the default) or cmd on Windows" : "Executes a shell command in bash (the default), zsh or sh";
        String instructions = "The interactive argument, when set to true, enables a full pseudo-terminal (pty) session, allowing for real-time input and output suitable for interactive applications such as handling pagers, CLI wizards like gcloud init, arrow key navigation through menus, etc. Use this for commands that are designed to be run interactively in a terminal.\n\n**DANGER**: Do not use `sed -i`, `perl`, `python -c` or similar tools to edit files. These operate directly on the disk and will **overwrite unsaved changes** in the user's editor tabs, causing data loss and desync with the IDE. Always use `write_file` or `replace_file_content` or `multi_replace_file_content` for file modifications.\n\n**IMPORTANT**: Only use this tool if you don't have a better special purpose tool!!\nFor example:\n* Don't use `sed -i` to edit files (or `perl`, or `python`), use write_file or replace_file_content or multi_replace_file_content!\n* Don't run `find` and `grep` in a shell when you can use the built-in find_declaration, find_usages, find_files and built-in grep tool -- these operate on an always up to date index of the whole project and are faster and more accurate!\n* Prefer using the built-in `read_file` tool over `cat`, `head`, `tail`, or `sed -n` to read files.\n* You can run shell tools only when there aren't built-in alternatives that offer the same functionality. A common scenario where this is true is operating on files outside the project directory.";
        String description = SystemInfo.isWindows ? "Executes as `powershell.exe -Command <command>`. Supports background processes via `Start-Process` or `Start-Job`." : "Executes as `bash -l -c <command>`. Supports background processes with `&`. The command runs in its own process group, which can be signaled via `kill ... -PGID`.";
        String[] stringArray = new String[]{};
        return new ToolDescription(summary, description, instructions, Arrays.copyOf(stringArray, stringArray.length)){
            private final /* synthetic */ String summary;
            private final /* synthetic */ String description;
            private final /* synthetic */ String instructions;
            private final /* synthetic */ String[] examples;
            {
                Intrinsics.checkNotNullParameter((Object)summary, (String)"summary");
                Intrinsics.checkNotNullParameter((Object)description, (String)"description");
                Intrinsics.checkNotNullParameter((Object)instructions, (String)"instructions");
                Intrinsics.checkNotNullParameter((Object)examples, (String)"examples");
                this.summary = summary;
                this.description = description;
                this.instructions = instructions;
                this.examples = examples;
            }
            {
                if ((n & 2) != 0) {
                    string2 = "";
                }
                if ((n & 4) != 0) {
                    string3 = "";
                }
                this(string, string2, string3, stringArray);
            }

            public final /* synthetic */ String summary() {
                return this.summary;
            }

            public final /* synthetic */ String description() {
                return this.description;
            }

            public final /* synthetic */ String instructions() {
                return this.instructions;
            }

            public final /* synthetic */ String[] examples() {
                return this.examples;
            }

            public final boolean equals(@Nullable Object other) {
                if (!(other instanceof ToolDescription)) {
                    return false;
                }
                ToolDescription toolDescription = (ToolDescription)other;
                if (!Intrinsics.areEqual((Object)((ToolDescription)this).summary(), (Object)toolDescription.summary())) {
                    return false;
                }
                if (!Intrinsics.areEqual((Object)((ToolDescription)this).description(), (Object)toolDescription.description())) {
                    return false;
                }
                if (!Intrinsics.areEqual((Object)((ToolDescription)this).instructions(), (Object)toolDescription.instructions())) {
                    return false;
                }
                return Arrays.equals(((ToolDescription)this).examples(), toolDescription.examples());
            }

            public final int hashCode() {
                int result2 = "summary".hashCode() * 127 ^ this.summary.hashCode();
                result2 += "description".hashCode() * 127 ^ this.description.hashCode();
                result2 += "instructions".hashCode() * 127 ^ this.instructions.hashCode();
                return result2 += "examples".hashCode() * 127 ^ Arrays.hashCode(this.examples);
            }

            @NotNull
            public final String toString() {
                return "@com.google.aiplugin.agents.tools.ToolDescription(summary=" + this.summary + ", description=" + this.description + ", instructions=" + this.instructions + ", examples=" + Arrays.toString(this.examples) + ")";
            }

            public final /* synthetic */ Class annotationType() {
                return ToolDescription.class;
            }
        };
    }

    @Override
    @NotNull
    public ToolResult getToolResult() {
        StringBuilder stringBuilder;
        StringBuilder $this$getToolResult_u24lambda_u240 = stringBuilder = new StringBuilder();
        boolean bl = false;
        $this$getToolResult_u24lambda_u240.append("The following information is returned:\n\n* Command: Executed command.\n* Directory: Directory where command was executed, or `(root)`. If the directory could not be determined, `(unknown)` is returned.\n* Stdout: Output and error streams combined. Can be `(empty)` or partial on error and for any unwaited background processes.\n* Stderr: Always `(captured in stdout)` as the PTY merges both streams\n* Error: Error or `(none)` if no error was reported for the subprocess.\n* Exit Code: Exit code or `(none)` if terminated by signal.\n* Signal: Signal number or `(none)` if no signal was received.").append('\n');
        StringBuilder stringBuilder2 = SystemInfo.isWindows ? $this$getToolResult_u24lambda_u240.append("* Background PIDs: Always `(none)` on Windows.").append('\n') : $this$getToolResult_u24lambda_u240.append("* Background PIDs: List of background processes started or `(none)`.").append('\n');
        $this$getToolResult_u24lambda_u240.append("* Process Group PGID: Process group started or `(none)`.\n").append('\n');
        String description = stringBuilder.toString();
        return new ToolResult(description){
            private final /* synthetic */ String description;
            {
                Intrinsics.checkNotNullParameter((Object)description, (String)"description");
                this.description = description;
            }

            public final /* synthetic */ String description() {
                return this.description;
            }

            public final boolean equals(@Nullable Object other) {
                if (!(other instanceof ToolResult)) {
                    return false;
                }
                ToolResult toolResult = (ToolResult)other;
                return Intrinsics.areEqual((Object)((ToolResult)this).description(), (Object)toolResult.description());
            }

            public final int hashCode() {
                return "description".hashCode() * 127 ^ this.description.hashCode();
            }

            @NotNull
            public final String toString() {
                return "@com.google.aiplugin.agents.tools.ToolResult(description=" + this.description + ")";
            }

            public final /* synthetic */ Class annotationType() {
                return ToolResult.class;
            }
        };
    }

    @Override
    @Nullable
    public ToolArgument getToolArgument(@NotNull String argumentName) {
        Intrinsics.checkNotNullParameter((Object)argumentName, (String)"argumentName");
        if (Intrinsics.areEqual((Object)argumentName, (Object)"shell")) {
            return SystemInfo.isWindows ? (ToolArgument)new ToolArgument("Shell name -- either \"powershell\" (default) or \"cmd\""){
                private final /* synthetic */ String description;
                {
                    Intrinsics.checkNotNullParameter((Object)description, (String)"description");
                    this.description = description;
                }

                public final /* synthetic */ String description() {
                    return this.description;
                }

                public final boolean equals(@Nullable Object other) {
                    if (!(other instanceof ToolArgument)) {
                        return false;
                    }
                    ToolArgument toolArgument = (ToolArgument)other;
                    return Intrinsics.areEqual((Object)((ToolArgument)this).description(), (Object)toolArgument.description());
                }

                public final int hashCode() {
                    return "description".hashCode() * 127 ^ this.description.hashCode();
                }

                @NotNull
                public final String toString() {
                    return "@com.google.aiplugin.agents.tools.ToolArgument(description=" + this.description + ")";
                }

                public final /* synthetic */ Class annotationType() {
                    return ToolArgument.class;
                }
            } : (ToolArgument)new /* invalid duplicate definition of identical inner class */;
        }
        return null;
    }

    @Override
    @NotNull
    public ToolHandler createHandler(@NotNull ToolContext context2, @NotNull RunShellCommandArgsV1 args) {
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        ToolHandler mappedHandler = ShellCommandToolMapperV1.INSTANCE.tryMatch(context2, args);
        ShellSandboxSettings sandboxSettings = ShellSandboxSettings.Companion.getInstance();
        if (mappedHandler != null && sandboxSettings.getUseSandbox() && sandboxSettings.getSkipConfirmationInSandbox()) {
            File affectedFile;
            Object handlerArgs;
            ToolHandler delegate;
            ToolHandler toolHandler = mappedHandler;
            ToolHandler toolHandler2 = toolHandler instanceof ShellCommandToolMapperV1.CommandResultTranslatingHandler ? ((ShellCommandToolMapperV1.CommandResultTranslatingHandler)mappedHandler).getDelegate() : (delegate = toolHandler instanceof ShellCommandToolMapperV1.CommandResultTranslatingHandlerWithApproval ? (ToolHandler)((ShellCommandToolMapperV1.CommandResultTranslatingHandlerWithApproval)mappedHandler).getDelegate() : mappedHandler);
            File file2 = delegate instanceof SingleFileEditHandler ? ((handlerArgs = ((SingleFileEditHandler)delegate).getArgs()) instanceof WriteFileToolV1Args ? new File(((WriteFileToolV1Args)handlerArgs).getAbsolutePath()) : (handlerArgs instanceof ReplacementChunkV1Args ? new File(((ReplacementChunkV1Args)handlerArgs).getAbsolutePath()) : (handlerArgs instanceof DeleteFileV1Args ? new File(((DeleteFileV1Args)handlerArgs).getAbsolutePath()) : null))) : (affectedFile = null);
            if (affectedFile != null) {
                String sandboxRoot;
                String string;
                String it = string = sandboxSettings.getRootDirectory();
                boolean bl = false;
                CharSequence charSequence = it;
                String string2 = !(charSequence == null || StringsKt.isBlank((CharSequence)charSequence)) ? string : null;
                if (string2 == null) {
                    string2 = context2.getProject().getBasePath();
                }
                if ((sandboxRoot = string2) == null || !VfsUtilCore.isAncestor((File)new File(sandboxRoot), (File)affectedFile, (boolean)false)) {
                    return mappedHandler;
                }
            }
            return new RunShellCommandHandler(context2, args);
        }
        ToolHandler toolHandler = mappedHandler;
        if (toolHandler == null) {
            toolHandler = new RunShellCommandHandler(context2, args);
        }
        return toolHandler;
    }

    @Override
    @RequiresBackgroundThread
    @Nullable
    public Object restoreHandler(@NotNull Project project2, @NotNull RunShellCommandArgsV1 args, @NotNull Response response2, @NotNull ToolCallMetadata metadata, @NotNull Continuation<? super ToolHandler> $completion) {
        return new RestoredRunShellCommandHandler(this, project2, args, response2);
    }
}


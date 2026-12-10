/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.jvm.JvmStatic
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.serialization.KSerializer
 *  kotlinx.serialization.Serializable
 *  kotlinx.serialization.descriptors.SerialDescriptor
 *  kotlinx.serialization.encoding.CompositeEncoder
 *  kotlinx.serialization.internal.PluginExceptionsKt
 *  kotlinx.serialization.internal.SerializationConstructorMarker
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.execute.v1;

import com.google.aiplugin.agents.tools.ToolArgument;
import com.google.aiplugin.agents.tools.execute.v1.RunShellCommandArgsV1$;
import com.google.aiplugin.agents.tools.execute.v1.RunShellCommandToolV1Kt;
import kotlin.Metadata;
import kotlin.jvm.JvmStatic;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.serialization.KSerializer;
import kotlinx.serialization.Serializable;
import kotlinx.serialization.descriptors.SerialDescriptor;
import kotlinx.serialization.encoding.CompositeEncoder;
import kotlinx.serialization.internal.PluginExceptionsKt;
import kotlinx.serialization.internal.SerializationConstructorMarker;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Serializable
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000D\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0004\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\t\n\u0002\b\u0003\n\u0002\u0010\b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0016\n\u0002\u0010\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\b\u0087\b\u0018\u0000 /2\u00020\u0001:\u0002./BC\u0012\b\b\u0001\u0010\u0002\u001a\u00020\u0003\u0012\b\b\u0003\u0010\u0004\u001a\u00020\u0003\u0012\b\b\u0003\u0010\u0005\u001a\u00020\u0003\u0012\b\b\u0002\u0010\u0006\u001a\u00020\u0003\u0012\b\b\u0003\u0010\u0007\u001a\u00020\b\u0012\b\b\u0003\u0010\t\u001a\u00020\n\u00a2\u0006\u0004\b\u000b\u0010\fBS\b\u0010\u0012\u0006\u0010\r\u001a\u00020\u000e\u0012\b\u0010\u0002\u001a\u0004\u0018\u00010\u0003\u0012\b\u0010\u0004\u001a\u0004\u0018\u00010\u0003\u0012\b\u0010\u0005\u001a\u0004\u0018\u00010\u0003\u0012\b\u0010\u0006\u001a\u0004\u0018\u00010\u0003\u0012\u0006\u0010\u0007\u001a\u00020\b\u0012\u0006\u0010\t\u001a\u00020\n\u0012\b\u0010\u000f\u001a\u0004\u0018\u00010\u0010\u00a2\u0006\u0004\b\u000b\u0010\u0011J\t\u0010\u001b\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u001c\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u001d\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u001e\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u001f\u001a\u00020\bH\u00c6\u0003J\t\u0010 \u001a\u00020\nH\u00c6\u0003JE\u0010!\u001a\u00020\u00002\b\b\u0003\u0010\u0002\u001a\u00020\u00032\b\b\u0003\u0010\u0004\u001a\u00020\u00032\b\b\u0003\u0010\u0005\u001a\u00020\u00032\b\b\u0002\u0010\u0006\u001a\u00020\u00032\b\b\u0003\u0010\u0007\u001a\u00020\b2\b\b\u0003\u0010\t\u001a\u00020\nH\u00c6\u0001J\u0014\u0010\"\u001a\u00020\b2\b\u0010#\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010$\u001a\u00020\u000eH\u00d6\u0081\u0004J\n\u0010%\u001a\u00020\u0003H\u00d6\u0081\u0004J%\u0010&\u001a\u00020'2\u0006\u0010(\u001a\u00020\u00002\u0006\u0010)\u001a\u00020*2\u0006\u0010+\u001a\u00020,H\u0001\u00a2\u0006\u0002\b-R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0012\u0010\u0013R\u0011\u0010\u0004\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0014\u0010\u0013R\u0011\u0010\u0005\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0015\u0010\u0013R\u0011\u0010\u0006\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0016\u0010\u0013R\u0011\u0010\u0007\u001a\u00020\b\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0017\u0010\u0018R\u0011\u0010\t\u001a\u00020\n\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0019\u0010\u001a\u00a8\u00060"}, d2={"Lcom/google/aiplugin/agents/tools/execute/v1/RunShellCommandArgsV1;", "", "command", "", "description", "directory", "shell", "interactive", "", "timeoutMillis", "", "<init>", "(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ZJ)V", "seen0", "", "serializationConstructorMarker", "Lkotlinx/serialization/internal/SerializationConstructorMarker;", "(ILjava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ZJLkotlinx/serialization/internal/SerializationConstructorMarker;)V", "getCommand", "()Ljava/lang/String;", "getDescription", "getDirectory", "getShell", "getInteractive", "()Z", "getTimeoutMillis", "()J", "component1", "component2", "component3", "component4", "component5", "component6", "copy", "equals", "other", "hashCode", "toString", "write$Self", "", "self", "output", "Lkotlinx/serialization/encoding/CompositeEncoder;", "serialDesc", "Lkotlinx/serialization/descriptors/SerialDescriptor;", "write$Self$aiplugin_agents_agents_core", "$serializer", "Companion", "aiplugin.agents.agents-core"})
public final class RunShellCommandArgsV1 {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final String command;
    @NotNull
    private final String description;
    @NotNull
    private final String directory;
    @NotNull
    private final String shell;
    private final boolean interactive;
    private final long timeoutMillis;

    public RunShellCommandArgsV1(@ToolArgument(description="The shell command to run") @NotNull String command, @ToolArgument(description="A brief description of what the command does, shown to the user") @NotNull String description, @ToolArgument(description="The working directory to use (optional)") @NotNull String directory, @NotNull String shell, @ToolArgument(description="Whether the shell should be interactive and accept user input (default false)") boolean interactive, @ToolArgument(description="Timeout before the command will be automatically killed, in milliseconds, or 0 to let the command run forever. (Ignored in interactive mode).") long timeoutMillis) {
        Intrinsics.checkNotNullParameter((Object)command, (String)"command");
        Intrinsics.checkNotNullParameter((Object)description, (String)"description");
        Intrinsics.checkNotNullParameter((Object)directory, (String)"directory");
        Intrinsics.checkNotNullParameter((Object)shell, (String)"shell");
        this.command = command;
        this.description = description;
        this.directory = directory;
        this.shell = shell;
        this.interactive = interactive;
        this.timeoutMillis = timeoutMillis;
    }

    public /* synthetic */ RunShellCommandArgsV1(String string, String string2, String string3, String string4, boolean bl, long l2, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 2) != 0) {
            string2 = "";
        }
        if ((n & 4) != 0) {
            string3 = "";
        }
        if ((n & 8) != 0) {
            string4 = "";
        }
        if ((n & 0x10) != 0) {
            bl = false;
        }
        if ((n & 0x20) != 0) {
            l2 = RunShellCommandToolV1Kt.getDefaultTimeoutMillis();
        }
        this(string, string2, string3, string4, bl, l2);
    }

    @NotNull
    public final String getCommand() {
        return this.command;
    }

    @NotNull
    public final String getDescription() {
        return this.description;
    }

    @NotNull
    public final String getDirectory() {
        return this.directory;
    }

    @NotNull
    public final String getShell() {
        return this.shell;
    }

    public final boolean getInteractive() {
        return this.interactive;
    }

    public final long getTimeoutMillis() {
        return this.timeoutMillis;
    }

    @NotNull
    public final String component1() {
        return this.command;
    }

    @NotNull
    public final String component2() {
        return this.description;
    }

    @NotNull
    public final String component3() {
        return this.directory;
    }

    @NotNull
    public final String component4() {
        return this.shell;
    }

    public final boolean component5() {
        return this.interactive;
    }

    public final long component6() {
        return this.timeoutMillis;
    }

    @NotNull
    public final RunShellCommandArgsV1 copy(@ToolArgument(description="The shell command to run") @NotNull String command, @ToolArgument(description="A brief description of what the command does, shown to the user") @NotNull String description, @ToolArgument(description="The working directory to use (optional)") @NotNull String directory, @NotNull String shell, @ToolArgument(description="Whether the shell should be interactive and accept user input (default false)") boolean interactive, @ToolArgument(description="Timeout before the command will be automatically killed, in milliseconds, or 0 to let the command run forever. (Ignored in interactive mode).") long timeoutMillis) {
        Intrinsics.checkNotNullParameter((Object)command, (String)"command");
        Intrinsics.checkNotNullParameter((Object)description, (String)"description");
        Intrinsics.checkNotNullParameter((Object)directory, (String)"directory");
        Intrinsics.checkNotNullParameter((Object)shell, (String)"shell");
        return new RunShellCommandArgsV1(command, description, directory, shell, interactive, timeoutMillis);
    }

    public static /* synthetic */ RunShellCommandArgsV1 copy$default(RunShellCommandArgsV1 runShellCommandArgsV1, String string, String string2, String string3, String string4, boolean bl, long l2, int n, Object object) {
        if ((n & 1) != 0) {
            string = runShellCommandArgsV1.command;
        }
        if ((n & 2) != 0) {
            string2 = runShellCommandArgsV1.description;
        }
        if ((n & 4) != 0) {
            string3 = runShellCommandArgsV1.directory;
        }
        if ((n & 8) != 0) {
            string4 = runShellCommandArgsV1.shell;
        }
        if ((n & 0x10) != 0) {
            bl = runShellCommandArgsV1.interactive;
        }
        if ((n & 0x20) != 0) {
            l2 = runShellCommandArgsV1.timeoutMillis;
        }
        return runShellCommandArgsV1.copy(string, string2, string3, string4, bl, l2);
    }

    @NotNull
    public String toString() {
        return "RunShellCommandArgsV1(command=" + this.command + ", description=" + this.description + ", directory=" + this.directory + ", shell=" + this.shell + ", interactive=" + this.interactive + ", timeoutMillis=" + this.timeoutMillis + ")";
    }

    public int hashCode() {
        int result2 = this.command.hashCode();
        result2 = result2 * 31 + this.description.hashCode();
        result2 = result2 * 31 + this.directory.hashCode();
        result2 = result2 * 31 + this.shell.hashCode();
        result2 = result2 * 31 + Boolean.hashCode(this.interactive);
        result2 = result2 * 31 + Long.hashCode(this.timeoutMillis);
        return result2;
    }

    public boolean equals(@Nullable Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof RunShellCommandArgsV1)) {
            return false;
        }
        RunShellCommandArgsV1 runShellCommandArgsV1 = (RunShellCommandArgsV1)other;
        if (!Intrinsics.areEqual((Object)this.command, (Object)runShellCommandArgsV1.command)) {
            return false;
        }
        if (!Intrinsics.areEqual((Object)this.description, (Object)runShellCommandArgsV1.description)) {
            return false;
        }
        if (!Intrinsics.areEqual((Object)this.directory, (Object)runShellCommandArgsV1.directory)) {
            return false;
        }
        if (!Intrinsics.areEqual((Object)this.shell, (Object)runShellCommandArgsV1.shell)) {
            return false;
        }
        if (this.interactive != runShellCommandArgsV1.interactive) {
            return false;
        }
        return this.timeoutMillis == runShellCommandArgsV1.timeoutMillis;
    }

    @JvmStatic
    public static final /* synthetic */ void write$Self$aiplugin_agents_agents_core(RunShellCommandArgsV1 self, CompositeEncoder output, SerialDescriptor serialDesc) {
        output.encodeStringElement(serialDesc, 0, self.command);
        if (output.shouldEncodeElementDefault(serialDesc, 1) ? true : !Intrinsics.areEqual((Object)self.description, (Object)"")) {
            output.encodeStringElement(serialDesc, 1, self.description);
        }
        if (output.shouldEncodeElementDefault(serialDesc, 2) ? true : !Intrinsics.areEqual((Object)self.directory, (Object)"")) {
            output.encodeStringElement(serialDesc, 2, self.directory);
        }
        if (output.shouldEncodeElementDefault(serialDesc, 3) ? true : !Intrinsics.areEqual((Object)self.shell, (Object)"")) {
            output.encodeStringElement(serialDesc, 3, self.shell);
        }
        if (output.shouldEncodeElementDefault(serialDesc, 4) ? true : self.interactive) {
            output.encodeBooleanElement(serialDesc, 4, self.interactive);
        }
        if (output.shouldEncodeElementDefault(serialDesc, 5) ? true : self.timeoutMillis != RunShellCommandToolV1Kt.getDefaultTimeoutMillis()) {
            output.encodeLongElement(serialDesc, 5, self.timeoutMillis);
        }
    }

    public /* synthetic */ RunShellCommandArgsV1(int seen0, String command, String description, String directory, String shell, boolean interactive, long timeoutMillis, SerializationConstructorMarker serializationConstructorMarker) {
        if (1 != (1 & seen0)) {
            PluginExceptionsKt.throwMissingFieldException((int)seen0, (int)1, (SerialDescriptor)$serializer.INSTANCE.getDescriptor());
        }
        this.command = command;
        this.description = (seen0 & 2) == 0 ? "" : description;
        this.directory = (seen0 & 4) == 0 ? "" : directory;
        this.shell = (seen0 & 8) == 0 ? "" : shell;
        this.interactive = (seen0 & 0x10) == 0 ? false : interactive;
        this.timeoutMillis = (seen0 & 0x20) == 0 ? RunShellCommandToolV1Kt.getDefaultTimeoutMillis() : timeoutMillis;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\f\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a8\u0006\u0007"}, d2={"Lcom/google/aiplugin/agents/tools/execute/v1/RunShellCommandArgsV1$Companion;", "", "<init>", "()V", "serializer", "Lkotlinx/serialization/KSerializer;", "Lcom/google/aiplugin/agents/tools/execute/v1/RunShellCommandArgsV1;", "aiplugin.agents.agents-core"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final KSerializer<RunShellCommandArgsV1> serializer() {
            return (KSerializer)$serializer.INSTANCE;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}


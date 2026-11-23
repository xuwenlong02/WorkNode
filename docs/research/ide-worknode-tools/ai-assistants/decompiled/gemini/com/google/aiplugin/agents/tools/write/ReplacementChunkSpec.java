/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.jvm.JvmStatic
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.serialization.KSerializer
 *  kotlinx.serialization.SerialName
 *  kotlinx.serialization.Serializable
 *  kotlinx.serialization.descriptors.SerialDescriptor
 *  kotlinx.serialization.encoding.CompositeEncoder
 *  kotlinx.serialization.internal.PluginExceptionsKt
 *  kotlinx.serialization.internal.SerializationConstructorMarker
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.write;

import com.google.aiplugin.agents.tools.write.ReplacementChunkSpec$;
import com.google.studiobot.agentsdk.tools.ToolArgument;
import kotlin.Metadata;
import kotlin.jvm.JvmStatic;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.serialization.KSerializer;
import kotlinx.serialization.SerialName;
import kotlinx.serialization.Serializable;
import kotlinx.serialization.descriptors.SerialDescriptor;
import kotlinx.serialization.encoding.CompositeEncoder;
import kotlinx.serialization.internal.PluginExceptionsKt;
import kotlinx.serialization.internal.SerializationConstructorMarker;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Serializable
@SerialName(value="ReplacementChunkSpec")
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000@\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0010\b\n\u0002\b\u0002\n\u0002\u0010\u000b\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0014\n\u0002\u0010\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\b\u0087\b\u0018\u0000 +2\u00020\u0001:\u0002*+B9\u0012\b\b\u0001\u0010\u0002\u001a\u00020\u0003\u0012\b\b\u0001\u0010\u0004\u001a\u00020\u0003\u0012\b\b\u0003\u0010\u0005\u001a\u00020\u0006\u0012\b\b\u0003\u0010\u0007\u001a\u00020\u0006\u0012\b\b\u0003\u0010\b\u001a\u00020\t\u00a2\u0006\u0004\b\n\u0010\u000bBG\b\u0010\u0012\u0006\u0010\f\u001a\u00020\u0006\u0012\b\u0010\u0002\u001a\u0004\u0018\u00010\u0003\u0012\b\u0010\u0004\u001a\u0004\u0018\u00010\u0003\u0012\u0006\u0010\u0005\u001a\u00020\u0006\u0012\u0006\u0010\u0007\u001a\u00020\u0006\u0012\u0006\u0010\b\u001a\u00020\t\u0012\b\u0010\r\u001a\u0004\u0018\u00010\u000e\u00a2\u0006\u0004\b\n\u0010\u000fJ\t\u0010\u0018\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u0019\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u001a\u001a\u00020\u0006H\u00c6\u0003J\t\u0010\u001b\u001a\u00020\u0006H\u00c6\u0003J\t\u0010\u001c\u001a\u00020\tH\u00c6\u0003J;\u0010\u001d\u001a\u00020\u00002\b\b\u0003\u0010\u0002\u001a\u00020\u00032\b\b\u0003\u0010\u0004\u001a\u00020\u00032\b\b\u0003\u0010\u0005\u001a\u00020\u00062\b\b\u0003\u0010\u0007\u001a\u00020\u00062\b\b\u0003\u0010\b\u001a\u00020\tH\u00c6\u0001J\u0014\u0010\u001e\u001a\u00020\t2\b\u0010\u001f\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010 \u001a\u00020\u0006H\u00d6\u0081\u0004J\n\u0010!\u001a\u00020\u0003H\u00d6\u0081\u0004J%\u0010\"\u001a\u00020#2\u0006\u0010$\u001a\u00020\u00002\u0006\u0010%\u001a\u00020&2\u0006\u0010'\u001a\u00020(H\u0001\u00a2\u0006\u0002\b)R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0010\u0010\u0011R\u0011\u0010\u0004\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0012\u0010\u0011R\u0011\u0010\u0005\u001a\u00020\u0006\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0013\u0010\u0014R\u0011\u0010\u0007\u001a\u00020\u0006\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0015\u0010\u0014R\u0011\u0010\b\u001a\u00020\t\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0016\u0010\u0017\u00a8\u0006,"}, d2={"Lcom/google/aiplugin/agents/tools/write/ReplacementChunkSpec;", "", "targetContent", "", "replacementContent", "startLine", "", "endLine", "allowMultiple", "", "<init>", "(Ljava/lang/String;Ljava/lang/String;IIZ)V", "seen0", "serializationConstructorMarker", "Lkotlinx/serialization/internal/SerializationConstructorMarker;", "(ILjava/lang/String;Ljava/lang/String;IIZLkotlinx/serialization/internal/SerializationConstructorMarker;)V", "getTargetContent", "()Ljava/lang/String;", "getReplacementContent", "getStartLine", "()I", "getEndLine", "getAllowMultiple", "()Z", "component1", "component2", "component3", "component4", "component5", "copy", "equals", "other", "hashCode", "toString", "write$Self", "", "self", "output", "Lkotlinx/serialization/encoding/CompositeEncoder;", "serialDesc", "Lkotlinx/serialization/descriptors/SerialDescriptor;", "write$Self$aiplugin_agents_agents_core", "$serializer", "Companion", "aiplugin.agents.agents-core"})
public final class ReplacementChunkSpec {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final String targetContent;
    @NotNull
    private final String replacementContent;
    private final int startLine;
    private final int endLine;
    private final boolean allowMultiple;

    public ReplacementChunkSpec(@ToolArgument(description="The exact string to be replaced. This must be the exact character-sequence to be replaced, including whitespace. Be very careful to include any leading whitespace otherwise this will not work at all.") @NotNull String targetContent, @ToolArgument(description="The content to replace the target content with.") @NotNull String replacementContent, @ToolArgument(description="The line number where the replacement should start (1-indexed, inclusive). Optional, defaults to start of the file. Should be at or before the first line containing the target content. Must satisfy 1 <= StartLine <= EndLine. The target content is searched for within the [StartLine, EndLine] range.") int startLine, @ToolArgument(description="The line number where the replacement should end (1-indexed, inclusive). Optional, defaults to the end of the file. Should be at or after the last line containing the target content. Must satisfy StartLine <= EndLine <= number of lines in the file. The target content is searched for within the [StartLine, EndLine] range.") int endLine, @ToolArgument(description="If true, multiple occurrences of 'targetContent' will be replaced by 'replacementContent' if they are found. Otherwise if multiple occurrences are found, an error will be returned.") boolean allowMultiple) {
        Intrinsics.checkNotNullParameter((Object)targetContent, (String)"targetContent");
        Intrinsics.checkNotNullParameter((Object)replacementContent, (String)"replacementContent");
        this.targetContent = targetContent;
        this.replacementContent = replacementContent;
        this.startLine = startLine;
        this.endLine = endLine;
        this.allowMultiple = allowMultiple;
    }

    public /* synthetic */ ReplacementChunkSpec(String string, String string2, int n, int n2, boolean bl, int n3, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n3 & 4) != 0) {
            n = -1;
        }
        if ((n3 & 8) != 0) {
            n2 = -1;
        }
        if ((n3 & 0x10) != 0) {
            bl = true;
        }
        this(string, string2, n, n2, bl);
    }

    @NotNull
    public final String getTargetContent() {
        return this.targetContent;
    }

    @NotNull
    public final String getReplacementContent() {
        return this.replacementContent;
    }

    public final int getStartLine() {
        return this.startLine;
    }

    public final int getEndLine() {
        return this.endLine;
    }

    public final boolean getAllowMultiple() {
        return this.allowMultiple;
    }

    @NotNull
    public final String component1() {
        return this.targetContent;
    }

    @NotNull
    public final String component2() {
        return this.replacementContent;
    }

    public final int component3() {
        return this.startLine;
    }

    public final int component4() {
        return this.endLine;
    }

    public final boolean component5() {
        return this.allowMultiple;
    }

    @NotNull
    public final ReplacementChunkSpec copy(@ToolArgument(description="The exact string to be replaced. This must be the exact character-sequence to be replaced, including whitespace. Be very careful to include any leading whitespace otherwise this will not work at all.") @NotNull String targetContent, @ToolArgument(description="The content to replace the target content with.") @NotNull String replacementContent, @ToolArgument(description="The line number where the replacement should start (1-indexed, inclusive). Optional, defaults to start of the file. Should be at or before the first line containing the target content. Must satisfy 1 <= StartLine <= EndLine. The target content is searched for within the [StartLine, EndLine] range.") int startLine, @ToolArgument(description="The line number where the replacement should end (1-indexed, inclusive). Optional, defaults to the end of the file. Should be at or after the last line containing the target content. Must satisfy StartLine <= EndLine <= number of lines in the file. The target content is searched for within the [StartLine, EndLine] range.") int endLine, @ToolArgument(description="If true, multiple occurrences of 'targetContent' will be replaced by 'replacementContent' if they are found. Otherwise if multiple occurrences are found, an error will be returned.") boolean allowMultiple) {
        Intrinsics.checkNotNullParameter((Object)targetContent, (String)"targetContent");
        Intrinsics.checkNotNullParameter((Object)replacementContent, (String)"replacementContent");
        return new ReplacementChunkSpec(targetContent, replacementContent, startLine, endLine, allowMultiple);
    }

    public static /* synthetic */ ReplacementChunkSpec copy$default(ReplacementChunkSpec replacementChunkSpec, String string, String string2, int n, int n2, boolean bl, int n3, Object object) {
        if ((n3 & 1) != 0) {
            string = replacementChunkSpec.targetContent;
        }
        if ((n3 & 2) != 0) {
            string2 = replacementChunkSpec.replacementContent;
        }
        if ((n3 & 4) != 0) {
            n = replacementChunkSpec.startLine;
        }
        if ((n3 & 8) != 0) {
            n2 = replacementChunkSpec.endLine;
        }
        if ((n3 & 0x10) != 0) {
            bl = replacementChunkSpec.allowMultiple;
        }
        return replacementChunkSpec.copy(string, string2, n, n2, bl);
    }

    @NotNull
    public String toString() {
        return "ReplacementChunkSpec(targetContent=" + this.targetContent + ", replacementContent=" + this.replacementContent + ", startLine=" + this.startLine + ", endLine=" + this.endLine + ", allowMultiple=" + this.allowMultiple + ")";
    }

    public int hashCode() {
        int result2 = this.targetContent.hashCode();
        result2 = result2 * 31 + this.replacementContent.hashCode();
        result2 = result2 * 31 + Integer.hashCode(this.startLine);
        result2 = result2 * 31 + Integer.hashCode(this.endLine);
        result2 = result2 * 31 + Boolean.hashCode(this.allowMultiple);
        return result2;
    }

    public boolean equals(@Nullable Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof ReplacementChunkSpec)) {
            return false;
        }
        ReplacementChunkSpec replacementChunkSpec = (ReplacementChunkSpec)other;
        if (!Intrinsics.areEqual((Object)this.targetContent, (Object)replacementChunkSpec.targetContent)) {
            return false;
        }
        if (!Intrinsics.areEqual((Object)this.replacementContent, (Object)replacementChunkSpec.replacementContent)) {
            return false;
        }
        if (this.startLine != replacementChunkSpec.startLine) {
            return false;
        }
        if (this.endLine != replacementChunkSpec.endLine) {
            return false;
        }
        return this.allowMultiple == replacementChunkSpec.allowMultiple;
    }

    @JvmStatic
    public static final /* synthetic */ void write$Self$aiplugin_agents_agents_core(ReplacementChunkSpec self, CompositeEncoder output, SerialDescriptor serialDesc) {
        output.encodeStringElement(serialDesc, 0, self.targetContent);
        output.encodeStringElement(serialDesc, 1, self.replacementContent);
        if (output.shouldEncodeElementDefault(serialDesc, 2) ? true : self.startLine != -1) {
            output.encodeIntElement(serialDesc, 2, self.startLine);
        }
        if (output.shouldEncodeElementDefault(serialDesc, 3) ? true : self.endLine != -1) {
            output.encodeIntElement(serialDesc, 3, self.endLine);
        }
        if (output.shouldEncodeElementDefault(serialDesc, 4) ? true : !self.allowMultiple) {
            output.encodeBooleanElement(serialDesc, 4, self.allowMultiple);
        }
    }

    public /* synthetic */ ReplacementChunkSpec(int seen0, String targetContent, String replacementContent, int startLine, int endLine, boolean allowMultiple, SerializationConstructorMarker serializationConstructorMarker) {
        if (3 != (3 & seen0)) {
            PluginExceptionsKt.throwMissingFieldException((int)seen0, (int)3, (SerialDescriptor)$serializer.INSTANCE.getDescriptor());
        }
        this.targetContent = targetContent;
        this.replacementContent = replacementContent;
        this.startLine = (seen0 & 4) == 0 ? -1 : startLine;
        this.endLine = (seen0 & 8) == 0 ? -1 : endLine;
        this.allowMultiple = (seen0 & 0x10) == 0 ? true : allowMultiple;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\f\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a8\u0006\u0007"}, d2={"Lcom/google/aiplugin/agents/tools/write/ReplacementChunkSpec$Companion;", "", "<init>", "()V", "serializer", "Lkotlinx/serialization/KSerializer;", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkSpec;", "aiplugin.agents.agents-core"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final KSerializer<ReplacementChunkSpec> serializer() {
            return (KSerializer)$serializer.INSTANCE;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}


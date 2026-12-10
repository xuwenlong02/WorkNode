/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Lazy
 *  kotlin.LazyKt
 *  kotlin.LazyThreadSafetyMode
 *  kotlin.Metadata
 *  kotlin.jvm.JvmField
 *  kotlin.jvm.JvmStatic
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.serialization.KSerializer
 *  kotlinx.serialization.SerialName
 *  kotlinx.serialization.Serializable
 *  kotlinx.serialization.SerializationStrategy
 *  kotlinx.serialization.descriptors.SerialDescriptor
 *  kotlinx.serialization.encoding.CompositeEncoder
 *  kotlinx.serialization.internal.ArrayListSerializer
 *  kotlinx.serialization.internal.PluginExceptionsKt
 *  kotlinx.serialization.internal.SerializationConstructorMarker
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.write;

import com.google.aiplugin.agents.tools.write.ReplacementChunkArgs$;
import com.google.aiplugin.agents.tools.write.ReplacementChunkSpec;
import com.google.aiplugin.agents.tools.write.ReplacementChunkSpec$;
import com.google.studiobot.agentsdk.tools.ToolArgument;
import java.util.List;
import kotlin.Lazy;
import kotlin.LazyKt;
import kotlin.LazyThreadSafetyMode;
import kotlin.Metadata;
import kotlin.jvm.JvmField;
import kotlin.jvm.JvmStatic;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.serialization.KSerializer;
import kotlinx.serialization.SerialName;
import kotlinx.serialization.Serializable;
import kotlinx.serialization.SerializationStrategy;
import kotlinx.serialization.descriptors.SerialDescriptor;
import kotlinx.serialization.encoding.CompositeEncoder;
import kotlinx.serialization.internal.ArrayListSerializer;
import kotlinx.serialization.internal.PluginExceptionsKt;
import kotlinx.serialization.internal.SerializationConstructorMarker;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Serializable
@SerialName(value="ReplacementChunkArgs")
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000H\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\t\n\u0002\u0010\u000b\n\u0002\b\u0004\n\u0002\u0010\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\b\u0087\b\u0018\u0000 #2\u00020\u0001:\u0002\"#B!\u0012\b\b\u0001\u0010\u0002\u001a\u00020\u0003\u0012\u000e\b\u0001\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a2\u0006\u0004\b\u0007\u0010\bB5\b\u0010\u0012\u0006\u0010\t\u001a\u00020\n\u0012\b\u0010\u0002\u001a\u0004\u0018\u00010\u0003\u0012\u000e\u0010\u0004\u001a\n\u0012\u0004\u0012\u00020\u0006\u0018\u00010\u0005\u0012\b\u0010\u000b\u001a\u0004\u0018\u00010\f\u00a2\u0006\u0004\b\u0007\u0010\rJ\t\u0010\u0012\u001a\u00020\u0003H\u00c6\u0003J\u000f\u0010\u0013\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005H\u00c6\u0003J#\u0010\u0014\u001a\u00020\u00002\b\b\u0003\u0010\u0002\u001a\u00020\u00032\u000e\b\u0003\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005H\u00c6\u0001J\u0014\u0010\u0015\u001a\u00020\u00162\b\u0010\u0017\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u0018\u001a\u00020\nH\u00d6\u0081\u0004J\n\u0010\u0019\u001a\u00020\u0003H\u00d6\u0081\u0004J%\u0010\u001a\u001a\u00020\u001b2\u0006\u0010\u001c\u001a\u00020\u00002\u0006\u0010\u001d\u001a\u00020\u001e2\u0006\u0010\u001f\u001a\u00020 H\u0001\u00a2\u0006\u0002\b!R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000e\u0010\u000fR\u0017\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0010\u0010\u0011\u00a8\u0006$"}, d2={"Lcom/google/aiplugin/agents/tools/write/ReplacementChunkArgs;", "", "absolutePath", "", "replacementChunks", "", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkSpec;", "<init>", "(Ljava/lang/String;Ljava/util/List;)V", "seen0", "", "serializationConstructorMarker", "Lkotlinx/serialization/internal/SerializationConstructorMarker;", "(ILjava/lang/String;Ljava/util/List;Lkotlinx/serialization/internal/SerializationConstructorMarker;)V", "getAbsolutePath", "()Ljava/lang/String;", "getReplacementChunks", "()Ljava/util/List;", "component1", "component2", "copy", "equals", "", "other", "hashCode", "toString", "write$Self", "", "self", "output", "Lkotlinx/serialization/encoding/CompositeEncoder;", "serialDesc", "Lkotlinx/serialization/descriptors/SerialDescriptor;", "write$Self$aiplugin_agents_agents_core", "$serializer", "Companion", "aiplugin.agents.agents-core"})
public final class ReplacementChunkArgs {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final String absolutePath;
    @NotNull
    private final List<ReplacementChunkSpec> replacementChunks;
    @JvmField
    @NotNull
    private static final Lazy<KSerializer<Object>>[] $childSerializers;

    public ReplacementChunkArgs(@ToolArgument(description="The absolute path to the target file") @NotNull String absolutePath, @ToolArgument(description="A list of chunks to replace. It is best to provide multiple chunks for non-contiguous edits if possible. This must be a JSON array, not a string.") @NotNull List<ReplacementChunkSpec> replacementChunks) {
        Intrinsics.checkNotNullParameter((Object)absolutePath, (String)"absolutePath");
        Intrinsics.checkNotNullParameter(replacementChunks, (String)"replacementChunks");
        this.absolutePath = absolutePath;
        this.replacementChunks = replacementChunks;
    }

    @NotNull
    public final String getAbsolutePath() {
        return this.absolutePath;
    }

    @NotNull
    public final List<ReplacementChunkSpec> getReplacementChunks() {
        return this.replacementChunks;
    }

    @NotNull
    public final String component1() {
        return this.absolutePath;
    }

    @NotNull
    public final List<ReplacementChunkSpec> component2() {
        return this.replacementChunks;
    }

    @NotNull
    public final ReplacementChunkArgs copy(@ToolArgument(description="The absolute path to the target file") @NotNull String absolutePath, @ToolArgument(description="A list of chunks to replace. It is best to provide multiple chunks for non-contiguous edits if possible. This must be a JSON array, not a string.") @NotNull List<ReplacementChunkSpec> replacementChunks) {
        Intrinsics.checkNotNullParameter((Object)absolutePath, (String)"absolutePath");
        Intrinsics.checkNotNullParameter(replacementChunks, (String)"replacementChunks");
        return new ReplacementChunkArgs(absolutePath, replacementChunks);
    }

    public static /* synthetic */ ReplacementChunkArgs copy$default(ReplacementChunkArgs replacementChunkArgs, String string, List list, int n, Object object) {
        if ((n & 1) != 0) {
            string = replacementChunkArgs.absolutePath;
        }
        if ((n & 2) != 0) {
            list = replacementChunkArgs.replacementChunks;
        }
        return replacementChunkArgs.copy(string, list);
    }

    @NotNull
    public String toString() {
        return "ReplacementChunkArgs(absolutePath=" + this.absolutePath + ", replacementChunks=" + this.replacementChunks + ")";
    }

    public int hashCode() {
        int result2 = this.absolutePath.hashCode();
        result2 = result2 * 31 + ((Object)this.replacementChunks).hashCode();
        return result2;
    }

    public boolean equals(@Nullable Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof ReplacementChunkArgs)) {
            return false;
        }
        ReplacementChunkArgs replacementChunkArgs = (ReplacementChunkArgs)other;
        if (!Intrinsics.areEqual((Object)this.absolutePath, (Object)replacementChunkArgs.absolutePath)) {
            return false;
        }
        return Intrinsics.areEqual(this.replacementChunks, replacementChunkArgs.replacementChunks);
    }

    @JvmStatic
    public static final /* synthetic */ void write$Self$aiplugin_agents_agents_core(ReplacementChunkArgs self, CompositeEncoder output, SerialDescriptor serialDesc) {
        Lazy<KSerializer<Object>>[] lazyArray = $childSerializers;
        output.encodeStringElement(serialDesc, 0, self.absolutePath);
        output.encodeSerializableElement(serialDesc, 1, (SerializationStrategy)lazyArray[1].getValue(), self.replacementChunks);
    }

    public /* synthetic */ ReplacementChunkArgs(int seen0, String absolutePath, List replacementChunks, SerializationConstructorMarker serializationConstructorMarker) {
        if (3 != (3 & seen0)) {
            PluginExceptionsKt.throwMissingFieldException((int)seen0, (int)3, (SerialDescriptor)$serializer.INSTANCE.getDescriptor());
        }
        this.absolutePath = absolutePath;
        this.replacementChunks = replacementChunks;
    }

    public static final /* synthetic */ Lazy[] access$get$childSerializers$cp() {
        return $childSerializers;
    }

    static {
        Lazy[] lazyArray = new Lazy[]{null, LazyKt.lazy((LazyThreadSafetyMode)LazyThreadSafetyMode.PUBLICATION, () -> (KSerializer)new ArrayListSerializer((KSerializer)ReplacementChunkSpec$.serializer.INSTANCE))};
        $childSerializers = lazyArray;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\f\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a8\u0006\u0007"}, d2={"Lcom/google/aiplugin/agents/tools/write/ReplacementChunkArgs$Companion;", "", "<init>", "()V", "serializer", "Lkotlinx/serialization/KSerializer;", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkArgs;", "aiplugin.agents.agents-core"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final KSerializer<ReplacementChunkArgs> serializer() {
            return (KSerializer)$serializer.INSTANCE;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}


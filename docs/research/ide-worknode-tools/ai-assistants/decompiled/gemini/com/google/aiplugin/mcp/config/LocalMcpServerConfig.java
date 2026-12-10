/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  kotlin.Lazy
 *  kotlin.LazyKt
 *  kotlin.LazyThreadSafetyMode
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.MapsKt
 *  kotlin.jvm.JvmField
 *  kotlin.jvm.JvmStatic
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.serialization.KSerializer
 *  kotlinx.serialization.Serializable
 *  kotlinx.serialization.SerializationStrategy
 *  kotlinx.serialization.descriptors.SerialDescriptor
 *  kotlinx.serialization.encoding.CompositeEncoder
 *  kotlinx.serialization.internal.ArrayListSerializer
 *  kotlinx.serialization.internal.LinkedHashMapSerializer
 *  kotlinx.serialization.internal.PluginExceptionsKt
 *  kotlinx.serialization.internal.SerializationConstructorMarker
 *  kotlinx.serialization.internal.StringSerializer
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.mcp.config;

import androidx.compose.runtime.internal.StabilityInferred;
import com.google.aiplugin.mcp.config.LocalMcpServerConfig$;
import com.google.aiplugin.mcp.config.McpServerConfig;
import java.util.List;
import java.util.Map;
import kotlin.Lazy;
import kotlin.LazyKt;
import kotlin.LazyThreadSafetyMode;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.collections.MapsKt;
import kotlin.jvm.JvmField;
import kotlin.jvm.JvmStatic;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.serialization.KSerializer;
import kotlinx.serialization.Serializable;
import kotlinx.serialization.SerializationStrategy;
import kotlinx.serialization.descriptors.SerialDescriptor;
import kotlinx.serialization.encoding.CompositeEncoder;
import kotlinx.serialization.internal.ArrayListSerializer;
import kotlinx.serialization.internal.LinkedHashMapSerializer;
import kotlinx.serialization.internal.PluginExceptionsKt;
import kotlinx.serialization.internal.SerializationConstructorMarker;
import kotlinx.serialization.internal.StringSerializer;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Serializable
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000P\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0010 \n\u0000\n\u0002\u0010$\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0006\n\u0002\u0010\b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0016\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\b\u0087\b\u0018\u0000 52\u00020\u0001:\u000245Bi\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u000e\b\u0002\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00030\u0005\u0012\u0014\b\u0002\u0010\u0006\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00030\u0007\u0012\b\b\u0002\u0010\b\u001a\u00020\t\u0012\b\b\u0002\u0010\n\u001a\u00020\t\u0012\u000e\b\u0002\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\u00030\u0005\u0012\u000e\b\u0002\u0010\f\u001a\b\u0012\u0004\u0012\u00020\u00030\u0005\u00a2\u0006\u0004\b\r\u0010\u000eB{\b\u0010\u0012\u0006\u0010\u000f\u001a\u00020\u0010\u0012\b\u0010\u0002\u001a\u0004\u0018\u00010\u0003\u0012\u000e\u0010\u0004\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u0005\u0012\u0014\u0010\u0006\u001a\u0010\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u0007\u0012\u0006\u0010\b\u001a\u00020\t\u0012\u0006\u0010\n\u001a\u00020\t\u0012\u000e\u0010\u000b\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u0005\u0012\u000e\u0010\f\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u0005\u0012\b\u0010\u0011\u001a\u0004\u0018\u00010\u0012\u00a2\u0006\u0004\b\r\u0010\u0013J\t\u0010\u001f\u001a\u00020\u0003H\u00c6\u0003J\u000f\u0010 \u001a\b\u0012\u0004\u0012\u00020\u00030\u0005H\u00c6\u0003J\u0015\u0010!\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00030\u0007H\u00c6\u0003J\t\u0010\"\u001a\u00020\tH\u00c6\u0003J\t\u0010#\u001a\u00020\tH\u00c6\u0003J\u000f\u0010$\u001a\b\u0012\u0004\u0012\u00020\u00030\u0005H\u00c6\u0003J\u000f\u0010%\u001a\b\u0012\u0004\u0012\u00020\u00030\u0005H\u00c6\u0003Jm\u0010&\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\u000e\b\u0002\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00030\u00052\u0014\b\u0002\u0010\u0006\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00030\u00072\b\b\u0002\u0010\b\u001a\u00020\t2\b\b\u0002\u0010\n\u001a\u00020\t2\u000e\b\u0002\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\u00030\u00052\u000e\b\u0002\u0010\f\u001a\b\u0012\u0004\u0012\u00020\u00030\u0005H\u00c6\u0001J\u0014\u0010'\u001a\u00020\t2\b\u0010(\u001a\u0004\u0018\u00010)H\u00d6\u0083\u0004J\n\u0010*\u001a\u00020\u0010H\u00d6\u0081\u0004J\n\u0010+\u001a\u00020\u0003H\u00d6\u0081\u0004J%\u0010,\u001a\u00020-2\u0006\u0010.\u001a\u00020\u00002\u0006\u0010/\u001a\u0002002\u0006\u00101\u001a\u000202H\u0001\u00a2\u0006\u0002\b3R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0014\u0010\u0015R\u0017\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00030\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0016\u0010\u0017R\u001d\u0010\u0006\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00030\u0007\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0018\u0010\u0019R\u0014\u0010\b\u001a\u00020\tX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001a\u0010\u001bR\u0014\u0010\n\u001a\u00020\tX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001c\u0010\u001bR\u001a\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\u00030\u0005X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001d\u0010\u0017R\u001a\u0010\f\u001a\b\u0012\u0004\u0012\u00020\u00030\u0005X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001e\u0010\u0017\u00a8\u00066"}, d2={"Lcom/google/aiplugin/mcp/config/LocalMcpServerConfig;", "Lcom/google/aiplugin/mcp/config/McpServerConfig;", "command", "", "args", "", "env", "", "enabled", "", "trust", "includeTools", "excludeTools", "<init>", "(Ljava/lang/String;Ljava/util/List;Ljava/util/Map;ZZLjava/util/List;Ljava/util/List;)V", "seen0", "", "serializationConstructorMarker", "Lkotlinx/serialization/internal/SerializationConstructorMarker;", "(ILjava/lang/String;Ljava/util/List;Ljava/util/Map;ZZLjava/util/List;Ljava/util/List;Lkotlinx/serialization/internal/SerializationConstructorMarker;)V", "getCommand", "()Ljava/lang/String;", "getArgs", "()Ljava/util/List;", "getEnv", "()Ljava/util/Map;", "getEnabled", "()Z", "getTrust", "getIncludeTools", "getExcludeTools", "component1", "component2", "component3", "component4", "component5", "component6", "component7", "copy", "equals", "other", "", "hashCode", "toString", "write$Self", "", "self", "output", "Lkotlinx/serialization/encoding/CompositeEncoder;", "serialDesc", "Lkotlinx/serialization/descriptors/SerialDescriptor;", "write$Self$aiplugin_mcp_client_sdkcompat", "$serializer", "Companion", "aiplugin.mcp.client.sdkcompat"})
@StabilityInferred(parameters=0)
public final class LocalMcpServerConfig
implements McpServerConfig {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final String command;
    @NotNull
    private final List<String> args;
    @NotNull
    private final Map<String, String> env;
    private final boolean enabled;
    private final boolean trust;
    @NotNull
    private final List<String> includeTools;
    @NotNull
    private final List<String> excludeTools;
    public static final int $stable = 8;
    @JvmField
    @NotNull
    private static final Lazy<KSerializer<Object>>[] $childSerializers;

    public LocalMcpServerConfig(@NotNull String command, @NotNull List<String> args, @NotNull Map<String, String> env, boolean enabled, boolean trust, @NotNull List<String> includeTools, @NotNull List<String> excludeTools) {
        Intrinsics.checkNotNullParameter((Object)command, (String)"command");
        Intrinsics.checkNotNullParameter(args, (String)"args");
        Intrinsics.checkNotNullParameter(env, (String)"env");
        Intrinsics.checkNotNullParameter(includeTools, (String)"includeTools");
        Intrinsics.checkNotNullParameter(excludeTools, (String)"excludeTools");
        this.command = command;
        this.args = args;
        this.env = env;
        this.enabled = enabled;
        this.trust = trust;
        this.includeTools = includeTools;
        this.excludeTools = excludeTools;
    }

    public /* synthetic */ LocalMcpServerConfig(String string, List list, Map map2, boolean bl, boolean bl2, List list2, List list3, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 2) != 0) {
            list = CollectionsKt.emptyList();
        }
        if ((n & 4) != 0) {
            map2 = MapsKt.emptyMap();
        }
        if ((n & 8) != 0) {
            bl = true;
        }
        if ((n & 0x10) != 0) {
            bl2 = false;
        }
        if ((n & 0x20) != 0) {
            list2 = CollectionsKt.emptyList();
        }
        if ((n & 0x40) != 0) {
            list3 = CollectionsKt.emptyList();
        }
        this(string, list, map2, bl, bl2, list2, list3);
    }

    @NotNull
    public final String getCommand() {
        return this.command;
    }

    @NotNull
    public final List<String> getArgs() {
        return this.args;
    }

    @NotNull
    public final Map<String, String> getEnv() {
        return this.env;
    }

    @Override
    public boolean getEnabled() {
        return this.enabled;
    }

    @Override
    public boolean getTrust() {
        return this.trust;
    }

    @Override
    @NotNull
    public List<String> getIncludeTools() {
        return this.includeTools;
    }

    @Override
    @NotNull
    public List<String> getExcludeTools() {
        return this.excludeTools;
    }

    @NotNull
    public final String component1() {
        return this.command;
    }

    @NotNull
    public final List<String> component2() {
        return this.args;
    }

    @NotNull
    public final Map<String, String> component3() {
        return this.env;
    }

    public final boolean component4() {
        return this.enabled;
    }

    public final boolean component5() {
        return this.trust;
    }

    @NotNull
    public final List<String> component6() {
        return this.includeTools;
    }

    @NotNull
    public final List<String> component7() {
        return this.excludeTools;
    }

    @NotNull
    public final LocalMcpServerConfig copy(@NotNull String command, @NotNull List<String> args, @NotNull Map<String, String> env, boolean enabled, boolean trust, @NotNull List<String> includeTools, @NotNull List<String> excludeTools) {
        Intrinsics.checkNotNullParameter((Object)command, (String)"command");
        Intrinsics.checkNotNullParameter(args, (String)"args");
        Intrinsics.checkNotNullParameter(env, (String)"env");
        Intrinsics.checkNotNullParameter(includeTools, (String)"includeTools");
        Intrinsics.checkNotNullParameter(excludeTools, (String)"excludeTools");
        return new LocalMcpServerConfig(command, args, env, enabled, trust, includeTools, excludeTools);
    }

    public static /* synthetic */ LocalMcpServerConfig copy$default(LocalMcpServerConfig localMcpServerConfig, String string, List list, Map map2, boolean bl, boolean bl2, List list2, List list3, int n, Object object) {
        if ((n & 1) != 0) {
            string = localMcpServerConfig.command;
        }
        if ((n & 2) != 0) {
            list = localMcpServerConfig.args;
        }
        if ((n & 4) != 0) {
            map2 = localMcpServerConfig.env;
        }
        if ((n & 8) != 0) {
            bl = localMcpServerConfig.enabled;
        }
        if ((n & 0x10) != 0) {
            bl2 = localMcpServerConfig.trust;
        }
        if ((n & 0x20) != 0) {
            list2 = localMcpServerConfig.includeTools;
        }
        if ((n & 0x40) != 0) {
            list3 = localMcpServerConfig.excludeTools;
        }
        return localMcpServerConfig.copy(string, list, map2, bl, bl2, list2, list3);
    }

    @NotNull
    public String toString() {
        return "LocalMcpServerConfig(command=" + this.command + ", args=" + this.args + ", env=" + this.env + ", enabled=" + this.enabled + ", trust=" + this.trust + ", includeTools=" + this.includeTools + ", excludeTools=" + this.excludeTools + ")";
    }

    public int hashCode() {
        int result2 = this.command.hashCode();
        result2 = result2 * 31 + ((Object)this.args).hashCode();
        result2 = result2 * 31 + ((Object)this.env).hashCode();
        result2 = result2 * 31 + Boolean.hashCode(this.enabled);
        result2 = result2 * 31 + Boolean.hashCode(this.trust);
        result2 = result2 * 31 + ((Object)this.includeTools).hashCode();
        result2 = result2 * 31 + ((Object)this.excludeTools).hashCode();
        return result2;
    }

    public boolean equals(@Nullable Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof LocalMcpServerConfig)) {
            return false;
        }
        LocalMcpServerConfig localMcpServerConfig = (LocalMcpServerConfig)other;
        if (!Intrinsics.areEqual((Object)this.command, (Object)localMcpServerConfig.command)) {
            return false;
        }
        if (!Intrinsics.areEqual(this.args, localMcpServerConfig.args)) {
            return false;
        }
        if (!Intrinsics.areEqual(this.env, localMcpServerConfig.env)) {
            return false;
        }
        if (this.enabled != localMcpServerConfig.enabled) {
            return false;
        }
        if (this.trust != localMcpServerConfig.trust) {
            return false;
        }
        if (!Intrinsics.areEqual(this.includeTools, localMcpServerConfig.includeTools)) {
            return false;
        }
        return Intrinsics.areEqual(this.excludeTools, localMcpServerConfig.excludeTools);
    }

    @JvmStatic
    public static final /* synthetic */ void write$Self$aiplugin_mcp_client_sdkcompat(LocalMcpServerConfig self, CompositeEncoder output, SerialDescriptor serialDesc) {
        Lazy<KSerializer<Object>>[] lazyArray = $childSerializers;
        output.encodeStringElement(serialDesc, 0, self.command);
        if (output.shouldEncodeElementDefault(serialDesc, 1) ? true : !Intrinsics.areEqual(self.args, (Object)CollectionsKt.emptyList())) {
            output.encodeSerializableElement(serialDesc, 1, (SerializationStrategy)lazyArray[1].getValue(), self.args);
        }
        if (output.shouldEncodeElementDefault(serialDesc, 2) ? true : !Intrinsics.areEqual(self.env, (Object)MapsKt.emptyMap())) {
            output.encodeSerializableElement(serialDesc, 2, (SerializationStrategy)lazyArray[2].getValue(), self.env);
        }
        if (output.shouldEncodeElementDefault(serialDesc, 3) ? true : !self.getEnabled()) {
            output.encodeBooleanElement(serialDesc, 3, self.getEnabled());
        }
        if (output.shouldEncodeElementDefault(serialDesc, 4) ? true : self.getTrust()) {
            output.encodeBooleanElement(serialDesc, 4, self.getTrust());
        }
        if (output.shouldEncodeElementDefault(serialDesc, 5) ? true : !Intrinsics.areEqual(self.getIncludeTools(), (Object)CollectionsKt.emptyList())) {
            output.encodeSerializableElement(serialDesc, 5, (SerializationStrategy)lazyArray[5].getValue(), self.getIncludeTools());
        }
        if (output.shouldEncodeElementDefault(serialDesc, 6) ? true : !Intrinsics.areEqual(self.getExcludeTools(), (Object)CollectionsKt.emptyList())) {
            output.encodeSerializableElement(serialDesc, 6, (SerializationStrategy)lazyArray[6].getValue(), self.getExcludeTools());
        }
    }

    public /* synthetic */ LocalMcpServerConfig(int seen0, String command, List args, Map env, boolean enabled, boolean trust, List includeTools, List excludeTools, SerializationConstructorMarker serializationConstructorMarker) {
        if (1 != (1 & seen0)) {
            PluginExceptionsKt.throwMissingFieldException((int)seen0, (int)1, (SerialDescriptor)$serializer.INSTANCE.getDescriptor());
        }
        this.command = command;
        this.args = (seen0 & 2) == 0 ? CollectionsKt.emptyList() : args;
        this.env = (seen0 & 4) == 0 ? MapsKt.emptyMap() : env;
        this.enabled = (seen0 & 8) == 0 ? true : enabled;
        this.trust = (seen0 & 0x10) == 0 ? false : trust;
        this.includeTools = (seen0 & 0x20) == 0 ? CollectionsKt.emptyList() : includeTools;
        this.excludeTools = (seen0 & 0x40) == 0 ? CollectionsKt.emptyList() : excludeTools;
    }

    public static final /* synthetic */ Lazy[] access$get$childSerializers$cp() {
        return $childSerializers;
    }

    static {
        Lazy[] lazyArray = new Lazy[]{null, LazyKt.lazy((LazyThreadSafetyMode)LazyThreadSafetyMode.PUBLICATION, () -> (KSerializer)new ArrayListSerializer((KSerializer)StringSerializer.INSTANCE)), LazyKt.lazy((LazyThreadSafetyMode)LazyThreadSafetyMode.PUBLICATION, () -> (KSerializer)new LinkedHashMapSerializer((KSerializer)StringSerializer.INSTANCE, (KSerializer)StringSerializer.INSTANCE)), null, null, LazyKt.lazy((LazyThreadSafetyMode)LazyThreadSafetyMode.PUBLICATION, () -> (KSerializer)new ArrayListSerializer((KSerializer)StringSerializer.INSTANCE)), LazyKt.lazy((LazyThreadSafetyMode)LazyThreadSafetyMode.PUBLICATION, () -> (KSerializer)new ArrayListSerializer((KSerializer)StringSerializer.INSTANCE))};
        $childSerializers = lazyArray;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\f\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a8\u0006\u0007"}, d2={"Lcom/google/aiplugin/mcp/config/LocalMcpServerConfig$Companion;", "", "<init>", "()V", "serializer", "Lkotlinx/serialization/KSerializer;", "Lcom/google/aiplugin/mcp/config/LocalMcpServerConfig;", "aiplugin.mcp.client.sdkcompat"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final KSerializer<LocalMcpServerConfig> serializer() {
            return (KSerializer)$serializer.INSTANCE;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}


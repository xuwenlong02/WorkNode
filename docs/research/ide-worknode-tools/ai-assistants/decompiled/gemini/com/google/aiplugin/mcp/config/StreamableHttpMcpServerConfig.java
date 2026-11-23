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
import com.google.aiplugin.mcp.config.McpOAuthConfig;
import com.google.aiplugin.mcp.config.McpOAuthConfig$;
import com.google.aiplugin.mcp.config.McpServerConfig;
import com.google.aiplugin.mcp.config.StreamableHttpMcpServerConfig$;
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
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000^\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0010$\n\u0000\n\u0002\u0010\t\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010 \n\u0002\b\u0004\n\u0002\u0010\b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u001a\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\b\u0087\b\u0018\u0000 <2\u00020\u0001:\u0002;<Bo\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0014\b\u0002\u0010\u0004\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00030\u0005\u0012\b\b\u0002\u0010\u0006\u001a\u00020\u0007\u0012\n\b\u0002\u0010\b\u001a\u0004\u0018\u00010\t\u0012\b\b\u0002\u0010\n\u001a\u00020\u000b\u0012\b\b\u0002\u0010\f\u001a\u00020\u000b\u0012\u000e\b\u0002\u0010\r\u001a\b\u0012\u0004\u0012\u00020\u00030\u000e\u0012\u000e\b\u0002\u0010\u000f\u001a\b\u0012\u0004\u0012\u00020\u00030\u000e\u00a2\u0006\u0004\b\u0010\u0010\u0011B}\b\u0010\u0012\u0006\u0010\u0012\u001a\u00020\u0013\u0012\b\u0010\u0002\u001a\u0004\u0018\u00010\u0003\u0012\u0014\u0010\u0004\u001a\u0010\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u0012\b\u0010\b\u001a\u0004\u0018\u00010\t\u0012\u0006\u0010\n\u001a\u00020\u000b\u0012\u0006\u0010\f\u001a\u00020\u000b\u0012\u000e\u0010\r\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u000e\u0012\u000e\u0010\u000f\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u000e\u0012\b\u0010\u0014\u001a\u0004\u0018\u00010\u0015\u00a2\u0006\u0004\b\u0010\u0010\u0016J\t\u0010%\u001a\u00020\u0003H\u00c6\u0003J\u0015\u0010&\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00030\u0005H\u00c6\u0003J\t\u0010'\u001a\u00020\u0007H\u00c6\u0003J\u000b\u0010(\u001a\u0004\u0018\u00010\tH\u00c6\u0003J\t\u0010)\u001a\u00020\u000bH\u00c6\u0003J\t\u0010*\u001a\u00020\u000bH\u00c6\u0003J\u000f\u0010+\u001a\b\u0012\u0004\u0012\u00020\u00030\u000eH\u00c6\u0003J\u000f\u0010,\u001a\b\u0012\u0004\u0012\u00020\u00030\u000eH\u00c6\u0003Js\u0010-\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\u0014\b\u0002\u0010\u0004\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00030\u00052\b\b\u0002\u0010\u0006\u001a\u00020\u00072\n\b\u0002\u0010\b\u001a\u0004\u0018\u00010\t2\b\b\u0002\u0010\n\u001a\u00020\u000b2\b\b\u0002\u0010\f\u001a\u00020\u000b2\u000e\b\u0002\u0010\r\u001a\b\u0012\u0004\u0012\u00020\u00030\u000e2\u000e\b\u0002\u0010\u000f\u001a\b\u0012\u0004\u0012\u00020\u00030\u000eH\u00c6\u0001J\u0014\u0010.\u001a\u00020\u000b2\b\u0010/\u001a\u0004\u0018\u000100H\u00d6\u0083\u0004J\n\u00101\u001a\u00020\u0013H\u00d6\u0081\u0004J\n\u00102\u001a\u00020\u0003H\u00d6\u0081\u0004J%\u00103\u001a\u0002042\u0006\u00105\u001a\u00020\u00002\u0006\u00106\u001a\u0002072\u0006\u00108\u001a\u000209H\u0001\u00a2\u0006\u0002\b:R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0017\u0010\u0018R\u001d\u0010\u0004\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00030\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0019\u0010\u001aR\u0011\u0010\u0006\u001a\u00020\u0007\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001b\u0010\u001cR\u0013\u0010\b\u001a\u0004\u0018\u00010\t\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001d\u0010\u001eR\u0014\u0010\n\u001a\u00020\u000bX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001f\u0010 R\u0014\u0010\f\u001a\u00020\u000bX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b!\u0010 R\u001a\u0010\r\u001a\b\u0012\u0004\u0012\u00020\u00030\u000eX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\"\u0010#R\u001a\u0010\u000f\u001a\b\u0012\u0004\u0012\u00020\u00030\u000eX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b$\u0010#\u00a8\u0006="}, d2={"Lcom/google/aiplugin/mcp/config/StreamableHttpMcpServerConfig;", "Lcom/google/aiplugin/mcp/config/McpServerConfig;", "httpUrl", "", "headers", "", "timeout", "", "oauth", "Lcom/google/aiplugin/mcp/config/McpOAuthConfig;", "enabled", "", "trust", "includeTools", "", "excludeTools", "<init>", "(Ljava/lang/String;Ljava/util/Map;JLcom/google/aiplugin/mcp/config/McpOAuthConfig;ZZLjava/util/List;Ljava/util/List;)V", "seen0", "", "serializationConstructorMarker", "Lkotlinx/serialization/internal/SerializationConstructorMarker;", "(ILjava/lang/String;Ljava/util/Map;JLcom/google/aiplugin/mcp/config/McpOAuthConfig;ZZLjava/util/List;Ljava/util/List;Lkotlinx/serialization/internal/SerializationConstructorMarker;)V", "getHttpUrl", "()Ljava/lang/String;", "getHeaders", "()Ljava/util/Map;", "getTimeout", "()J", "getOauth", "()Lcom/google/aiplugin/mcp/config/McpOAuthConfig;", "getEnabled", "()Z", "getTrust", "getIncludeTools", "()Ljava/util/List;", "getExcludeTools", "component1", "component2", "component3", "component4", "component5", "component6", "component7", "component8", "copy", "equals", "other", "", "hashCode", "toString", "write$Self", "", "self", "output", "Lkotlinx/serialization/encoding/CompositeEncoder;", "serialDesc", "Lkotlinx/serialization/descriptors/SerialDescriptor;", "write$Self$aiplugin_mcp_client_sdkcompat", "$serializer", "Companion", "aiplugin.mcp.client.sdkcompat"})
@StabilityInferred(parameters=0)
public final class StreamableHttpMcpServerConfig
implements McpServerConfig {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final String httpUrl;
    @NotNull
    private final Map<String, String> headers;
    private final long timeout;
    @Nullable
    private final McpOAuthConfig oauth;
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

    public StreamableHttpMcpServerConfig(@NotNull String httpUrl, @NotNull Map<String, String> headers, long timeout, @Nullable McpOAuthConfig oauth, boolean enabled, boolean trust, @NotNull List<String> includeTools, @NotNull List<String> excludeTools) {
        Intrinsics.checkNotNullParameter((Object)httpUrl, (String)"httpUrl");
        Intrinsics.checkNotNullParameter(headers, (String)"headers");
        Intrinsics.checkNotNullParameter(includeTools, (String)"includeTools");
        Intrinsics.checkNotNullParameter(excludeTools, (String)"excludeTools");
        this.httpUrl = httpUrl;
        this.headers = headers;
        this.timeout = timeout;
        this.oauth = oauth;
        this.enabled = enabled;
        this.trust = trust;
        this.includeTools = includeTools;
        this.excludeTools = excludeTools;
    }

    public /* synthetic */ StreamableHttpMcpServerConfig(String string, Map map2, long l2, McpOAuthConfig mcpOAuthConfig, boolean bl, boolean bl2, List list, List list2, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 2) != 0) {
            map2 = MapsKt.emptyMap();
        }
        if ((n & 4) != 0) {
            l2 = -1L;
        }
        if ((n & 8) != 0) {
            mcpOAuthConfig = null;
        }
        if ((n & 0x10) != 0) {
            bl = true;
        }
        if ((n & 0x20) != 0) {
            bl2 = false;
        }
        if ((n & 0x40) != 0) {
            list = CollectionsKt.emptyList();
        }
        if ((n & 0x80) != 0) {
            list2 = CollectionsKt.emptyList();
        }
        this(string, map2, l2, mcpOAuthConfig, bl, bl2, list, list2);
    }

    @NotNull
    public final String getHttpUrl() {
        return this.httpUrl;
    }

    @NotNull
    public final Map<String, String> getHeaders() {
        return this.headers;
    }

    public final long getTimeout() {
        return this.timeout;
    }

    @Nullable
    public final McpOAuthConfig getOauth() {
        return this.oauth;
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
        return this.httpUrl;
    }

    @NotNull
    public final Map<String, String> component2() {
        return this.headers;
    }

    public final long component3() {
        return this.timeout;
    }

    @Nullable
    public final McpOAuthConfig component4() {
        return this.oauth;
    }

    public final boolean component5() {
        return this.enabled;
    }

    public final boolean component6() {
        return this.trust;
    }

    @NotNull
    public final List<String> component7() {
        return this.includeTools;
    }

    @NotNull
    public final List<String> component8() {
        return this.excludeTools;
    }

    @NotNull
    public final StreamableHttpMcpServerConfig copy(@NotNull String httpUrl, @NotNull Map<String, String> headers, long timeout, @Nullable McpOAuthConfig oauth, boolean enabled, boolean trust, @NotNull List<String> includeTools, @NotNull List<String> excludeTools) {
        Intrinsics.checkNotNullParameter((Object)httpUrl, (String)"httpUrl");
        Intrinsics.checkNotNullParameter(headers, (String)"headers");
        Intrinsics.checkNotNullParameter(includeTools, (String)"includeTools");
        Intrinsics.checkNotNullParameter(excludeTools, (String)"excludeTools");
        return new StreamableHttpMcpServerConfig(httpUrl, headers, timeout, oauth, enabled, trust, includeTools, excludeTools);
    }

    public static /* synthetic */ StreamableHttpMcpServerConfig copy$default(StreamableHttpMcpServerConfig streamableHttpMcpServerConfig, String string, Map map2, long l2, McpOAuthConfig mcpOAuthConfig, boolean bl, boolean bl2, List list, List list2, int n, Object object) {
        if ((n & 1) != 0) {
            string = streamableHttpMcpServerConfig.httpUrl;
        }
        if ((n & 2) != 0) {
            map2 = streamableHttpMcpServerConfig.headers;
        }
        if ((n & 4) != 0) {
            l2 = streamableHttpMcpServerConfig.timeout;
        }
        if ((n & 8) != 0) {
            mcpOAuthConfig = streamableHttpMcpServerConfig.oauth;
        }
        if ((n & 0x10) != 0) {
            bl = streamableHttpMcpServerConfig.enabled;
        }
        if ((n & 0x20) != 0) {
            bl2 = streamableHttpMcpServerConfig.trust;
        }
        if ((n & 0x40) != 0) {
            list = streamableHttpMcpServerConfig.includeTools;
        }
        if ((n & 0x80) != 0) {
            list2 = streamableHttpMcpServerConfig.excludeTools;
        }
        return streamableHttpMcpServerConfig.copy(string, map2, l2, mcpOAuthConfig, bl, bl2, list, list2);
    }

    @NotNull
    public String toString() {
        return "StreamableHttpMcpServerConfig(httpUrl=" + this.httpUrl + ", headers=" + this.headers + ", timeout=" + this.timeout + ", oauth=" + this.oauth + ", enabled=" + this.enabled + ", trust=" + this.trust + ", includeTools=" + this.includeTools + ", excludeTools=" + this.excludeTools + ")";
    }

    public int hashCode() {
        int result2 = this.httpUrl.hashCode();
        result2 = result2 * 31 + ((Object)this.headers).hashCode();
        result2 = result2 * 31 + Long.hashCode(this.timeout);
        result2 = result2 * 31 + (this.oauth == null ? 0 : this.oauth.hashCode());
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
        if (!(other instanceof StreamableHttpMcpServerConfig)) {
            return false;
        }
        StreamableHttpMcpServerConfig streamableHttpMcpServerConfig = (StreamableHttpMcpServerConfig)other;
        if (!Intrinsics.areEqual((Object)this.httpUrl, (Object)streamableHttpMcpServerConfig.httpUrl)) {
            return false;
        }
        if (!Intrinsics.areEqual(this.headers, streamableHttpMcpServerConfig.headers)) {
            return false;
        }
        if (this.timeout != streamableHttpMcpServerConfig.timeout) {
            return false;
        }
        if (!Intrinsics.areEqual((Object)this.oauth, (Object)streamableHttpMcpServerConfig.oauth)) {
            return false;
        }
        if (this.enabled != streamableHttpMcpServerConfig.enabled) {
            return false;
        }
        if (this.trust != streamableHttpMcpServerConfig.trust) {
            return false;
        }
        if (!Intrinsics.areEqual(this.includeTools, streamableHttpMcpServerConfig.includeTools)) {
            return false;
        }
        return Intrinsics.areEqual(this.excludeTools, streamableHttpMcpServerConfig.excludeTools);
    }

    @JvmStatic
    public static final /* synthetic */ void write$Self$aiplugin_mcp_client_sdkcompat(StreamableHttpMcpServerConfig self, CompositeEncoder output, SerialDescriptor serialDesc) {
        Lazy<KSerializer<Object>>[] lazyArray = $childSerializers;
        output.encodeStringElement(serialDesc, 0, self.httpUrl);
        if (output.shouldEncodeElementDefault(serialDesc, 1) ? true : !Intrinsics.areEqual(self.headers, (Object)MapsKt.emptyMap())) {
            output.encodeSerializableElement(serialDesc, 1, (SerializationStrategy)lazyArray[1].getValue(), self.headers);
        }
        if (output.shouldEncodeElementDefault(serialDesc, 2) ? true : self.timeout != -1L) {
            output.encodeLongElement(serialDesc, 2, self.timeout);
        }
        if (output.shouldEncodeElementDefault(serialDesc, 3) ? true : self.oauth != null) {
            output.encodeNullableSerializableElement(serialDesc, 3, (SerializationStrategy)McpOAuthConfig$.serializer.INSTANCE, (Object)self.oauth);
        }
        if (output.shouldEncodeElementDefault(serialDesc, 4) ? true : !self.getEnabled()) {
            output.encodeBooleanElement(serialDesc, 4, self.getEnabled());
        }
        if (output.shouldEncodeElementDefault(serialDesc, 5) ? true : self.getTrust()) {
            output.encodeBooleanElement(serialDesc, 5, self.getTrust());
        }
        if (output.shouldEncodeElementDefault(serialDesc, 6) ? true : !Intrinsics.areEqual(self.getIncludeTools(), (Object)CollectionsKt.emptyList())) {
            output.encodeSerializableElement(serialDesc, 6, (SerializationStrategy)lazyArray[6].getValue(), self.getIncludeTools());
        }
        if (output.shouldEncodeElementDefault(serialDesc, 7) ? true : !Intrinsics.areEqual(self.getExcludeTools(), (Object)CollectionsKt.emptyList())) {
            output.encodeSerializableElement(serialDesc, 7, (SerializationStrategy)lazyArray[7].getValue(), self.getExcludeTools());
        }
    }

    public /* synthetic */ StreamableHttpMcpServerConfig(int seen0, String httpUrl, Map headers, long timeout, McpOAuthConfig oauth, boolean enabled, boolean trust, List includeTools, List excludeTools, SerializationConstructorMarker serializationConstructorMarker) {
        if (1 != (1 & seen0)) {
            PluginExceptionsKt.throwMissingFieldException((int)seen0, (int)1, (SerialDescriptor)$serializer.INSTANCE.getDescriptor());
        }
        this.httpUrl = httpUrl;
        this.headers = (seen0 & 2) == 0 ? MapsKt.emptyMap() : headers;
        this.timeout = (seen0 & 4) == 0 ? -1L : timeout;
        this.oauth = (seen0 & 8) == 0 ? null : oauth;
        this.enabled = (seen0 & 0x10) == 0 ? true : enabled;
        this.trust = (seen0 & 0x20) == 0 ? false : trust;
        this.includeTools = (seen0 & 0x40) == 0 ? CollectionsKt.emptyList() : includeTools;
        this.excludeTools = (seen0 & 0x80) == 0 ? CollectionsKt.emptyList() : excludeTools;
    }

    public static final /* synthetic */ Lazy[] access$get$childSerializers$cp() {
        return $childSerializers;
    }

    static {
        Lazy[] lazyArray = new Lazy[]{null, LazyKt.lazy((LazyThreadSafetyMode)LazyThreadSafetyMode.PUBLICATION, () -> (KSerializer)new LinkedHashMapSerializer((KSerializer)StringSerializer.INSTANCE, (KSerializer)StringSerializer.INSTANCE)), null, null, null, null, LazyKt.lazy((LazyThreadSafetyMode)LazyThreadSafetyMode.PUBLICATION, () -> (KSerializer)new ArrayListSerializer((KSerializer)StringSerializer.INSTANCE)), LazyKt.lazy((LazyThreadSafetyMode)LazyThreadSafetyMode.PUBLICATION, () -> (KSerializer)new ArrayListSerializer((KSerializer)StringSerializer.INSTANCE))};
        $childSerializers = lazyArray;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\f\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a8\u0006\u0007"}, d2={"Lcom/google/aiplugin/mcp/config/StreamableHttpMcpServerConfig$Companion;", "", "<init>", "()V", "serializer", "Lkotlinx/serialization/KSerializer;", "Lcom/google/aiplugin/mcp/config/StreamableHttpMcpServerConfig;", "aiplugin.mcp.client.sdkcompat"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final KSerializer<StreamableHttpMcpServerConfig> serializer() {
            return (KSerializer)$serializer.INSTANCE;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}


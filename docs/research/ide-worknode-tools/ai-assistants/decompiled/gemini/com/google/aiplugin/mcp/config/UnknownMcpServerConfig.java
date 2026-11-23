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
 *  kotlinx.serialization.KSerializer
 *  kotlinx.serialization.Serializable
 *  kotlinx.serialization.internal.ObjectSerializer
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.mcp.config;

import androidx.compose.runtime.internal.StabilityInferred;
import com.google.aiplugin.mcp.config.McpServerConfig;
import java.lang.annotation.Annotation;
import java.util.List;
import kotlin.Lazy;
import kotlin.LazyKt;
import kotlin.LazyThreadSafetyMode;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlinx.serialization.KSerializer;
import kotlinx.serialization.Serializable;
import kotlinx.serialization.internal.ObjectSerializer;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Serializable
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00004\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0002\b\u0005\n\u0002\u0010 \n\u0002\u0010\u000e\n\u0002\b\u0006\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\b\u00c7\n\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0014\u0010\u0011\u001a\u00020\u00052\b\u0010\u0012\u001a\u0004\u0018\u00010\u0013H\u00d6\u0083\u0004J\n\u0010\u0014\u001a\u00020\u0015H\u00d6\u0081\u0004J\f\u0010\u0016\u001a\b\u0012\u0004\u0012\u00020\u00000\u0017J\n\u0010\u0018\u001a\u00020\fH\u00d6\u0081\u0004R\u0014\u0010\u0004\u001a\u00020\u0005X\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0006\u0010\u0007R\u0014\u0010\b\u001a\u00020\u0005X\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\t\u0010\u0007R\u001a\u0010\n\u001a\b\u0012\u0004\u0012\u00020\f0\u000bX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\r\u0010\u000eR\u001a\u0010\u000f\u001a\b\u0012\u0004\u0012\u00020\f0\u000bX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0010\u0010\u000e\u00a8\u0006\u0019"}, d2={"Lcom/google/aiplugin/mcp/config/UnknownMcpServerConfig;", "Lcom/google/aiplugin/mcp/config/McpServerConfig;", "<init>", "()V", "enabled", "", "getEnabled", "()Z", "trust", "getTrust", "includeTools", "", "", "getIncludeTools", "()Ljava/util/List;", "excludeTools", "getExcludeTools", "equals", "other", "", "hashCode", "", "serializer", "Lkotlinx/serialization/KSerializer;", "toString", "aiplugin.mcp.client.sdkcompat"})
@StabilityInferred(parameters=0)
public final class UnknownMcpServerConfig
implements McpServerConfig {
    @NotNull
    public static final UnknownMcpServerConfig INSTANCE = new UnknownMcpServerConfig();
    private static final boolean enabled;
    private static final boolean trust;
    @NotNull
    private static final List<String> includeTools;
    @NotNull
    private static final List<String> excludeTools;
    private static final /* synthetic */ Lazy<KSerializer<Object>> $cachedSerializer$delegate;
    public static final int $stable;

    private UnknownMcpServerConfig() {
    }

    @Override
    public boolean getEnabled() {
        return enabled;
    }

    @Override
    public boolean getTrust() {
        return trust;
    }

    @Override
    @NotNull
    public List<String> getIncludeTools() {
        return includeTools;
    }

    @Override
    @NotNull
    public List<String> getExcludeTools() {
        return excludeTools;
    }

    @NotNull
    public final KSerializer<UnknownMcpServerConfig> serializer() {
        return this.get$cachedSerializer();
    }

    @NotNull
    public String toString() {
        return "UnknownMcpServerConfig";
    }

    public int hashCode() {
        return 1322027074;
    }

    public boolean equals(@Nullable Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof UnknownMcpServerConfig)) {
            return false;
        }
        UnknownMcpServerConfig cfr_ignored_0 = (UnknownMcpServerConfig)other;
        return true;
    }

    private final /* synthetic */ KSerializer get$cachedSerializer() {
        return (KSerializer)$cachedSerializer$delegate.getValue();
    }

    static {
        includeTools = CollectionsKt.emptyList();
        excludeTools = CollectionsKt.emptyList();
        $cachedSerializer$delegate = LazyKt.lazy((LazyThreadSafetyMode)LazyThreadSafetyMode.PUBLICATION, () -> (KSerializer)new ObjectSerializer("com.google.aiplugin.mcp.config.UnknownMcpServerConfig", (Object)INSTANCE, new Annotation[0]));
        $stable = 8;
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlinx.serialization.KSerializer
 *  kotlinx.serialization.Serializable
 *  org.jetbrains.annotations.NotNull
 */
package com.google.aiplugin.mcp.config;

import com.google.aiplugin.mcp.config.HttpSSEMcpServerConfig;
import com.google.aiplugin.mcp.config.LocalMcpServerConfig;
import com.google.aiplugin.mcp.config.McpServerConfigPolymorphicSerializer;
import com.google.aiplugin.mcp.config.StreamableHttpMcpServerConfig;
import com.google.aiplugin.mcp.config.UnknownMcpServerConfig;
import java.util.List;
import kotlin.Metadata;
import kotlinx.serialization.KSerializer;
import kotlinx.serialization.Serializable;
import org.jetbrains.annotations.NotNull;

@Serializable(with=McpServerConfigPolymorphicSerializer.class)
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00000\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0005\n\u0002\u0010 \n\u0002\u0010\u000e\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\bw\u0018\u0000 \u000f2\u00020\u0001:\u0001\u000fR\u0012\u0010\u0002\u001a\u00020\u0003X\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0004\u0010\u0005R\u0012\u0010\u0006\u001a\u00020\u0003X\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0007\u0010\u0005R\u0018\u0010\b\u001a\b\u0012\u0004\u0012\u00020\n0\tX\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\u000b\u0010\fR\u0018\u0010\r\u001a\b\u0012\u0004\u0012\u00020\n0\tX\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\u000e\u0010\f\u0082\u0001\u0004\u0010\u0011\u0012\u0013\u00a8\u0006\u0014\u00c0\u0006\u0003"}, d2={"Lcom/google/aiplugin/mcp/config/McpServerConfig;", "", "enabled", "", "getEnabled", "()Z", "trust", "getTrust", "includeTools", "", "", "getIncludeTools", "()Ljava/util/List;", "excludeTools", "getExcludeTools", "Companion", "Lcom/google/aiplugin/mcp/config/HttpSSEMcpServerConfig;", "Lcom/google/aiplugin/mcp/config/LocalMcpServerConfig;", "Lcom/google/aiplugin/mcp/config/StreamableHttpMcpServerConfig;", "Lcom/google/aiplugin/mcp/config/UnknownMcpServerConfig;", "aiplugin.mcp.client.sdkcompat"})
public sealed interface McpServerConfig
permits HttpSSEMcpServerConfig, LocalMcpServerConfig, StreamableHttpMcpServerConfig, UnknownMcpServerConfig {
    @NotNull
    public static final Companion Companion = com.google.aiplugin.mcp.config.McpServerConfig$Companion.$$INSTANCE;

    public boolean getEnabled();

    public boolean getTrust();

    @NotNull
    public List<String> getIncludeTools();

    @NotNull
    public List<String> getExcludeTools();

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\f\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a8\u0006\u0007"}, d2={"Lcom/google/aiplugin/mcp/config/McpServerConfig$Companion;", "", "<init>", "()V", "serializer", "Lkotlinx/serialization/KSerializer;", "Lcom/google/aiplugin/mcp/config/McpServerConfig;", "aiplugin.mcp.client.sdkcompat"})
    public static final class Companion {
        static final /* synthetic */ Companion $$INSTANCE;

        private Companion() {
        }

        @NotNull
        public final KSerializer<McpServerConfig> serializer() {
            return (KSerializer)McpServerConfigPolymorphicSerializer.INSTANCE;
        }

        static {
            $$INSTANCE = new Companion();
        }
    }
}


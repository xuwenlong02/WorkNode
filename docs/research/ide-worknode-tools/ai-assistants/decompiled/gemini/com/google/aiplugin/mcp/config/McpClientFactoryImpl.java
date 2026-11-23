/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.Service$Level
 *  io.ktor.client.HttpClient
 *  io.ktor.client.request.HttpRequestBuilder
 *  kotlin.Metadata
 *  kotlin.Unit
 *  kotlin.coroutines.Continuation
 *  kotlin.jvm.functions.Function1
 *  kotlin.time.Duration
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.mcp.config;

import androidx.compose.runtime.internal.StabilityInferred;
import com.google.aiplugin.mcp.config.McpClientFactory;
import com.intellij.openapi.components.Service;
import io.ktor.client.HttpClient;
import io.ktor.client.request.HttpRequestBuilder;
import io.modelcontextprotocol.kotlin.sdk.client.Client;
import io.modelcontextprotocol.kotlin.sdk.client.KtorClientKt;
import io.modelcontextprotocol.kotlin.sdk.client.StreamableHttpMcpKtorClientExtensionsKt;
import kotlin.Metadata;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function1;
import kotlin.time.Duration;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

/*
 * Illegal identifiers - consider using --renameillegalidents true
 */
@Service(value={Service.Level.APP})
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00008\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0010\u0002\n\u0002\u0018\u0002\n\u0002\b\u0005\b\u0007\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003JC\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\t2\b\u0010\n\u001a\u0004\u0018\u00010\u000b2\u0017\u0010\f\u001a\u0013\u0012\u0004\u0012\u00020\u000e\u0012\u0004\u0012\u00020\u000f0\r\u00a2\u0006\u0002\b\u0010H\u0096@\u00a2\u0006\u0004\b\u0011\u0010\u0012J7\u0010\u0013\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\t2\u0017\u0010\f\u001a\u0013\u0012\u0004\u0012\u00020\u000e\u0012\u0004\u0012\u00020\u000f0\r\u00a2\u0006\u0002\b\u0010H\u0096@\u00a2\u0006\u0002\u0010\u0014\u00a8\u0006\u0015"}, d2={"Lcom/google/aiplugin/mcp/config/McpClientFactoryImpl;", "Lcom/google/aiplugin/mcp/config/McpClientFactory;", "<init>", "()V", "createSseClient", "Lio/modelcontextprotocol/kotlin/sdk/client/Client;", "httpClient", "Lio/ktor/client/HttpClient;", "url", "", "reconnectionTime", "Lkotlin/time/Duration;", "requestBuilder", "Lkotlin/Function1;", "Lio/ktor/client/request/HttpRequestBuilder;", "", "Lkotlin/ExtensionFunctionType;", "createSseClient-BZiP2OM", "(Lio/ktor/client/HttpClient;Ljava/lang/String;Lkotlin/time/Duration;Lkotlin/jvm/functions/Function1;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "createStreamableHttpClient", "(Lio/ktor/client/HttpClient;Ljava/lang/String;Lkotlin/jvm/functions/Function1;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "aiplugin.mcp.client.sdkcompat"})
@StabilityInferred(parameters=1)
public final class McpClientFactoryImpl
implements McpClientFactory {
    public static final int $stable;

    @Override
    @Nullable
    public Object createSseClient-BZiP2OM(@NotNull HttpClient httpClient, @NotNull String url, @Nullable Duration reconnectionTime, @NotNull Function1<? super HttpRequestBuilder, Unit> requestBuilder, @NotNull Continuation<? super Client> $completion) {
        return KtorClientKt.mcpSse-BZiP2OM(httpClient, url, reconnectionTime, requestBuilder, $completion);
    }

    @Override
    @Nullable
    public Object createStreamableHttpClient(@NotNull HttpClient httpClient, @NotNull String url, @NotNull Function1<? super HttpRequestBuilder, Unit> requestBuilder, @NotNull Continuation<? super Client> $completion) {
        return StreamableHttpMcpKtorClientExtensionsKt.mcpStreamableHttp$default(httpClient, url, null, requestBuilder, $completion, 2, null);
    }
}


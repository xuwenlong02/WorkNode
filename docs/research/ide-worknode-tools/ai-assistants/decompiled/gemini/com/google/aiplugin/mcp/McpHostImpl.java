/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.notification.NotificationGroupManager
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.wm.ToolWindow
 *  com.intellij.openapi.wm.ex.ToolWindowManagerListener
 *  kotlin.ExceptionsKt
 *  kotlin.Metadata
 *  kotlin.Pair
 *  kotlin.ResultKt
 *  kotlin.TuplesKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.MapsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.CoroutineContext
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.Boxing
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlinx.coroutines.AwaitKt
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.Dispatchers
 *  kotlinx.serialization.json.ClassDiscriminatorMode
 *  kotlinx.serialization.json.Json
 *  kotlinx.serialization.json.JsonBuilder
 *  kotlinx.serialization.json.JsonKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.jetbrains.annotations.TestOnly
 */
package com.google.aiplugin.mcp;

import androidx.compose.runtime.internal.StabilityInferred;
import com.google.aiplugin.mcp.McpHost;
import com.google.aiplugin.mcp.config.GlobalMcpServerRegistry;
import com.google.aiplugin.mcp.config.McpServerConfig;
import com.google.aiplugin.mcp.config.McpServerRegistry;
import com.google.aiplugin.mcp.tools.SchemaKt;
import com.intellij.notification.NotificationGroupManager;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.wm.ToolWindow;
import com.intellij.openapi.wm.ex.ToolWindowManagerListener;
import io.modelcontextprotocol.kotlin.sdk.client.Client;
import io.modelcontextprotocol.kotlin.sdk.types.CallToolResult;
import io.modelcontextprotocol.kotlin.sdk.types.Implementation;
import io.modelcontextprotocol.kotlin.sdk.types.ListToolsResult;
import io.modelcontextprotocol.kotlin.sdk.types.TextContent;
import io.modelcontextprotocol.kotlin.sdk.types.Tool;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Map;
import kotlin.ExceptionsKt;
import kotlin.Metadata;
import kotlin.Pair;
import kotlin.ResultKt;
import kotlin.TuplesKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.collections.MapsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.Boxing;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlinx.coroutines.AwaitKt;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.Dispatchers;
import kotlinx.serialization.json.ClassDiscriminatorMode;
import kotlinx.serialization.json.Json;
import kotlinx.serialization.json.JsonBuilder;
import kotlinx.serialization.json.JsonKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.jetbrains.annotations.TestOnly;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000B\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010$\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\u0010\u0000\n\u0002\b\u0005\b\u0007\u0018\u0000 \u001a2\u00020\u0001:\u0002\u0019\u001aB\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\u0004\b\u0006\u0010\u0007J\u0014\u0010\r\u001a\u000e\u0012\u0004\u0012\u00020\u000f\u0012\u0004\u0012\u00020\n0\u000eH\u0016J4\u0010\u0010\u001a\u00020\u00112\u0006\u0010\u0012\u001a\u00020\n2\u0006\u0010\u0013\u001a\u00020\u000f2\u0014\u0010\u0014\u001a\u0010\u0012\u0004\u0012\u00020\u0015\u0012\u0006\u0012\u0004\u0018\u00010\u00160\u000eH\u0096@\u00a2\u0006\u0002\u0010\u0017J\b\u0010\u0018\u001a\u00020\nH\u0007R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u0010\b\u001a\b\u0012\u0004\u0012\u00020\n0\t8VX\u0096\u0004\u00a2\u0006\u0006\u001a\u0004\b\u000b\u0010\f\u00a8\u0006\u001b"}, d2={"Lcom/google/aiplugin/mcp/McpHostImpl;", "Lcom/google/aiplugin/mcp/McpHost;", "project", "Lcom/intellij/openapi/project/Project;", "cs", "Lkotlinx/coroutines/CoroutineScope;", "<init>", "(Lcom/intellij/openapi/project/Project;Lkotlinx/coroutines/CoroutineScope;)V", "clients", "", "Lio/modelcontextprotocol/kotlin/sdk/client/Client;", "getClients", "()Ljava/util/List;", "getTools", "", "Lio/modelcontextprotocol/kotlin/sdk/types/Tool;", "callTool", "Lio/modelcontextprotocol/kotlin/sdk/types/CallToolResult;", "client", "tool", "arguments", "", "", "(Lio/modelcontextprotocol/kotlin/sdk/client/Client;Lio/modelcontextprotocol/kotlin/sdk/types/Tool;Ljava/util/Map;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "createEmptyClient", "StudioBotToolWindowListener", "Companion", "aiplugin.mcp.client.sdkcompat"})
@StabilityInferred(parameters=0)
@SourceDebugExtension(value={"SMAP\nMcpHost.kt\nKotlin\n*S Kotlin\n*F\n+ 1 McpHost.kt\ncom/google/aiplugin/mcp/McpHostImpl\n+ 2 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n*L\n1#1,166:1\n13#2:167\n*S KotlinDebug\n*F\n+ 1 McpHost.kt\ncom/google/aiplugin/mcp/McpHostImpl\n*L\n146#1:167\n*E\n"})
public final class McpHostImpl
implements McpHost {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final Project project;
    @NotNull
    private final CoroutineScope cs;
    public static final int $stable = 8;
    @NotNull
    public static final String CLIENT_VERSION = "0.0.1";
    @NotNull
    public static final String CLIENT_NAME = "aiplugin-mcp-client";
    @NotNull
    public static final String NOTIFICATION_GROUP_ID = "Mcp Host";
    @NotNull
    private static final Logger LOG;
    @NotNull
    private static final Json McpJson;
    @NotNull
    private static final Json PrettyMcpJson;

    public McpHostImpl(@NotNull Project project2, @NotNull CoroutineScope cs) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter((Object)cs, (String)"cs");
        this.project = project2;
        this.cs = cs;
    }

    @Override
    @NotNull
    public List<Client> getClients() {
        return GlobalMcpServerRegistry.Companion.getInstance().getClients();
    }

    @Override
    @NotNull
    public Map<Tool, Client> getTools() {
        return (Map)BuildersKt.runBlocking((CoroutineContext)((CoroutineContext)Dispatchers.getIO()), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Map<Tool, ? extends Client>>, Object>(this, null){
            int label;
            final /* synthetic */ McpHostImpl this$0;
            {
                this.this$0 = $receiver;
                super(2, $completion);
            }

            /*
             * WARNING - void declaration
             * Enabled force condition propagation
             * Lifted jumps to return sites
             */
            public final Object invokeSuspend(Object object) {
                Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        void $this$mapTo$iv$iv;
                        void $this$map$iv;
                        ResultKt.throwOnFailure((Object)object);
                        McpServerRegistry registry = GlobalMcpServerRegistry.Companion.getInstance().getRegistry();
                        List<String> globalExcludeTools = registry.getExcludeTools();
                        Map<String, McpServerConfig> serverConfigs = registry.getConfiguredMcpServers();
                        Iterable iterable = this.this$0.getClients();
                        McpHostImpl mcpHostImpl = this.this$0;
                        boolean $i$f$map = false;
                        void var8_9 = $this$map$iv;
                        Collection destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                        boolean $i$f$mapTo = false;
                        for (T item$iv$iv : $this$mapTo$iv$iv) {
                            void client2;
                            Client client3 = (Client)item$iv$iv;
                            Collection collection = destination$iv$iv;
                            boolean bl = false;
                            collection.add(BuildersKt.async$default((CoroutineScope)McpHostImpl.access$getCs$p(mcpHostImpl), null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super List<? extends Pair<? extends Tool, ? extends Client>>>, Object>((Client)client2, mcpHostImpl, serverConfigs, globalExcludeTools, null){
                                Object L$0;
                                int label;
                                final /* synthetic */ Client $client;
                                final /* synthetic */ McpHostImpl this$0;
                                final /* synthetic */ Map<String, McpServerConfig> $serverConfigs;
                                final /* synthetic */ List<String> $globalExcludeTools;
                                {
                                    this.$client = $client;
                                    this.this$0 = $receiver;
                                    this.$serverConfigs = $serverConfigs;
                                    this.$globalExcludeTools = $globalExcludeTools;
                                    super(2, $completion);
                                }

                                /*
                                 * Unable to fully structure code
                                 */
                                public final Object invokeSuspend(Object var1_1) {
                                    var17_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                    switch (this.label) {
                                        case 0: {
                                            ResultKt.throwOnFailure((Object)var1_1);
                                            v0 = GlobalMcpServerRegistry.Companion.getInstance().getServerName(this.$client);
                                            if (v0 == null) {
                                                v1 = this.$client.getServerVersion();
                                                v0 = v1 != null ? v1.getName() : null;
                                                if (v0 == null) {
                                                    v0 = "";
                                                }
                                            }
                                            serverName = v0;
                                            this.L$0 = serverName;
                                            this.label = 1;
                                            v2 = Client.listTools$default(this.$client, null, null, (Continuation)this, 3, null);
                                            ** if (v2 != var17_2) goto lbl19
lbl18:
                                            // 1 sources

                                            return var17_2;
lbl19:
                                            // 1 sources

                                            ** GOTO lbl26
                                        }
                                        case 1: {
                                            serverName = (String)this.L$0;
                                            try {
                                                ResultKt.throwOnFailure((Object)$result);
                                                v2 = $result;
lbl26:
                                                // 2 sources

                                                if ((v3 = (ListToolsResult)v2) == null || (v3 = v3.getTools()) == null) {
                                                    v3 = CollectionsKt.emptyList();
                                                }
                                                var4_4 = v3;
                                            }
                                            catch (Exception e) {
                                                McpHostImpl.Companion.getLOG().warn("Failed to get tools from MCP server " + serverName + ": " + e.getMessage(), (Throwable)e);
                                                NotificationGroupManager.getInstance().getNotificationGroup("Mcp Host").createNotification("Could not load tools from " + serverName + " due to error: " + e.getMessage(), NotificationType.WARNING).notify(McpHostImpl.access$getProject$p(this.this$0));
                                                var4_4 = CollectionsKt.emptyList();
                                            }
                                            allTools = var4_4;
                                            config = this.$serverConfigs.get(serverName);
                                            var6_8 = (Iterable)allTools;
                                            var7_9 = this.$globalExcludeTools;
                                            $i$f$filter = false;
                                            var9_11 = $this$filter$iv;
                                            destination$iv$iv = new ArrayList<E>();
                                            $i$f$filterTo = false;
                                            for (T element$iv$iv : $this$filterTo$iv$iv) {
                                                tool = (Tool)element$iv$iv;
                                                $i$a$-filter-McpHostImpl$getTools$1$1$1$tools$1 = false;
                                                if (!var7_9.contains(tool.getName())) ** GOTO lbl48
                                                v4 = false;
                                                ** GOTO lbl56
lbl48:
                                                // 1 sources

                                                if (config == null) ** GOTO lbl-1000
                                                if (config.getExcludeTools().contains(tool.getName())) {
                                                    v4 = false;
                                                } else if (((Collection)config.getIncludeTools()).isEmpty() == false && !config.getIncludeTools().contains(tool.getName())) {
                                                    v4 = false;
                                                } else lbl-1000:
                                                // 2 sources

                                                {
                                                    v4 = true;
                                                }
lbl56:
                                                // 4 sources

                                                if (!v4) continue;
                                                destination$iv$iv.add(element$iv$iv);
                                            }
                                            tools = (List)destination$iv$iv;
                                            $this$filter$iv = tools;
                                            var7_9 = this.$client;
                                            $i$f$map = false;
                                            $this$filterTo$iv$iv = $this$map$iv;
                                            destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                                            $i$f$mapTo = false;
                                            for (T item$iv$iv : $this$mapTo$iv$iv) {
                                                tool = (Tool)item$iv$iv;
                                                var16_18 = destination$iv$iv;
                                                $i$a$-map-McpHostImpl$getTools$1$1$1$1 = false;
                                                var16_18.add(TuplesKt.to((Object)tool, (Object)var7_9));
                                            }
                                            return (List)destination$iv$iv;
                                        }
                                    }
                                    throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                                }

                                public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                                    return (Continuation)new /* invalid duplicate definition of identical inner class */;
                                }

                                public final Object invoke(CoroutineScope p1, Continuation<? super List<? extends Pair<Tool, ? extends Client>>> p2) {
                                    return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                                }
                            }), (int)3, null));
                        }
                        this.label = 1;
                        Object object3 = AwaitKt.awaitAll((Collection)((List)destination$iv$iv), (Continuation)((Continuation)this));
                        if (object3 != object2) return MapsKt.toMap((Iterable)CollectionsKt.flatten((Iterable)((Iterable)object3)));
                        return object2;
                    }
                    case 1: {
                        void $result;
                        ResultKt.throwOnFailure((Object)$result);
                        Object object3 = $result;
                        return MapsKt.toMap((Iterable)CollectionsKt.flatten((Iterable)((Iterable)object3)));
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Map<Tool, ? extends Client>> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }));
    }

    @Override
    @Nullable
    public Object callTool(@NotNull Client client2, @NotNull Tool tool, @NotNull Map<String, ? extends Object> arguments2, @NotNull Continuation<? super CallToolResult> $completion) {
        return BuildersKt.withContext((CoroutineContext)((CoroutineContext)Dispatchers.getIO()), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super CallToolResult>, Object>(client2, tool, arguments2, null){
            int label;
            final /* synthetic */ Client $client;
            final /* synthetic */ Tool $tool;
            final /* synthetic */ Map<String, Object> $arguments;
            {
                this.$client = $client;
                this.$tool = $tool;
                this.$arguments = $arguments;
                super(2, $completion);
            }

            /*
             * WARNING - void declaration
             * Enabled force condition propagation
             * Lifted jumps to return sites
             */
            public final Object invokeSuspend(Object object) {
                Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)object);
                        this.label = 1;
                        Object object3 = Client.callTool$default(this.$client, this.$tool.getName(), SchemaKt.serializeArgs(this.$tool.getInputSchema(), this.$arguments), null, null, (Continuation)this, 12, null);
                        Object object4 = object3;
                        if (object3 != object2) return (CallToolResult)object4;
                        return object2;
                    }
                    case 1: {
                        Object object4;
                        try {
                            void $result;
                            ResultKt.throwOnFailure((Object)$result);
                            object4 = $result;
                            return (CallToolResult)object4;
                        }
                        catch (Exception ex) {
                            String string = ex.getMessage();
                            String string2 = string;
                            if (string != null) return new CallToolResult(CollectionsKt.listOf((Object)new TextContent(string2, null, null, 6, null)), Boxing.boxBoolean((boolean)true), null, null, 12, null);
                            string2 = ExceptionsKt.stackTraceToString((Throwable)ex);
                            return new CallToolResult(CollectionsKt.listOf((Object)new TextContent(string2, null, null, 6, null)), Boxing.boxBoolean((boolean)true), null, null, 12, null);
                        }
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super CallToolResult> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), $completion);
    }

    @TestOnly
    @NotNull
    public final Client createEmptyClient() {
        return new Client(new Implementation(CLIENT_NAME, CLIENT_VERSION, null, null, null, 28, null), null, 2, null);
    }

    private static final Unit McpJson$lambda$0(JsonBuilder $this$Json) {
        Intrinsics.checkNotNullParameter((Object)$this$Json, (String)"$this$Json");
        $this$Json.setIgnoreUnknownKeys(true);
        $this$Json.setEncodeDefaults(true);
        $this$Json.setLenient(true);
        $this$Json.setAllowTrailingComma(true);
        $this$Json.setAllowComments(true);
        $this$Json.setClassDiscriminatorMode(ClassDiscriminatorMode.NONE);
        $this$Json.setExplicitNulls(false);
        return Unit.INSTANCE;
    }

    private static final Unit PrettyMcpJson$lambda$0(JsonBuilder $this$Json) {
        Intrinsics.checkNotNullParameter((Object)$this$Json, (String)"$this$Json");
        $this$Json.setPrettyPrint(true);
        return Unit.INSTANCE;
    }

    public static final /* synthetic */ CoroutineScope access$getCs$p(McpHostImpl $this) {
        return $this.cs;
    }

    public static final /* synthetic */ Project access$getProject$p(McpHostImpl $this) {
        return $this.project;
    }

    static {
        boolean $i$f$logger = false;
        Logger logger = Logger.getInstance(McpHost.class);
        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
        LOG = logger;
        McpJson = JsonKt.Json$default(null, McpHostImpl::McpJson$lambda$0, (int)1, null);
        PrettyMcpJson = JsonKt.Json((Json)McpJson, McpHostImpl::PrettyMcpJson$lambda$0);
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0006\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003R\u000e\u0010\u0004\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0007\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000R\u0011\u0010\b\u001a\u00020\t\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\u000bR\u0017\u0010\f\u001a\u00020\r\u00a2\u0006\u000e\n\u0000\u0012\u0004\b\u000e\u0010\u0003\u001a\u0004\b\u000f\u0010\u0010R\u0011\u0010\u0011\u001a\u00020\r\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0012\u0010\u0010\u00a8\u0006\u0013"}, d2={"Lcom/google/aiplugin/mcp/McpHostImpl$Companion;", "", "<init>", "()V", "CLIENT_VERSION", "", "CLIENT_NAME", "NOTIFICATION_GROUP_ID", "LOG", "Lcom/intellij/openapi/diagnostic/Logger;", "getLOG", "()Lcom/intellij/openapi/diagnostic/Logger;", "McpJson", "Lkotlinx/serialization/json/Json;", "getMcpJson$annotations", "getMcpJson", "()Lkotlinx/serialization/json/Json;", "PrettyMcpJson", "getPrettyMcpJson", "aiplugin.mcp.client.sdkcompat"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final Logger getLOG() {
            return LOG;
        }

        @NotNull
        public final Json getMcpJson() {
            return McpJson;
        }

        public static /* synthetic */ void getMcpJson$annotations() {
        }

        @NotNull
        public final Json getPrettyMcpJson() {
            return PrettyMcpJson;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001e\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0007\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\u0010\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0016R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\n"}, d2={"Lcom/google/aiplugin/mcp/McpHostImpl$StudioBotToolWindowListener;", "Lcom/intellij/openapi/wm/ex/ToolWindowManagerListener;", "project", "Lcom/intellij/openapi/project/Project;", "<init>", "(Lcom/intellij/openapi/project/Project;)V", "toolWindowShown", "", "toolWindow", "Lcom/intellij/openapi/wm/ToolWindow;", "aiplugin.mcp.client.sdkcompat"})
    @StabilityInferred(parameters=0)
    public static final class StudioBotToolWindowListener
    implements ToolWindowManagerListener {
        @NotNull
        private final Project project;
        public static final int $stable = 8;

        public StudioBotToolWindowListener(@NotNull Project project2) {
            Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
            this.project = project2;
        }

        public void toolWindowShown(@NotNull ToolWindow toolWindow) {
            Intrinsics.checkNotNullParameter((Object)toolWindow, (String)"toolWindow");
            if (Intrinsics.areEqual((Object)toolWindow.getId(), (Object)"StudioBot") && Intrinsics.areEqual((Object)toolWindow.getProject(), (Object)this.project)) {
                McpHost.Companion.getInstance(this.project).getClients();
            }
        }
    }
}


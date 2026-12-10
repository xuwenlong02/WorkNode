/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.annotation.VisibleForTesting
 *  com.google.gson.GsonBuilder
 *  com.google.gson.JsonArray
 *  com.google.gson.JsonElement
 *  com.google.gson.JsonObject
 *  com.google.gson.JsonParser
 *  com.intellij.openapi.application.ApplicationInfo
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.Service$Level
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.extensions.AreaInstance
 *  com.intellij.openapi.project.Project
 *  io.ktor.util.Base64Kt
 *  kotlin.KotlinNothingValueException
 *  kotlin.Metadata
 *  kotlin.NoWhenBranchMatchedException
 *  kotlin.Pair
 *  kotlin.ResultKt
 *  kotlin.TuplesKt
 *  kotlin.Unit
 *  kotlin.collections.ArraysKt
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.MapsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.CoroutineContext
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.Boxing
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.enums.EnumEntries
 *  kotlin.enums.EnumEntriesKt
 *  kotlin.io.CloseableKt
 *  kotlin.io.FilesKt
 *  kotlin.io.path.PathsKt
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.functions.Function3
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.Ref$ObjectRef
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.ranges.RangesKt
 *  kotlin.sequences.Sequence
 *  kotlin.text.StringsKt
 *  kotlin.time.DurationKt
 *  kotlin.time.DurationUnit
 *  kotlinx.coroutines.AwaitKt
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.CoroutineScopeKt
 *  kotlinx.coroutines.DelayKt
 *  kotlinx.coroutines.Dispatchers
 *  kotlinx.coroutines.NonCancellable
 *  kotlinx.coroutines.TimeoutKt
 *  kotlinx.coroutines.flow.Flow
 *  kotlinx.coroutines.flow.FlowCollector
 *  kotlinx.coroutines.flow.FlowKt
 *  kotlinx.coroutines.flow.MutableStateFlow
 *  kotlinx.coroutines.flow.StateFlow
 *  kotlinx.coroutines.flow.StateFlowKt
 *  kotlinx.coroutines.flow.internal.CombineKt
 *  kotlinx.datetime.Clock
 *  kotlinx.datetime.Clock$System
 *  kotlinx.serialization.DeserializationStrategy
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.studiobot.agentsdk.conversations;

import androidx.annotation.VisibleForTesting;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.studiobot.agentsdk.agents.AgentConfiguration;
import com.google.studiobot.agentsdk.agents.AgentConfigurationData;
import com.google.studiobot.agentsdk.agents.AgentConfigurations;
import com.google.studiobot.agentsdk.conversations.AgentEnvironment;
import com.google.studiobot.agentsdk.conversations.AgentEnvironmentImpl;
import com.google.studiobot.agentsdk.conversations.Conversation;
import com.google.studiobot.agentsdk.conversations.ConversationListener;
import com.google.studiobot.agentsdk.conversations.ConversationManager;
import com.google.studiobot.agentsdk.conversations.ConversationManagerEvent;
import com.google.studiobot.agentsdk.conversations.ConversationManagerImpl;
import com.google.studiobot.agentsdk.conversations.ConversationManagerImplKt;
import com.google.studiobot.agentsdk.conversations.ConversationManagerListener;
import com.google.studiobot.agentsdk.conversations.ConversationMetadata;
import com.google.studiobot.agentsdk.conversations.ConversationProxy;
import com.google.studiobot.agentsdk.conversations.ConversationState;
import com.google.studiobot.agentsdk.conversations.ConversationStatus;
import com.google.studiobot.agentsdk.conversations.ConversationsState;
import com.google.studiobot.agentsdk.conversations.DetachedConversation;
import com.google.studiobot.agentsdk.conversations.SafeEventDispatcher;
import com.google.studiobot.agentsdk.conversations.TopLevelConversation;
import com.google.studiobot.agentsdk.tools.ToolsProviderKt;
import com.google.studiobot.agentsdk.utils.ExceptionUtilsKt;
import com.intellij.openapi.application.ApplicationInfo;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.extensions.AreaInstance;
import com.intellij.openapi.project.Project;
import io.ktor.util.Base64Kt;
import java.io.Closeable;
import java.io.File;
import java.io.OutputStream;
import java.lang.invoke.LambdaMetafactory;
import java.nio.channels.FileChannel;
import java.nio.channels.FileLock;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.OpenOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.FileAttribute;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Properties;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.CancellationException;
import java.util.concurrent.CopyOnWriteArrayList;
import kotlin.KotlinNothingValueException;
import kotlin.Metadata;
import kotlin.NoWhenBranchMatchedException;
import kotlin.Pair;
import kotlin.ResultKt;
import kotlin.TuplesKt;
import kotlin.Unit;
import kotlin.collections.ArraysKt;
import kotlin.collections.CollectionsKt;
import kotlin.collections.MapsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.Boxing;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.enums.EnumEntries;
import kotlin.enums.EnumEntriesKt;
import kotlin.io.CloseableKt;
import kotlin.io.FilesKt;
import kotlin.io.path.PathsKt;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.functions.Function3;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.Ref;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.ranges.RangesKt;
import kotlin.sequences.Sequence;
import kotlin.text.StringsKt;
import kotlin.time.DurationKt;
import kotlin.time.DurationUnit;
import kotlinx.coroutines.AwaitKt;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.CoroutineScopeKt;
import kotlinx.coroutines.DelayKt;
import kotlinx.coroutines.Dispatchers;
import kotlinx.coroutines.NonCancellable;
import kotlinx.coroutines.TimeoutKt;
import kotlinx.coroutines.flow.Flow;
import kotlinx.coroutines.flow.FlowCollector;
import kotlinx.coroutines.flow.FlowKt;
import kotlinx.coroutines.flow.MutableStateFlow;
import kotlinx.coroutines.flow.StateFlow;
import kotlinx.coroutines.flow.StateFlowKt;
import kotlinx.coroutines.flow.internal.CombineKt;
import kotlinx.datetime.Clock;
import kotlinx.serialization.DeserializationStrategy;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Service(value={Service.Level.PROJECT})
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u00bf\u0001\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010$\n\u0002\u0010\u000e\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0007\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0010\n\u0002\u0010\u000b\n\u0002\b\u0005*\u0001\u000e\b\u0007\u0018\u00002\u00020\u0001:\u0001eB)\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u0012\b\b\u0002\u0010\b\u001a\u00020\t\u00a2\u0006\u0004\b\n\u0010\u000bB\u0019\b\u0016\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u00a2\u0006\u0004\b\n\u0010\fJ\u0018\u0010&\u001a\u0004\u0018\u00010'2\u0006\u0010(\u001a\u00020\u0019H\u0096@\u00a2\u0006\u0002\u0010)J\u0018\u0010*\u001a\u0004\u0018\u00010+2\u0006\u0010(\u001a\u00020\u0019H\u0096@\u00a2\u0006\u0002\u0010)J\b\u0010,\u001a\u00020-H\u0016J\u0010\u00101\u001a\u00020-2\u0006\u00102\u001a\u000200H\u0016J\u0010\u00103\u001a\u00020-2\u0006\u00102\u001a\u000200H\u0016J\u0010\u00109\u001a\u00020-2\u0006\u0010:\u001a\u000208H\u0002J\u0010\u0010;\u001a\u00020-2\u0006\u00102\u001a\u000205H\u0016J\u0010\u0010<\u001a\u00020-2\u0006\u00102\u001a\u000205H\u0016J\u0010\u0010=\u001a\u00020'2\u0006\u0010>\u001a\u00020?H\u0016J\u0018\u0010@\u001a\u00020A2\u0006\u0010>\u001a\u00020?2\u0006\u0010\u0006\u001a\u00020\u0007H\u0016J\u0016\u0010B\u001a\u00020-2\u0006\u0010C\u001a\u00020'H\u0096@\u00a2\u0006\u0002\u0010DJ\u000e\u0010E\u001a\u00020-H\u0082@\u00a2\u0006\u0002\u0010FJ\u0016\u0010G\u001a\u00020\u00192\u0006\u0010C\u001a\u00020'H\u0096@\u00a2\u0006\u0002\u0010DJ)\u0010H\u001a\u000e\u0012\u0004\u0012\u00020J\u0012\u0004\u0012\u00020K0I2\u0006\u0010L\u001a\u00020\u00192\u0006\u0010M\u001a\u00020\u0019H\u0000\u00a2\u0006\u0002\bNJ%\u0010O\u001a\u00020\u00192\u0006\u0010L\u001a\u00020P2\u0006\u0010Q\u001a\u00020J2\u0006\u0010R\u001a\u00020KH\u0000\u00a2\u0006\u0002\bSJ%\u0010T\u001a\u00020-2\u0006\u0010U\u001a\u00020J2\u0006\u0010V\u001a\u00020\u00192\u0006\u0010W\u001a\u00020\u0019H\u0000\u00a2\u0006\u0002\bXJ\u0010\u0010Y\u001a\u00020K2\u0006\u0010Z\u001a\u00020PH\u0002J\u0018\u0010[\u001a\u00020-2\u0006\u0010Z\u001a\u00020P2\u0006\u0010\\\u001a\u00020KH\u0002J\u0018\u0010]\u001a\u0004\u0018\u00010'2\u0006\u0010^\u001a\u00020\u0019H\u0096@\u00a2\u0006\u0002\u0010)J\u000e\u0010_\u001a\u00020-H\u0082@\u00a2\u0006\u0002\u0010FJ\u000e\u0010`\u001a\u00020aH\u0082@\u00a2\u0006\u0002\u0010FJ\u0010\u0010b\u001a\u00020-2\u0006\u0010c\u001a\u00020PH\u0002J\b\u0010d\u001a\u00020-H\u0002R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\b\u001a\u00020\tX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0010\u0010\r\u001a\u00020\u000eX\u0082\u0004\u00a2\u0006\u0004\n\u0002\u0010\u000fR\u0014\u0010\u0010\u001a\b\u0012\u0004\u0012\u00020\u00120\u0011X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0010\u0010\u0013\u001a\u0004\u0018\u00010\u0014X\u0082\u000e\u00a2\u0006\u0002\n\u0000R\u0010\u0010\u0015\u001a\u0004\u0018\u00010\u0016X\u0082\u000e\u00a2\u0006\u0002\n\u0000R.\u0010\u0017\u001a\u0014\u0012\u0010\u0012\u000e\u0012\u0004\u0012\u00020\u0019\u0012\u0004\u0012\u00020\u001a0\u00180\u00118\u0000X\u0081\u0004\u00a2\u0006\u000e\n\u0000\u0012\u0004\b\u001b\u0010\u001c\u001a\u0004\b\u001d\u0010\u001eR\u0014\u0010\u001f\u001a\b\u0012\u0004\u0012\u00020 0\u0011X\u0082\u0004\u00a2\u0006\u0002\n\u0000R \u0010!\u001a\b\u0012\u0004\u0012\u00020 0\"X\u0096\u0004\u00a2\u0006\u000e\n\u0000\u0012\u0004\b#\u0010\u001c\u001a\u0004\b$\u0010%R\u0014\u0010.\u001a\b\u0012\u0004\u0012\u0002000/X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u00104\u001a\b\u0012\u0004\u0012\u0002050/X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u00106\u001a\b\u0012\u0004\u0012\u00020807X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006f"}, d2={"Lcom/google/studiobot/agentsdk/conversations/ConversationManagerImpl;", "Lcom/google/studiobot/agentsdk/conversations/ConversationManager;", "project", "Lcom/intellij/openapi/project/Project;", "environment", "Lcom/google/studiobot/agentsdk/conversations/AgentEnvironment;", "scope", "Lkotlinx/coroutines/CoroutineScope;", "clock", "Lkotlinx/datetime/Clock;", "<init>", "(Lcom/intellij/openapi/project/Project;Lcom/google/studiobot/agentsdk/conversations/AgentEnvironment;Lkotlinx/coroutines/CoroutineScope;Lkotlinx/datetime/Clock;)V", "(Lcom/intellij/openapi/project/Project;Lkotlinx/coroutines/CoroutineScope;)V", "proxyListener", "com/google/studiobot/agentsdk/conversations/ConversationManagerImpl$proxyListener$1", "Lcom/google/studiobot/agentsdk/conversations/ConversationManagerImpl$proxyListener$1;", "status", "Lkotlinx/coroutines/flow/MutableStateFlow;", "Lcom/google/studiobot/agentsdk/conversations/ConversationManagerImpl$InternalStatus;", "storageLockChannel", "Ljava/nio/channels/FileChannel;", "storageFileLock", "Ljava/nio/channels/FileLock;", "conversationMap", "", "", "Lcom/google/studiobot/agentsdk/conversations/ConversationProxy;", "getConversationMap$aiplugin_v2_agent_sdk$annotations", "()V", "getConversationMap$aiplugin_v2_agent_sdk", "()Lkotlinx/coroutines/flow/MutableStateFlow;", "_conversationsState", "Lcom/google/studiobot/agentsdk/conversations/ConversationsState;", "conversationsState", "Lkotlinx/coroutines/flow/StateFlow;", "getConversationsState$annotations", "getConversationsState", "()Lkotlinx/coroutines/flow/StateFlow;", "getConversation", "Lcom/google/studiobot/agentsdk/conversations/Conversation;", "id", "(Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "getConversationState", "Lcom/google/studiobot/agentsdk/conversations/ConversationState;", "retryLoad", "", "globalListeners", "Ljava/util/concurrent/CopyOnWriteArrayList;", "Lcom/google/studiobot/agentsdk/conversations/ConversationListener;", "addGlobalConversationListener", "listener", "removeGlobalConversationListener", "listeners", "Lcom/google/studiobot/agentsdk/conversations/ConversationManagerListener;", "eventDispatcher", "Lcom/google/studiobot/agentsdk/conversations/SafeEventDispatcher;", "Lcom/google/studiobot/agentsdk/conversations/ConversationManagerEvent;", "dispatch", "event", "addListener", "removeListener", "createConversation", "agentConfiguration", "Lcom/google/studiobot/agentsdk/agents/AgentConfiguration;", "createDetachedConversation", "Lcom/google/studiobot/agentsdk/conversations/DetachedConversation;", "delete", "conversation", "(Lcom/google/studiobot/agentsdk/conversations/Conversation;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "loadConversations", "(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "saveConversationBundle", "encodeBlobs", "Lkotlin/Pair;", "Lcom/google/gson/JsonElement;", "Lcom/google/gson/JsonArray;", "blobsLocation", "stepsJsonPayload", "encodeBlobs$aiplugin_v2_agent_sdk", "decodeBlobs", "Ljava/nio/file/Path;", "stepsElement", "blobsArray", "decodeBlobs$aiplugin_v2_agent_sdk", "replaceBlobLocations", "element", "target", "replacement", "replaceBlobLocations$aiplugin_v2_agent_sdk", "encodeDirectory", "dir", "decodeDirectory", "fileArray", "importConversationBundle", "jsonPayload", "performTeardown", "tryAcquireStorageLock", "", "writeProjectProperties", "conversationsDir", "releaseStorageLock", "InternalStatus", "aiplugin.v2.agent-sdk"})
@SourceDebugExtension(value={"SMAP\nConversationManagerImpl.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ConversationManagerImpl.kt\ncom/google/studiobot/agentsdk/conversations/ConversationManagerImpl\n+ 2 _Arrays.kt\nkotlin/collections/ArraysKt___ArraysKt\n+ 3 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 4 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 5 StateFlow.kt\nkotlinx/coroutines/flow/StateFlowKt\n+ 6 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n+ 7 _Sequences.kt\nkotlin/sequences/SequencesKt___SequencesKt\n*L\n1#1,689:1\n14048#2,2:690\n1915#3,2:692\n1915#3,2:694\n1915#3,2:697\n1915#3:710\n1916#3:712\n1220#3,2:716\n1249#3,4:718\n1915#3,2:724\n1915#3,2:728\n1915#3,2:730\n1915#3,2:746\n1#4:696\n230#5,5:699\n230#5,5:704\n230#5,3:713\n233#5,2:722\n230#5,5:739\n23#6:709\n23#6:711\n23#6:726\n23#6:727\n23#6:733\n23#6:734\n23#6:735\n23#6:737\n23#6:738\n23#6:744\n23#6:745\n1342#7:732\n1343#7:736\n*S KotlinDebug\n*F\n+ 1 ConversationManagerImpl.kt\ncom/google/studiobot/agentsdk/conversations/ConversationManagerImpl\n*L\n165#1:690,2\n138#1:692,2\n143#1:694,2\n225#1:697,2\n312#1:710\n312#1:712\n324#1:716,2\n324#1:718,4\n328#1:724,2\n422#1:728,2\n444#1:730,2\n150#1:746,2\n226#1:699,5\n249#1:704,5\n322#1:713,3\n322#1:722,2\n583#1:739,5\n305#1:709\n316#1:711\n389#1:726\n411#1:727\n462#1:733\n467#1:734\n481#1:735\n499#1:737\n506#1:738\n649#1:744\n658#1:745\n456#1:732\n456#1:736\n*E\n"})
public final class ConversationManagerImpl
implements ConversationManager {
    @NotNull
    private final Project project;
    @NotNull
    private final AgentEnvironment environment;
    @NotNull
    private final CoroutineScope scope;
    @NotNull
    private final Clock clock;
    @NotNull
    private final proxyListener.1 proxyListener;
    @NotNull
    private final MutableStateFlow<InternalStatus> status;
    @Nullable
    private FileChannel storageLockChannel;
    @Nullable
    private FileLock storageFileLock;
    @NotNull
    private final MutableStateFlow<Map<String, ConversationProxy>> conversationMap;
    @NotNull
    private final MutableStateFlow<ConversationsState> _conversationsState;
    @NotNull
    private final StateFlow<ConversationsState> conversationsState;
    @NotNull
    private final CopyOnWriteArrayList<ConversationListener> globalListeners;
    @NotNull
    private final CopyOnWriteArrayList<ConversationManagerListener> listeners;
    @NotNull
    private final SafeEventDispatcher<ConversationManagerEvent> eventDispatcher;

    public ConversationManagerImpl(@NotNull Project project2, @NotNull AgentEnvironment environment2, @NotNull CoroutineScope scope, @NotNull Clock clock) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter((Object)environment2, (String)"environment");
        Intrinsics.checkNotNullParameter((Object)scope, (String)"scope");
        Intrinsics.checkNotNullParameter((Object)clock, (String)"clock");
        this.project = project2;
        this.environment = environment2;
        this.scope = scope;
        this.clock = clock;
        this.proxyListener = new ConversationProxy.Listener(this){
            final /* synthetic */ ConversationManagerImpl this$0;
            {
                this.this$0 = $receiver;
            }

            public void onConversationEvicted(ConversationProxy proxy) {
                Intrinsics.checkNotNullParameter((Object)proxy, (String)"proxy");
                ConversationManagerImpl.access$dispatch(this.this$0, new ConversationManagerEvent.Evicted(proxy));
            }

            public void onConversationHydrated(ConversationProxy proxy) {
                Intrinsics.checkNotNullParameter((Object)proxy, (String)"proxy");
                ConversationManagerImpl.access$dispatch(this.this$0, new ConversationManagerEvent.Hydrated(proxy));
            }
        };
        this.status = StateFlowKt.MutableStateFlow((Object)((Object)InternalStatus.Created));
        this.conversationMap = StateFlowKt.MutableStateFlow((Object)MapsKt.emptyMap());
        this._conversationsState = StateFlowKt.MutableStateFlow((Object)ConversationsState.Created.INSTANCE);
        this.conversationsState = (StateFlow)this._conversationsState;
        this.globalListeners = new CopyOnWriteArrayList();
        this.listeners = new CopyOnWriteArrayList();
        this.eventDispatcher = new SafeEventDispatcher(arg_0 -> ConversationManagerImpl.eventDispatcher$lambda$0(this, arg_0));
        Object[] $this$forEach$iv = ConversationManagerListener.Companion.getEP_NAME().getExtensions((AreaInstance)this.project);
        boolean $i$f$forEach = false;
        for (Object element$iv : $this$forEach$iv) {
            ConversationManagerListener it = (ConversationManagerListener)element$iv;
            boolean bl = false;
            this.addListener(it);
        }
        BuildersKt.launch$default((CoroutineScope)this.scope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, null){
            int label;
            final /* synthetic */ ConversationManagerImpl this$0;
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
                        ResultKt.throwOnFailure((Object)object);
                        this.label = 1;
                        Object object3 = this.this$0.loadConversations((Continuation<? super Unit>)((Continuation)this));
                        if (object3 != object2) return Unit.INSTANCE;
                        return object2;
                    }
                    case 1: {
                        void $result;
                        ResultKt.throwOnFailure((Object)$result);
                        Object object3 = $result;
                        return Unit.INSTANCE;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)3, null);
        BuildersKt.launch$default((CoroutineScope)this.scope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, null){
            Object L$0;
            int label;
            final /* synthetic */ ConversationManagerImpl this$0;
            {
                this.this$0 = $receiver;
                super(2, $completion);
            }

            /*
             * Unable to fully structure code
             */
            public final Object invokeSuspend(Object var1_1) {
                var8_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)var1_1);
lbl5:
                        // 2 sources

                        while (ConversationManagerImpl.access$getStatus$p(this.this$0).getValue() != InternalStatus.Closed) {
                            this.L$0 = null;
                            this.label = 1;
                            v0 = DelayKt.delay-VtjQ1oo((long)DurationKt.toDuration((int)5, (DurationUnit)DurationUnit.MINUTES), (Continuation)((Continuation)this));
                            if (v0 == var8_2) {
                                return var8_2;
                            }
                            ** GOTO lbl17
                        }
                        break;
                    }
                    case 1: {
                        ResultKt.throwOnFailure((Object)$result);
                        v0 = $result;
lbl17:
                        // 2 sources

                        $this$forEach$iv = ((Map)this.this$0.getConversationMap$aiplugin_v2_agent_sdk().getValue()).values();
                        $i$f$forEach = false;
                        var4_5 = $this$forEach$iv.iterator();
lbl20:
                        // 3 sources

                        while (var4_5.hasNext()) {
                            element$iv = var4_5.next();
                            it = (ConversationProxy)element$iv;
                            $i$a$-forEach-ConversationManagerImpl$3$1 = false;
                            this.L$0 = var4_5;
                            this.label = 2;
                            v1 = ConversationProxy.tryEvict$default(it, 0L, (Continuation)this, 1, null);
                            if (v1 != var8_2) continue;
                            return var8_2;
                        }
                        ** GOTO lbl5
                    }
                    case 2: {
                        $i$f$forEach = false;
                        $i$a$-forEach-ConversationManagerImpl$3$1 = false;
                        var4_5 = (Iterator<T>)this.L$0;
                        ResultKt.throwOnFailure((Object)$result);
                        v1 = $result;
                        ** GOTO lbl20
                    }
                }
                return Unit.INSTANCE;
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)3, null);
        BuildersKt.launch$default((CoroutineScope)this.scope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, null){
            int label;
            final /* synthetic */ ConversationManagerImpl this$0;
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
                        void $this$flatMapLatest$iv;
                        ResultKt.throwOnFailure((Object)object);
                        Flow flow = (Flow)this.this$0.status;
                        ConversationManagerImpl conversationManagerImpl = this.this$0;
                        boolean $i$f$flatMapLatest = false;
                        this.label = 1;
                        Object object3 = FlowKt.transformLatest((Flow)$this$flatMapLatest$iv, (Function3)((Function3)new Function3<FlowCollector<? super ConversationsState>, InternalStatus, Continuation<? super Unit>, Object>(null, conversationManagerImpl){
                            int label;
                            private /* synthetic */ Object L$0;
                            /* synthetic */ Object L$1;
                            final /* synthetic */ ConversationManagerImpl this$0;
                            {
                                this.this$0 = conversationManagerImpl;
                                super(3, $completion);
                            }

                            /*
                             * WARNING - void declaration
                             * Enabled force condition propagation
                             * Lifted jumps to return sites
                             */
                            public final Object invokeSuspend(Object $completion) {
                                Object object = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                switch (this.label) {
                                    case 0: {
                                        ResultKt.throwOnFailure((Object)$completion);
                                        FlowCollector $this$transformLatest = (FlowCollector)this.L$0;
                                        Object it = this.L$1;
                                        FlowCollector flowCollector = $this$transformLatest;
                                        Continuation cfr_ignored_0 = (Continuation)this;
                                        InternalStatus s = (InternalStatus)((Object)it);
                                        boolean bl = false;
                                        Flow flow = switch (WhenMappings.$EnumSwitchMapping$0[s.ordinal()]) {
                                            case 1 -> FlowKt.flowOf((Object)ConversationsState.Created.INSTANCE);
                                            case 2 -> FlowKt.flowOf((Object)ConversationsState.Loading.INSTANCE);
                                            case 3 -> FlowKt.flowOf((Object)ConversationsState.Closed.INSTANCE);
                                            case 4 -> FlowKt.flowOf((Object)ConversationsState.Locked.INSTANCE);
                                            case 5 -> {
                                                Flow $this$flatMapLatest$iv = (Flow)this.this$0.getConversationMap$aiplugin_v2_agent_sdk();
                                                boolean $i$f$flatMapLatest = false;
                                                yield FlowKt.transformLatest((Flow)$this$flatMapLatest$iv, (Function3)((Function3)new Function3<FlowCollector<? super ConversationsState.Loaded>, Map<String, ? extends ConversationProxy>, Continuation<? super Unit>, Object>(null){
                                                    int label;
                                                    private /* synthetic */ Object L$0;
                                                    /* synthetic */ Object L$1;

                                                    /*
                                                     * WARNING - void declaration
                                                     * Enabled force condition propagation
                                                     * Lifted jumps to return sites
                                                     */
                                                    public final Object invokeSuspend(Object $completion) {
                                                        Object object = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                                        switch (this.label) {
                                                            case 0: {
                                                                Flow flow;
                                                                ResultKt.throwOnFailure((Object)$completion);
                                                                FlowCollector $this$transformLatest = (FlowCollector)this.L$0;
                                                                Object it = this.L$1;
                                                                FlowCollector flowCollector = $this$transformLatest;
                                                                Continuation cfr_ignored_0 = (Continuation)this;
                                                                Map map2 = (Map)it;
                                                                boolean bl = false;
                                                                if (map2.isEmpty()) {
                                                                    flow = FlowKt.flowOf((Object)new ConversationsState.Loaded(CollectionsKt.emptyList()));
                                                                } else {
                                                                    void $this$mapTo$iv$iv;
                                                                    ConversationProxy it2;
                                                                    Iterable $this$filterTo$iv$iv;
                                                                    Iterable $this$filter$iv = map2.values();
                                                                    boolean $i$f$filter = false;
                                                                    Iterable iterable = $this$filter$iv;
                                                                    Collection destination$iv$iv = new ArrayList<E>();
                                                                    boolean $i$f$filterTo = false;
                                                                    for (T element$iv$iv : $this$filterTo$iv$iv) {
                                                                        it2 = (ConversationProxy)element$iv$iv;
                                                                        boolean bl2 = false;
                                                                        if (!(((ConversationMetadata)it2.getMetadata().getValue()).getStatus() != ConversationStatus.CLOSED)) continue;
                                                                        destination$iv$iv.add(element$iv$iv);
                                                                    }
                                                                    Iterable $this$map$iv = (List)destination$iv$iv;
                                                                    boolean $i$f$map = false;
                                                                    $this$filterTo$iv$iv = $this$map$iv;
                                                                    destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                                                                    boolean $i$f$mapTo = false;
                                                                    for (T item$iv$iv : $this$mapTo$iv$iv) {
                                                                        it2 = (ConversationProxy)item$iv$iv;
                                                                        Collection collection = destination$iv$iv;
                                                                        boolean bl3 = false;
                                                                        collection.add(it2.getMetadata());
                                                                    }
                                                                    Iterable flows$iv = (List)destination$iv$iv;
                                                                    boolean $i$f$combine = false;
                                                                    Collection $this$toTypedArray$iv$iv = CollectionsKt.toList((Iterable)flows$iv);
                                                                    boolean $i$f$toTypedArray = false;
                                                                    Collection thisCollection$iv$iv = $this$toTypedArray$iv$iv;
                                                                    Flow[] flowArray$iv = thisCollection$iv$iv.toArray(new Flow[0]);
                                                                    boolean $i$f$unsafeFlow = false;
                                                                    flow = (Flow)new Flow<ConversationsState.Loaded>(flowArray$iv){
                                                                        final /* synthetic */ Flow[] $flowArray$inlined;
                                                                        {
                                                                            this.$flowArray$inlined = flowArray;
                                                                        }

                                                                        public Object collect(FlowCollector collector2, Continuation $completion) {
                                                                            Continuation continuation = $completion;
                                                                            FlowCollector $this$combine_u24lambda_u2411 = collector2;
                                                                            boolean bl = false;
                                                                            Object object = CombineKt.combineInternal((FlowCollector)$this$combine_u24lambda_u2411, (Flow[])this.$flowArray$inlined, (Function0)((Function0)new Function0<ConversationMetadata[]>(this.$flowArray$inlined){
                                                                                final /* synthetic */ Flow[] $flowArray;
                                                                                {
                                                                                    this.$flowArray = $flowArray;
                                                                                }

                                                                                public final ConversationMetadata[] invoke() {
                                                                                    return new ConversationMetadata[this.$flowArray.length];
                                                                                }
                                                                            }), (Function3)((Function3)new Function3<FlowCollector<? super ConversationsState.Loaded>, ConversationMetadata[], Continuation<? super Unit>, Object>(null){
                                                                                int label;
                                                                                private /* synthetic */ Object L$0;
                                                                                /* synthetic */ Object L$1;

                                                                                /*
                                                                                 * WARNING - void declaration
                                                                                 * Enabled force condition propagation
                                                                                 * Lifted jumps to return sites
                                                                                 */
                                                                                public final Object invokeSuspend(Object $completion) {
                                                                                    Object object = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                                                                    switch (this.label) {
                                                                                        case 0: {
                                                                                            ResultKt.throwOnFailure((Object)$completion);
                                                                                            FlowCollector $this$combineInternal = (FlowCollector)this.L$0;
                                                                                            Object[] it = (Object[])this.L$1;
                                                                                            FlowCollector flowCollector = $this$combineInternal;
                                                                                            Continuation cfr_ignored_0 = (Continuation)this;
                                                                                            Object[] metadatas = (ConversationMetadata[])it;
                                                                                            boolean bl = false;
                                                                                            this.label = 1;
                                                                                            Object object2 = flowCollector.emit((Object)new ConversationsState.Loaded(ArraysKt.toList((Object[])metadatas)), (Continuation)this);
                                                                                            if (object2 != object) return Unit.INSTANCE;
                                                                                            return object;
                                                                                        }
                                                                                        case 1: {
                                                                                            void $result;
                                                                                            ResultKt.throwOnFailure((Object)$result);
                                                                                            Object object2 = $result;
                                                                                            return Unit.INSTANCE;
                                                                                        }
                                                                                    }
                                                                                    throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                                                                                }

                                                                                /*
                                                                                 * Ignored method signature, as it can't be verified against descriptor
                                                                                 */
                                                                                public final Object invoke(FlowCollector p1, Object[] p2, Continuation p3) {
                                                                                    var var4_4 = new /* invalid duplicate definition of identical inner class */;
                                                                                    var4_4.L$0 = p1;
                                                                                    var4_4.L$1 = p2;
                                                                                    return var4_4.invokeSuspend(Unit.INSTANCE);
                                                                                }
                                                                            }), (Continuation)$completion);
                                                                            if (object == IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
                                                                                return object;
                                                                            }
                                                                            return Unit.INSTANCE;
                                                                        }
                                                                    };
                                                                }
                                                                this.label = 1;
                                                                Object object2 = FlowKt.emitAll((FlowCollector)flowCollector, (Flow)flow, (Continuation)((Continuation)this));
                                                                if (object2 != object) return Unit.INSTANCE;
                                                                return object;
                                                            }
                                                            case 1: {
                                                                void $result;
                                                                ResultKt.throwOnFailure((Object)$result);
                                                                Object object2 = $result;
                                                                return Unit.INSTANCE;
                                                            }
                                                        }
                                                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                                                    }

                                                    /*
                                                     * Ignored method signature, as it can't be verified against descriptor
                                                     */
                                                    public final Object invoke(FlowCollector p1, Object p2, Continuation p3) {
                                                        var var4_4 = new /* invalid duplicate definition of identical inner class */;
                                                        var4_4.L$0 = p1;
                                                        var4_4.L$1 = p2;
                                                        return var4_4.invokeSuspend(Unit.INSTANCE);
                                                    }
                                                }));
                                            }
                                            default -> throw new NoWhenBranchMatchedException();
                                        };
                                        this.label = 1;
                                        Object object2 = FlowKt.emitAll((FlowCollector)flowCollector, (Flow)flow, (Continuation)((Continuation)this));
                                        if (object2 != object) return Unit.INSTANCE;
                                        return object;
                                    }
                                    case 1: {
                                        void $result;
                                        ResultKt.throwOnFailure((Object)$result);
                                        Object object2 = $result;
                                        return Unit.INSTANCE;
                                    }
                                }
                                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                            }

                            /*
                             * Ignored method signature, as it can't be verified against descriptor
                             */
                            public final Object invoke(FlowCollector p1, Object p2, Continuation p3) {
                                var var4_4 = new /* invalid duplicate definition of identical inner class */;
                                var4_4.L$0 = p1;
                                var4_4.L$1 = p2;
                                return var4_4.invokeSuspend(Unit.INSTANCE);
                            }
                        })).collect(new FlowCollector(){

                            public final Object emit(ConversationsState it, Continuation<? super Unit> $completion) {
                                this$0._conversationsState.setValue((Object)it);
                                return Unit.INSTANCE;
                            }
                        }, (Continuation)this);
                        if (object3 != object2) return Unit.INSTANCE;
                        return object2;
                    }
                    case 1: {
                        void $result;
                        ResultKt.throwOnFailure((Object)$result);
                        Object object3 = $result;
                        return Unit.INSTANCE;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }

            @Metadata(mv={2, 0, 0}, k=3, xi=48)
            public static final class WhenMappings {
                public static final /* synthetic */ int[] $EnumSwitchMapping$0;

                static {
                    int[] nArray = new int[InternalStatus.values().length];
                    try {
                        nArray[InternalStatus.Created.ordinal()] = 1;
                    }
                    catch (NoSuchFieldError noSuchFieldError) {
                        // empty catch block
                    }
                    try {
                        nArray[InternalStatus.Loading.ordinal()] = 2;
                    }
                    catch (NoSuchFieldError noSuchFieldError) {
                        // empty catch block
                    }
                    try {
                        nArray[InternalStatus.Closed.ordinal()] = 3;
                    }
                    catch (NoSuchFieldError noSuchFieldError) {
                        // empty catch block
                    }
                    try {
                        nArray[InternalStatus.Locked.ordinal()] = 4;
                    }
                    catch (NoSuchFieldError noSuchFieldError) {
                        // empty catch block
                    }
                    try {
                        nArray[InternalStatus.Loaded.ordinal()] = 5;
                    }
                    catch (NoSuchFieldError noSuchFieldError) {
                        // empty catch block
                    }
                    $EnumSwitchMapping$0 = nArray;
                }
            }
        }), (int)3, null);
        BuildersKt.launch$default((CoroutineScope)this.scope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, null){
            Object L$0;
            int label;
            final /* synthetic */ ConversationManagerImpl this$0;
            {
                this.this$0 = $receiver;
                super(2, $completion);
            }

            /*
             * WARNING - Removed try catching itself - possible behaviour change.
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
                        Object object3 = DelayKt.awaitCancellation((Continuation)((Continuation)this));
                        if (object3 != object2) throw new KotlinNothingValueException();
                        return object2;
                    }
                    case 1: {
                        Throwable throwable;
                        Object object4;
                        void $result;
                        Object object3;
                        try {
                            ResultKt.throwOnFailure((Object)$result);
                            object3 = $result;
                            throw new KotlinNothingValueException();
                        }
                        catch (Throwable throwable2) {
                            this.L$0 = throwable2;
                            this.label = 2;
                            object4 = BuildersKt.withContext((CoroutineContext)((CoroutineContext)NonCancellable.INSTANCE), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this.this$0, null){
                                int label;
                                final /* synthetic */ ConversationManagerImpl this$0;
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
                                            ResultKt.throwOnFailure((Object)object);
                                            this.label = 1;
                                            Object object3 = this.this$0.performTeardown((Continuation<? super Unit>)((Continuation)this));
                                            if (object3 != object2) return Unit.INSTANCE;
                                            return object2;
                                        }
                                        case 1: {
                                            void $result;
                                            ResultKt.throwOnFailure((Object)$result);
                                            Object object3 = $result;
                                            return Unit.INSTANCE;
                                        }
                                    }
                                    throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                                }

                                public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                                    return (Continuation)new /* invalid duplicate definition of identical inner class */;
                                }

                                public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                                    return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                                }
                            }), (Continuation)((Continuation)this));
                            if (object4 != object2) throw throwable;
                            return object2;
                        }
                    }
                    case 2: {
                        void $result;
                        Throwable throwable = (Throwable)this.L$0;
                        ResultKt.throwOnFailure((Object)$result);
                        Object object4 = $result;
                        throw throwable;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)3, null);
    }

    public /* synthetic */ ConversationManagerImpl(Project project2, AgentEnvironment agentEnvironment, CoroutineScope coroutineScope, Clock clock, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 8) != 0) {
            clock = (Clock)Clock.System.INSTANCE;
        }
        this(project2, agentEnvironment, coroutineScope, clock);
    }

    public ConversationManagerImpl(@NotNull Project project2, @NotNull CoroutineScope scope) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter((Object)scope, (String)"scope");
        this(project2, AgentEnvironmentImpl.Companion.getProductionEnvironment(project2), scope, null, 8, null);
    }

    @NotNull
    public final MutableStateFlow<Map<String, ConversationProxy>> getConversationMap$aiplugin_v2_agent_sdk() {
        return this.conversationMap;
    }

    @VisibleForTesting
    public static /* synthetic */ void getConversationMap$aiplugin_v2_agent_sdk$annotations() {
    }

    @Override
    @NotNull
    public StateFlow<ConversationsState> getConversationsState() {
        return this.conversationsState;
    }

    public static /* synthetic */ void getConversationsState$annotations() {
    }

    @Override
    @Nullable
    public Object getConversation(@NotNull String id, @NotNull Continuation<? super Conversation> $completion) {
        ConversationProxy conversationProxy;
        ConversationProxy conversationProxy2 = (ConversationProxy)((Map)this.conversationMap.getValue()).get(id);
        if (conversationProxy2 != null) {
            Object object = conversationProxy2.hydrate($completion);
            if (object == IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
                return object;
            }
            conversationProxy = (ConversationProxy)object;
        } else {
            conversationProxy = null;
        }
        return conversationProxy;
    }

    /*
     * Unable to fully structure code
     */
    @Override
    @Nullable
    public Object getConversationState(@NotNull String var1_1, @NotNull Continuation<? super ConversationState> $completion) {
        if (!($completion instanceof getConversationState.1)) ** GOTO lbl-1000
        var4_3 = $completion;
        if ((var4_3.label & -2147483648) != 0) {
            var4_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ ConversationManagerImpl this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.getConversationState(null, (Continuation<? super ConversationState>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var5_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                $continuation.label = 1;
                v0 = this.getConversation((String)id, (Continuation<? super Conversation>)$continuation);
                if (v0 == var5_5) {
                    return var5_5;
                }
                ** GOTO lbl20
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl20:
                // 2 sources

                return (v1 = (StateFlow<ConversationState>)v0) != null && (v1 = v1.getState()) != null ? (ConversationState)v1.getValue() : null;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    @Override
    public void retryLoad() {
        if (this.status.compareAndSet((Object)InternalStatus.Locked, (Object)InternalStatus.Created)) {
            BuildersKt.launch$default((CoroutineScope)this.scope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, null){
                int label;
                final /* synthetic */ ConversationManagerImpl this$0;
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
                            ResultKt.throwOnFailure((Object)object);
                            this.label = 1;
                            Object object3 = ConversationManagerImpl.access$loadConversations(this.this$0, (Continuation)this);
                            if (object3 != object2) return Unit.INSTANCE;
                            return object2;
                        }
                        case 1: {
                            void $result;
                            ResultKt.throwOnFailure((Object)$result);
                            Object object3 = $result;
                            return Unit.INSTANCE;
                        }
                    }
                    throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                }

                public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                    return (Continuation)new /* invalid duplicate definition of identical inner class */;
                }

                public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                    return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                }
            }), (int)3, null);
        }
    }

    @Override
    public void addGlobalConversationListener(@NotNull ConversationListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.globalListeners.add(listener2);
        Iterable $this$forEach$iv = ((Map)this.conversationMap.getValue()).values();
        boolean $i$f$forEach = false;
        for (Object element$iv : $this$forEach$iv) {
            ConversationProxy it = (ConversationProxy)element$iv;
            boolean bl = false;
            it.addListener(listener2);
        }
    }

    @Override
    public void removeGlobalConversationListener(@NotNull ConversationListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.globalListeners.remove(listener2);
        Iterable $this$forEach$iv = ((Map)this.conversationMap.getValue()).values();
        boolean $i$f$forEach = false;
        for (Object element$iv : $this$forEach$iv) {
            ConversationProxy it = (ConversationProxy)element$iv;
            boolean bl = false;
            it.removeListener(listener2);
        }
    }

    private final void dispatch(ConversationManagerEvent event) {
        this.eventDispatcher.dispatch(event);
    }

    @Override
    public void addListener(@NotNull ConversationManagerListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.listeners.add(listener2);
    }

    @Override
    public void removeListener(@NotNull ConversationManagerListener listener2) {
        Intrinsics.checkNotNullParameter((Object)listener2, (String)"listener");
        this.listeners.remove(listener2);
    }

    @Override
    @NotNull
    public Conversation createConversation(@NotNull AgentConfiguration agentConfiguration) {
        Map it;
        Map nextValue$iv;
        Object prevValue$iv;
        Intrinsics.checkNotNullParameter((Object)agentConfiguration, (String)"agentConfiguration");
        if (this.status.getValue() == InternalStatus.Closed) {
            throw new IllegalStateException("Manager is disposed");
        }
        if (!(this.status.getValue() == InternalStatus.Loaded)) {
            boolean $i$a$-check-ConversationManagerImpl$createConversation$22 = false;
            String $i$a$-check-ConversationManagerImpl$createConversation$22 = "Cannot create a conversation while conversations are still loading";
            throw new IllegalStateException($i$a$-check-ConversationManagerImpl$createConversation$22.toString());
        }
        ConversationProxy proxy = ConversationProxy.Companion.create(agentConfiguration, this.project, this.environment, this.scope, this.clock, this.proxyListener);
        Iterable $this$forEach$iv = this.globalListeners;
        boolean $i$f$forEach = false;
        for (Object element$iv : $this$forEach$iv) {
            ConversationListener it2 = (ConversationListener)element$iv;
            boolean bl = false;
            Intrinsics.checkNotNull((Object)it2);
            proxy.addListener(it2);
        }
        MutableStateFlow<Map<String, ConversationProxy>> $this$update$iv = this.conversationMap;
        boolean $i$f$update = false;
        do {
            prevValue$iv = $this$update$iv.getValue();
            it = (Map)prevValue$iv;
            boolean bl = false;
        } while (!$this$update$iv.compareAndSet(prevValue$iv, (Object)(nextValue$iv = MapsKt.plus((Map)it, (Pair)TuplesKt.to((Object)proxy.getId(), (Object)proxy)))));
        this.dispatch(new ConversationManagerEvent.Created(proxy));
        return proxy;
    }

    @Override
    @NotNull
    public DetachedConversation createDetachedConversation(@NotNull AgentConfiguration agentConfiguration, @NotNull CoroutineScope scope) {
        Intrinsics.checkNotNullParameter((Object)agentConfiguration, (String)"agentConfiguration");
        Intrinsics.checkNotNullParameter((Object)scope, (String)"scope");
        return new TopLevelConversation(agentConfiguration, null, this.project, this.environment, scope, true, null, false, 0, 448, null);
    }

    /*
     * Unable to fully structure code
     */
    @Override
    @Nullable
    public Object delete(@NotNull Conversation var1_1, @NotNull Continuation<? super Unit> $completion) {
        if (!($completion instanceof delete.1)) ** GOTO lbl-1000
        var10_3 = $completion;
        if ((var10_3.label & -2147483648) != 0) {
            var10_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                Object L$0;
                /* synthetic */ Object result;
                final /* synthetic */ ConversationManagerImpl this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.delete(null, (Continuation<? super Unit>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var11_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                if (this.status.getValue() == InternalStatus.Closed) {
                    throw new IllegalStateException("Manager is disposed");
                }
                v0 = conversation instanceof ConversationProxy != false ? (ConversationProxy)conversation : null;
                if (v0 == null) {
                    throw new IllegalStateException("Only managed conversations can be deleted via the manager".toString());
                }
                proxy = v0;
                $this$update$iv = this.conversationMap;
                $i$f$update = false;
                do {
                    prevValue$iv = $this$update$iv.getValue();
                    it = (Map)prevValue$iv;
                    $i$a$-update-ConversationManagerImpl$delete$2 = false;
                } while (!$this$update$iv.compareAndSet(prevValue$iv, (Object)(nextValue$iv = MapsKt.minus((Map)it, (Object)((ConversationProxy)conversation).getId()))));
                $continuation.L$0 = conversation;
                $continuation.label = 1;
                v1 = proxy.shutdown$aiplugin_v2_agent_sdk(false, (Continuation<? super Unit>)$continuation);
                if (v1 == var11_5) {
                    return var11_5;
                }
                ** GOTO lbl37
            }
            case 1: {
                conversation = (Conversation)$continuation.L$0;
                ResultKt.throwOnFailure((Object)$result);
                v1 = $result;
lbl37:
                // 2 sources

                this.dispatch(new ConversationManagerEvent.Deleted(conversation));
                ExceptionUtilsKt.catchAndLog((Function0)LambdaMetafactory.metafactory(null, null, null, ()Ljava/lang/Object;, delete$lambda$1(com.google.studiobot.agentsdk.conversations.ConversationManagerImpl com.google.studiobot.agentsdk.conversations.Conversation ), ()Lkotlin/Unit;)((ConversationManagerImpl)this, (Conversation)conversation));
                return Unit.INSTANCE;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    private final Object loadConversations(Continuation<? super Unit> $completion) {
        block24: {
            if (!($completion instanceof loadConversations.1)) ** GOTO lbl-1000
            var22_2 = $completion;
            if ((var22_2.label & -2147483648) != 0) {
                var22_2.label -= -2147483648;
            } else lbl-1000:
            // 2 sources

            {
                $continuation = new ContinuationImpl(this, $completion){
                    Object L$0;
                    Object L$1;
                    /* synthetic */ Object result;
                    final /* synthetic */ ConversationManagerImpl this$0;
                    int label;
                    {
                        this.this$0 = this$0;
                        super($completion);
                    }

                    @Nullable
                    public final Object invokeSuspend(@NotNull Object $result) {
                        this.result = $result;
                        this.label |= Integer.MIN_VALUE;
                        return ConversationManagerImpl.access$loadConversations(this.this$0, (Continuation)this);
                    }
                };
            }
            $result = $continuation.result;
            var23_4 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
            switch ($continuation.label) {
                case 0: {
                    ResultKt.throwOnFailure((Object)$result);
                    if (!this.status.compareAndSet((Object)InternalStatus.Created, (Object)InternalStatus.Loading)) {
                        return Unit.INSTANCE;
                    }
                    $continuation.label = 1;
                    v0 = this.tryAcquireStorageLock((Continuation<? super Boolean>)$continuation);
                    if (v0 == var23_4) {
                        return var23_4;
                    }
                    ** GOTO lbl22
                }
                case 1: {
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
lbl22:
                    // 2 sources

                    if (!((Boolean)v0).booleanValue()) {
                        this.status.setValue((Object)InternalStatus.Locked);
                        return Unit.INSTANCE;
                    }
                    $continuation.label = 2;
                    v1 = BuildersKt.withContext((CoroutineContext)((CoroutineContext)Dispatchers.getIO()), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super List<? extends ConversationProxy>>, Object>(this, null){
                        Object L$1;
                        Object L$2;
                        int I$0;
                        int I$1;
                        int label;
                        private /* synthetic */ Object L$0;
                        final /* synthetic */ ConversationManagerImpl this$0;
                        {
                            this.this$0 = $receiver;
                            super(2, $completion);
                        }

                        /*
                         * Unable to fully structure code
                         */
                        public final Object invokeSuspend(Object var1_1) {
                            var16_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                            block2 : switch (this.label) {
                                case 0: {
                                    ResultKt.throwOnFailure((Object)var1_1);
                                    $this$withContext = (CoroutineScope)this.L$0;
                                    conversationsDir = ConversationManagerImplKt.getConversationStorage(ConversationManagerImpl.access$getProject$p(this.this$0), ConversationManagerImpl.access$getEnvironment$p(this.this$0).getConversationStoragePathProvider());
                                    v0 = new LinkOption[]{};
                                    if (!Files.exists(conversationsDir, Arrays.copyOf(v0, v0.length))) ** GOTO lbl11
                                    v1 = new LinkOption[]{};
                                    if (Files.isDirectory(conversationsDir, Arrays.copyOf(v1, v1.length))) ** GOTO lbl12
lbl11:
                                    // 2 sources

                                    return CollectionsKt.emptyList();
lbl12:
                                    // 1 sources

                                    ConversationManagerImpl.access$writeProjectProperties(this.this$0, conversationsDir);
                                    loadedList = new ArrayList<E>();
                                    v2 = conversationsDir.toFile().listFiles();
                                    if (v2 == null) {
                                        return CollectionsKt.emptyList();
                                    }
                                    files = v2;
                                    var6_7 = 0;
                                    var7_8 = files.length;
lbl20:
                                    // 2 sources

                                    while (var6_7 < var7_8) {
                                        dir = files[var6_7];
                                        if (!dir.isDirectory()) ** GOTO lbl68
                                        if (ConversationManagerImpl.access$getStatus$p(this.this$0).getValue() == InternalStatus.Closed) break block2;
                                        var10_12 = dir.toPath();
                                        Intrinsics.checkNotNullExpressionValue((Object)var10_12, (String)"toPath(...)");
                                        this.L$0 = $this$withContext;
                                        this.L$1 = loadedList;
                                        this.L$2 = files;
                                        this.I$0 = var6_7;
                                        this.I$1 = var7_8;
                                        this.label = 1;
                                        v3 = ConversationProxy.Companion.load(var10_12, ConversationManagerImpl.access$getProject$p(this.this$0), ConversationManagerImpl.access$getEnvironment$p(this.this$0), ConversationManagerImpl.access$getScope$p(this.this$0), ConversationManagerImpl.access$getClock$p(this.this$0), ConversationManagerImpl.access$getProxyListener$p(this.this$0), (Continuation<? super ConversationProxy>)((Continuation)this));
                                        ** if (v3 != var16_2) goto lbl37
lbl36:
                                        // 1 sources

                                        return var16_2;
lbl37:
                                        // 1 sources

                                        ** GOTO lbl49
                                    }
                                    break;
                                }
                                case 1: {
                                    var7_8 = this.I$1;
                                    var6_7 = this.I$0;
                                    files = (File[])this.L$2;
                                    loadedList = (List)this.L$1;
                                    $this$withContext = (CoroutineScope)this.L$0;
                                    try {
                                        ResultKt.throwOnFailure((Object)$result);
                                        v3 = $result;
lbl49:
                                        // 2 sources

                                        if ((proxy = (ConversationProxy)v3) != null) {
                                            $this$forEach$iv = ConversationManagerImpl.access$getGlobalListeners$p(this.this$0);
                                            $i$f$forEach = false;
                                            for (T element$iv : $this$forEach$iv) {
                                                it = (ConversationListener)element$iv;
                                                $i$a$-forEach-ConversationManagerImpl$loadConversations$loaded$1$1 = false;
                                                Intrinsics.checkNotNull((Object)it);
                                                proxy.addListener(it);
                                            }
                                            loadedList.add(proxy);
                                        }
                                    }
                                    catch (Exception e) {
                                        if (e instanceof CancellationException) {
                                            throw e;
                                        }
                                        $i$f$thisLogger = false;
                                        v4 = Logger.getInstance(CoroutineScope.class);
                                        Intrinsics.checkNotNullExpressionValue((Object)v4, (String)"getInstance(...)");
                                        v4.warn((Throwable)e);
                                    }
lbl68:
                                    // 3 sources

                                    ++var6_7;
                                    ** GOTO lbl20
                                }
                            }
                            return loadedList;
                            throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                        }

                        public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                            var var3_3 = new /* invalid duplicate definition of identical inner class */;
                            var3_3.L$0 = value;
                            return (Continuation)var3_3;
                        }

                        public final Object invoke(CoroutineScope p1, Continuation<? super List<ConversationProxy>> p2) {
                            return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                        }
                    }), (Continuation)$continuation);
                    ** if (v1 != var23_4) goto lbl31
lbl30:
                    // 1 sources

                    return var23_4;
lbl31:
                    // 1 sources

                    ** GOTO lbl37
                }
                case 2: {
                    try {
                        ResultKt.throwOnFailure((Object)$result);
                        v1 = $result;
lbl37:
                        // 2 sources

                        var3_5 = (List)v1;
                    }
                    catch (CancellationException e) {
                        throw e;
                    }
                    catch (Exception e) {
                        $i$f$thisLogger = false;
                        v2 = Logger.getInstance(ConversationManagerImpl.class);
                        Intrinsics.checkNotNullExpressionValue((Object)v2, (String)"getInstance(...)");
                        v2.warn("Failed to load conversations from disk", (Throwable)e);
                        var3_5 = CollectionsKt.emptyList();
                    }
                    loaded = var3_5;
                    if (!this.status.compareAndSet((Object)InternalStatus.Loading, (Object)InternalStatus.Loaded)) {
                        $this$forEach$iv = loaded;
                        $i$f$forEach = false;
                        var5_14 = $this$forEach$iv.iterator();
lbl52:
                        // 4 sources

                        while (var5_14.hasNext()) {
                            element$iv = var5_14.next();
                            proxy = (ConversationProxy)element$iv;
                            $i$a$-forEach-ConversationManagerImpl$loadConversations$2 = false;
                            $continuation.L$0 = var5_14;
                            $continuation.L$1 = proxy;
                            $continuation.label = 3;
                            v3 = proxy.shutdown$aiplugin_v2_agent_sdk(true, (Continuation<? super Unit>)$continuation);
                            if (v3 != var23_4) continue;
                            return var23_4;
                        }
                        break;
                    }
                    break block24;
                }
                case 3: {
                    $i$f$forEach = false;
                    $i$a$-forEach-ConversationManagerImpl$loadConversations$2 = false;
                    proxy = (ConversationProxy)$continuation.L$1;
                    var5_14 = (Iterator<T>)$continuation.L$0;
                    try {
                        ResultKt.throwOnFailure((Object)$result);
                        v3 = $result;
                    }
                    catch (Exception e) {
                        $i$f$thisLogger = false;
                        v4 = Logger.getInstance(ConversationManagerImpl.class);
                        Intrinsics.checkNotNullExpressionValue((Object)v4, (String)"getInstance(...)");
                        v4.error("Failed to close conversation " + proxy.getId() + " that was loaded after manager disposal", (Throwable)e);
                    }
                    ** GOTO lbl52
                }
            }
            return Unit.INSTANCE;
        }
        $this$update$iv = this.conversationMap;
        $i$f$update = false;
        do {
            prevValue$iv = $this$update$iv.getValue();
            existing = (Map)prevValue$iv;
            $i$a$-update-ConversationManagerImpl$loadConversations$3 = false;
            newMap = MapsKt.toMutableMap((Map)existing);
            e = loaded;
            var10_28 = newMap;
            $i$f$associateBy = false;
            capacity$iv = RangesKt.coerceAtLeast((int)MapsKt.mapCapacity((int)CollectionsKt.collectionSizeOrDefault((Iterable)$this$associateBy$iv, (int)10)), (int)16);
            var13_30 = $this$associateBy$iv;
            destination$iv$iv = new LinkedHashMap<K, V>(capacity$iv);
            $i$f$associateByTo = false;
            for (T element$iv$iv : $this$associateByTo$iv$iv) {
                var18_35 = (ConversationProxy)element$iv$iv;
                var19_36 = destination$iv$iv;
                $i$a$-associateBy-ConversationManagerImpl$loadConversations$3$1 = false;
                var19_36.put(it.getId(), element$iv$iv);
            }
            var10_28.putAll(destination$iv$iv);
        } while (!$this$update$iv.compareAndSet(prevValue$iv, (Object)(nextValue$iv = newMap)));
        $this$forEach$iv = loaded;
        $i$f$forEach = false;
        for (T element$iv : $this$forEach$iv) {
            proxy = (ConversationProxy)element$iv;
            $i$a$-forEach-ConversationManagerImpl$loadConversations$4 = false;
            this.dispatch(new ConversationManagerEvent.Loaded(proxy));
        }
        return Unit.INSTANCE;
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    /*
     * Unable to fully structure code
     */
    @Override
    @Nullable
    public Object saveConversationBundle(@NotNull Conversation var1_1, @NotNull Continuation<? super String> $completion) {
        if (!($completion instanceof saveConversationBundle.1)) ** GOTO lbl-1000
        var4_3 = $completion;
        if ((var4_3.label & -2147483648) != 0) {
            var4_3.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ ConversationManagerImpl this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return this.this$0.saveConversationBundle(null, (Continuation<? super String>)((Continuation)this));
                }
            };
        }
        $result = $continuation.result;
        var5_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                $continuation.label = 1;
                v0 = BuildersKt.withContext((CoroutineContext)((CoroutineContext)Dispatchers.getIO()), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super String>, Object>((Conversation)conversation, this, null){
                    int label;
                    final /* synthetic */ Conversation $conversation;
                    final /* synthetic */ ConversationManagerImpl this$0;
                    {
                        this.$conversation = $conversation;
                        this.this$0 = $receiver;
                        super(2, $completion);
                    }

                    /*
                     * Unable to fully structure code
                     */
                    public final Object invokeSuspend(Object var1_1) {
                        block5: {
                            var14_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                            switch (this.label) {
                                case 0: {
                                    ResultKt.throwOnFailure((Object)var1_1);
                                    var3_3 = this.$conversation;
                                    if (!(var3_3 instanceof TopLevelConversation)) ** GOTO lbl9
                                    v0 = (TopLevelConversation)this.$conversation;
                                    break block5;
lbl9:
                                    // 1 sources

                                    if (!(var3_3 instanceof ConversationProxy)) break;
                                    this.label = 1;
                                    v1 = ((ConversationProxy)this.$conversation).ensureHydrated$aiplugin_v2_agent_sdk((Continuation<? super Conversation>)((Continuation)this));
                                    if (v1 == var14_2) {
                                        return var14_2;
                                    }
                                    ** GOTO lbl18
                                }
                                case 1: {
                                    ResultKt.throwOnFailure((Object)$result);
                                    v1 = $result;
lbl18:
                                    // 2 sources

                                    Intrinsics.checkNotNull((Object)v1, (String)"null cannot be cast to non-null type com.google.studiobot.agentsdk.conversations.TopLevelConversation");
                                    v0 = (TopLevelConversation)v1;
                                    break block5;
                                }
                            }
                            throw new IllegalStateException("Only top level conversations can be saved".toString());
                        }
                        topLevel = v0;
                        persistenceRoot = ConversationManagerImplKt.getConversationStorage(ConversationManagerImpl.access$getProject$p(this.this$0), ConversationManagerImpl.access$getEnvironment$p(this.this$0).getConversationStoragePathProvider()).resolve(this.$conversation.getId());
                        applicationInfo = ApplicationInfo.getInstance();
                        exportData = new JsonObject();
                        exportData.addProperty("formatVersion", (Number)Boxing.boxInt((int)2));
                        exportData.addProperty("title", ((ConversationState)this.$conversation.getState().getValue()).getMetadata().getTitle());
                        exportData.addProperty("date", ConversationManagerImpl.access$getClock$p(this.this$0).now().toString());
                        exportData.addProperty("creator", applicationInfo.getFullApplicationName());
                        exportData.addProperty("version", applicationInfo.getFullVersion());
                        var6_7 = topLevel.getExportMetadataAndSteps$aiplugin_v2_agent_sdk();
                        metadataJson = (String)var6_7.component1();
                        stepsJson = (String)var6_7.component2();
                        exportData.add("metadata", JsonParser.parseString((String)metadataJson));
                        blobRoot = persistenceRoot.resolve("blobs").toString();
                        var10_11 = this.this$0.encodeBlobs$aiplugin_v2_agent_sdk(blobRoot, stepsJson);
                        finalStepElement = (JsonElement)var10_11.component1();
                        blobArray = (JsonArray)var10_11.component2();
                        exportData.add("steps", finalStepElement);
                        exportData.add("blobs", (JsonElement)blobArray);
                        sessionDir = persistenceRoot.resolve("session");
                        Intrinsics.checkNotNull((Object)sessionDir);
                        exportData.add("session", (JsonElement)ConversationManagerImpl.access$encodeDirectory(this.this$0, sessionDir));
                        return new GsonBuilder().setPrettyPrinting().serializeNulls().create().toJson((JsonElement)exportData);
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }

                    public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super String> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }
                }), (Continuation)$continuation);
                if (v0 == var5_5) {
                    return var5_5;
                }
                ** GOTO lbl20
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v0 = $result;
lbl20:
                // 2 sources

                Intrinsics.checkNotNullExpressionValue((Object)v0, (String)"withContext(...)");
                return v0;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    @NotNull
    public final Pair<JsonElement, JsonArray> encodeBlobs$aiplugin_v2_agent_sdk(@NotNull String blobsLocation, @NotNull String stepsJsonPayload) {
        Intrinsics.checkNotNullParameter((Object)blobsLocation, (String)"blobsLocation");
        Intrinsics.checkNotNullParameter((Object)stepsJsonPayload, (String)"stepsJsonPayload");
        Path folder = Paths.get(blobsLocation, new String[0]);
        JsonArray blobArray = new JsonArray();
        Intrinsics.checkNotNull((Object)folder);
        LinkOption[] linkOptionArray = new LinkOption[]{};
        if (Files.exists(folder, Arrays.copyOf(linkOptionArray, linkOptionArray.length))) {
            List blobs = PathsKt.listDirectoryEntries((Path)folder, (String)"*.blob");
            for (Path blob : blobs) {
                try {
                    byte[] data2;
                    String id = StringsKt.removeSuffix((String)((Object)blob.getFileName()).toString(), (CharSequence)".blob");
                    Intrinsics.checkNotNullExpressionValue((Object)Files.readAllBytes(blob), (String)"readAllBytes(...)");
                    JsonObject blobObject = new JsonObject();
                    blobObject.addProperty("id", id);
                    blobObject.addProperty("data", Base64Kt.encodeBase64((byte[])data2));
                    blobArray.add((JsonElement)blobObject);
                }
                catch (Exception e) {
                    ConversationManagerImpl $this$thisLogger$iv = this;
                    boolean $i$f$thisLogger = false;
                    Logger logger = Logger.getInstance(ConversationManagerImpl.class);
                    Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
                    logger.warn("Could not read blob: " + blob, (Throwable)e);
                }
            }
        }
        JsonElement stepsElement = JsonParser.parseString((String)stepsJsonPayload);
        Intrinsics.checkNotNull((Object)stepsElement);
        this.replaceBlobLocations$aiplugin_v2_agent_sdk(stepsElement, blobsLocation, "INTERNAL_BLOB_LOCATION");
        return TuplesKt.to((Object)stepsElement, (Object)blobArray);
    }

    @NotNull
    public final String decodeBlobs$aiplugin_v2_agent_sdk(@NotNull Path blobsLocation, @NotNull JsonElement stepsElement, @NotNull JsonArray blobsArray) {
        Intrinsics.checkNotNullParameter((Object)blobsLocation, (String)"blobsLocation");
        Intrinsics.checkNotNullParameter((Object)stepsElement, (String)"stepsElement");
        Intrinsics.checkNotNullParameter((Object)blobsArray, (String)"blobsArray");
        FileAttribute[] fileAttributeArray = new FileAttribute[]{};
        Intrinsics.checkNotNullExpressionValue((Object)Files.createDirectories(blobsLocation, Arrays.copyOf(fileAttributeArray, fileAttributeArray.length)), (String)"createDirectories(...)");
        Iterator iterator = blobsArray.iterator();
        Intrinsics.checkNotNullExpressionValue((Object)iterator, (String)"iterator(...)");
        Iterator iterator2 = iterator;
        while (iterator2.hasNext()) {
            JsonElement blobElement = (JsonElement)iterator2.next();
            try {
                JsonObject blobObject = blobElement.getAsJsonObject();
                String id = blobObject.get("id").getAsString();
                String string = blobObject.get("data").getAsString();
                Intrinsics.checkNotNullExpressionValue((Object)string, (String)"getAsString(...)");
                byte[] data2 = Base64Kt.decodeBase64Bytes((String)string);
                Path blobPath = blobsLocation.resolve(id + ".blob");
                Intrinsics.checkNotNull((Object)blobPath);
                OpenOption[] openOptionArray = new OpenOption[]{};
                Files.write(blobPath, data2, Arrays.copyOf(openOptionArray, openOptionArray.length));
            }
            catch (Exception e) {
                ConversationManagerImpl $this$thisLogger$iv = this;
                boolean $i$f$thisLogger = false;
                Logger logger = Logger.getInstance(ConversationManagerImpl.class);
                Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
                logger.warn("Could not decode blob", (Throwable)e);
            }
        }
        this.replaceBlobLocations$aiplugin_v2_agent_sdk(stepsElement, "INTERNAL_BLOB_LOCATION", ((Object)blobsLocation).toString());
        String string = stepsElement.toString();
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"toString(...)");
        return string;
    }

    public final void replaceBlobLocations$aiplugin_v2_agent_sdk(@NotNull JsonElement element, @NotNull String target, @NotNull String replacement) {
        block4: {
            block3: {
                Intrinsics.checkNotNullParameter((Object)element, (String)"element");
                Intrinsics.checkNotNullParameter((Object)target, (String)"target");
                Intrinsics.checkNotNullParameter((Object)replacement, (String)"replacement");
                if (!element.isJsonObject()) break block3;
                JsonObject obj = element.getAsJsonObject();
                Set set = obj.entrySet();
                Intrinsics.checkNotNullExpressionValue((Object)set, (String)"entrySet(...)");
                Iterable $this$forEach$iv = set;
                boolean $i$f$forEach = false;
                for (Object element$iv : $this$forEach$iv) {
                    Map.Entry entry = (Map.Entry)element$iv;
                    boolean bl = false;
                    String key = (String)entry.getKey();
                    JsonElement value = (JsonElement)entry.getValue();
                    if (Intrinsics.areEqual((Object)key, (Object)"blobDataLocation") && value.isJsonPrimitive() && value.getAsJsonPrimitive().isString()) {
                        String normalizedTarget;
                        String str = value.getAsString();
                        Intrinsics.checkNotNull((Object)str);
                        String normalizedStr = StringsKt.replace$default((String)str, (char)'\\', (char)'/', (boolean)false, (int)4, null);
                        if (!StringsKt.startsWith$default((String)normalizedStr, (String)(normalizedTarget = StringsKt.replace$default((String)target, (char)'\\', (char)'/', (boolean)false, (int)4, null)), (boolean)false, (int)2, null)) continue;
                        String string = normalizedStr.substring(normalizedTarget.length());
                        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"substring(...)");
                        String suffix = StringsKt.removePrefix((String)string, (CharSequence)"/");
                        String finalPath = Intrinsics.areEqual((Object)replacement, (Object)"INTERNAL_BLOB_LOCATION") ? replacement + "/" + suffix : ((Object)Paths.get(replacement, new String[0]).resolve(suffix)).toString();
                        obj.addProperty(key, finalPath);
                        continue;
                    }
                    Intrinsics.checkNotNull((Object)value);
                    this.replaceBlobLocations$aiplugin_v2_agent_sdk(value, target, replacement);
                }
                break block4;
            }
            if (!element.isJsonArray()) break block4;
            JsonArray jsonArray = element.getAsJsonArray();
            Intrinsics.checkNotNullExpressionValue((Object)jsonArray, (String)"getAsJsonArray(...)");
            Iterable $this$forEach$iv = (Iterable)jsonArray;
            boolean $i$f$forEach = false;
            for (Object element$iv : $this$forEach$iv) {
                JsonElement child = (JsonElement)element$iv;
                boolean bl = false;
                Intrinsics.checkNotNull((Object)child);
                this.replaceBlobLocations$aiplugin_v2_agent_sdk(child, target, replacement);
            }
        }
    }

    private final JsonArray encodeDirectory(Path dir) {
        JsonArray fileArray = new JsonArray();
        LinkOption[] linkOptionArray = new LinkOption[]{};
        if (Files.exists(dir, Arrays.copyOf(linkOptionArray, linkOptionArray.length))) {
            LinkOption[] linkOptionArray2 = new LinkOption[]{};
            if (Files.isDirectory(dir, Arrays.copyOf(linkOptionArray2, linkOptionArray2.length))) {
                Path normalizedDir = dir.toAbsolutePath().normalize();
                long limit = this.environment.getMaxSessionStorageSizeLimitBytes();
                long totalSize = 0L;
                File file2 = dir.toFile();
                Intrinsics.checkNotNullExpressionValue((Object)file2, (String)"toFile(...)");
                Sequence $this$forEach$iv = (Sequence)FilesKt.walk$default((File)file2, null, (int)1, null);
                boolean $i$f$forEach = false;
                for (Object element$iv : $this$forEach$iv) {
                    File file3 = (File)element$iv;
                    boolean bl = false;
                    if (!file3.isFile()) continue;
                    try {
                        long fileLength = file3.length();
                        if (fileLength > 0xA00000L) {
                            ConversationManagerImpl $this$thisLogger$iv = this;
                            boolean $i$f$thisLogger = false;
                            Logger logger = Logger.getInstance(ConversationManagerImpl.class);
                            Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
                            logger.warn("Skipping file during bundle export due to size: " + file3);
                            continue;
                        }
                        if (totalSize + fileLength > limit) {
                            ConversationManagerImpl $this$thisLogger$iv = this;
                            boolean $i$f$thisLogger = false;
                            Logger logger = Logger.getInstance(ConversationManagerImpl.class);
                            Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
                            logger.warn("Skipping file " + file3 + " during bundle export: total session size would exceed the limit of " + limit + " bytes");
                            continue;
                        }
                        Path normalizedFile = file3.toPath().toAbsolutePath().normalize();
                        String relativePath = StringsKt.replace$default((String)((Object)normalizedDir.relativize(normalizedFile)).toString(), (char)'\\', (char)'/', (boolean)false, (int)4, null);
                        byte[] data2 = FilesKt.readBytes((File)file3);
                        JsonObject fileObject = new JsonObject();
                        fileObject.addProperty("path", relativePath);
                        fileObject.addProperty("data", Base64Kt.encodeBase64((byte[])data2));
                        fileArray.add((JsonElement)fileObject);
                        totalSize += fileLength;
                    }
                    catch (Exception e) {
                        ConversationManagerImpl $this$thisLogger$iv = this;
                        boolean $i$f$thisLogger = false;
                        Logger logger = Logger.getInstance(ConversationManagerImpl.class);
                        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
                        logger.warn("Could not read file for bundle: " + file3, (Throwable)e);
                    }
                }
            }
        }
        return fileArray;
    }

    private final void decodeDirectory(Path dir, JsonArray fileArray) {
        FileAttribute[] fileAttributeArray = new FileAttribute[]{};
        Intrinsics.checkNotNullExpressionValue((Object)Files.createDirectories(dir, Arrays.copyOf(fileAttributeArray, fileAttributeArray.length)), (String)"createDirectories(...)");
        Path normalizedDir = dir.toAbsolutePath().normalize();
        Iterator iterator = fileArray.iterator();
        Intrinsics.checkNotNullExpressionValue((Object)iterator, (String)"iterator(...)");
        Iterator iterator2 = iterator;
        while (iterator2.hasNext()) {
            JsonElement fileElement = (JsonElement)iterator2.next();
            String relativePath = "unknown";
            try {
                Path path2;
                JsonObject fileObject = fileElement.getAsJsonObject();
                String string = fileObject.get("path").getAsString();
                Intrinsics.checkNotNullExpressionValue((Object)string, (String)"getAsString(...)");
                relativePath = string;
                Path targetPath = dir.resolve(relativePath).toAbsolutePath().normalize();
                if (!targetPath.startsWith(normalizedDir)) {
                    ConversationManagerImpl $this$thisLogger$iv = this;
                    boolean $i$f$thisLogger = false;
                    Logger logger = Logger.getInstance(ConversationManagerImpl.class);
                    Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
                    logger.warn("Skipping file due to directory traversal attempt: " + relativePath);
                    continue;
                }
                String string2 = fileObject.get("data").getAsString();
                Intrinsics.checkNotNullExpressionValue((Object)string2, (String)"getAsString(...)");
                byte[] data2 = Base64Kt.decodeBase64Bytes((String)string2);
                Intrinsics.checkNotNullExpressionValue((Object)targetPath.getParent(), (String)"getParent(...)");
                FileAttribute[] fileAttributeArray2 = new FileAttribute[]{};
                Intrinsics.checkNotNullExpressionValue((Object)Files.createDirectories(path2, Arrays.copyOf(fileAttributeArray2, fileAttributeArray2.length)), (String)"createDirectories(...)");
                Intrinsics.checkNotNull((Object)targetPath);
                OpenOption[] openOptionArray = new OpenOption[]{};
                Files.write(targetPath, data2, Arrays.copyOf(openOptionArray, openOptionArray.length));
            }
            catch (Exception e) {
                ConversationManagerImpl $this$thisLogger$iv = this;
                boolean $i$f$thisLogger = false;
                Logger logger = Logger.getInstance(ConversationManagerImpl.class);
                Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
                logger.warn("Could not decode file: " + relativePath, (Throwable)e);
            }
        }
    }

    @Override
    @Nullable
    public Object importConversationBundle(@NotNull String jsonPayload, @NotNull Continuation<? super Conversation> $completion) {
        return BuildersKt.withContext((CoroutineContext)((CoroutineContext)Dispatchers.getIO()), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super ConversationProxy>, Object>(jsonPayload, this, null){
            Object L$0;
            int label;
            final /* synthetic */ String $jsonPayload;
            final /* synthetic */ ConversationManagerImpl this$0;
            {
                this.$jsonPayload = $jsonPayload;
                this.this$0 = $receiver;
                super(2, $completion);
            }

            /*
             * Unable to fully structure code
             */
            public final Object invokeSuspend(Object var1_1) {
                block18: {
                    var17_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                    switch (this.label) {
                        case 0: {
                            ResultKt.throwOnFailure((Object)var1_1);
                            try {
                                var3_3 = JsonParser.parseString((String)this.$jsonPayload).getAsJsonObject();
                            }
                            catch (Exception var4_5) {
                                throw new IllegalArgumentException("The provided file is not a valid JSON export.");
                            }
                            exportData = var3_3;
                            v0 = exportData.get("formatVersion");
                            v1 = v0 != null && (v0 = v0.getAsJsonPrimitive()) != null ? v0.getAsInt() : (formatVersion = 0);
                            if (!(1 <= formatVersion ? formatVersion < 3 : false)) {
                                throw new IllegalArgumentException("This conversation was saved in a version not compatible with the current one.");
                            }
                            metadataElement = exportData.get("metadata");
                            stepsElement = exportData.get("steps");
                            blobsElement = exportData.get("blobs");
                            v2 = UUID.randomUUID().toString();
                            Intrinsics.checkNotNullExpressionValue((Object)v2, (String)"toString(...)");
                            newId = v2;
                            persistenceDir = ConversationManagerImplKt.getConversationStorage(ConversationManagerImpl.access$getProject$p(this.this$0), ConversationManagerImpl.access$getEnvironment$p(this.this$0).getConversationStoragePathProvider()).resolve(newId);
                            Intrinsics.checkNotNull((Object)persistenceDir);
                            v3 = new FileAttribute[]{};
                            Intrinsics.checkNotNullExpressionValue((Object)Files.createDirectories(persistenceDir, Arrays.copyOf(v3, v3.length)), (String)"createDirectories(...)");
                            if (metadataElement == null || metadataElement.isJsonNull() || stepsElement == null || stepsElement.isJsonNull()) break;
                            metadataJson = metadataElement.getAsJsonObject();
                            metadataJson.addProperty("id", newId);
                            blobsLocation = persistenceDir.resolve("blobs");
                            if (blobsElement != null && !blobsElement.isJsonNull()) {
                                Intrinsics.checkNotNull((Object)blobsLocation);
                                var12_14 = blobsElement.getAsJsonArray();
                                Intrinsics.checkNotNullExpressionValue((Object)var12_14, (String)"getAsJsonArray(...)");
                                v4 = this.this$0.decodeBlobs$aiplugin_v2_agent_sdk(blobsLocation, stepsElement, (JsonArray)var12_14);
                            } else {
                                var12_14 = stepsElement.toString();
                                Intrinsics.checkNotNull((Object)var12_14);
                                v4 = var12_14;
                            }
                            decodedStepsJson = v4;
                            sessionElement = exportData.get("session");
                            if (sessionElement != null && !sessionElement.isJsonNull()) {
                                v5 = persistenceDir.resolve("session");
                                Intrinsics.checkNotNullExpressionValue((Object)v5, (String)"resolve(...)");
                                var13_17 = sessionElement.getAsJsonArray();
                                Intrinsics.checkNotNullExpressionValue((Object)var13_17, (String)"getAsJsonArray(...)");
                                ConversationManagerImpl.access$decodeDirectory(this.this$0, v5, var13_17);
                            }
                            var14_18 = TopLevelConversation.Companion.getJson();
                            var15_20 = metadataJson.toString();
                            Intrinsics.checkNotNullExpressionValue((Object)var15_20, (String)"toString(...)");
                            string$iv = var15_20;
                            $i$f$decodeFromString = false;
                            this_$iv.getSerializersModule();
                            agentConfiguration = AgentConfigurations.INSTANCE.fromData$aiplugin_v2_agent_sdk((AgentConfigurationData)this_$iv.decodeFromString((DeserializationStrategy)AgentConfigurationData.Companion.serializer(), string$iv));
                            allTools = ToolsProviderKt.getAllToolSets(ConversationManagerImpl.access$getEnvironment$p(this.this$0).getToolsProviders(), ConversationManagerImpl.access$getProject$p(this.this$0));
                            string$iv = metadataJson.toString();
                            Intrinsics.checkNotNullExpressionValue((Object)string$iv, (String)"toString(...)");
                            this.L$0 = persistenceDir;
                            this.label = 1;
                            v6 = TopLevelConversation.Companion.persistImportedConversation(persistenceDir, string$iv, decodedStepsJson, allTools, agentConfiguration, (Continuation<? super Unit>)((Continuation)this));
                            if (v6 == var17_2) {
                                return var17_2;
                            }
                            break block18;
                        }
                        case 1: {
                            persistenceDir = (Path)this.L$0;
                            ResultKt.throwOnFailure((Object)$result);
                            v6 = $result;
                            break block18;
                        }
                    }
                    PathsKt.deleteRecursively((Path)persistenceDir);
                    return null;
                }
                Intrinsics.checkNotNull((Object)persistenceDir);
                this.L$0 = persistenceDir;
                this.label = 2;
                v7 = ConversationProxy.Companion.load(persistenceDir, ConversationManagerImpl.access$getProject$p(this.this$0), ConversationManagerImpl.access$getEnvironment$p(this.this$0), ConversationManagerImpl.access$getScope$p(this.this$0), ConversationManagerImpl.access$getClock$p(this.this$0), ConversationManagerImpl.access$getProxyListener$p(this.this$0), (Continuation<? super ConversationProxy>)((Continuation)this));
                if (v7 == var17_2) {
                    return var17_2;
                }
                ** GOTO lbl84
                {
                    case 2: {
                        persistenceDir = (Path)this.L$0;
                        ResultKt.throwOnFailure((Object)$result);
                        v7 = $result;
lbl84:
                        // 2 sources

                        if ((proxy = (ConversationProxy)v7) == null) {
                            Intrinsics.checkNotNull((Object)persistenceDir);
                            PathsKt.deleteRecursively((Path)persistenceDir);
                            return null;
                        }
                        $this$forEach$iv = ConversationManagerImpl.access$getGlobalListeners$p(this.this$0);
                        $i$f$forEach = false;
                        for (T element$iv : $this$forEach$iv) {
                            it = (ConversationListener)element$iv;
                            $i$a$-forEach-ConversationManagerImpl$importConversationBundle$2$1 = false;
                            Intrinsics.checkNotNull((Object)it);
                            proxy.addListener(it);
                        }
                        $this$update$iv = this.this$0.getConversationMap$aiplugin_v2_agent_sdk();
                        $i$f$update = false;
                        do {
                            prevValue$iv = $this$update$iv.getValue();
                            it = (Map)prevValue$iv;
                            $i$a$-update-ConversationManagerImpl$importConversationBundle$2$2 = false;
                        } while (!$this$update$iv.compareAndSet(prevValue$iv, (Object)(nextValue$iv = MapsKt.plus((Map)it, (Pair)TuplesKt.to((Object)proxy.getId(), (Object)proxy)))));
                        ConversationManagerImpl.access$dispatch(this.this$0, new ConversationManagerEvent.Loaded(proxy));
                        this.L$0 = null;
                        this.label = 3;
                        v8 = proxy.hydrate((Continuation<? super ConversationProxy>)((Continuation)this));
                        if (v8 == var17_2) {
                            return var17_2;
                        }
                        ** GOTO lbl115
                    }
                    case 3: {
                        ResultKt.throwOnFailure((Object)$result);
                        v8 = $result;
lbl115:
                        // 2 sources

                        return v8;
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                return (Continuation)new /* invalid duplicate definition of identical inner class */;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super ConversationProxy> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), $completion);
    }

    /*
     * Unable to fully structure code
     */
    private final Object performTeardown(Continuation<? super Unit> $completion) {
        if (!($completion instanceof performTeardown.1)) ** GOTO lbl-1000
        var10_2 = $completion;
        if ((var10_2.label & -2147483648) != 0) {
            var10_2.label -= -2147483648;
        } else lbl-1000:
        // 2 sources

        {
            $continuation = new ContinuationImpl(this, $completion){
                /* synthetic */ Object result;
                final /* synthetic */ ConversationManagerImpl this$0;
                int label;
                {
                    this.this$0 = this$0;
                    super($completion);
                }

                @Nullable
                public final Object invokeSuspend(@NotNull Object $result) {
                    this.result = $result;
                    this.label |= Integer.MIN_VALUE;
                    return ConversationManagerImpl.access$performTeardown(this.this$0, (Continuation)this);
                }
            };
        }
        $result = $continuation.result;
        var11_4 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
        switch ($continuation.label) {
            case 0: {
                ResultKt.throwOnFailure((Object)$result);
                prevMap = new Ref.ObjectRef();
                $this$update$iv = this.status;
                $i$f$update = false;
                do {
                    prevValue$iv = $this$update$iv.getValue();
                    current = (InternalStatus)prevValue$iv;
                    $i$a$-update-ConversationManagerImpl$performTeardown$2 = false;
                    if (current == InternalStatus.Closed) {
                        v0 = current;
                        continue;
                    }
                    prevMap.element = this.conversationMap.getValue();
                    v0 = InternalStatus.Closed;
                } while (!$this$update$iv.compareAndSet(prevValue$iv, (Object)(nextValue$iv = v0)));
                v1 = (Map)prevMap.element;
                if (v1 == null) {
                    return Unit.INSTANCE;
                }
                mapToClose = v1;
                conversationsToClose = mapToClose.values();
                $continuation.label = 1;
                v2 = TimeoutKt.withTimeoutOrNull-KLykuaI((long)DurationKt.toDuration((int)5, (DurationUnit)DurationUnit.SECONDS), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(conversationsToClose, null){
                    int label;
                    final /* synthetic */ Collection<ConversationProxy> $conversationsToClose;
                    {
                        this.$conversationsToClose = $conversationsToClose;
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
                                Object object3 = CoroutineScopeKt.coroutineScope((Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this.$conversationsToClose, null){
                                    int label;
                                    private /* synthetic */ Object L$0;
                                    final /* synthetic */ Collection<ConversationProxy> $conversationsToClose;
                                    {
                                        this.$conversationsToClose = $conversationsToClose;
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
                                                ResultKt.throwOnFailure((Object)object);
                                                CoroutineScope $this$coroutineScope = (CoroutineScope)this.L$0;
                                                Iterable $this$map$iv = this.$conversationsToClose;
                                                boolean $i$f$map = false;
                                                Iterable iterable = $this$map$iv;
                                                Collection destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                                                boolean $i$f$mapTo = false;
                                                for (T item$iv$iv : $this$mapTo$iv$iv) {
                                                    void conversation;
                                                    ConversationProxy conversationProxy = (ConversationProxy)item$iv$iv;
                                                    Collection collection = destination$iv$iv;
                                                    boolean bl = false;
                                                    collection.add(BuildersKt.launch$default((CoroutineScope)$this$coroutineScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>((ConversationProxy)conversation, null){
                                                        int label;
                                                        private /* synthetic */ Object L$0;
                                                        final /* synthetic */ ConversationProxy $conversation;
                                                        {
                                                            this.$conversation = $conversation;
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
                                                                    CoroutineScope $this$launch = (CoroutineScope)this.L$0;
                                                                    this.L$0 = $this$launch;
                                                                    this.label = 1;
                                                                    Object object3 = this.$conversation.shutdown$aiplugin_v2_agent_sdk(true, (Continuation<? super Unit>)((Continuation)this));
                                                                    if (object3 != object2) return Unit.INSTANCE;
                                                                    return object2;
                                                                }
                                                                case 1: {
                                                                    Object object3;
                                                                    CoroutineScope $this$launch = (CoroutineScope)this.L$0;
                                                                    try {
                                                                        void $result;
                                                                        ResultKt.throwOnFailure((Object)$result);
                                                                        object3 = $result;
                                                                        return Unit.INSTANCE;
                                                                    }
                                                                    catch (Throwable e) {
                                                                        if (e instanceof CancellationException) {
                                                                            throw e;
                                                                        }
                                                                        boolean $i$f$thisLogger = false;
                                                                        Logger logger = Logger.getInstance(CoroutineScope.class);
                                                                        Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
                                                                        logger.error("Failed to close conversation " + this.$conversation.getId() + " during disposal", e);
                                                                    }
                                                                    return Unit.INSTANCE;
                                                                }
                                                            }
                                                            throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                                                        }

                                                        public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                                                            var var3_3 = new /* invalid duplicate definition of identical inner class */;
                                                            var3_3.L$0 = value;
                                                            return (Continuation)var3_3;
                                                        }

                                                        public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                                                            return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                                                        }
                                                    }), (int)3, null));
                                                }
                                                this.label = 1;
                                                Object object3 = AwaitKt.joinAll((Collection)((List)destination$iv$iv), (Continuation)((Continuation)this));
                                                if (object3 != object2) return Unit.INSTANCE;
                                                return object2;
                                            }
                                            case 1: {
                                                void $result;
                                                ResultKt.throwOnFailure((Object)$result);
                                                Object object3 = $result;
                                                return Unit.INSTANCE;
                                            }
                                        }
                                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                                    }

                                    public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                                        var var3_3 = new /* invalid duplicate definition of identical inner class */;
                                        var3_3.L$0 = value;
                                        return (Continuation)var3_3;
                                    }

                                    public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                                    }
                                }), (Continuation)((Continuation)this));
                                if (object3 != object2) return Unit.INSTANCE;
                                return object2;
                            }
                            case 1: {
                                void $result;
                                ResultKt.throwOnFailure((Object)$result);
                                Object object3 = $result;
                                return Unit.INSTANCE;
                            }
                        }
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }

                    public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }
                }), (Continuation)$continuation);
                if (v2 == var11_4) {
                    return var11_4;
                }
                ** GOTO lbl41
            }
            case 1: {
                ResultKt.throwOnFailure((Object)$result);
                v2 = $result;
lbl41:
                // 2 sources

                this.eventDispatcher.dispatch(ConversationManagerEvent.Closed.INSTANCE);
                $continuation.label = 2;
                v3 = this.eventDispatcher.shutdown((Continuation<Unit>)$continuation);
                if (v3 == var11_4) {
                    return var11_4;
                }
                ** GOTO lbl50
            }
            case 2: {
                ResultKt.throwOnFailure((Object)$result);
                v3 = $result;
lbl50:
                // 2 sources

                this.releaseStorageLock();
                this._conversationsState.setValue((Object)ConversationsState.Closed.INSTANCE);
                return Unit.INSTANCE;
            }
        }
        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
    }

    private final Object tryAcquireStorageLock(Continuation<? super Boolean> $completion) {
        return BuildersKt.withContext((CoroutineContext)((CoroutineContext)Dispatchers.getIO()), (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Boolean>, Object>(this, null){
            int label;
            private /* synthetic */ Object L$0;
            final /* synthetic */ ConversationManagerImpl this$0;
            {
                this.this$0 = $receiver;
                super(2, $completion);
            }

            public final Object invokeSuspend(Object object) {
                IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        boolean bl;
                        ResultKt.throwOnFailure((Object)object);
                        CoroutineScope $this$withContext = (CoroutineScope)this.L$0;
                        Path storageDir = ConversationManagerImplKt.getConversationStorage(ConversationManagerImpl.access$getProject$p(this.this$0), ConversationManagerImpl.access$getEnvironment$p(this.this$0).getConversationStoragePathProvider());
                        LinkOption[] linkOptionArray = new LinkOption[]{};
                        if (!Files.exists(storageDir, Arrays.copyOf(linkOptionArray, linkOptionArray.length))) {
                            FileAttribute[] fileAttributeArray = new FileAttribute[]{};
                            Intrinsics.checkNotNullExpressionValue((Object)Files.createDirectories(storageDir, Arrays.copyOf(fileAttributeArray, fileAttributeArray.length)), (String)"createDirectories(...)");
                        }
                        Path lockFile = storageDir.resolve(".lock");
                        try {
                            boolean bl2;
                            OpenOption[] openOptionArray = new OpenOption[]{StandardOpenOption.CREATE, StandardOpenOption.WRITE};
                            FileChannel channel = FileChannel.open(lockFile, openOptionArray);
                            FileLock lock = channel.tryLock();
                            if (lock != null) {
                                ConversationManagerImpl.access$setStorageLockChannel$p(this.this$0, channel);
                                ConversationManagerImpl.access$setStorageFileLock$p(this.this$0, lock);
                                bl2 = true;
                            } else {
                                channel.close();
                                bl2 = false;
                            }
                            bl = bl2;
                        }
                        catch (Exception e) {
                            boolean $i$f$thisLogger = false;
                            Logger logger = Logger.getInstance(CoroutineScope.class);
                            Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
                            logger.warn("Failed to acquire conversation storage lock", (Throwable)e);
                            bl = false;
                        }
                        return Boxing.boxBoolean((boolean)bl);
                    }
                }
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                var var3_3 = new /* invalid duplicate definition of identical inner class */;
                var3_3.L$0 = value;
                return (Continuation)var3_3;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Boolean> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), $completion);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private final void writeProjectProperties(Path conversationsDir) {
        Path propertiesFile = conversationsDir.resolve("project.properties");
        Properties properties = new Properties();
        String string = this.project.getBasePath();
        if (string == null) {
            string = "";
        }
        properties.setProperty("projectPath", string);
        properties.setProperty("lastOpened", String.valueOf(this.clock.now().toEpochMilliseconds()));
        try {
            Closeable closeable = Files.newOutputStream(propertiesFile, new OpenOption[0]);
            Throwable throwable = null;
            try {
                OutputStream output = (OutputStream)closeable;
                boolean bl = false;
                properties.store(output, "Project properties");
                output = Unit.INSTANCE;
            }
            catch (Throwable throwable2) {
                throwable = throwable2;
                throw throwable2;
            }
            finally {
                CloseableKt.closeFinally((Closeable)closeable, (Throwable)throwable);
            }
        }
        catch (Exception e) {
            ConversationManagerImpl $this$thisLogger$iv = this;
            boolean $i$f$thisLogger = false;
            Logger logger = Logger.getInstance(ConversationManagerImpl.class);
            Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
            logger.warn("Failed to write project.properties", (Throwable)e);
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private final void releaseStorageLock() {
        try {
            FileLock fileLock = this.storageFileLock;
            if (fileLock != null) {
                fileLock.release();
            }
            FileChannel fileChannel = this.storageLockChannel;
            if (fileChannel != null) {
                fileChannel.close();
            }
        }
        catch (Exception e) {
            ConversationManagerImpl $this$thisLogger$iv = this;
            boolean $i$f$thisLogger = false;
            Logger logger = Logger.getInstance(ConversationManagerImpl.class);
            Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
            logger.warn("Failed to release conversation storage lock", (Throwable)e);
        }
        finally {
            this.storageFileLock = null;
            this.storageLockChannel = null;
        }
    }

    private static final Unit eventDispatcher$lambda$0$0$0(ConversationManagerEvent $event, ConversationManagerListener $listener) {
        ConversationManagerEvent conversationManagerEvent = $event;
        if (conversationManagerEvent instanceof ConversationManagerEvent.Created) {
            $listener.onConversationCreated(((ConversationManagerEvent.Created)$event).getConversation());
        } else if (conversationManagerEvent instanceof ConversationManagerEvent.Deleted) {
            $listener.onConversationDeleted(((ConversationManagerEvent.Deleted)$event).getConversation());
        } else if (conversationManagerEvent instanceof ConversationManagerEvent.Loaded) {
            $listener.onConversationLoaded(((ConversationManagerEvent.Loaded)$event).getConversation());
        } else if (conversationManagerEvent instanceof ConversationManagerEvent.Evicted) {
            $listener.onConversationEvicted(((ConversationManagerEvent.Evicted)$event).getConversation());
        } else if (conversationManagerEvent instanceof ConversationManagerEvent.Hydrated) {
            $listener.onConversationHydrated(((ConversationManagerEvent.Hydrated)$event).getConversation());
        } else if (conversationManagerEvent instanceof ConversationManagerEvent.Closed) {
            $listener.onConversationsClosed();
        } else {
            throw new NoWhenBranchMatchedException();
        }
        return Unit.INSTANCE;
    }

    private static final Unit eventDispatcher$lambda$0(ConversationManagerImpl this$0, ConversationManagerEvent event) {
        Intrinsics.checkNotNullParameter((Object)event, (String)"event");
        Iterable $this$forEach$iv = this$0.listeners;
        boolean $i$f$forEach = false;
        for (Object element$iv : $this$forEach$iv) {
            ConversationManagerListener listener2 = (ConversationManagerListener)element$iv;
            boolean bl = false;
            ExceptionUtilsKt.catchAndLog(() -> ConversationManagerImpl.eventDispatcher$lambda$0$0$0(event, listener2));
        }
        return Unit.INSTANCE;
    }

    private static final Unit delete$lambda$1(ConversationManagerImpl this$0, Conversation $conversation) {
        Path persistenceDir = ConversationManagerImplKt.getConversationStorage(this$0.project, this$0.environment.getConversationStoragePathProvider()).resolve(((ConversationProxy)$conversation).getId());
        Intrinsics.checkNotNull((Object)persistenceDir);
        LinkOption[] linkOptionArray = new LinkOption[]{};
        if (Files.isDirectory(persistenceDir, Arrays.copyOf(linkOptionArray, linkOptionArray.length))) {
            PathsKt.deleteRecursively((Path)persistenceDir);
        }
        return Unit.INSTANCE;
    }

    public static final /* synthetic */ Project access$getProject$p(ConversationManagerImpl $this) {
        return $this.project;
    }

    public static final /* synthetic */ AgentEnvironment access$getEnvironment$p(ConversationManagerImpl $this) {
        return $this.environment;
    }

    public static final /* synthetic */ void access$writeProjectProperties(ConversationManagerImpl $this, Path conversationsDir) {
        $this.writeProjectProperties(conversationsDir);
    }

    public static final /* synthetic */ CoroutineScope access$getScope$p(ConversationManagerImpl $this) {
        return $this.scope;
    }

    public static final /* synthetic */ Clock access$getClock$p(ConversationManagerImpl $this) {
        return $this.clock;
    }

    public static final /* synthetic */ proxyListener.1 access$getProxyListener$p(ConversationManagerImpl $this) {
        return $this.proxyListener;
    }

    public static final /* synthetic */ CopyOnWriteArrayList access$getGlobalListeners$p(ConversationManagerImpl $this) {
        return $this.globalListeners;
    }

    public static final /* synthetic */ JsonArray access$encodeDirectory(ConversationManagerImpl $this, Path dir) {
        return $this.encodeDirectory(dir);
    }

    public static final /* synthetic */ void access$decodeDirectory(ConversationManagerImpl $this, Path dir, JsonArray fileArray) {
        $this.decodeDirectory(dir, fileArray);
    }

    public static final /* synthetic */ void access$dispatch(ConversationManagerImpl $this, ConversationManagerEvent event) {
        $this.dispatch(event);
    }

    public static final /* synthetic */ Object access$tryAcquireStorageLock(ConversationManagerImpl $this, Continuation $completion) {
        return $this.tryAcquireStorageLock((Continuation<? super Boolean>)$completion);
    }

    public static final /* synthetic */ void access$setStorageLockChannel$p(ConversationManagerImpl $this, FileChannel fileChannel) {
        $this.storageLockChannel = fileChannel;
    }

    public static final /* synthetic */ void access$setStorageFileLock$p(ConversationManagerImpl $this, FileLock fileLock) {
        $this.storageFileLock = fileLock;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\f\n\u0002\u0018\u0002\n\u0002\u0010\u0010\n\u0002\b\b\b\u0082\u0081\u0002\u0018\u00002\b\u0012\u0004\u0012\u00020\u00000\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003j\u0002\b\u0004j\u0002\b\u0005j\u0002\b\u0006j\u0002\b\u0007j\u0002\b\b\u00a8\u0006\t"}, d2={"Lcom/google/studiobot/agentsdk/conversations/ConversationManagerImpl$InternalStatus;", "", "<init>", "(Ljava/lang/String;I)V", "Created", "Loading", "Loaded", "Locked", "Closed", "aiplugin.v2.agent-sdk"})
    private static final class InternalStatus
    extends Enum<InternalStatus> {
        public static final /* enum */ InternalStatus Created = new InternalStatus();
        public static final /* enum */ InternalStatus Loading = new InternalStatus();
        public static final /* enum */ InternalStatus Loaded = new InternalStatus();
        public static final /* enum */ InternalStatus Locked = new InternalStatus();
        public static final /* enum */ InternalStatus Closed = new InternalStatus();
        private static final /* synthetic */ InternalStatus[] $VALUES;
        private static final /* synthetic */ EnumEntries $ENTRIES;

        public static InternalStatus[] values() {
            return (InternalStatus[])$VALUES.clone();
        }

        public static InternalStatus valueOf(String value) {
            return Enum.valueOf(InternalStatus.class, value);
        }

        @NotNull
        public static EnumEntries<InternalStatus> getEntries() {
            return $ENTRIES;
        }

        static {
            $VALUES = internalStatusArray = new InternalStatus[]{InternalStatus.Created, InternalStatus.Loading, InternalStatus.Loaded, InternalStatus.Locked, InternalStatus.Closed};
            $ENTRIES = EnumEntriesKt.enumEntries((Enum[])$VALUES);
        }
    }
}


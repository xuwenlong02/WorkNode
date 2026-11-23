/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.aiplugin.lucene.queryparser.classic.QueryParser
 *  com.google.aiplugin.lucene.search.BooleanClause$Occur
 *  com.google.aiplugin.lucene.search.BooleanQuery
 *  com.google.aiplugin.lucene.search.BooleanQuery$Builder
 *  com.google.aiplugin.lucene.search.Query
 *  com.intellij.openapi.application.CoroutinesKt
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.progress.Cancellation
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.roots.GeneratedSourcesFilter
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.util.concurrency.annotations.RequiresBackgroundThread
 *  kotlin.Lazy
 *  kotlin.LazyKt
 *  kotlin.LazyThreadSafetyMode
 *  kotlin.Metadata
 *  kotlin.Pair
 *  kotlin.ResultKt
 *  kotlin.TuplesKt
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.MapsKt
 *  kotlin.comparisons.ComparisonsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.coroutines.jvm.internal.Boxing
 *  kotlin.coroutines.jvm.internal.ContinuationImpl
 *  kotlin.jvm.JvmField
 *  kotlin.jvm.JvmStatic
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.Ref$ObjectRef
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.ranges.RangesKt
 *  kotlin.text.StringsKt
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.CoroutineScopeKt
 *  kotlinx.coroutines.channels.Channel
 *  kotlinx.coroutines.channels.ChannelIterator
 *  kotlinx.coroutines.channels.ChannelKt
 *  kotlinx.coroutines.channels.SendChannel
 *  kotlinx.coroutines.channels.SendChannel$DefaultImpls
 *  kotlinx.coroutines.flow.FlowKt
 *  kotlinx.coroutines.flow.MutableStateFlow
 *  kotlinx.coroutines.flow.StateFlow
 *  kotlinx.coroutines.flow.StateFlowKt
 *  kotlinx.serialization.KSerializer
 *  kotlinx.serialization.Serializable
 *  kotlinx.serialization.SerializationStrategy
 *  kotlinx.serialization.descriptors.SerialDescriptor
 *  kotlinx.serialization.encoding.CompositeEncoder
 *  kotlinx.serialization.internal.ArrayListSerializer
 *  kotlinx.serialization.internal.PluginExceptionsKt
 *  kotlinx.serialization.internal.SerializationConstructorMarker
 *  kotlinx.serialization.internal.StringSerializer
 *  org.jetbrains.annotations.Nls
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.rag.bm25;

import com.google.aiplugin.agents.BasicToolIcon;
import com.google.aiplugin.agents.PathUtilsKt;
import com.google.aiplugin.agents.Response;
import com.google.aiplugin.agents.SessionStorage;
import com.google.aiplugin.agents.Tool;
import com.google.aiplugin.agents.ToolCallMetadata;
import com.google.aiplugin.agents.ToolHandler;
import com.google.aiplugin.agents.tools.ToolArgument;
import com.google.aiplugin.agents.tools.ToolContext;
import com.google.aiplugin.agents.tools.ToolDescription;
import com.google.aiplugin.agents.tools.ToolResult;
import com.google.aiplugin.agents.tools.search.SearchCodebaseToolHandler;
import com.google.aiplugin.agents.tools.search.SearchResult;
import com.google.aiplugin.agents.tools.search.SearchUtilsKt;
import com.google.aiplugin.lucene.queryparser.classic.QueryParser;
import com.google.aiplugin.lucene.search.BooleanClause;
import com.google.aiplugin.lucene.search.BooleanQuery;
import com.google.aiplugin.lucene.search.Query;
import com.google.aiplugin.rag.RagIndexerBundle;
import com.google.aiplugin.rag.bm25.Bm25Indexer;
import com.google.aiplugin.rag.bm25.Bm25SearchTool;
import com.google.aiplugin.rag.bm25.Bm25SearchToolV1;
import com.google.aiplugin.rag.bm25.Bm25SearchToolV1$Args$;
import com.google.aiplugin.rag.bm25.Bm25ToolResult;
import com.google.aiplugin.rag.internal.MatchingFile;
import com.google.aiplugin.rag.internal.RagIndexer;
import com.google.aiplugin.rag.internal.RagIndexerUtilsKt;
import com.google.aiplugin.rag.internal.RagSearchToolResult;
import com.google.aiplugin.rag.processing.Bm25SearchResult;
import com.google.aiplugin.rag.processing.RagReranker;
import com.intellij.openapi.application.CoroutinesKt;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.progress.Cancellation;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.roots.GeneratedSourcesFilter;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.util.concurrency.annotations.RequiresBackgroundThread;
import java.lang.invoke.CallSite;
import java.lang.invoke.LambdaMetafactory;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import kotlin.Lazy;
import kotlin.LazyKt;
import kotlin.LazyThreadSafetyMode;
import kotlin.Metadata;
import kotlin.Pair;
import kotlin.ResultKt;
import kotlin.TuplesKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.collections.MapsKt;
import kotlin.comparisons.ComparisonsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.coroutines.jvm.internal.Boxing;
import kotlin.coroutines.jvm.internal.ContinuationImpl;
import kotlin.jvm.JvmField;
import kotlin.jvm.JvmStatic;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.Ref;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.ranges.RangesKt;
import kotlin.text.StringsKt;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.CoroutineScopeKt;
import kotlinx.coroutines.channels.Channel;
import kotlinx.coroutines.channels.ChannelIterator;
import kotlinx.coroutines.channels.ChannelKt;
import kotlinx.coroutines.channels.SendChannel;
import kotlinx.coroutines.flow.FlowKt;
import kotlinx.coroutines.flow.MutableStateFlow;
import kotlinx.coroutines.flow.StateFlow;
import kotlinx.coroutines.flow.StateFlowKt;
import kotlinx.serialization.KSerializer;
import kotlinx.serialization.Serializable;
import kotlinx.serialization.SerializationStrategy;
import kotlinx.serialization.descriptors.SerialDescriptor;
import kotlinx.serialization.encoding.CompositeEncoder;
import kotlinx.serialization.internal.ArrayListSerializer;
import kotlinx.serialization.internal.PluginExceptionsKt;
import kotlinx.serialization.internal.SerializationConstructorMarker;
import kotlinx.serialization.internal.StringSerializer;
import org.jetbrains.annotations.Nls;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@ToolDescription(summary="Searches an index of the user's code base", description="The index is created by Lucene, and contains a field for the file name and one for its contents.", instructions="This tool uses BM25 based on Apache Lucene, so it is powerful for fuzzy search when you\ndo not know the exact symbols or matching strings to search. Use this tool when answering the\nuser's query requires first searching through the codebase in natural language. When using this\ntool, if there are not enough relevant results, consider widening the search terms and search again.\n\nIf the search results exceed the response limit, the tool dumps all overflowed results into a plain text file, and specifies the file's absolute path in the response. Since each line in this plain text file represents exactly one search result, you can read the file in specific line ranges to implement pagination.\n\n\nThe plain text file output format:\n<file_path>: <matching_text>\nExample:\n/path/to/src/MainActivity.kt: class MainActivity : AppCompatActivity() {}", examples={})
@ToolResult(description="A formatted plain text string with search results grouped by semantic root (Project source, Gradle, Android SDK) where each entry includes the file path and search result previews for that file.")
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000L\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\b\n\u0002\b\u0004\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0005\b\u0017\u0018\u0000 \"2\b\u0012\u0004\u0012\u00020\u00020\u0001:\u0003 !\"B\u001b\u0012\b\b\u0002\u0010\u0003\u001a\u00020\u0004\u0012\b\b\u0002\u0010\u0005\u001a\u00020\u0004\u00a2\u0006\u0004\b\u0006\u0010\u0007J\u0010\u0010\u0010\u001a\u00020\t2\u0006\u0010\u0011\u001a\u00020\u0002H\u0017J\u0010\u0010\u0012\u001a\u00020\t2\u0006\u0010\u0011\u001a\u00020\u0002H\u0017J\u0018\u0010\u0013\u001a\u00020\u00142\u0006\u0010\u0015\u001a\u00020\u00162\u0006\u0010\u0011\u001a\u00020\u0002H\u0016J0\u0010\u0017\u001a\u0004\u0018\u00010\u00182\u0006\u0010\u0019\u001a\u00020\u001a2\u0006\u0010\u0011\u001a\u00020\u00022\u0006\u0010\u001b\u001a\u00020\u001c2\u0006\u0010\u001d\u001a\u00020\u001eH\u0097@\u00a2\u0006\u0002\u0010\u001fR\u000e\u0010\u0003\u001a\u00020\u0004X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0005\u001a\u00020\u0004X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\b\u001a\u00020\tX\u0096D\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\u000bR\u0014\u0010\f\u001a\u00020\rX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000e\u0010\u000f\u00a8\u0006#"}, d2={"Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1;", "Lcom/google/aiplugin/agents/Tool;", "Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Args;", "maxResults", "", "maxResultsInResponse", "<init>", "(II)V", "name", "", "getName", "()Ljava/lang/String;", "icon", "Lcom/google/aiplugin/agents/BasicToolIcon;", "getIcon", "()Lcom/google/aiplugin/agents/BasicToolIcon;", "getRunningDisplayText", "args", "getCompletedDisplayText", "createHandler", "Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Handler;", "context", "Lcom/google/aiplugin/agents/tools/ToolContext;", "restoreHandler", "Lcom/google/aiplugin/agents/ToolHandler;", "project", "Lcom/intellij/openapi/project/Project;", "response", "Lcom/google/aiplugin/agents/Response;", "metadata", "Lcom/google/aiplugin/agents/ToolCallMetadata;", "(Lcom/intellij/openapi/project/Project;Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Args;Lcom/google/aiplugin/agents/Response;Lcom/google/aiplugin/agents/ToolCallMetadata;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "Args", "Handler", "Companion", "aiplugin.rag.indexer"})
public class Bm25SearchToolV1
implements Tool<Args> {
    @NotNull
    public static final Companion Companion = new Companion(null);
    private final int maxResults;
    private final int maxResultsInResponse;
    @NotNull
    private final String name;
    @NotNull
    private final BasicToolIcon icon;

    public Bm25SearchToolV1(int maxResults, int maxResultsInResponse) {
        this.maxResults = maxResults;
        this.maxResultsInResponse = maxResultsInResponse;
        this.name = "code_search";
        this.icon = BasicToolIcon.SEARCH;
    }

    public /* synthetic */ Bm25SearchToolV1(int n, int n2, int n3, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n3 & 1) != 0) {
            n = 1600;
        }
        if ((n3 & 2) != 0) {
            n2 = 160;
        }
        this(n, n2);
    }

    @Override
    @NotNull
    public String getName() {
        return this.name;
    }

    @Override
    @NotNull
    public BasicToolIcon getIcon() {
        return this.icon;
    }

    @Override
    @Nls
    @NotNull
    public String getRunningDisplayText(@NotNull Args args) {
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        return RagIndexerBundle.message("sml.studiobot.indexer.tool.bm25Search.running", new Object[0]);
    }

    @Override
    @Nls
    @NotNull
    public String getCompletedDisplayText(@NotNull Args args) {
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        return RagIndexerBundle.message("sml.studiobot.indexer.tool.bm25Search.completed", new Object[0]);
    }

    @NotNull
    public Handler createHandler(@NotNull ToolContext context2, @NotNull Args args) {
        Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
        Intrinsics.checkNotNullParameter((Object)args, (String)"args");
        return new Handler(context2, args, this.maxResults, this.maxResultsInResponse);
    }

    @Override
    @RequiresBackgroundThread
    @Nullable
    public Object restoreHandler(@NotNull Project project2, @NotNull Args args, @NotNull Response response2, @NotNull ToolCallMetadata metadata, @NotNull Continuation<? super ToolHandler> $completion) {
        return Bm25SearchToolV1.restoreHandler$suspendImpl(this, project2, args, response2, metadata, $completion);
    }

    @RequiresBackgroundThread
    static /* synthetic */ Object restoreHandler$suspendImpl(Bm25SearchToolV1 $this, Project project2, Args args, Response response2, ToolCallMetadata metadata, Continuation<? super ToolHandler> $completion) {
        return null;
    }

    public Bm25SearchToolV1() {
        this(0, 0, 3, null);
    }

    @Serializable
    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000B\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010 \n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0010\b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0010\u000b\n\u0002\b\u0004\n\u0002\u0010\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\b\u0087\b\u0018\u0000 \u001e2\u00020\u0001:\u0002\u001d\u001eB\u0017\u0012\u000e\b\u0001\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003\u00a2\u0006\u0004\b\u0005\u0010\u0006B+\b\u0010\u0012\u0006\u0010\u0007\u001a\u00020\b\u0012\u000e\u0010\u0002\u001a\n\u0012\u0004\u0012\u00020\u0004\u0018\u00010\u0003\u0012\b\u0010\t\u001a\u0004\u0018\u00010\n\u00a2\u0006\u0004\b\u0005\u0010\u000bJ\u000f\u0010\u000e\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003H\u00c6\u0003J\u0019\u0010\u000f\u001a\u00020\u00002\u000e\b\u0003\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003H\u00c6\u0001J\u0014\u0010\u0010\u001a\u00020\u00112\b\u0010\u0012\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u0013\u001a\u00020\bH\u00d6\u0081\u0004J\n\u0010\u0014\u001a\u00020\u0004H\u00d6\u0081\u0004J%\u0010\u0015\u001a\u00020\u00162\u0006\u0010\u0017\u001a\u00020\u00002\u0006\u0010\u0018\u001a\u00020\u00192\u0006\u0010\u001a\u001a\u00020\u001bH\u0001\u00a2\u0006\u0002\b\u001cR\u0017\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\f\u0010\r\u00a8\u0006\u001f"}, d2={"Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Args;", "", "terms", "", "", "<init>", "(Ljava/util/List;)V", "seen0", "", "serializationConstructorMarker", "Lkotlinx/serialization/internal/SerializationConstructorMarker;", "(ILjava/util/List;Lkotlinx/serialization/internal/SerializationConstructorMarker;)V", "getTerms", "()Ljava/util/List;", "component1", "copy", "equals", "", "other", "hashCode", "toString", "write$Self", "", "self", "output", "Lkotlinx/serialization/encoding/CompositeEncoder;", "serialDesc", "Lkotlinx/serialization/descriptors/SerialDescriptor;", "write$Self$aiplugin_rag_indexer", "$serializer", "Companion", "aiplugin.rag.indexer"})
    public static final class Args {
        @NotNull
        public static final Companion Companion = new Companion(null);
        @NotNull
        private final List<String> terms;
        @JvmField
        @NotNull
        private static final Lazy<KSerializer<Object>>[] $childSerializers;

        public Args(@ToolArgument(description="List of string terms that should be present in the file content.") @NotNull List<String> terms) {
            Intrinsics.checkNotNullParameter(terms, (String)"terms");
            this.terms = terms;
        }

        @NotNull
        public final List<String> getTerms() {
            return this.terms;
        }

        @NotNull
        public final List<String> component1() {
            return this.terms;
        }

        @NotNull
        public final Args copy(@ToolArgument(description="List of string terms that should be present in the file content.") @NotNull List<String> terms) {
            Intrinsics.checkNotNullParameter(terms, (String)"terms");
            return new Args(terms);
        }

        public static /* synthetic */ Args copy$default(Args args, List list, int n, Object object) {
            if ((n & 1) != 0) {
                list = args.terms;
            }
            return args.copy(list);
        }

        @NotNull
        public String toString() {
            return "Args(terms=" + this.terms + ")";
        }

        public int hashCode() {
            return ((Object)this.terms).hashCode();
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof Args)) {
                return false;
            }
            Args args = (Args)other;
            return Intrinsics.areEqual(this.terms, args.terms);
        }

        @JvmStatic
        public static final /* synthetic */ void write$Self$aiplugin_rag_indexer(Args self, CompositeEncoder output, SerialDescriptor serialDesc) {
            Lazy<KSerializer<Object>>[] lazyArray = $childSerializers;
            output.encodeSerializableElement(serialDesc, 0, (SerializationStrategy)lazyArray[0].getValue(), self.terms);
        }

        public /* synthetic */ Args(int seen0, List terms, SerializationConstructorMarker serializationConstructorMarker) {
            if (1 != (1 & seen0)) {
                PluginExceptionsKt.throwMissingFieldException((int)seen0, (int)1, (SerialDescriptor)Args$$serializer.INSTANCE.getDescriptor());
            }
            this.terms = terms;
        }

        public static final /* synthetic */ Lazy[] access$get$childSerializers$cp() {
            return $childSerializers;
        }

        static {
            Lazy[] lazyArray = new Lazy[]{LazyKt.lazy((LazyThreadSafetyMode)LazyThreadSafetyMode.PUBLICATION, () -> (KSerializer)new ArrayListSerializer((KSerializer)StringSerializer.INSTANCE))};
            $childSerializers = lazyArray;
        }

        @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\f\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a8\u0006\u0007"}, d2={"Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Args$Companion;", "", "<init>", "()V", "serializer", "Lkotlinx/serialization/KSerializer;", "Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Args;", "aiplugin.rag.indexer"})
        public static final class Companion {
            private Companion() {
            }

            @NotNull
            public final KSerializer<Args> serializer() {
                return (KSerializer)Args$$serializer.INSTANCE;
            }

            public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
                this();
            }
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000V\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0010\u000e\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010$\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\t\n\u0000\n\u0002\u0010\b\n\u0002\b\u0002\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u001a\u0010\u0004\u001a\u00020\u0005*\u00020\u00062\f\u0010\u0007\u001a\b\u0012\u0004\u0012\u00020\t0\bH\u0002JH\u0010\n\u001a\u00020\u000b2\u0006\u0010\f\u001a\u00020\r2\f\u0010\u000e\u001a\b\u0012\u0004\u0012\u00020\u000f0\b2\u0012\u0010\u0010\u001a\u000e\u0012\u0004\u0012\u00020\t\u0012\u0004\u0012\u00020\u00120\u00112\u0006\u0010\u0013\u001a\u00020\u00142\u0006\u0010\u0015\u001a\u00020\u0016H\u0082@\u00a2\u0006\u0002\u0010\u0017J\u0010\u0010\u0018\u001a\u00020\u00192\u0006\u0010\u001a\u001a\u00020\u001bH\u0002\u00a8\u0006\u001c"}, d2={"Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Companion;", "", "<init>", "()V", "buildSearchQuery", "Lcom/google/aiplugin/lucene/search/Query;", "Lcom/google/aiplugin/rag/bm25/Bm25Indexer;", "terms", "", "", "reportMetrics", "", "project", "Lcom/intellij/openapi/project/Project;", "results", "Lcom/google/aiplugin/rag/internal/MatchingFile;", "pathToFileMap", "", "Lcom/google/aiplugin/rag/processing/Bm25SearchResult;", "millis", "", "totalIndexedDocs", "", "(Lcom/intellij/openapi/project/Project;Ljava/util/List;Ljava/util/Map;JILkotlin/coroutines/Continuation;)Ljava/lang/Object;", "isResourceFile", "", "vFile", "Lcom/intellij/openapi/vfs/VirtualFile;", "aiplugin.rag.indexer"})
    public static final class Companion {
        private Companion() {
        }

        private final Query buildSearchQuery(Bm25Indexer $this$buildSearchQuery, List<String> terms) {
            BooleanQuery.Builder booleanQuery = new BooleanQuery.Builder();
            String query = CollectionsKt.joinToString$default((Iterable)terms, (CharSequence)" OR ", null, null, (int)0, null, Companion::buildSearchQuery$lambda$0, (int)30, null);
            Query filePathQuery = new QueryParser("vfile.path", $this$buildSearchQuery.getAnalyzer()).parse(query);
            booleanQuery.add(filePathQuery, BooleanClause.Occur.SHOULD);
            Query contentQuery = new QueryParser("vfile.contents", $this$buildSearchQuery.getAnalyzer()).parse(query);
            booleanQuery.add(contentQuery, BooleanClause.Occur.SHOULD);
            BooleanQuery booleanQuery2 = booleanQuery.build();
            Intrinsics.checkNotNullExpressionValue((Object)booleanQuery2, (String)"build(...)");
            return (Query)booleanQuery2;
        }

        /*
         * Unable to fully structure code
         */
        private final Object reportMetrics(Project var1_1, List<MatchingFile> var2_2, Map<String, Bm25SearchResult> var3_3, long var4_4, int var6_5, Continuation<? super Unit> $completion) {
            if (!($completion instanceof reportMetrics.1)) ** GOTO lbl-1000
            var12_7 = $completion;
            if ((var12_7.label & -2147483648) != 0) {
                var12_7.label -= -2147483648;
            } else lbl-1000:
            // 2 sources

            {
                $continuation = new ContinuationImpl(this, $completion){
                    Object L$0;
                    long J$0;
                    int I$0;
                    /* synthetic */ Object result;
                    final /* synthetic */ Companion this$0;
                    int label;
                    {
                        this.this$0 = this$0;
                        super($completion);
                    }

                    @Nullable
                    public final Object invokeSuspend(@NotNull Object $result) {
                        this.result = $result;
                        this.label |= Integer.MIN_VALUE;
                        return com.google.aiplugin.rag.bm25.Bm25SearchToolV1$Companion.access$reportMetrics(this.this$0, null, null, null, 0L, 0, (Continuation)this);
                    }
                };
            }
            $result = $continuation.result;
            var13_9 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
            switch ($continuation.label) {
                case 0: {
                    ResultKt.throwOnFailure((Object)$result);
                    $continuation.L$0 = results;
                    $continuation.J$0 = millis;
                    $continuation.I$0 = totalIndexedDocs;
                    $continuation.label = 1;
                    v0 = CoroutinesKt.readAction((Function0)(Function0)LambdaMetafactory.metafactory(null, null, null, ()Ljava/lang/Object;, reportMetrics$lambda$0(java.util.List java.util.Map com.intellij.openapi.project.Project ), ()Lkotlin/Pair;)((List)results, (Map)pathToFileMap, (Project)project), (Continuation)$continuation);
                    if (v0 == var13_9) {
                        return var13_9;
                    }
                    ** GOTO lbl26
                }
                case 1: {
                    totalIndexedDocs = $continuation.I$0;
                    millis = $continuation.J$0;
                    results = (List)$continuation.L$0;
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
lbl26:
                    // 2 sources

                    var8_10 = (Pair)v0;
                    resourceCount = ((Number)var8_10.component1()).intValue();
                    generatedFiles = ((Number)var8_10.component2()).intValue();
                    RagIndexerUtilsKt.reportRagToolMetrics(results.size(), resourceCount, generatedFiles, millis, totalIndexedDocs);
                    return Unit.INSTANCE;
                }
            }
            throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
        }

        private final boolean isResourceFile(VirtualFile vFile) {
            String string = vFile.getPath();
            Intrinsics.checkNotNullExpressionValue((Object)string, (String)"getPath(...)");
            String path2 = string;
            return StringsKt.contains$default((CharSequence)path2, (CharSequence)"/res/", (boolean)false, (int)2, null) || StringsKt.contains$default((CharSequence)path2, (CharSequence)"/resources/", (boolean)false, (int)2, null) || StringsKt.contains$default((CharSequence)path2, (CharSequence)"/assets/", (boolean)false, (int)2, null);
        }

        private static final CharSequence buildSearchQuery$lambda$0(String it) {
            Intrinsics.checkNotNullParameter((Object)it, (String)"it");
            String string = QueryParser.escape((String)it);
            Intrinsics.checkNotNullExpressionValue((Object)string, (String)"escape(...)");
            return string;
        }

        private static final Pair reportMetrics$lambda$0(List $results, Map $pathToFileMap, Project $project) {
            int resources = 0;
            int generated = 0;
            for (MatchingFile matchingFile : $results) {
                Bm25SearchResult bm25SearchResult = (Bm25SearchResult)$pathToFileMap.get(matchingFile.getPath());
                if (bm25SearchResult == null || (bm25SearchResult = bm25SearchResult.getVirtualFile()) == null) continue;
                Bm25SearchResult vFile = bm25SearchResult;
                if (GeneratedSourcesFilter.Companion.isGeneratedSourceByAnyFilter((VirtualFile)vFile, $project)) {
                    ++generated;
                    continue;
                }
                if (!Companion.isResourceFile((VirtualFile)vFile)) continue;
                ++resources;
            }
            return TuplesKt.to((Object)resources, (Object)generated);
        }

        public static final /* synthetic */ Object access$reportMetrics(Companion $this, Project project2, List results, Map pathToFileMap, long millis, int totalIndexedDocs, Continuation $completion) {
            return $this.reportMetrics(project2, results, pathToFileMap, millis, totalIndexedDocs, (Continuation<? super Unit>)$completion);
        }

        public static final /* synthetic */ Query access$buildSearchQuery(Companion $this, Bm25Indexer $receiver, List terms) {
            return $this.buildSearchQuery($receiver, terms);
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0080\u0001\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\b\n\u0002\b\u000b\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0010\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010$\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\b\u0004\u0018\u00002\u00020\u0001B'\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u0012\u0006\u0010\b\u001a\u00020\u0007\u00a2\u0006\u0004\b\t\u0010\nJ\u000e\u0010%\u001a\u00020&H\u0096@\u00a2\u0006\u0002\u0010'J(\u0010(\u001a\u0014\u0012\u0004\u0012\u00020*\u0012\n\u0012\b\u0012\u0004\u0012\u00020+0\u00150)2\u0006\u0010,\u001a\u00020-H\u0082@\u00a2\u0006\u0002\u0010.JD\u0010/\u001a\u001a\u0012\u0010\u0012\u000e\u0012\u0004\u0012\u00020\u0016\u0012\u0004\u0012\u00020+00\u0012\u0004\u0012\u0002010)2\u0006\u0010,\u001a\u00020-2\u0006\u00102\u001a\u00020*2\f\u00103\u001a\b\u0012\u0004\u0012\u00020+0\u0015H\u0082@\u00a2\u0006\u0002\u00104J0\u00105\u001a\u00020\"2\f\u00106\u001a\b\u0012\u0004\u0012\u0002070\u00152\u0012\u00108\u001a\u000e\u0012\u0004\u0012\u00020\u0016\u0012\u0004\u0012\u00020+00H\u0082@\u00a2\u0006\u0002\u00109J\u001c\u0010:\u001a\u00020&*\u0002012\u0006\u0010\u0002\u001a\u00020\u00032\u0006\u0010\b\u001a\u00020\u0007H\u0002R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000b\u0010\fR\u0011\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\r\u0010\u000eR\u0011\u0010\u0006\u001a\u00020\u0007\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000f\u0010\u0010R\u0011\u0010\b\u001a\u00020\u0007\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0011\u0010\u0010R\u000e\u0010\u0012\u001a\u00020\u0013X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u0010\u0014\u001a\b\u0012\u0004\u0012\u00020\u00160\u0015X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0017\u0010\u0018R\u001a\u0010\u0019\u001a\u000e\u0012\n\u0012\b\u0012\u0004\u0012\u00020\u001b0\u00150\u001aX\u0082\u0004\u00a2\u0006\u0002\n\u0000R \u0010\u001c\u001a\u000e\u0012\n\u0012\b\u0012\u0004\u0012\u00020\u001b0\u00150\u001dX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u001e\u0010\u001fR \u0010 \u001a\u000e\u0012\u0004\u0012\u00020\u001b\u0012\u0004\u0012\u00020\"0!X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b#\u0010$\u00a8\u0006;"}, d2={"Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Handler;", "Lcom/google/aiplugin/agents/tools/search/SearchCodebaseToolHandler;", "context", "Lcom/google/aiplugin/agents/tools/ToolContext;", "args", "Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Args;", "maxResults", "", "maxResultsInResponse", "<init>", "(Lcom/google/aiplugin/agents/tools/ToolContext;Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Args;II)V", "getContext", "()Lcom/google/aiplugin/agents/tools/ToolContext;", "getArgs", "()Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Args;", "getMaxResults", "()I", "getMaxResultsInResponse", "logger", "Lcom/intellij/openapi/diagnostic/Logger;", "terms", "", "", "getTerms", "()Ljava/util/List;", "_searchResults", "Lkotlinx/coroutines/flow/MutableStateFlow;", "Lcom/google/aiplugin/agents/tools/search/SearchResult;", "searchResults", "Lkotlinx/coroutines/flow/StateFlow;", "getSearchResults", "()Lkotlinx/coroutines/flow/StateFlow;", "onResultClick", "Lkotlin/Function1;", "", "getOnResultClick", "()Lkotlin/jvm/functions/Function1;", "handle", "Lcom/google/aiplugin/agents/Response;", "(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "searchAndRerank", "Lkotlin/Pair;", "Lcom/google/aiplugin/lucene/search/Query;", "Lcom/google/aiplugin/rag/processing/Bm25SearchResult;", "indexer", "Lcom/google/aiplugin/rag/bm25/Bm25Indexer;", "(Lcom/google/aiplugin/rag/bm25/Bm25Indexer;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "processSearchResults", "", "Lcom/google/aiplugin/rag/internal/RagSearchToolResult;", "query", "results", "(Lcom/google/aiplugin/rag/bm25/Bm25Indexer;Lcom/google/aiplugin/lucene/search/Query;Ljava/util/List;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "updateSearchResults", "matchingFiles", "Lcom/google/aiplugin/rag/internal/MatchingFile;", "pathToFileMap", "(Ljava/util/List;Ljava/util/Map;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "toResponse", "aiplugin.rag.indexer"})
    @SourceDebugExtension(value={"SMAP\nBm25SearchToolV1.kt\nKotlin\n*S Kotlin\n*F\n+ 1 Bm25SearchToolV1.kt\ncom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Handler\n+ 2 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n+ 3 Timing.kt\nkotlin/system/TimingKt\n+ 4 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 5 Maps.kt\nkotlin/collections/MapsKt__MapsKt\n*L\n1#1,325:1\n23#2:326\n29#3,3:327\n1512#4:330\n1538#4,3:331\n1541#4,3:341\n1266#4,2:346\n1586#4:348\n1661#4,3:349\n1269#4:352\n1586#4:353\n1661#4,3:354\n1586#4:357\n1661#4,3:358\n410#5,7:334\n493#5:344\n442#5:345\n*S KotlinDebug\n*F\n+ 1 Bm25SearchToolV1.kt\ncom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Handler\n*L\n106#1:326\n124#1:327,3\n235#1:330\n235#1:331,3\n235#1:341,3\n236#1:346,2\n237#1:348\n237#1:349,3\n236#1:352\n247#1:353\n247#1:354,3\n212#1:357\n212#1:358,3\n235#1:334,7\n236#1:344\n236#1:345\n*E\n"})
    public static final class Handler
    implements SearchCodebaseToolHandler {
        @NotNull
        private final ToolContext context;
        @NotNull
        private final Args args;
        private final int maxResults;
        private final int maxResultsInResponse;
        @NotNull
        private final Logger logger;
        @NotNull
        private final List<String> terms;
        @NotNull
        private final MutableStateFlow<List<SearchResult>> _searchResults;
        @NotNull
        private final StateFlow<List<SearchResult>> searchResults;
        @NotNull
        private final Function1<SearchResult, Unit> onResultClick;

        public Handler(@NotNull ToolContext context2, @NotNull Args args, int maxResults, int maxResultsInResponse) {
            Intrinsics.checkNotNullParameter((Object)context2, (String)"context");
            Intrinsics.checkNotNullParameter((Object)args, (String)"args");
            this.context = context2;
            this.args = args;
            this.maxResults = maxResults;
            this.maxResultsInResponse = maxResultsInResponse;
            Handler $this$thisLogger$iv = this;
            boolean $i$f$thisLogger = false;
            Logger logger = Logger.getInstance(Handler.class);
            Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
            this.logger = logger;
            this.terms = this.args.getTerms();
            this._searchResults = StateFlowKt.MutableStateFlow((Object)CollectionsKt.emptyList());
            this.searchResults = FlowKt.asStateFlow(this._searchResults);
            this.onResultClick = arg_0 -> Handler.onResultClick$lambda$0(this, arg_0);
        }

        @NotNull
        public final ToolContext getContext() {
            return this.context;
        }

        @NotNull
        public final Args getArgs() {
            return this.args;
        }

        public final int getMaxResults() {
            return this.maxResults;
        }

        public final int getMaxResultsInResponse() {
            return this.maxResultsInResponse;
        }

        @Override
        @NotNull
        public List<String> getTerms() {
            return this.terms;
        }

        @Override
        @NotNull
        public StateFlow<List<SearchResult>> getSearchResults() {
            return this.searchResults;
        }

        @Override
        @NotNull
        public Function1<SearchResult, Unit> getOnResultClick() {
            return this.onResultClick;
        }

        /*
         * Unable to fully structure code
         */
        @Override
        @Nullable
        public Object handle(@NotNull Continuation<? super Response> $completion) {
            if (!($completion instanceof handle.1)) ** GOTO lbl-1000
            var18_2 = $completion;
            if ((var18_2.label & -2147483648) != 0) {
                var18_2.label -= -2147483648;
            } else lbl-1000:
            // 2 sources

            {
                $continuation = new ContinuationImpl(this, $completion){
                    Object L$0;
                    Object L$1;
                    Object L$2;
                    long J$0;
                    /* synthetic */ Object result;
                    final /* synthetic */ Handler this$0;
                    int label;
                    {
                        this.this$0 = this$0;
                        super($completion);
                    }

                    @Nullable
                    public final Object invokeSuspend(@NotNull Object $result) {
                        this.result = $result;
                        this.label |= Integer.MIN_VALUE;
                        return this.this$0.handle((Continuation<? super Response>)((Continuation)this));
                    }
                };
            }
            $result = $continuation.result;
            var19_4 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
            switch ($continuation.label) {
                case 0: {
                    ResultKt.throwOnFailure((Object)$result);
                    indexer = RagIndexer.Companion.getInstance();
                    if (!(indexer instanceof Bm25Indexer)) {
                        this.logger.warn("Bm25 Indexer is not active");
                        RagIndexerUtilsKt.reportRagToolError$default("Bm25 Indexer is not active in code_search", null, 2, null);
                        return Response.Companion.error("code search is disabled", Response.ToolExecutionStatus.ERROR_OCCURRED);
                    }
                    result = new Ref.ObjectRef();
                    pathToFileMap = new Ref.ObjectRef();
                    $i$f$measureTimeMillis = false;
                    start$iv = System.currentTimeMillis();
                    $i$a$-measureTimeMillis-Bm25SearchToolV1$Handler$handle$millis$1 = false;
                    $continuation.L$0 = indexer;
                    $continuation.L$1 = result;
                    $continuation.L$2 = pathToFileMap;
                    $continuation.J$0 = start$iv;
                    $continuation.label = 1;
                    v0 = this.searchAndRerank((Bm25Indexer)indexer, (Continuation<? super Pair<? extends Query, ? extends List<Bm25SearchResult>>>)$continuation);
                    if (v0 == var19_4) {
                        return var19_4;
                    }
                    ** GOTO lbl40
                }
                case 1: {
                    $i$f$measureTimeMillis = false;
                    $i$a$-measureTimeMillis-Bm25SearchToolV1$Handler$handle$millis$1 = false;
                    start$iv = $continuation.J$0;
                    pathToFileMap = (Ref.ObjectRef)$continuation.L$2;
                    result = (Ref.ObjectRef)$continuation.L$1;
                    indexer = (RagIndexer)$continuation.L$0;
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
lbl40:
                    // 2 sources

                    var11_17 = (Pair)v0;
                    query = (Query)var11_17.component1();
                    searchResults = (List)var11_17.component2();
                    $continuation.L$0 = indexer;
                    $continuation.L$1 = result;
                    $continuation.L$2 = pathToFileMap;
                    $continuation.J$0 = start$iv;
                    $continuation.label = 2;
                    v1 = this.processSearchResults((Bm25Indexer)indexer, query, searchResults, (Continuation<? super Pair<? extends Map<String, Bm25SearchResult>, RagSearchToolResult>>)$continuation);
                    if (v1 == var19_4) {
                        return var19_4;
                    }
                    ** GOTO lbl61
                }
                case 2: {
                    $i$f$measureTimeMillis = false;
                    $i$a$-measureTimeMillis-Bm25SearchToolV1$Handler$handle$millis$1 = false;
                    start$iv = $continuation.J$0;
                    pathToFileMap = (Ref.ObjectRef)$continuation.L$2;
                    result = (Ref.ObjectRef)$continuation.L$1;
                    indexer = (RagIndexer)$continuation.L$0;
                    ResultKt.throwOnFailure((Object)$result);
                    v1 = $result;
lbl61:
                    // 2 sources

                    var14_20 = (Pair)v1;
                    processedMap = (Map)var14_20.component1();
                    processedResult = (RagSearchToolResult)var14_20.component2();
                    pathToFileMap.element = processedMap;
                    result.element = processedResult;
                    if (result.element == null) {
                        Intrinsics.throwUninitializedPropertyAccessException((String)"result");
                        v2 = null;
                    } else {
                        v2 = (RagSearchToolResult)result.element;
                    }
                    v3 = v2.getMatchingFiles();
                    if (pathToFileMap.element == null) {
                        Intrinsics.throwUninitializedPropertyAccessException((String)"pathToFileMap");
                        v4 = null;
                    } else {
                        v4 = (Map)pathToFileMap.element;
                    }
                    $continuation.L$0 = indexer;
                    $continuation.L$1 = result;
                    $continuation.L$2 = pathToFileMap;
                    $continuation.J$0 = start$iv;
                    $continuation.label = 3;
                    v5 = this.updateSearchResults(v3, v4, (Continuation<? super Unit>)$continuation);
                    if (v5 == var19_4) {
                        return var19_4;
                    }
                    ** GOTO lbl95
                }
                case 3: {
                    $i$f$measureTimeMillis = false;
                    $i$a$-measureTimeMillis-Bm25SearchToolV1$Handler$handle$millis$1 = false;
                    start$iv = $continuation.J$0;
                    pathToFileMap = (Ref.ObjectRef)$continuation.L$2;
                    result = (Ref.ObjectRef)$continuation.L$1;
                    indexer = (RagIndexer)$continuation.L$0;
                    ResultKt.throwOnFailure((Object)$result);
                    v5 = $result;
lbl95:
                    // 2 sources

                    millis = System.currentTimeMillis() - start$iv;
                    v6 = this.context.getProject();
                    if (result.element == null) {
                        Intrinsics.throwUninitializedPropertyAccessException((String)"result");
                        v7 = null;
                    } else {
                        v7 = (RagSearchToolResult)result.element;
                    }
                    v8 = v7.getMatchingFiles();
                    if (pathToFileMap.element == null) {
                        Intrinsics.throwUninitializedPropertyAccessException((String)"pathToFileMap");
                        v9 = null;
                    } else {
                        v9 = (Map)pathToFileMap.element;
                    }
                    $continuation.L$0 = result;
                    $continuation.L$1 = null;
                    $continuation.L$2 = null;
                    $continuation.label = 4;
                    v10 = com.google.aiplugin.rag.bm25.Bm25SearchToolV1$Companion.access$reportMetrics(Bm25SearchToolV1.Companion, v6, v8, v9, millis, ((Bm25Indexer)indexer).getNumberOfIndexedDocs(), (Continuation)$continuation);
                    if (v10 == var19_4) {
                        return var19_4;
                    }
                    ** GOTO lbl120
                }
                case 4: {
                    result = (Ref.ObjectRef)$continuation.L$0;
                    ResultKt.throwOnFailure((Object)$result);
                    v10 = $result;
lbl120:
                    // 2 sources

                    if (result.element == null) {
                        Intrinsics.throwUninitializedPropertyAccessException((String)"result");
                        v11 = null;
                    } else {
                        v11 = (RagSearchToolResult)result.element;
                    }
                    return this.toResponse(v11, this.context, this.maxResultsInResponse);
                }
            }
            throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
        }

        /*
         * Unable to fully structure code
         */
        private final Object searchAndRerank(Bm25Indexer var1_1, Continuation<? super Pair<? extends Query, ? extends List<Bm25SearchResult>>> $completion) {
            if (!($completion instanceof searchAndRerank.1)) ** GOTO lbl-1000
            var7_3 = $completion;
            if ((var7_3.label & -2147483648) != 0) {
                var7_3.label -= -2147483648;
            } else lbl-1000:
            // 2 sources

            {
                $continuation = new ContinuationImpl(this, $completion){
                    Object L$0;
                    /* synthetic */ Object result;
                    final /* synthetic */ Handler this$0;
                    int label;
                    {
                        this.this$0 = this$0;
                        super($completion);
                    }

                    @Nullable
                    public final Object invokeSuspend(@NotNull Object $result) {
                        this.result = $result;
                        this.label |= Integer.MIN_VALUE;
                        return Handler.access$searchAndRerank(this.this$0, null, (Continuation)this);
                    }
                };
            }
            $result = $continuation.result;
            var8_5 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
            switch ($continuation.label) {
                case 0: {
                    ResultKt.throwOnFailure((Object)$result);
                    query = com.google.aiplugin.rag.bm25.Bm25SearchToolV1$Companion.access$buildSearchQuery(Bm25SearchToolV1.Companion, (Bm25Indexer)indexer, this.args.getTerms());
                    $continuation.L$0 = query;
                    $continuation.label = 1;
                    v0 = Bm25SearchTool.Companion.bm25Search$aiplugin_rag_indexer((Bm25Indexer)indexer, query, this.logger, (Continuation<? super List<Bm25SearchResult>>)$continuation);
                    if (v0 == var8_5) {
                        return var8_5;
                    }
                    ** GOTO lbl23
                }
                case 1: {
                    query = (Query)$continuation.L$0;
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
lbl23:
                    // 2 sources

                    bm25Results = (List)v0;
                    Cancellation.checkCancelled();
                    $continuation.L$0 = query;
                    $continuation.label = 2;
                    v1 = RagReranker.Companion.rerank(this.context.getProject(), bm25Results, (Continuation<? super List<Bm25SearchResult>>)$continuation);
                    if (v1 == var8_5) {
                        return var8_5;
                    }
                    ** GOTO lbl35
                }
                case 2: {
                    query = (Query)$continuation.L$0;
                    ResultKt.throwOnFailure((Object)$result);
                    v1 = $result;
lbl35:
                    // 2 sources

                    rerankedResults = (List)v1;
                    Cancellation.checkCancelled();
                    return TuplesKt.to((Object)query, (Object)CollectionsKt.take((Iterable)rerankedResults, (int)this.maxResults));
                }
            }
            throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
        }

        private final Object processSearchResults(Bm25Indexer indexer2, Query query, List<Bm25SearchResult> results, Continuation<? super Pair<? extends Map<String, Bm25SearchResult>, RagSearchToolResult>> $completion) {
            return CoroutineScopeKt.coroutineScope((Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Pair<? extends Map<String, ? extends Bm25SearchResult>, ? extends RagSearchToolResult>>, Object>(results, this, indexer2, query, null){
                Object L$1;
                int label;
                private /* synthetic */ Object L$0;
                final /* synthetic */ List<Bm25SearchResult> $results;
                final /* synthetic */ Handler this$0;
                final /* synthetic */ Bm25Indexer $indexer;
                final /* synthetic */ Query $query;
                {
                    this.$results = $results;
                    this.this$0 = $receiver;
                    this.$indexer = $indexer;
                    this.$query = $query;
                    super(2, $completion);
                }

                /*
                 * WARNING - Removed back jump from a try to a catch block - possible behaviour change.
                 * Unable to fully structure code
                 * Enabled aggressive block sorting
                 * Enabled unnecessary exception pruning
                 * Enabled aggressive exception aggregation
                 */
                public final Object invokeSuspend(Object var1_1) {
                    var22_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                    switch (this.label) {
                        case 0: {
                            ResultKt.throwOnFailure((Object)var1_1);
                            $this$coroutineScope = (CoroutineScope)this.L$0;
                            rawChannel = ChannelKt.Channel$default((int)0x7FFFFFFF, null, null, (int)6, null);
                            processedChannel = ChannelKt.Channel$default((int)0x7FFFFFFF, null, null, (int)6, null);
                            sender = BuildersKt.launch$default((CoroutineScope)$this$coroutineScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this.$results, (Channel<Pair<Integer, Bm25SearchResult>>)rawChannel, null){
                                Object L$0;
                                Object L$1;
                                int I$0;
                                int label;
                                final /* synthetic */ List<Bm25SearchResult> $results;
                                final /* synthetic */ Channel<Pair<Integer, Bm25SearchResult>> $rawChannel;
                                {
                                    this.$results = $results;
                                    this.$rawChannel = $rawChannel;
                                    super(2, $completion);
                                }

                                /*
                                 * Unable to fully structure code
                                 */
                                public final Object invokeSuspend(Object var1_1) {
                                    var12_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                    switch (this.label) {
                                        case 0: {
                                            ResultKt.throwOnFailure((Object)var1_1);
                                            var2_3 = this.$results;
                                            var3_4 = this.$rawChannel;
                                            $i$f$forEachIndexed = false;
                                            index$iv = 0;
                                            var6_7 = $this$forEachIndexed$iv.iterator();
lbl10:
                                            // 3 sources

                                            while (var6_7.hasNext()) {
                                                item$iv = var6_7.next();
                                                if ((var8_9 = index$iv++) < 0) {
                                                    CollectionsKt.throwIndexOverflow();
                                                }
                                                var9_10 = (Bm25SearchResult)item$iv;
                                                index = var8_9;
                                                $i$a$-forEachIndexed-Bm25SearchToolV1$Handler$processSearchResults$2$sender$1$1 = false;
                                                this.L$0 = var3_4;
                                                this.L$1 = var6_7;
                                                this.I$0 = index$iv;
                                                this.label = 1;
                                                v0 = var3_4.send((Object)TuplesKt.to((Object)Boxing.boxInt((int)index), (Object)result), (Continuation)this);
                                                if (v0 != var12_2) continue;
                                                return var12_2;
                                            }
                                            break;
                                        }
                                        case 1: {
                                            $i$f$forEachIndexed = false;
                                            $i$a$-forEachIndexed-Bm25SearchToolV1$Handler$processSearchResults$2$sender$1$1 = false;
                                            index$iv = this.I$0;
                                            var6_7 = (Iterator<T>)this.L$1;
                                            var3_4 = (Channel)this.L$0;
                                            ResultKt.throwOnFailure((Object)$result);
                                            v0 = $result;
                                            ** GOTO lbl10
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
                            sender.invokeOnCompletion((Function1)LambdaMetafactory.metafactory(null, null, null, (Ljava/lang/Object;)Ljava/lang/Object;, invokeSuspend$lambda$0(kotlinx.coroutines.channels.Channel java.lang.Throwable ), (Ljava/lang/Throwable;)Lkotlin/Unit;)((Channel)rawChannel));
                            activeWorkers = new AtomicInteger(16);
                            var7_8 = 16;
                            var8_10 /* !! */  = this.this$0;
                            var9_12 = this.$indexer;
                            var10_15 = this.$query;
                            for (var11_18 = 0; var11_18 < var7_8; ++var11_18) {
                                $i$a$-repeat-Bm25SearchToolV1$Handler$processSearchResults$2$2 = false;
                                BuildersKt.launch$default((CoroutineScope)$this$coroutineScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>((Channel<Pair<Integer, Bm25SearchResult>>)rawChannel, (Handler)var8_10 /* !! */ , var9_12, var10_15, (Channel<processSearchResults.ProcessedItem>)processedChannel, activeWorkers, null){
                                    Object L$0;
                                    Object L$1;
                                    Object L$2;
                                    int I$0;
                                    int label;
                                    final /* synthetic */ Channel<Pair<Integer, Bm25SearchResult>> $rawChannel;
                                    final /* synthetic */ Handler this$0;
                                    final /* synthetic */ Bm25Indexer $indexer;
                                    final /* synthetic */ Query $query;
                                    final /* synthetic */ Channel<processSearchResults.ProcessedItem> $processedChannel;
                                    final /* synthetic */ AtomicInteger $activeWorkers;
                                    {
                                        this.$rawChannel = $rawChannel;
                                        this.this$0 = $receiver;
                                        this.$indexer = $indexer;
                                        this.$query = $query;
                                        @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000-\n\u0000\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0011\n\u0002\u0010\u000b\n\u0002\b\u0004*\u0001\u0000\b\u008a\b\u0018\u00002\u00020\u0001B'\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u0012\u0006\u0010\b\u001a\u00020\t\u00a2\u0006\u0004\b\n\u0010\u000bJ\t\u0010\u0014\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u0015\u001a\u00020\u0005H\u00c6\u0003J\t\u0010\u0016\u001a\u00020\u0007H\u00c6\u0003J\t\u0010\u0017\u001a\u00020\tH\u00c6\u0003J6\u0010\u0018\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\b\b\u0002\u0010\u0004\u001a\u00020\u00052\b\b\u0002\u0010\u0006\u001a\u00020\u00072\b\b\u0002\u0010\b\u001a\u00020\tH\u00c6\u0001\u00a2\u0006\u0002\u0010\u0019J\u0014\u0010\u001a\u001a\u00020\u001b2\b\u0010\u001c\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u001d\u001a\u00020\u0003H\u00d6\u0081\u0004J\n\u0010\u001e\u001a\u00020\u0005H\u00d6\u0081\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\f\u0010\rR\u0011\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000e\u0010\u000fR\u0011\u0010\u0006\u001a\u00020\u0007\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0010\u0010\u0011R\u0011\u0010\b\u001a\u00020\t\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0012\u0010\u0013\u00a8\u0006\u001f"}, d2={"com/google/aiplugin/rag/bm25/Bm25SearchToolV1$Handler$processSearchResults$2$ProcessedItem", "", "index", "", "path", "", "processedResult", "Lcom/google/aiplugin/rag/processing/Bm25SearchResult;", "matchingFile", "Lcom/google/aiplugin/rag/internal/MatchingFile;", "<init>", "(ILjava/lang/String;Lcom/google/aiplugin/rag/processing/Bm25SearchResult;Lcom/google/aiplugin/rag/internal/MatchingFile;)V", "getIndex", "()I", "getPath", "()Ljava/lang/String;", "getProcessedResult", "()Lcom/google/aiplugin/rag/processing/Bm25SearchResult;", "getMatchingFile", "()Lcom/google/aiplugin/rag/internal/MatchingFile;", "component1", "component2", "component3", "component4", "copy", "(ILjava/lang/String;Lcom/google/aiplugin/rag/processing/Bm25SearchResult;Lcom/google/aiplugin/rag/internal/MatchingFile;)Lcom/google/aiplugin/rag/bm25/Bm25SearchToolV1$Handler$processSearchResults$2$ProcessedItem;", "equals", "", "other", "hashCode", "toString", "aiplugin.rag.indexer"})
                                        public final class processSearchResults.ProcessedItem {
                                            private final int index;
                                            private final String path;
                                            private final Bm25SearchResult processedResult;
                                            private final MatchingFile matchingFile;

                                            public processSearchResults.ProcessedItem(int index, String path2, Bm25SearchResult processedResult, MatchingFile matchingFile) {
                                                Intrinsics.checkNotNullParameter((Object)path2, (String)"path");
                                                Intrinsics.checkNotNullParameter((Object)processedResult, (String)"processedResult");
                                                Intrinsics.checkNotNullParameter((Object)matchingFile, (String)"matchingFile");
                                                this.index = index;
                                                this.path = path2;
                                                this.processedResult = processedResult;
                                                this.matchingFile = matchingFile;
                                            }

                                            public final int getIndex() {
                                                return this.index;
                                            }

                                            public final String getPath() {
                                                return this.path;
                                            }

                                            public final Bm25SearchResult getProcessedResult() {
                                                return this.processedResult;
                                            }

                                            public final MatchingFile getMatchingFile() {
                                                return this.matchingFile;
                                            }

                                            public final int component1() {
                                                return this.index;
                                            }

                                            public final String component2() {
                                                return this.path;
                                            }

                                            public final Bm25SearchResult component3() {
                                                return this.processedResult;
                                            }

                                            public final MatchingFile component4() {
                                                return this.matchingFile;
                                            }

                                            public final processSearchResults.ProcessedItem copy(int index, String path2, Bm25SearchResult processedResult, MatchingFile matchingFile) {
                                                Intrinsics.checkNotNullParameter((Object)path2, (String)"path");
                                                Intrinsics.checkNotNullParameter((Object)processedResult, (String)"processedResult");
                                                Intrinsics.checkNotNullParameter((Object)matchingFile, (String)"matchingFile");
                                                return new processSearchResults.ProcessedItem(index, path2, processedResult, matchingFile);
                                            }

                                            public static /* synthetic */ processSearchResults.ProcessedItem copy$default(processSearchResults.ProcessedItem processedItem, int n, String string, Bm25SearchResult bm25SearchResult, MatchingFile matchingFile, int n2, Object object) {
                                                if ((n2 & 1) != 0) {
                                                    n = processedItem.index;
                                                }
                                                if ((n2 & 2) != 0) {
                                                    string = processedItem.path;
                                                }
                                                if ((n2 & 4) != 0) {
                                                    bm25SearchResult = processedItem.processedResult;
                                                }
                                                if ((n2 & 8) != 0) {
                                                    matchingFile = processedItem.matchingFile;
                                                }
                                                return processedItem.copy(n, string, bm25SearchResult, matchingFile);
                                            }

                                            public String toString() {
                                                return "ProcessedItem(index=" + this.index + ", path=" + this.path + ", processedResult=" + this.processedResult + ", matchingFile=" + this.matchingFile + ")";
                                            }

                                            public int hashCode() {
                                                int result2 = Integer.hashCode(this.index);
                                                result2 = result2 * 31 + this.path.hashCode();
                                                result2 = result2 * 31 + this.processedResult.hashCode();
                                                result2 = result2 * 31 + this.matchingFile.hashCode();
                                                return result2;
                                            }

                                            public boolean equals(Object other) {
                                                if (this == other) {
                                                    return true;
                                                }
                                                if (!(other instanceof processSearchResults.ProcessedItem)) {
                                                    return false;
                                                }
                                                processSearchResults.ProcessedItem processedItem = (processSearchResults.ProcessedItem)other;
                                                if (this.index != processedItem.index) {
                                                    return false;
                                                }
                                                if (!Intrinsics.areEqual((Object)this.path, (Object)processedItem.path)) {
                                                    return false;
                                                }
                                                if (!Intrinsics.areEqual((Object)this.processedResult, (Object)processedItem.processedResult)) {
                                                    return false;
                                                }
                                                return Intrinsics.areEqual((Object)this.matchingFile, (Object)processedItem.matchingFile);
                                            }
                                        }
                                        this.$processedChannel = $processedChannel;
                                        this.$activeWorkers = $activeWorkers;
                                        super(2, $completion);
                                    }

                                    /*
                                     * Exception decompiling
                                     */
                                    public final Object invokeSuspend(Object var1_1) {
                                        /*
                                         * This method has failed to decompile.  When submitting a bug report, please provide this stack trace, and (if you hold appropriate legal rights) the relevant class file.
                                         * 
                                         * org.benf.cfr.reader.util.ConfusedCFRException: Tried to end blocks [0[TRYBLOCK]], but top level block is 13[UNCONDITIONALDOLOOP]
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.processEndingBlocks(Op04StructuredStatement.java:435)
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.buildNestedBlocks(Op04StructuredStatement.java:484)
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op03SimpleStatement.createInitialStructuredBlock(Op03SimpleStatement.java:736)
                                         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisInner(CodeAnalyser.java:850)
                                         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisOrWrapFail(CodeAnalyser.java:278)
                                         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysis(CodeAnalyser.java:201)
                                         *     at org.benf.cfr.reader.entities.attributes.AttributeCode.analyse(AttributeCode.java:94)
                                         *     at org.benf.cfr.reader.entities.Method.dump(Method.java:598)
                                         *     at org.benf.cfr.reader.entities.classfilehelpers.ClassFileDumperAnonymousInner.dumpWithArgs(ClassFileDumperAnonymousInner.java:87)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.ConstructorInvokationAnonymousInner.dumpInner(ConstructorInvokationAnonymousInner.java:82)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dumpWithOuterPrecedence(AbstractExpression.java:142)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.CastExpression.dumpInner(CastExpression.java:114)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dumpWithOuterPrecedence(AbstractExpression.java:139)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.CastExpression.dumpInner(CastExpression.java:114)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dumpWithOuterPrecedence(AbstractExpression.java:142)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dump(AbstractExpression.java:98)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.StaticFunctionInvokation.dumpInner(StaticFunctionInvokation.java:143)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dumpWithOuterPrecedence(AbstractExpression.java:142)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dump(AbstractExpression.java:98)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.structured.statement.StructuredExpressionStatement.dump(StructuredExpressionStatement.java:29)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.dump(Op04StructuredStatement.java:220)
                                         *     at org.benf.cfr.reader.bytecode.analysis.structured.statement.Block.dump(Block.java:564)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.dump(Op04StructuredStatement.java:220)
                                         *     at org.benf.cfr.reader.bytecode.analysis.structured.statement.StructuredFor.dump(StructuredFor.java:82)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.dump(Op04StructuredStatement.java:220)
                                         *     at org.benf.cfr.reader.bytecode.analysis.structured.statement.Block.dump(Block.java:564)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.dump(Op04StructuredStatement.java:220)
                                         *     at org.benf.cfr.reader.bytecode.analysis.structured.statement.StructuredCase.dump(StructuredCase.java:94)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.dump(Op04StructuredStatement.java:220)
                                         *     at org.benf.cfr.reader.bytecode.analysis.structured.statement.Block.dump(Block.java:564)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.dump(Op04StructuredStatement.java:220)
                                         *     at org.benf.cfr.reader.bytecode.analysis.structured.statement.StructuredSwitch.dump(StructuredSwitch.java:59)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.dump(Op04StructuredStatement.java:220)
                                         *     at org.benf.cfr.reader.bytecode.analysis.structured.statement.Block.dump(Block.java:564)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.dump(Op04StructuredStatement.java:220)
                                         *     at org.benf.cfr.reader.entities.attributes.AttributeCode.dump(AttributeCode.java:135)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.entities.Method.dump(Method.java:627)
                                         *     at org.benf.cfr.reader.entities.classfilehelpers.ClassFileDumperAnonymousInner.dumpWithArgs(ClassFileDumperAnonymousInner.java:87)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.ConstructorInvokationAnonymousInner.dumpInner(ConstructorInvokationAnonymousInner.java:82)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dumpWithOuterPrecedence(AbstractExpression.java:142)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.CastExpression.dumpInner(CastExpression.java:114)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dumpWithOuterPrecedence(AbstractExpression.java:139)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.CastExpression.dumpInner(CastExpression.java:114)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dumpWithOuterPrecedence(AbstractExpression.java:142)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dump(AbstractExpression.java:98)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.StaticFunctionInvokation.dumpInner(StaticFunctionInvokation.java:143)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dumpWithOuterPrecedence(AbstractExpression.java:142)
                                         *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dump(AbstractExpression.java:98)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.structured.statement.StructuredReturn.dump(StructuredReturn.java:60)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.dump(Op04StructuredStatement.java:220)
                                         *     at org.benf.cfr.reader.bytecode.analysis.structured.statement.Block.dump(Block.java:564)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.dump(Op04StructuredStatement.java:220)
                                         *     at org.benf.cfr.reader.entities.attributes.AttributeCode.dump(AttributeCode.java:135)
                                         *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                                         *     at org.benf.cfr.reader.entities.Method.dump(Method.java:627)
                                         *     at org.benf.cfr.reader.entities.classfilehelpers.AbstractClassFileDumper.dumpMethods(AbstractClassFileDumper.java:211)
                                         *     at org.benf.cfr.reader.entities.classfilehelpers.ClassFileDumperNormal.dump(ClassFileDumperNormal.java:70)
                                         *     at org.benf.cfr.reader.entities.ClassFile.dumpNamedInnerClasses(ClassFile.java:1161)
                                         *     at org.benf.cfr.reader.entities.classfilehelpers.ClassFileDumperNormal.dump(ClassFileDumperNormal.java:71)
                                         *     at org.benf.cfr.reader.entities.ClassFile.dump(ClassFile.java:1167)
                                         *     at org.benf.cfr.reader.entities.ClassFile.analyseTop(ClassFile.java:952)
                                         *     at org.benf.cfr.reader.Driver.doJarVersionTypes(Driver.java:257)
                                         *     at org.benf.cfr.reader.Driver.doJar(Driver.java:139)
                                         *     at org.benf.cfr.reader.CfrDriverImpl.analyse(CfrDriverImpl.java:76)
                                         *     at org.benf.cfr.reader.Main.main(Main.java:54)
                                         */
                                        throw new IllegalStateException("Decompilation failed");
                                    }

                                    public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                                    }

                                    public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                                    }

                                    private static final Pair invokeSuspend$lambda$0(VirtualFile $virtualFile, Handler this$0) {
                                        return TuplesKt.to((Object)$virtualFile.getPath(), (Object)SearchUtilsKt.getRepositoryPath(this$0.getContext().getProject(), $virtualFile));
                                    }
                                }), (int)3, null);
                            }
                            processedItems = new ArrayList<processSearchResults.ProcessedItem>(this.$results.size());
                            var8_10 /* !! */  = processedChannel.iterator();
lbl29:
                            // 2 sources

                            while (true) {
                                this.L$0 = processedItems;
                                this.L$1 = var8_10 /* !! */ ;
                                this.label = 1;
                                v0 = var8_10 /* !! */ .hasNext((Continuation)this);
                                if (v0 == var22_2) {
                                    return var22_2;
                                }
                                ** GOTO lbl43
                                break;
                            }
                        }
                        case 1: {
                            var8_10 /* !! */  = (ChannelIterator)this.L$1;
                            processedItems = (ArrayList<processSearchResults.ProcessedItem>)this.L$0;
                            {
                                ResultKt.throwOnFailure((Object)$result);
                                v0 = $result;
lbl43:
                                // 2 sources

                                if (!((Boolean)v0).booleanValue()) ** GOTO lbl48
                                item = (processSearchResults.ProcessedItem)var8_10 /* !! */ .next();
                                processedItems.add(item);
                                ** continue;
                            }
lbl48:
                            // 1 sources

                            $this$sortBy$iv = processedItems;
                            $i$f$sortBy = false;
                            if ($this$sortBy$iv.size() > 1) {
                                CollectionsKt.sortWith((List)$this$sortBy$iv, (Comparator)new Comparator(){

                                    public final int compare(T a, T b) {
                                        ProcessedItem it = (ProcessedItem)a;
                                        boolean bl = false;
                                        Comparable comparable = Integer.valueOf(it.getIndex());
                                        it = (ProcessedItem)b;
                                        Comparable comparable2 = comparable;
                                        bl = false;
                                        return ComparisonsKt.compareValues((Comparable)comparable2, (Comparable)Integer.valueOf(it.getIndex()));
                                    }
                                });
                            }
                            $this$associateBy$iv = processedItems;
                            $i$f$associateBy = false;
                            capacity$iv = RangesKt.coerceAtLeast((int)MapsKt.mapCapacity((int)CollectionsKt.collectionSizeOrDefault((Iterable)$this$associateBy$iv, (int)10)), (int)16);
                            var12_21 = $this$associateBy$iv;
                            destination$iv$iv = new LinkedHashMap<K, V>(capacity$iv);
                            $i$f$associateByTo = false;
                            for (T element$iv$iv : $this$associateByTo$iv$iv) {
                                var17_25 = (processSearchResults.ProcessedItem)element$iv$iv;
                                var19_27 = destination$iv$iv;
                                $i$a$-associateBy-Bm25SearchToolV1$Handler$processSearchResults$2$resultsByPath$1 = false;
                                it = (processSearchResults.ProcessedItem)element$iv$iv;
                                var20_28 = it.getPath();
                                $i$a$-associateBy-Bm25SearchToolV1$Handler$processSearchResults$2$resultsByPath$2 = false;
                                var21_29 = it.getProcessedResult();
                                var19_27.put(var20_28, var21_29);
                            }
                            resultsByPath = destination$iv$iv;
                            $this$map$iv = processedItems;
                            $i$f$map = false;
                            $this$associateByTo$iv$iv = $this$map$iv;
                            destination$iv$iv = new ArrayList<E>(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                            $i$f$mapTo = false;
                            var15_23 = $this$mapTo$iv$iv.iterator();
                            while (true) {
                                if (!var15_23.hasNext()) {
                                    allMatchingFiles = (List)destination$iv$iv;
                                    return TuplesKt.to((Object)resultsByPath, (Object)new RagSearchToolResult(allMatchingFiles));
                                }
                                item$iv$iv = var15_23.next();
                                it = (processSearchResults.ProcessedItem)item$iv$iv;
                                var19_27 = destination$iv$iv;
                                $i$a$-map-Bm25SearchToolV1$Handler$processSearchResults$2$allMatchingFiles$1 = false;
                                var19_27.add(it.getMatchingFile());
                            }
                        }
                    }
                    throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                }

                public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                    var var3_3 = new /* invalid duplicate definition of identical inner class */;
                    var3_3.L$0 = value;
                    return (Continuation)var3_3;
                }

                public final Object invoke(CoroutineScope p1, Continuation<? super Pair<? extends Map<String, Bm25SearchResult>, RagSearchToolResult>> p2) {
                    return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                }

                private static final Unit invokeSuspend$lambda$0(Channel $rawChannel, Throwable it) {
                    SendChannel.DefaultImpls.close$default((SendChannel)((SendChannel)$rawChannel), null, (int)1, null);
                    return Unit.INSTANCE;
                }
            }), $completion);
        }

        /*
         * Unable to fully structure code
         */
        private final Object updateSearchResults(List<MatchingFile> var1_1, Map<String, Bm25SearchResult> var2_2, Continuation<? super Unit> $completion) {
            if (!($completion instanceof updateSearchResults.1)) ** GOTO lbl-1000
            var8_4 = $completion;
            if ((var8_4.label & -2147483648) != 0) {
                var8_4.label -= -2147483648;
            } else lbl-1000:
            // 2 sources

            {
                $continuation = new ContinuationImpl(this, $completion){
                    Object L$0;
                    /* synthetic */ Object result;
                    final /* synthetic */ Handler this$0;
                    int label;
                    {
                        this.this$0 = this$0;
                        super($completion);
                    }

                    @Nullable
                    public final Object invokeSuspend(@NotNull Object $result) {
                        this.result = $result;
                        this.label |= Integer.MIN_VALUE;
                        return Handler.access$updateSearchResults(this.this$0, null, null, (Continuation)this);
                    }
                };
            }
            $result = $continuation.result;
            var9_6 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
            switch ($continuation.label) {
                case 0: {
                    ResultKt.throwOnFailure((Object)$result);
                    limitedResults = SearchUtilsKt.takeElementsNotExceedingCharsLimit$default((List)matchingFiles, 0, (Function1)LambdaMetafactory.metafactory(null, null, null, (Ljava/lang/Object;)Ljava/lang/Object;, updateSearchResults$lambda$0(com.google.aiplugin.rag.internal.MatchingFile ), (Lcom/google/aiplugin/rag/internal/MatchingFile;)Ljava/lang/Integer;)(), 1, null);
                    resultsInResponseList = CollectionsKt.take((Iterable)limitedResults, (int)this.maxResultsInResponse);
                    $continuation.L$0 = var6_9 = this._searchResults;
                    $continuation.label = 1;
                    v0 = CoroutinesKt.readAction((Function0)(Function0)LambdaMetafactory.metafactory(null, null, null, ()Ljava/lang/Object;, updateSearchResults$lambda$1(java.util.List java.util.Map com.google.aiplugin.rag.bm25.Bm25SearchToolV1$Handler ), ()Ljava/util/List;)((List)resultsInResponseList, (Map)pathToFileMap, (Handler)this), (Continuation)$continuation);
                    if (v0 == var9_6) {
                        return var9_6;
                    }
                    ** GOTO lbl24
                }
                case 1: {
                    var6_9 = (MutableStateFlow<List<SearchResult>>)$continuation.L$0;
                    ResultKt.throwOnFailure((Object)$result);
                    v0 = $result;
lbl24:
                    // 2 sources

                    var6_9.setValue(v0);
                    return Unit.INSTANCE;
                }
            }
            throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
        }

        /*
         * WARNING - void declaration
         */
        private final Response toResponse(RagSearchToolResult $this$toResponse, ToolContext context2, int maxResultsInResponse) {
            Path path2;
            Collection<CallSite> collection;
            Object object;
            Object object2;
            void $this$associateByTo$iv$iv$iv;
            void $this$mapValuesTo$iv$iv;
            void $this$mapValues$iv;
            Map.Entry $this$getOrPut$iv$iv$iv;
            void $this$groupByTo$iv$iv;
            Map $this$groupBy$iv;
            if ($this$toResponse.getMatchingFiles().isEmpty()) {
                return Response.Companion.success$default(Response.Companion, "No matches found", null, 2, null);
            }
            List limitedByChars = SearchUtilsKt.takeElementsNotExceedingCharsLimit$default($this$toResponse.getMatchingFiles(), 0, Handler::toResponse$lambda$0, 1, null);
            List resultsInResponseList = CollectionsKt.take((Iterable)limitedByChars, (int)maxResultsInResponse);
            Iterable iterable = resultsInResponseList;
            boolean $i$f$groupBy = false;
            void var9_9 = $this$groupBy$iv;
            Map destination$iv$iv = new LinkedHashMap();
            boolean $i$f$groupByTo = false;
            for (Object element$iv$iv : $this$groupByTo$iv$iv) {
                Object object3;
                MatchingFile it = (MatchingFile)element$iv$iv;
                boolean bl = false;
                String key$iv$iv = it.getContentRootPath();
                Map map2 = destination$iv$iv;
                String key$iv$iv$iv = key$iv$iv;
                boolean $i$f$getOrPut = false;
                Object value$iv$iv$iv = $this$getOrPut$iv$iv$iv.get(key$iv$iv$iv);
                if (value$iv$iv$iv == null) {
                    boolean bl2 = false;
                    List answer$iv$iv$iv = new ArrayList();
                    $this$getOrPut$iv$iv$iv.put(key$iv$iv$iv, answer$iv$iv$iv);
                    object3 = answer$iv$iv$iv;
                } else {
                    object3 = value$iv$iv$iv;
                }
                List list$iv$iv = (List)object3;
                list$iv$iv.add(element$iv$iv);
            }
            $this$groupBy$iv = destination$iv$iv;
            boolean $i$f$mapValues2 = false;
            $this$groupByTo$iv$iv = $this$mapValues$iv;
            destination$iv$iv = new LinkedHashMap(MapsKt.mapCapacity((int)$this$mapValues$iv.size()));
            boolean $i$f$mapValuesTo = false;
            Iterable iterable2 = $this$mapValuesTo$iv$iv.entrySet();
            Map destination$iv$iv$iv = destination$iv$iv;
            boolean $i$f$associateByTo = false;
            for (Object element$iv$iv$iv : $this$associateByTo$iv$iv$iv) {
                void $this$mapTo$iv$iv;
                void it$iv$iv;
                $this$getOrPut$iv$iv$iv = (Map.Entry)element$iv$iv$iv;
                Map map3 = destination$iv$iv$iv;
                boolean bl = false;
                Map.Entry entry = (Map.Entry)element$iv$iv$iv;
                object2 = it$iv$iv.getKey();
                object = map3;
                boolean bl3 = false;
                List itemsUnderRoot = (List)entry.getValue();
                Iterable $this$map$iv = itemsUnderRoot;
                boolean $i$f$map = false;
                Iterable iterable3 = $this$map$iv;
                Collection destination$iv$iv2 = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                boolean $i$f$mapTo = false;
                for (Object item$iv$iv : $this$mapTo$iv$iv) {
                    void matchingFile;
                    MatchingFile matchingFile2 = (MatchingFile)item$iv$iv;
                    Collection collection2 = destination$iv$iv2;
                    boolean bl4 = false;
                    collection2.add(new Bm25ToolResult(matchingFile.getPath(), CollectionsKt.listOf((Object)new Bm25ToolResult.ResultInPath(matchingFile.getMatchingText()))));
                }
                collection = (List)destination$iv$iv2;
                object.put(object2, collection);
            }
            Map results = destination$iv$iv$iv;
            if ($this$toResponse.getMatchingFiles().size() > resultsInResponseList.size()) {
                void $this$mapTo$iv$iv;
                void $this$map$iv;
                Iterable $i$f$mapValues2 = $this$toResponse.getMatchingFiles();
                object2 = "code_search";
                object = context2.getSessionStorage();
                boolean $i$f$map = false;
                destination$iv$iv = $this$map$iv;
                Collection destination$iv$iv3 = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                boolean $i$f$mapTo = false;
                for (Object item$iv$iv : $this$mapTo$iv$iv) {
                    void matchingFile;
                    MatchingFile bl = (MatchingFile)item$iv$iv;
                    collection = destination$iv$iv3;
                    boolean bl5 = false;
                    String matchingText = ((CharSequence)matchingFile.getMatchingText()).length() == 0 ? " (snippet skipped)" : ": " + matchingFile.getMatchingText();
                    collection.add((CallSite)((Object)(matchingFile.getPath() + matchingText)));
                }
                collection = (List)destination$iv$iv3;
                path2 = SearchUtilsKt.writePlainTextV1((SessionStorage)object, object2, (List<String>)collection);
            } else {
                path2 = null;
            }
            Path file2 = path2;
            return Response.Companion.success$default(Response.Companion, SearchUtilsKt.formatSearchResults(context2.getProject(), results, maxResultsInResponse, $this$toResponse.getMatchingFiles().size(), file2), null, 2, null);
        }

        private static final Unit onResultClick$lambda$0(Handler this$0, SearchResult it) {
            Intrinsics.checkNotNullParameter((Object)it, (String)"it");
            PathUtilsKt.navigateToPath$default(this$0.context.getProject(), it.getAbsoluteFilePath(), 0, null, false, 28, null);
            return Unit.INSTANCE;
        }

        private static final int updateSearchResults$lambda$0(MatchingFile matchingFile) {
            Intrinsics.checkNotNullParameter((Object)matchingFile, (String)"matchingFile");
            return matchingFile.getMatchingText().length();
        }

        /*
         * WARNING - void declaration
         */
        private static final List updateSearchResults$lambda$1(List $resultsInResponseList, Map $pathToFileMap, Handler this$0) {
            void $this$mapTo$iv$iv;
            Iterable $this$map$iv = $resultsInResponseList;
            boolean $i$f$map = false;
            Iterable iterable = $this$map$iv;
            Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
            boolean $i$f$mapTo = false;
            for (Object item$iv$iv : $this$mapTo$iv$iv) {
                VirtualFile vFile;
                void matchingFile;
                MatchingFile matchingFile2 = (MatchingFile)item$iv$iv;
                Collection collection = destination$iv$iv;
                boolean bl = false;
                Bm25SearchResult bm25SearchResult = (Bm25SearchResult)$pathToFileMap.get(matchingFile.getPath());
                VirtualFile virtualFile2 = vFile = bm25SearchResult != null ? bm25SearchResult.getVirtualFile() : null;
                boolean bl2 = virtualFile2 != null ? virtualFile2.isDirectory() : false;
                String string = matchingFile.getPath();
                Object object = vFile;
                if (object == null || (object = PathUtilsKt.projectRelativePath(object, this$0.context.getProject())) == null) {
                    object = matchingFile.getPath();
                }
                collection.add(new SearchResult(bl2, string, (String)object, 0, matchingFile.getMatchingText(), false, 40, null));
            }
            return (List)destination$iv$iv;
        }

        private static final int toResponse$lambda$0(MatchingFile matchingFile) {
            Intrinsics.checkNotNullParameter((Object)matchingFile, (String)"matchingFile");
            return matchingFile.getMatchingText().length();
        }

        public static final /* synthetic */ Object access$searchAndRerank(Handler $this, Bm25Indexer indexer2, Continuation $completion) {
            return $this.searchAndRerank(indexer2, (Continuation<? super Pair<? extends Query, ? extends List<Bm25SearchResult>>>)$completion);
        }

        public static final /* synthetic */ Object access$processSearchResults(Handler $this, Bm25Indexer indexer2, Query query, List results, Continuation $completion) {
            return $this.processSearchResults(indexer2, query, results, (Continuation<? super Pair<? extends Map<String, Bm25SearchResult>, RagSearchToolResult>>)$completion);
        }

        public static final /* synthetic */ Logger access$getLogger$p(Handler $this) {
            return $this.logger;
        }

        public static final /* synthetic */ Object access$updateSearchResults(Handler $this, List matchingFiles, Map pathToFileMap, Continuation $completion) {
            return $this.updateSearchResults(matchingFiles, pathToFileMap, (Continuation<? super Unit>)$completion);
        }
    }
}


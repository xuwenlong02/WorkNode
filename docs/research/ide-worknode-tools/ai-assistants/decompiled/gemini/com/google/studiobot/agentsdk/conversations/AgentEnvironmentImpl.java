/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.CoroutinesKt
 *  com.intellij.openapi.fileEditor.FileEditor
 *  com.intellij.openapi.fileEditor.FileEditorManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.VirtualFile
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.studiobot.agentsdk.conversations;

import com.google.studiobot.agentsdk.agentsmd.AgentsMdFileProvider;
import com.google.studiobot.agentsdk.conversations.AgentEnvironment;
import com.google.studiobot.agentsdk.conversations.ConversationStoragePathProvider;
import com.google.studiobot.agentsdk.prompt.DefaultPromptKt;
import com.google.studiobot.agentsdk.prompt.ProjectStructureContextProvider;
import com.google.studiobot.agentsdk.prompt.PromptSectionType;
import com.google.studiobot.agentsdk.prompt.UserPromptSectionProvider;
import com.google.studiobot.agentsdk.skills.SkillRegistry;
import com.google.studiobot.agentsdk.tools.ToolsProvider;
import com.intellij.openapi.application.CoroutinesKt;
import com.intellij.openapi.fileEditor.FileEditor;
import com.intellij.openapi.fileEditor.FileEditorManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.VirtualFile;
import java.util.List;
import java.util.Map;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.coroutines.Continuation;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000n\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010$\n\u0002\u0018\u0002\n\u0002\u0010\u000e\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\t\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b$\n\u0002\u0010\b\n\u0002\b\u0003\b\u0086\b\u0018\u0000 D2\u00020\u0001:\u0001DB\u00a3\u0001\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\f\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u0012\u0006\u0010\u0007\u001a\u00020\b\u0012\u0006\u0010\t\u001a\u00020\n\u0012\f\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\f0\u0005\u0012\f\u0010\r\u001a\b\u0012\u0004\u0012\u00020\u000e0\u0005\u0012\f\u0010\u000f\u001a\b\u0012\u0004\u0012\u00020\u00100\u0005\u0012\u0012\u0010\u0011\u001a\u000e\u0012\u0004\u0012\u00020\u0013\u0012\u0004\u0012\u00020\u00140\u0012\u0012\b\b\u0002\u0010\u0015\u001a\u00020\u0016\u0012\b\b\u0002\u0010\u0017\u001a\u00020\u0018\u0012\"\b\u0002\u0010\u0019\u001a\u001c\b\u0001\u0012\f\u0012\n\u0012\u0006\u0012\u0004\u0018\u00010\u001c0\u001b\u0012\u0006\u0012\u0004\u0018\u00010\u001d\u0018\u00010\u001a\u00a2\u0006\u0004\b\u001e\u0010\u001fJ\u0010\u0010/\u001a\u0004\u0018\u00010\u001cH\u0096@\u00a2\u0006\u0002\u00100J\t\u00101\u001a\u00020\u0003H\u00c2\u0003J\u000f\u00102\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005H\u00c6\u0003J\t\u00103\u001a\u00020\bH\u00c6\u0003J\t\u00104\u001a\u00020\nH\u00c6\u0003J\u000f\u00105\u001a\b\u0012\u0004\u0012\u00020\f0\u0005H\u00c6\u0003J\u000f\u00106\u001a\b\u0012\u0004\u0012\u00020\u000e0\u0005H\u00c6\u0003J\u000f\u00107\u001a\b\u0012\u0004\u0012\u00020\u00100\u0005H\u00c6\u0003J\u0015\u00108\u001a\u000e\u0012\u0004\u0012\u00020\u0013\u0012\u0004\u0012\u00020\u00140\u0012H\u00c6\u0003J\t\u00109\u001a\u00020\u0016H\u00c6\u0003J\t\u0010:\u001a\u00020\u0018H\u00c6\u0003J(\u0010;\u001a\u001c\b\u0001\u0012\f\u0012\n\u0012\u0006\u0012\u0004\u0018\u00010\u001c0\u001b\u0012\u0006\u0012\u0004\u0018\u00010\u001d\u0018\u00010\u001aH\u00c2\u0003\u00a2\u0006\u0002\u0010<J\u00ba\u0001\u0010=\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\u000e\b\u0002\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u00052\b\b\u0002\u0010\u0007\u001a\u00020\b2\b\b\u0002\u0010\t\u001a\u00020\n2\u000e\b\u0002\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\f0\u00052\u000e\b\u0002\u0010\r\u001a\b\u0012\u0004\u0012\u00020\u000e0\u00052\u000e\b\u0002\u0010\u000f\u001a\b\u0012\u0004\u0012\u00020\u00100\u00052\u0014\b\u0002\u0010\u0011\u001a\u000e\u0012\u0004\u0012\u00020\u0013\u0012\u0004\u0012\u00020\u00140\u00122\b\b\u0002\u0010\u0015\u001a\u00020\u00162\b\b\u0002\u0010\u0017\u001a\u00020\u00182\"\b\u0002\u0010\u0019\u001a\u001c\b\u0001\u0012\f\u0012\n\u0012\u0006\u0012\u0004\u0018\u00010\u001c0\u001b\u0012\u0006\u0012\u0004\u0018\u00010\u001d\u0018\u00010\u001aH\u00c6\u0001\u00a2\u0006\u0002\u0010>J\u0014\u0010?\u001a\u00020\u00162\b\u0010@\u001a\u0004\u0018\u00010\u001dH\u00d6\u0083\u0004J\n\u0010A\u001a\u00020BH\u00d6\u0081\u0004J\n\u0010C\u001a\u00020\u0014H\u00d6\u0081\u0004R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b \u0010!R\u0014\u0010\u0007\u001a\u00020\bX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\"\u0010#R\u0014\u0010\t\u001a\u00020\nX\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b$\u0010%R\u001a\u0010\u000b\u001a\b\u0012\u0004\u0012\u00020\f0\u0005X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b&\u0010!R\u001a\u0010\r\u001a\b\u0012\u0004\u0012\u00020\u000e0\u0005X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b'\u0010!R\u001a\u0010\u000f\u001a\b\u0012\u0004\u0012\u00020\u00100\u0005X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b(\u0010!R \u0010\u0011\u001a\u000e\u0012\u0004\u0012\u00020\u0013\u0012\u0004\u0012\u00020\u00140\u0012X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b)\u0010*R\u0014\u0010\u0015\u001a\u00020\u0016X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0015\u0010+R\u0014\u0010\u0017\u001a\u00020\u0018X\u0096\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b,\u0010-R*\u0010\u0019\u001a\u001c\b\u0001\u0012\f\u0012\n\u0012\u0006\u0012\u0004\u0018\u00010\u001c0\u001b\u0012\u0006\u0012\u0004\u0018\u00010\u001d\u0018\u00010\u001aX\u0082\u0004\u00a2\u0006\u0004\n\u0002\u0010.\u00a8\u0006E"}, d2={"Lcom/google/studiobot/agentsdk/conversations/AgentEnvironmentImpl;", "Lcom/google/studiobot/agentsdk/conversations/AgentEnvironment;", "project", "Lcom/intellij/openapi/project/Project;", "toolsProviders", "", "Lcom/google/studiobot/agentsdk/tools/ToolsProvider;", "skillRegistry", "Lcom/google/studiobot/agentsdk/skills/SkillRegistry;", "conversationStoragePathProvider", "Lcom/google/studiobot/agentsdk/conversations/ConversationStoragePathProvider;", "projectStructureContextProviders", "Lcom/google/studiobot/agentsdk/prompt/ProjectStructureContextProvider;", "agentsMdFileProviders", "Lcom/google/studiobot/agentsdk/agentsmd/AgentsMdFileProvider;", "userPromptSectionProviders", "Lcom/google/studiobot/agentsdk/prompt/UserPromptSectionProvider;", "defaultPromptSections", "", "Lcom/google/studiobot/agentsdk/prompt/PromptSectionType;", "", "isProduction", "", "maxSessionStorageSizeLimitBytes", "", "currentEditorFileProvider", "Lkotlin/Function1;", "Lkotlin/coroutines/Continuation;", "Lcom/intellij/openapi/vfs/VirtualFile;", "", "<init>", "(Lcom/intellij/openapi/project/Project;Ljava/util/List;Lcom/google/studiobot/agentsdk/skills/SkillRegistry;Lcom/google/studiobot/agentsdk/conversations/ConversationStoragePathProvider;Ljava/util/List;Ljava/util/List;Ljava/util/List;Ljava/util/Map;ZJLkotlin/jvm/functions/Function1;)V", "getToolsProviders", "()Ljava/util/List;", "getSkillRegistry", "()Lcom/google/studiobot/agentsdk/skills/SkillRegistry;", "getConversationStoragePathProvider", "()Lcom/google/studiobot/agentsdk/conversations/ConversationStoragePathProvider;", "getProjectStructureContextProviders", "getAgentsMdFileProviders", "getUserPromptSectionProviders", "getDefaultPromptSections", "()Ljava/util/Map;", "()Z", "getMaxSessionStorageSizeLimitBytes", "()J", "Lkotlin/jvm/functions/Function1;", "getCurrentEditorFile", "(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;", "component1", "component2", "component3", "component4", "component5", "component6", "component7", "component8", "component9", "component10", "component11", "()Lkotlin/jvm/functions/Function1;", "copy", "(Lcom/intellij/openapi/project/Project;Ljava/util/List;Lcom/google/studiobot/agentsdk/skills/SkillRegistry;Lcom/google/studiobot/agentsdk/conversations/ConversationStoragePathProvider;Ljava/util/List;Ljava/util/List;Ljava/util/List;Ljava/util/Map;ZJLkotlin/jvm/functions/Function1;)Lcom/google/studiobot/agentsdk/conversations/AgentEnvironmentImpl;", "equals", "other", "hashCode", "", "toString", "Companion", "aiplugin.v2.agent-sdk"})
public final class AgentEnvironmentImpl
implements AgentEnvironment {
    @NotNull
    public static final Companion Companion = new Companion(null);
    @NotNull
    private final Project project;
    @NotNull
    private final List<ToolsProvider> toolsProviders;
    @NotNull
    private final SkillRegistry skillRegistry;
    @NotNull
    private final ConversationStoragePathProvider conversationStoragePathProvider;
    @NotNull
    private final List<ProjectStructureContextProvider> projectStructureContextProviders;
    @NotNull
    private final List<AgentsMdFileProvider> agentsMdFileProviders;
    @NotNull
    private final List<UserPromptSectionProvider> userPromptSectionProviders;
    @NotNull
    private final Map<PromptSectionType, String> defaultPromptSections;
    private final boolean isProduction;
    private final long maxSessionStorageSizeLimitBytes;
    @Nullable
    private final Function1<Continuation<? super VirtualFile>, Object> currentEditorFileProvider;

    public AgentEnvironmentImpl(@NotNull Project project2, @NotNull List<? extends ToolsProvider> toolsProviders, @NotNull SkillRegistry skillRegistry, @NotNull ConversationStoragePathProvider conversationStoragePathProvider, @NotNull List<? extends ProjectStructureContextProvider> projectStructureContextProviders, @NotNull List<? extends AgentsMdFileProvider> agentsMdFileProviders, @NotNull List<? extends UserPromptSectionProvider> userPromptSectionProviders, @NotNull Map<PromptSectionType, String> defaultPromptSections, boolean isProduction, long maxSessionStorageSizeLimitBytes, @Nullable Function1<? super Continuation<? super VirtualFile>, ? extends Object> currentEditorFileProvider) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter(toolsProviders, (String)"toolsProviders");
        Intrinsics.checkNotNullParameter((Object)skillRegistry, (String)"skillRegistry");
        Intrinsics.checkNotNullParameter((Object)conversationStoragePathProvider, (String)"conversationStoragePathProvider");
        Intrinsics.checkNotNullParameter(projectStructureContextProviders, (String)"projectStructureContextProviders");
        Intrinsics.checkNotNullParameter(agentsMdFileProviders, (String)"agentsMdFileProviders");
        Intrinsics.checkNotNullParameter(userPromptSectionProviders, (String)"userPromptSectionProviders");
        Intrinsics.checkNotNullParameter(defaultPromptSections, (String)"defaultPromptSections");
        this.project = project2;
        this.toolsProviders = toolsProviders;
        this.skillRegistry = skillRegistry;
        this.conversationStoragePathProvider = conversationStoragePathProvider;
        this.projectStructureContextProviders = projectStructureContextProviders;
        this.agentsMdFileProviders = agentsMdFileProviders;
        this.userPromptSectionProviders = userPromptSectionProviders;
        this.defaultPromptSections = defaultPromptSections;
        this.isProduction = isProduction;
        this.maxSessionStorageSizeLimitBytes = maxSessionStorageSizeLimitBytes;
        this.currentEditorFileProvider = currentEditorFileProvider;
    }

    public /* synthetic */ AgentEnvironmentImpl(Project project2, List list, SkillRegistry skillRegistry, ConversationStoragePathProvider conversationStoragePathProvider, List list2, List list3, List list4, Map map2, boolean bl, long l2, Function1 function1, int n, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n & 0x100) != 0) {
            bl = false;
        }
        if ((n & 0x200) != 0) {
            l2 = 0x40000000L;
        }
        if ((n & 0x400) != 0) {
            function1 = null;
        }
        this(project2, list, skillRegistry, conversationStoragePathProvider, list2, list3, list4, map2, bl, l2, (Function1<? super Continuation<? super VirtualFile>, ? extends Object>)function1);
    }

    @Override
    @NotNull
    public List<ToolsProvider> getToolsProviders() {
        return this.toolsProviders;
    }

    @Override
    @NotNull
    public SkillRegistry getSkillRegistry() {
        return this.skillRegistry;
    }

    @Override
    @NotNull
    public ConversationStoragePathProvider getConversationStoragePathProvider() {
        return this.conversationStoragePathProvider;
    }

    @Override
    @NotNull
    public List<ProjectStructureContextProvider> getProjectStructureContextProviders() {
        return this.projectStructureContextProviders;
    }

    @Override
    @NotNull
    public List<AgentsMdFileProvider> getAgentsMdFileProviders() {
        return this.agentsMdFileProviders;
    }

    @Override
    @NotNull
    public List<UserPromptSectionProvider> getUserPromptSectionProviders() {
        return this.userPromptSectionProviders;
    }

    @Override
    @NotNull
    public Map<PromptSectionType, String> getDefaultPromptSections() {
        return this.defaultPromptSections;
    }

    @Override
    public boolean isProduction() {
        return this.isProduction;
    }

    @Override
    public long getMaxSessionStorageSizeLimitBytes() {
        return this.maxSessionStorageSizeLimitBytes;
    }

    @Override
    @Nullable
    public Object getCurrentEditorFile(@NotNull Continuation<? super VirtualFile> $completion) {
        if (this.currentEditorFileProvider != null) {
            return this.currentEditorFileProvider.invoke($completion);
        }
        return CoroutinesKt.readAction(() -> AgentEnvironmentImpl.getCurrentEditorFile$lambda$0(this), $completion);
    }

    private final Project component1() {
        return this.project;
    }

    @NotNull
    public final List<ToolsProvider> component2() {
        return this.toolsProviders;
    }

    @NotNull
    public final SkillRegistry component3() {
        return this.skillRegistry;
    }

    @NotNull
    public final ConversationStoragePathProvider component4() {
        return this.conversationStoragePathProvider;
    }

    @NotNull
    public final List<ProjectStructureContextProvider> component5() {
        return this.projectStructureContextProviders;
    }

    @NotNull
    public final List<AgentsMdFileProvider> component6() {
        return this.agentsMdFileProviders;
    }

    @NotNull
    public final List<UserPromptSectionProvider> component7() {
        return this.userPromptSectionProviders;
    }

    @NotNull
    public final Map<PromptSectionType, String> component8() {
        return this.defaultPromptSections;
    }

    public final boolean component9() {
        return this.isProduction;
    }

    public final long component10() {
        return this.maxSessionStorageSizeLimitBytes;
    }

    private final Function1<Continuation<? super VirtualFile>, Object> component11() {
        return this.currentEditorFileProvider;
    }

    @NotNull
    public final AgentEnvironmentImpl copy(@NotNull Project project2, @NotNull List<? extends ToolsProvider> toolsProviders, @NotNull SkillRegistry skillRegistry, @NotNull ConversationStoragePathProvider conversationStoragePathProvider, @NotNull List<? extends ProjectStructureContextProvider> projectStructureContextProviders, @NotNull List<? extends AgentsMdFileProvider> agentsMdFileProviders, @NotNull List<? extends UserPromptSectionProvider> userPromptSectionProviders, @NotNull Map<PromptSectionType, String> defaultPromptSections, boolean isProduction, long maxSessionStorageSizeLimitBytes, @Nullable Function1<? super Continuation<? super VirtualFile>, ? extends Object> currentEditorFileProvider) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter(toolsProviders, (String)"toolsProviders");
        Intrinsics.checkNotNullParameter((Object)skillRegistry, (String)"skillRegistry");
        Intrinsics.checkNotNullParameter((Object)conversationStoragePathProvider, (String)"conversationStoragePathProvider");
        Intrinsics.checkNotNullParameter(projectStructureContextProviders, (String)"projectStructureContextProviders");
        Intrinsics.checkNotNullParameter(agentsMdFileProviders, (String)"agentsMdFileProviders");
        Intrinsics.checkNotNullParameter(userPromptSectionProviders, (String)"userPromptSectionProviders");
        Intrinsics.checkNotNullParameter(defaultPromptSections, (String)"defaultPromptSections");
        return new AgentEnvironmentImpl(project2, toolsProviders, skillRegistry, conversationStoragePathProvider, projectStructureContextProviders, agentsMdFileProviders, userPromptSectionProviders, defaultPromptSections, isProduction, maxSessionStorageSizeLimitBytes, currentEditorFileProvider);
    }

    public static /* synthetic */ AgentEnvironmentImpl copy$default(AgentEnvironmentImpl agentEnvironmentImpl, Project project2, List list, SkillRegistry skillRegistry, ConversationStoragePathProvider conversationStoragePathProvider, List list2, List list3, List list4, Map map2, boolean bl, long l2, Function1 function1, int n, Object object) {
        if ((n & 1) != 0) {
            project2 = agentEnvironmentImpl.project;
        }
        if ((n & 2) != 0) {
            list = agentEnvironmentImpl.toolsProviders;
        }
        if ((n & 4) != 0) {
            skillRegistry = agentEnvironmentImpl.skillRegistry;
        }
        if ((n & 8) != 0) {
            conversationStoragePathProvider = agentEnvironmentImpl.conversationStoragePathProvider;
        }
        if ((n & 0x10) != 0) {
            list2 = agentEnvironmentImpl.projectStructureContextProviders;
        }
        if ((n & 0x20) != 0) {
            list3 = agentEnvironmentImpl.agentsMdFileProviders;
        }
        if ((n & 0x40) != 0) {
            list4 = agentEnvironmentImpl.userPromptSectionProviders;
        }
        if ((n & 0x80) != 0) {
            map2 = agentEnvironmentImpl.defaultPromptSections;
        }
        if ((n & 0x100) != 0) {
            bl = agentEnvironmentImpl.isProduction;
        }
        if ((n & 0x200) != 0) {
            l2 = agentEnvironmentImpl.maxSessionStorageSizeLimitBytes;
        }
        if ((n & 0x400) != 0) {
            function1 = agentEnvironmentImpl.currentEditorFileProvider;
        }
        return agentEnvironmentImpl.copy(project2, list, skillRegistry, conversationStoragePathProvider, list2, list3, list4, map2, bl, l2, function1);
    }

    @NotNull
    public String toString() {
        return "AgentEnvironmentImpl(project=" + this.project + ", toolsProviders=" + this.toolsProviders + ", skillRegistry=" + this.skillRegistry + ", conversationStoragePathProvider=" + this.conversationStoragePathProvider + ", projectStructureContextProviders=" + this.projectStructureContextProviders + ", agentsMdFileProviders=" + this.agentsMdFileProviders + ", userPromptSectionProviders=" + this.userPromptSectionProviders + ", defaultPromptSections=" + this.defaultPromptSections + ", isProduction=" + this.isProduction + ", maxSessionStorageSizeLimitBytes=" + this.maxSessionStorageSizeLimitBytes + ", currentEditorFileProvider=" + this.currentEditorFileProvider + ")";
    }

    public int hashCode() {
        int result2 = this.project.hashCode();
        result2 = result2 * 31 + ((Object)this.toolsProviders).hashCode();
        result2 = result2 * 31 + this.skillRegistry.hashCode();
        result2 = result2 * 31 + this.conversationStoragePathProvider.hashCode();
        result2 = result2 * 31 + ((Object)this.projectStructureContextProviders).hashCode();
        result2 = result2 * 31 + ((Object)this.agentsMdFileProviders).hashCode();
        result2 = result2 * 31 + ((Object)this.userPromptSectionProviders).hashCode();
        result2 = result2 * 31 + ((Object)this.defaultPromptSections).hashCode();
        result2 = result2 * 31 + Boolean.hashCode(this.isProduction);
        result2 = result2 * 31 + Long.hashCode(this.maxSessionStorageSizeLimitBytes);
        result2 = result2 * 31 + (this.currentEditorFileProvider == null ? 0 : this.currentEditorFileProvider.hashCode());
        return result2;
    }

    public boolean equals(@Nullable Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof AgentEnvironmentImpl)) {
            return false;
        }
        AgentEnvironmentImpl agentEnvironmentImpl = (AgentEnvironmentImpl)other;
        if (!Intrinsics.areEqual((Object)this.project, (Object)agentEnvironmentImpl.project)) {
            return false;
        }
        if (!Intrinsics.areEqual(this.toolsProviders, agentEnvironmentImpl.toolsProviders)) {
            return false;
        }
        if (!Intrinsics.areEqual((Object)this.skillRegistry, (Object)agentEnvironmentImpl.skillRegistry)) {
            return false;
        }
        if (!Intrinsics.areEqual((Object)this.conversationStoragePathProvider, (Object)agentEnvironmentImpl.conversationStoragePathProvider)) {
            return false;
        }
        if (!Intrinsics.areEqual(this.projectStructureContextProviders, agentEnvironmentImpl.projectStructureContextProviders)) {
            return false;
        }
        if (!Intrinsics.areEqual(this.agentsMdFileProviders, agentEnvironmentImpl.agentsMdFileProviders)) {
            return false;
        }
        if (!Intrinsics.areEqual(this.userPromptSectionProviders, agentEnvironmentImpl.userPromptSectionProviders)) {
            return false;
        }
        if (!Intrinsics.areEqual(this.defaultPromptSections, agentEnvironmentImpl.defaultPromptSections)) {
            return false;
        }
        if (this.isProduction != agentEnvironmentImpl.isProduction) {
            return false;
        }
        if (this.maxSessionStorageSizeLimitBytes != agentEnvironmentImpl.maxSessionStorageSizeLimitBytes) {
            return false;
        }
        return Intrinsics.areEqual(this.currentEditorFileProvider, agentEnvironmentImpl.currentEditorFileProvider);
    }

    private static final VirtualFile getCurrentEditorFile$lambda$0(AgentEnvironmentImpl this$0) {
        FileEditor fileEditor = FileEditorManager.getInstance((Project)this$0.project).getSelectedEditor();
        return fileEditor != null ? fileEditor.getFile() : null;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u000e\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u0007\u00a8\u0006\b"}, d2={"Lcom/google/studiobot/agentsdk/conversations/AgentEnvironmentImpl$Companion;", "", "<init>", "()V", "getProductionEnvironment", "Lcom/google/studiobot/agentsdk/conversations/AgentEnvironment;", "project", "Lcom/intellij/openapi/project/Project;", "aiplugin.v2.agent-sdk"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final AgentEnvironment getProductionEnvironment(@NotNull Project project2) {
            Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
            ConversationStoragePathProvider conversationStoragePathProvider = (ConversationStoragePathProvider)CollectionsKt.firstOrNull((List)ConversationStoragePathProvider.Companion.getEP_NAME().getExtensionList());
            if (conversationStoragePathProvider == null) {
                throw new IllegalStateException("No ConversationStoragePathProvider registered in AgentEnvironment");
            }
            return new AgentEnvironmentImpl(project2, ToolsProvider.Companion.getEP_NAME().getExtensionList(), SkillRegistry.Companion.getInstance(project2), conversationStoragePathProvider, ProjectStructureContextProvider.Companion.getEP_NAME().getExtensionList(), AgentsMdFileProvider.Companion.getEP_NAME().getExtensionList(), UserPromptSectionProvider.Companion.getEP_NAME().getExtensionList(), DefaultPromptKt.defaultPromptSections(), true, 0L, null, 1536, null);
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.internal.Reflection
 *  kotlin.reflect.KClass
 */
package com.google.aiplugin.agents;

import com.android.studio.ml.bot.StudioBotFlags;
import com.google.aiplugin.agents.ToolSetId;
import com.google.aiplugin.agents.tools.AbstractToolsProvider;
import com.google.aiplugin.agents.tools.analyze.AnalyzeFileToolV1;
import com.google.aiplugin.agents.tools.execute.v1.RunShellCommandToolV1;
import com.google.aiplugin.agents.tools.read.ReadFileOutlineToolV1;
import com.google.aiplugin.agents.tools.read.ReadFileToolV1;
import com.google.aiplugin.agents.tools.read.ReadUrlToolV1;
import com.google.aiplugin.agents.tools.search.FindDeclarationToolV1;
import com.google.aiplugin.agents.tools.search.FindUsagesToolV1;
import com.google.aiplugin.agents.tools.search.ListFilesToolV1;
import com.google.aiplugin.agents.tools.ui.AskUserToolV1;
import com.google.aiplugin.agents.tools.write.MultiReplaceFileContentToolV1;
import com.google.aiplugin.agents.tools.write.ReplaceFileContentToolV1;
import com.google.aiplugin.agents.tools.write.WriteFileToolV1;
import com.intellij.openapi.project.Project;
import kotlin.Metadata;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.internal.Reflection;
import kotlin.reflect.KClass;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\f\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003\u00a8\u0006\u0004"}, d2={"Lcom/google/aiplugin/agents/BuiltinToolsProvider;", "Lcom/google/aiplugin/agents/tools/AbstractToolsProvider;", "<init>", "()V", "aiplugin.agents.agents-core"})
public final class BuiltinToolsProvider
extends AbstractToolsProvider {
    public BuiltinToolsProvider() {
        KClass[] kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(ReadFileToolV1.class)};
        AbstractToolsProvider.register$default(this, ToolSetId.READ_FILE, kClassArray, null, 4, null);
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(ReadFileOutlineToolV1.class)};
        this.register(ToolSetId.READ_FILE_OUTLINE, kClassArray, (Function1<? super Project, Boolean>)((Function1)BuiltinToolsProvider::_init_$lambda$0));
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(WriteFileToolV1.class)};
        AbstractToolsProvider.register$default(this, ToolSetId.WRITE_FILE, kClassArray, null, 4, null);
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(ReplaceFileContentToolV1.class)};
        this.register(ToolSetId.REPLACE_TEXT, kClassArray, (Function1<? super Project, Boolean>)((Function1)BuiltinToolsProvider::_init_$lambda$1));
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(MultiReplaceFileContentToolV1.class)};
        this.register(ToolSetId.MULTI_REPLACE_FILE_CONTENT, kClassArray, (Function1<? super Project, Boolean>)((Function1)BuiltinToolsProvider::_init_$lambda$2));
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(ReadUrlToolV1.class)};
        this.register(ToolSetId.READ_URL, kClassArray, (Function1<? super Project, Boolean>)((Function1)BuiltinToolsProvider::_init_$lambda$3));
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(ListFilesToolV1.class)};
        AbstractToolsProvider.register$default(this, ToolSetId.LIST_FILES, kClassArray, null, 4, null);
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(FindDeclarationToolV1.class)};
        AbstractToolsProvider.register$default(this, ToolSetId.FIND_DECLARATION, kClassArray, null, 4, null);
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(FindUsagesToolV1.class)};
        AbstractToolsProvider.register$default(this, ToolSetId.FIND_USAGE, kClassArray, null, 4, null);
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(AskUserToolV1.class)};
        this.register(ToolSetId.ASK_USER, kClassArray, (Function1<? super Project, Boolean>)((Function1)BuiltinToolsProvider::_init_$lambda$4));
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(AnalyzeFileToolV1.class)};
        AbstractToolsProvider.register$default(this, ToolSetId.ANALYZE_FILE, kClassArray, null, 4, null);
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(RunShellCommandToolV1.class)};
        this.register(ToolSetId.RUN_SHELL_TOOL, kClassArray, (Function1<? super Project, Boolean>)((Function1)BuiltinToolsProvider::_init_$lambda$5));
    }

    private static final boolean _init_$lambda$0(Project it) {
        return StudioBotFlags.Companion.getInstance().isReadOutlineToolEnabled();
    }

    private static final boolean _init_$lambda$1(Project it) {
        return StudioBotFlags.Companion.getInstance().isReplaceTextToolEnabled();
    }

    private static final boolean _init_$lambda$2(Project it) {
        return StudioBotFlags.Companion.getInstance().isReplaceTextToolEnabled();
    }

    private static final boolean _init_$lambda$3(Project it) {
        return StudioBotFlags.Companion.getInstance().isPermissionModelEnabled() && StudioBotFlags.Companion.getInstance().isReadUrlToolEnabled();
    }

    private static final boolean _init_$lambda$4(Project it) {
        return StudioBotFlags.Companion.getInstance().isAskUserToolEnabled();
    }

    private static final boolean _init_$lambda$5(Project it) {
        return StudioBotFlags.Companion.getInstance().isRunShellCommandEnabled() && StudioBotFlags.Companion.getInstance().isPermissionModelEnabled();
    }
}


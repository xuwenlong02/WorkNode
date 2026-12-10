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
package com.google.studiobot.agentsdk.impl.tools;

import com.android.studio.ml.bot.StudioBotFlags;
import com.google.studiobot.agentsdk.impl.tools.AskUserTool;
import com.google.studiobot.agentsdk.impl.tools.SkillTool;
import com.google.studiobot.agentsdk.impl.tools.TaskTool;
import com.google.studiobot.agentsdk.impl.tools.TaskToolKt;
import com.google.studiobot.agentsdk.tools.AbstractToolsProvider;
import com.google.studiobot.datamodel.tools.ToolSetId;
import com.intellij.openapi.project.Project;
import kotlin.Metadata;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.internal.Reflection;
import kotlin.reflect.KClass;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\f\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003\u00a8\u0006\u0004"}, d2={"Lcom/google/studiobot/agentsdk/impl/tools/DefaultToolsProvider;", "Lcom/google/studiobot/agentsdk/tools/AbstractToolsProvider;", "<init>", "()V", "aiplugin.v2.agent-sdk"})
public final class DefaultToolsProvider
extends AbstractToolsProvider {
    public DefaultToolsProvider() {
        KClass[] kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(TaskTool.class)};
        this.register(ToolSetId.TASK, kClassArray, (Function1<? super Project, Boolean>)((Function1)DefaultToolsProvider::_init_$lambda$0)).withInstructions(TaskToolKt.getTASK_INSTRUCTIONS());
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(SkillTool.class)};
        this.register(ToolSetId.SKILL, kClassArray, (Function1<? super Project, Boolean>)((Function1)DefaultToolsProvider::_init_$lambda$1));
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(AskUserTool.class)};
        AbstractToolsProvider.register$default(this, ToolSetId.ASK_USER, kClassArray, null, 4, null);
    }

    private static final boolean _init_$lambda$0(Project it) {
        return StudioBotFlags.Companion.getInstance().isSubAgentToolsEnabled();
    }

    private static final boolean _init_$lambda$1(Project it) {
        return StudioBotFlags.Companion.getInstance().isSubAgentToolsEnabled();
    }
}


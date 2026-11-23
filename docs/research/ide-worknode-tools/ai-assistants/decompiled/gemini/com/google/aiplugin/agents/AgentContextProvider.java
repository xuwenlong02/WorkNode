/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.extensions.ExtensionPointName
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents;

import com.intellij.openapi.extensions.ExtensionPointName;
import com.intellij.openapi.project.Project;
import kotlin.Metadata;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001e\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0004\bf\u0018\u0000 \n2\u00020\u0001:\u0001\nJ\u0012\u0010\u0002\u001a\u0004\u0018\u00010\u00032\u0006\u0010\u0004\u001a\u00020\u0005H&R\u0016\u0010\u0006\u001a\u0004\u0018\u00010\u00078VX\u0096\u0004\u00a2\u0006\u0006\u001a\u0004\b\b\u0010\t\u00a8\u0006\u000b\u00c0\u0006\u0003"}, d2={"Lcom/google/aiplugin/agents/AgentContextProvider;", "", "getContext", "", "project", "Lcom/intellij/openapi/project/Project;", "asReference", "", "getAsReference", "()Ljava/lang/Boolean;", "Companion", "aiplugin.agents.agents-core"})
public interface AgentContextProvider {
    @NotNull
    public static final Companion Companion = com.google.aiplugin.agents.AgentContextProvider$Companion.$$INSTANCE;

    @Nullable
    public String getContext(@NotNull Project var1);

    @Nullable
    default public Boolean getAsReference() {
        return null;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003R\u0017\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0007\u0010\b\u00a8\u0006\t"}, d2={"Lcom/google/aiplugin/agents/AgentContextProvider$Companion;", "", "<init>", "()V", "EP_NAME", "Lcom/intellij/openapi/extensions/ExtensionPointName;", "Lcom/google/aiplugin/agents/AgentContextProvider;", "getEP_NAME", "()Lcom/intellij/openapi/extensions/ExtensionPointName;", "aiplugin.agents.agents-core"})
    public static final class Companion {
        static final /* synthetic */ Companion $$INSTANCE;
        @NotNull
        private static final ExtensionPointName<AgentContextProvider> EP_NAME;

        private Companion() {
        }

        @NotNull
        public final ExtensionPointName<AgentContextProvider> getEP_NAME() {
            return EP_NAME;
        }

        static {
            $$INSTANCE = new Companion();
            EP_NAME = ExtensionPointName.Companion.create("com.google.aiplugin.agentContextProvider");
        }
    }

    @Metadata(mv={2, 0, 0}, k=3, xi=48)
    public static final class DefaultImpls {
        @Deprecated
        @Nullable
        public static Boolean getAsReference(@NotNull AgentContextProvider $this) {
            return $this.getAsReference();
        }
    }
}


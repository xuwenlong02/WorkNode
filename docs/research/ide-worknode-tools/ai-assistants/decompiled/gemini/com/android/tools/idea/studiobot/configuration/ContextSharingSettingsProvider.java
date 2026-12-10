/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.extensions.ExtensionPointName
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.jvm.internal.Intrinsics
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.idea.studiobot.configuration;

import com.intellij.openapi.extensions.ExtensionPointName;
import com.intellij.openapi.project.Project;
import java.util.List;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\bf\u0018\u0000 \u00062\u00020\u0001:\u0001\u0006J\u0010\u0010\u0002\u001a\u00020\u00032\u0006\u0010\u0004\u001a\u00020\u0005H&\u00a8\u0006\u0007\u00c0\u0006\u0003"}, d2={"Lcom/android/tools/idea/studiobot/configuration/ContextSharingSettingsProvider;", "", "isContextSharingAllowed", "", "project", "Lcom/intellij/openapi/project/Project;", "Companion", "aiplugin.model.api"})
public interface ContextSharingSettingsProvider {
    @NotNull
    public static final Companion Companion = com.android.tools.idea.studiobot.configuration.ContextSharingSettingsProvider$Companion.$$INSTANCE;

    public boolean isContextSharingAllowed(@NotNull Project var1);

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u000e\u0010\t\u001a\u00020\n2\u0006\u0010\u000b\u001a\u00020\fR\u0017\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0007\u0010\b\u00a8\u0006\r"}, d2={"Lcom/android/tools/idea/studiobot/configuration/ContextSharingSettingsProvider$Companion;", "", "<init>", "()V", "EP_NAME", "Lcom/intellij/openapi/extensions/ExtensionPointName;", "Lcom/android/tools/idea/studiobot/configuration/ContextSharingSettingsProvider;", "getEP_NAME", "()Lcom/intellij/openapi/extensions/ExtensionPointName;", "isContextSharingAllowed", "", "project", "Lcom/intellij/openapi/project/Project;", "aiplugin.model.api"})
    public static final class Companion {
        static final /* synthetic */ Companion $$INSTANCE;
        @NotNull
        private static final ExtensionPointName<ContextSharingSettingsProvider> EP_NAME;

        private Companion() {
        }

        @NotNull
        public final ExtensionPointName<ContextSharingSettingsProvider> getEP_NAME() {
            return EP_NAME;
        }

        public final boolean isContextSharingAllowed(@NotNull Project project2) {
            Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
            return ((ContextSharingSettingsProvider)CollectionsKt.single((List)EP_NAME.getExtensionList())).isContextSharingAllowed(project2);
        }

        static {
            $$INSTANCE = new Companion();
            EP_NAME = ExtensionPointName.Companion.create("com.android.sml.contextSharingSettingsProvider");
        }
    }
}


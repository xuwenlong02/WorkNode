/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.extensions.ExtensionPointName
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.VirtualFile
 *  kotlin.Metadata
 *  kotlinx.coroutines.CoroutineScope
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.journeys.run;

import com.intellij.openapi.extensions.ExtensionPointName;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.VirtualFile;
import java.util.List;
import kotlin.Metadata;
import kotlinx.coroutines.CoroutineScope;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00004\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0002\bf\u0018\u0000 \u000f2\u00020\u0001:\u0001\u000fJ8\u0010\u0002\u001a\u00020\u00032\u0006\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00072\f\u0010\b\u001a\b\u0012\u0004\u0012\u00020\n0\t2\b\u0010\u000b\u001a\u0004\u0018\u00010\f2\u0006\u0010\r\u001a\u00020\u000eH&\u00a8\u0006\u0010\u00c0\u0006\u0003"}, d2={"Lcom/android/studio/ml/journeys/run/JourneyAgentExecutor;", "", "execute", "", "project", "Lcom/intellij/openapi/project/Project;", "scope", "Lkotlinx/coroutines/CoroutineScope;", "actions", "", "", "virtualFile", "Lcom/intellij/openapi/vfs/VirtualFile;", "launchApp", "", "Companion", "aiplugin.android.journeys"})
public interface JourneyAgentExecutor {
    @NotNull
    public static final Companion Companion = com.android.studio.ml.journeys.run.JourneyAgentExecutor$Companion.$$INSTANCE;

    public void execute(@NotNull Project var1, @NotNull CoroutineScope var2, @NotNull List<String> var3, @Nullable VirtualFile var4, boolean var5);

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003R\u0017\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0007\u0010\b\u00a8\u0006\t"}, d2={"Lcom/android/studio/ml/journeys/run/JourneyAgentExecutor$Companion;", "", "<init>", "()V", "EP_NAME", "Lcom/intellij/openapi/extensions/ExtensionPointName;", "Lcom/android/studio/ml/journeys/run/JourneyAgentExecutor;", "getEP_NAME", "()Lcom/intellij/openapi/extensions/ExtensionPointName;", "aiplugin.android.journeys"})
    public static final class Companion {
        static final /* synthetic */ Companion $$INSTANCE;
        @NotNull
        private static final ExtensionPointName<JourneyAgentExecutor> EP_NAME;

        private Companion() {
        }

        @NotNull
        public final ExtensionPointName<JourneyAgentExecutor> getEP_NAME() {
            return EP_NAME;
        }

        static {
            $$INSTANCE = new Companion();
            EP_NAME = ExtensionPointName.Companion.create("com.android.studio.ml.journeys.run.journeyAgentExecutor");
        }
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  org.jetbrains.annotations.NotNull
 */
package com.google.studiobot.ui.api;

import com.google.studiobot.ui.api.ToolPayloadPresenter;
import kotlin.Metadata;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\b\n\u0000\bf\u0018\u00002\u00020\u0001J\u0010\u0010\u0002\u001a\u00020\u00032\u0006\u0010\u0004\u001a\u00020\u0005H&\u00a8\u0006\u0006\u00c0\u0006\u0003"}, d2={"Lcom/google/studiobot/ui/api/ReadFileToolPayloadPresenter;", "Lcom/google/studiobot/ui/api/ToolPayloadPresenter;", "navigateToPath", "", "line", "", "aiplugin.v2.agent-ui-api"})
public interface ReadFileToolPayloadPresenter
extends ToolPayloadPresenter {
    public void navigateToPath(int var1);

    @Metadata(mv={2, 0, 0}, k=3, xi=48)
    public static final class DefaultImpls {
        @Deprecated
        public static void onHidden(@NotNull ReadFileToolPayloadPresenter $this) {
            $this.onHidden();
        }
    }
}


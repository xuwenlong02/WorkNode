/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.device;

import com.google.aiplugin.agents.ToolHandlerWithApproval;
import com.google.aiplugin.agents.tools.SettableApprovalProvider;
import kotlin.Metadata;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\n\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\bf\u0018\u00002\u00020\u0001\u00a8\u0006\u0002\u00c0\u0006\u0003"}, d2={"Lcom/google/aiplugin/agents/tools/device/AdbShellInputToolHandlerV1;", "Lcom/google/aiplugin/agents/ToolHandlerWithApproval;", "aiplugin.agents.agents-core"})
public interface AdbShellInputToolHandlerV1
extends ToolHandlerWithApproval {

    @Metadata(mv={2, 0, 0}, k=3, xi=48)
    public static final class DefaultImpls {
        @Deprecated
        @Nullable
        public static SettableApprovalProvider getApprovalProvider(@NotNull AdbShellInputToolHandlerV1 $this) {
            return $this.getApprovalProvider();
        }

        @Deprecated
        @Nullable
        public static String getMessage(@NotNull AdbShellInputToolHandlerV1 $this) {
            return $this.getMessage();
        }
    }
}


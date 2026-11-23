/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.coroutines.flow.StateFlow
 *  org.jetbrains.annotations.NotNull
 */
package com.android.studio.ml.bot.ui.compose.payloadrenderer;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.bot.ui.compose.payloadrenderer.ReadFilePayloadPresenterImpl;
import com.google.aiplugin.agents.tools.read.ReadFilePayload;
import com.google.studiobot.agentsdk.conversations.UserRequestKey;
import com.google.studiobot.agentsdk.tools.ToolCallPayload;
import com.google.studiobot.agentsdk.tools.UserRequest;
import com.google.studiobot.agentsdk.trajectory.ToolCallStep;
import com.google.studiobot.ui.PermissionsApprovalUiState;
import com.google.studiobot.ui.api.ReadFileToolPayloadPresenter;
import com.google.studiobot.ui.api.ToolPayloadPresenter;
import com.google.studiobot.ui.api.ToolPayloadRenderer;
import com.intellij.openapi.project.Project;
import java.util.Map;
import kotlin.Metadata;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.coroutines.flow.StateFlow;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000P\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0007\u0018\u00002\u000e\u0012\u0004\u0012\u00020\u0002\u0012\u0004\u0012\u00020\u00030\u0001B\u0007\u00a2\u0006\u0004\b\u0004\u0010\u0005J\u0014\u0010\u0006\u001a\u00020\u00072\n\u0010\b\u001a\u0006\u0012\u0002\b\u00030\tH\u0016JZ\u0010\n\u001a\u00020\u000b2\u0006\u0010\f\u001a\u00020\r2\u0006\u0010\u000e\u001a\u00020\u000f2\f\u0010\u0010\u001a\b\u0012\u0004\u0012\u00020\u00120\u00112\u0006\u0010\b\u001a\u00020\u00022\u001c\u0010\u0013\u001a\u0018\u0012\u0014\u0012\u0012\u0012\u0004\u0012\u00020\u0015\u0012\b\u0012\u0006\u0012\u0002\b\u00030\u00160\u00140\u00112\f\u0010\u0017\u001a\b\u0012\u0004\u0012\u00020\u00180\u0011H\u0016\u00a8\u0006\u0019"}, d2={"Lcom/android/studio/ml/bot/ui/compose/payloadrenderer/ReadFileToolPayloadRenderer;", "Lcom/google/studiobot/ui/api/ToolPayloadRenderer;", "Lcom/google/aiplugin/agents/tools/read/ReadFilePayload;", "Lcom/google/studiobot/ui/api/ReadFileToolPayloadPresenter;", "<init>", "()V", "canRender", "", "payload", "Lcom/google/studiobot/agentsdk/tools/ToolCallPayload;", "createPresenter", "Lcom/google/studiobot/ui/api/ToolPayloadPresenter;", "project", "Lcom/intellij/openapi/project/Project;", "stepId", "", "stepFlow", "Lkotlinx/coroutines/flow/StateFlow;", "Lcom/google/studiobot/agentsdk/trajectory/ToolCallStep;", "userRequestsFlow", "", "Lcom/google/studiobot/agentsdk/conversations/UserRequestKey;", "Lcom/google/studiobot/agentsdk/tools/UserRequest;", "permissionsApprovalUiStateFlow", "Lcom/google/studiobot/ui/PermissionsApprovalUiState;", "aiplugin.core.aicore"})
@StabilityInferred(parameters=1)
public final class ReadFileToolPayloadRenderer
implements ToolPayloadRenderer<ReadFilePayload, ReadFileToolPayloadPresenter> {
    public static final int $stable;

    @Override
    public boolean canRender(@NotNull ToolCallPayload<?> payload) {
        Intrinsics.checkNotNullParameter(payload, (String)"payload");
        return payload instanceof ReadFilePayload;
    }

    @Override
    @NotNull
    public ToolPayloadPresenter createPresenter(@NotNull Project project2, @NotNull String stepId, @NotNull StateFlow<? extends ToolCallStep> stepFlow, @NotNull ReadFilePayload payload, @NotNull StateFlow<? extends Map<UserRequestKey, ? extends UserRequest<?>>> userRequestsFlow, @NotNull StateFlow<? extends PermissionsApprovalUiState> permissionsApprovalUiStateFlow) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        Intrinsics.checkNotNullParameter((Object)stepId, (String)"stepId");
        Intrinsics.checkNotNullParameter(stepFlow, (String)"stepFlow");
        Intrinsics.checkNotNullParameter((Object)payload, (String)"payload");
        Intrinsics.checkNotNullParameter(userRequestsFlow, (String)"userRequestsFlow");
        Intrinsics.checkNotNullParameter(permissionsApprovalUiStateFlow, (String)"permissionsApprovalUiStateFlow");
        return new ReadFilePayloadPresenterImpl(project2, stepFlow);
    }
}


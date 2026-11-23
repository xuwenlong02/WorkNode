/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 */
package com.google.studiobot.agentsdk.harness;

import com.google.studiobot.agentsdk.trajectory.MutableToolCallStep;
import com.google.studiobot.agentsdk.trajectory.StepStatus;
import com.google.studiobot.datamodel.tools.Response;
import com.google.studiobot.datamodel.tools.ToolExecutionStatus;
import java.util.concurrent.CancellationException;
import kotlin.Metadata;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000\u001c\n\u0000\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\u001a\u0018\u0010\u0002\u001a\u00020\u0003*\u00020\u00042\n\u0010\u0005\u001a\u00060\u0006j\u0002`\u0007H\u0002\"\u000e\u0010\u0000\u001a\u00020\u0001X\u0080T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\b"}, d2={"TOOL_TIMEOUT_MINUTES", "", "handleCancellation", "", "Lcom/google/studiobot/agentsdk/trajectory/MutableToolCallStep;", "exception", "Ljava/util/concurrent/CancellationException;", "Lkotlinx/coroutines/CancellationException;", "aiplugin.v2.agent-sdk"})
public final class ToolCallProcessorImplKt {
    public static final int TOOL_TIMEOUT_MINUTES = 5;

    private static final void handleCancellation(MutableToolCallStep $this$handleCancellation, CancellationException exception) {
        $this$handleCancellation.setResponse(Response.Companion.error("Tool call was cancelled", ToolExecutionStatus.TOOL_EXECUTION_INTERRUPTED));
        $this$handleCancellation.setStatus(StepStatus.INTERRUPTED);
    }

    public static final /* synthetic */ void access$handleCancellation(MutableToolCallStep $receiver, CancellationException exception) {
        ToolCallProcessorImplKt.handleCancellation($receiver, exception);
    }
}


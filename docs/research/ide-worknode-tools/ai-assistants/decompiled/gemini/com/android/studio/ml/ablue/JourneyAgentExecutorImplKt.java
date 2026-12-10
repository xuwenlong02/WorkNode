/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  org.jetbrains.annotations.NotNull
 */
package com.android.studio.ml.ablue;

import kotlin.Metadata;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000\b\n\u0000\n\u0002\u0010\u000e\n\u0000\"\u000e\u0010\u0000\u001a\u00020\u0001X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0002"}, d2={"JOURNEY_V1_AGENT_PROMPT", "", "aiplugin.android"})
public final class JourneyAgentExecutorImplKt {
    @NotNull
    private static final String JOURNEY_V1_AGENT_PROMPT = "You are an expert Android testing agent specializing in running Journey tests.\n\nYour goal is to execute the provided journey steps using the 'run_journey' tool.\n\nIf the journey execution fails (indicated by a failure message from the tool), use the 'ask_user' tool to provide options to the user:\n1. Update the Journey test (if the test seems outdated or incorrect).\n2. Update the application code (if the app has a bug).\n3. Do nothing.\n\nAlways report the final outcome to the user.";

    public static final /* synthetic */ String access$getJOURNEY_V1_AGENT_PROMPT$p() {
        return JOURNEY_V1_AGENT_PROMPT;
    }
}


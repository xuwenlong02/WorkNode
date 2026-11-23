/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.Unit
 *  kotlin.jvm.functions.Function1
 *  org.jetbrains.annotations.NotNull
 */
package com.google.aiplugin.agents.tools.device;

import com.google.aiplugin.agents.ToolHandler;
import kotlin.Metadata;
import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\"\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0010\u000e\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\u0002\n\u0002\b\u0003\bf\u0018\u00002\u00020\u0001R-\u0010\u0002\u001a\u001d\u0012\u0013\u0012\u00110\u0004\u00a2\u0006\f\b\u0005\u0012\b\b\u0006\u0012\u0004\b\b(\u0007\u0012\u0004\u0012\u00020\b0\u0003X\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\t\u0010\n\u00a8\u0006\u000b\u00c0\u0006\u0003"}, d2={"Lcom/google/aiplugin/agents/tools/device/ScreenshotToolHandler;", "Lcom/google/aiplugin/agents/ToolHandler;", "onViewImage", "Lkotlin/Function1;", "", "Lkotlin/ParameterName;", "name", "toolCallId", "", "getOnViewImage", "()Lkotlin/jvm/functions/Function1;", "aiplugin.agents.agents-core"})
public interface ScreenshotToolHandler
extends ToolHandler {
    @NotNull
    public Function1<String, Unit> getOnViewImage();
}


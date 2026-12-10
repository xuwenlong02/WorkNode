/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.ApplicationManager
 *  kotlin.Metadata
 */
package com.android.tools.idea.streaming.device;

import com.intellij.openapi.application.ApplicationManager;
import kotlin.Metadata;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000\n\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0002\"\u0014\u0010\u0000\u001a\u00020\u00018BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0000\u0010\u0002\u00a8\u0006\u0003"}, d2={"isUnitTestMode", "", "()Z", "intellij.android.streaming"})
public final class DeviceViewKt {
    private static final boolean isUnitTestMode() {
        return ApplicationManager.getApplication().isUnitTestMode();
    }

    public static final /* synthetic */ boolean access$isUnitTestMode() {
        return DeviceViewKt.isUnitTestMode();
    }
}


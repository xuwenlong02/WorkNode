/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.android.tools.idea.flags.StudioFlags
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.Reflection
 *  kotlin.reflect.KClass
 */
package com.android.studio.ml.device;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.device.AdbShellInputToolV1;
import com.android.studio.ml.device.ConnectDeviceToolV1;
import com.android.studio.ml.device.ListDevicesToolV1;
import com.android.studio.ml.device.LogcatToolV1;
import com.android.studio.ml.device.ScreenshotToolV1;
import com.android.studio.ml.device.UiStateToolV1;
import com.android.studio.ml.device.WaitToolV1;
import com.android.tools.idea.flags.StudioFlags;
import com.google.aiplugin.agents.ToolSetId;
import com.google.aiplugin.agents.tools.AbstractToolsProvider;
import com.intellij.openapi.project.Project;
import kotlin.Metadata;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.Reflection;
import kotlin.reflect.KClass;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\f\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\b\u0007\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003\u00a8\u0006\u0004"}, d2={"Lcom/android/studio/ml/device/DeviceToolsProviderV1;", "Lcom/google/aiplugin/agents/tools/AbstractToolsProvider;", "<init>", "()V", "aiplugin.android"})
@StabilityInferred(parameters=0)
public final class DeviceToolsProviderV1
extends AbstractToolsProvider {
    public static final int $stable = 8;

    public DeviceToolsProviderV1() {
        KClass[] kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(ListDevicesToolV1.class)};
        this.register(ToolSetId.LIST_DEVICES, kClassArray, (Function1<? super Project, Boolean>)((Function1)DeviceToolsProviderV1::_init_$lambda$0));
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(ConnectDeviceToolV1.class)};
        this.register(ToolSetId.CONNECT_DEVICE, kClassArray, (Function1<? super Project, Boolean>)((Function1)DeviceToolsProviderV1::_init_$lambda$1));
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(LogcatToolV1.class)};
        this.register(ToolSetId.LOGCAT, kClassArray, (Function1<? super Project, Boolean>)((Function1)DeviceToolsProviderV1::_init_$lambda$2));
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(ScreenshotToolV1.class)};
        this.register(ToolSetId.SCREENSHOT, kClassArray, (Function1<? super Project, Boolean>)((Function1)DeviceToolsProviderV1::_init_$lambda$3));
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(UiStateToolV1.class)};
        this.register(ToolSetId.UI_STATE, kClassArray, (Function1<? super Project, Boolean>)((Function1)DeviceToolsProviderV1::_init_$lambda$4));
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(AdbShellInputToolV1.class)};
        this.register(ToolSetId.ADB_SHELL_INPUT, kClassArray, (Function1<? super Project, Boolean>)((Function1)DeviceToolsProviderV1::_init_$lambda$5));
        kClassArray = new KClass[]{Reflection.getOrCreateKotlinClass(WaitToolV1.class)};
        this.register(ToolSetId.WAIT, kClassArray, (Function1<? super Project, Boolean>)((Function1)DeviceToolsProviderV1::_init_$lambda$6));
    }

    private static final boolean _init_$lambda$0(Project it) {
        Object object = StudioFlags.STUDIOBOT_DEVICE_TOOLS.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return (Boolean)object;
    }

    private static final boolean _init_$lambda$1(Project it) {
        Object object = StudioFlags.STUDIOBOT_DEVICE_TOOLS.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return (Boolean)object;
    }

    private static final boolean _init_$lambda$2(Project it) {
        Object object = StudioFlags.STUDIOBOT_LOGCAT_TOOL.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return (Boolean)object;
    }

    private static final boolean _init_$lambda$3(Project it) {
        Object object = StudioFlags.STUDIOBOT_SCREENSHOT_TOOL.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return (Boolean)object;
    }

    private static final boolean _init_$lambda$4(Project it) {
        Object object = StudioFlags.STUDIOBOT_UI_STATE_TOOLS.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return (Boolean)object;
    }

    private static final boolean _init_$lambda$5(Project it) {
        Object object = StudioFlags.STUDIOBOT_UI_STATE_TOOLS.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return (Boolean)object;
    }

    private static final boolean _init_$lambda$6(Project it) {
        Object object = StudioFlags.STUDIOBOT_WAIT_TOOL.get();
        Intrinsics.checkNotNullExpressionValue((Object)object, (String)"get(...)");
        return (Boolean)object;
    }
}


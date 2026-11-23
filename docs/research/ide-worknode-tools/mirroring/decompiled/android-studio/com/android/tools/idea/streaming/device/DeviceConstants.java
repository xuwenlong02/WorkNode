/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.actionSystem.DataKey
 *  kotlin.Metadata
 *  kotlin.jvm.JvmField
 *  kotlin.jvm.JvmName
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.idea.streaming.device;

import com.android.tools.idea.streaming.device.DeviceClient;
import com.android.tools.idea.streaming.device.DeviceController;
import com.android.tools.idea.streaming.device.DeviceView;
import com.intellij.openapi.actionSystem.DataKey;
import kotlin.Metadata;
import kotlin.jvm.JvmField;
import kotlin.jvm.JvmName;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000$\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0010\b\n\u0000\"\u0016\u0010\u0000\u001a\b\u0012\u0004\u0012\u00020\u00020\u00018\u0000X\u0081\u0004\u00a2\u0006\u0002\n\u0000\"\u0016\u0010\u0003\u001a\b\u0012\u0004\u0012\u00020\u00040\u00018\u0000X\u0081\u0004\u00a2\u0006\u0002\n\u0000\"\u0016\u0010\u0005\u001a\b\u0012\u0004\u0012\u00020\u00060\u00018\u0006X\u0087\u0004\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0007\u001a\u00020\bX\u0080T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\t\u001a\u00020\nX\u0080T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u000b"}, d2={"DEVICE_CONTROLLER_KEY", "Lcom/intellij/openapi/actionSystem/DataKey;", "Lcom/android/tools/idea/streaming/device/DeviceController;", "DEVICE_VIEW_KEY", "Lcom/android/tools/idea/streaming/device/DeviceView;", "DEVICE_CLIENT_KEY", "Lcom/android/tools/idea/streaming/device/DeviceClient;", "DEVICE_MAIN_TOOLBAR_ID", "", "UNKNOWN_ORIENTATION", "", "intellij.android.streaming"})
@JvmName(name="DeviceConstants")
public final class DeviceConstants {
    @JvmField
    @NotNull
    public static final DataKey<DeviceController> DEVICE_CONTROLLER_KEY = DataKey.Companion.create("DeviceController");
    @JvmField
    @NotNull
    public static final DataKey<DeviceView> DEVICE_VIEW_KEY = DataKey.Companion.create("DeviceView");
    @JvmField
    @NotNull
    public static final DataKey<DeviceClient> DEVICE_CLIENT_KEY = DataKey.Companion.create("DeviceClient");
    @NotNull
    public static final String DEVICE_MAIN_TOOLBAR_ID = "StreamingToolbarPhysicalDevice";
    public static final int UNKNOWN_ORIENTATION = -1;
}


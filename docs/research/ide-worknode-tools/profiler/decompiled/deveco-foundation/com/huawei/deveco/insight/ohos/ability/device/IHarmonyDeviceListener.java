/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.insight.ohos.ability.device;

import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import java.util.List;
import org.jetbrains.annotations.NotNull;

public interface IHarmonyDeviceListener {
    public void updateDeviceMap(@NotNull List<IHarmonyDevice> var1);

    public void clearDeviceMap();

    public void resetDevicesToOffline();
}


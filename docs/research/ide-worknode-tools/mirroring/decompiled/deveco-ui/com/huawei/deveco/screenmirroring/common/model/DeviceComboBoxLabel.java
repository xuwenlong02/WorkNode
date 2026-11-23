/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.screenmirroring.common.model;

import com.huawei.deveco.screenmirroring.common.model.DeviceComboBoxItem;
import com.huawei.deveco.screenmirroring.common.util.ScreenMirroringBundle;

public enum DeviceComboBoxLabel implements DeviceComboBoxItem
{
    OPEN_HARMONY_DEVICE(ScreenMirroringBundle.message("ohos.device")),
    HARMONY_DEVICE(ScreenMirroringBundle.message("hos.device")),
    NO_DEVICES(ScreenMirroringBundle.message("devices.notfound"));

    private final String text;

    private DeviceComboBoxLabel(String text) {
        this.text = text;
    }

    @Override
    public String getDisplayName() {
        return this.text;
    }
}


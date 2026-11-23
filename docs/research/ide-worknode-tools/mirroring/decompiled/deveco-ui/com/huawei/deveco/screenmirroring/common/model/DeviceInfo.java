/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.hdclib.ohos.devices.Devices
 *  lombok.Generated
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.screenmirroring.common.model;

import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.screenmirroring.common.model.DeviceComboBoxItem;
import javax.swing.Icon;
import lombok.Generated;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class DeviceInfo
implements DeviceComboBoxItem {
    @NotNull
    private final String deviceId;
    @Nullable
    private String displayName;
    private Devices device;
    private Icon icon;
    private boolean isFirstConnect;

    public DeviceInfo(@NotNull String deviceId) {
        if (deviceId == null) {
            DeviceInfo.$$$reportNull$$$0(0);
        }
        this.isFirstConnect = true;
        this.deviceId = deviceId;
    }

    @NotNull
    public String getDeviceId() {
        String string = this.deviceId;
        if (string == null) {
            DeviceInfo.$$$reportNull$$$0(1);
        }
        return string;
    }

    @Override
    @Nullable
    public String getDisplayName() {
        return this.displayName;
    }

    public void setDisplayName(@Nullable String displayName) {
        this.displayName = displayName;
    }

    public boolean equals(Object o) {
        if (this == o) {
            return true;
        }
        if (o == null || this.getClass() != o.getClass()) {
            return false;
        }
        DeviceInfo that = (DeviceInfo)o;
        return this.deviceId.equals(that.deviceId);
    }

    public int hashCode() {
        return this.deviceId.hashCode();
    }

    @Generated
    public void setDevice(Devices device) {
        this.device = device;
    }

    @Generated
    public Devices getDevice() {
        return this.device;
    }

    @Generated
    public Icon getIcon() {
        return this.icon;
    }

    @Generated
    public void setIcon(Icon icon) {
        this.icon = icon;
    }

    @Generated
    public boolean isFirstConnect() {
        return this.isFirstConnect;
    }

    @Generated
    public void setFirstConnect(boolean isFirstConnect) {
        this.isFirstConnect = isFirstConnect;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 1 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "deviceId";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/deveco/screenmirroring/common/model/DeviceInfo";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/deveco/screenmirroring/common/model/DeviceInfo";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[1] = "getDeviceId";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "<init>";
                break;
            }
            case 1: {
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 1 -> new IllegalStateException(string);
        };
    }
}


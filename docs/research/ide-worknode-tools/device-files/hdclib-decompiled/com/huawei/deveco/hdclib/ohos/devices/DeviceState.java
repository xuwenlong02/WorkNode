/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hdclib.ohos.devices;

public class DeviceState {
    private String serialNumber = "";
    private String type = "";
    private String status = "";
    private String address = "localhost";

    public DeviceState(String serialNo) {
        if (serialNo == null || DeviceState.isUnValid(serialNo)) {
            this.serialNumber = "TestModeDeviceID";
        } else {
            this.setSerialNumber(serialNo);
        }
    }

    public String getSerialNumber() {
        return this.serialNumber;
    }

    private void setSerialNumber(String serialNumber) {
        this.serialNumber = serialNumber;
    }

    public String getConnection() {
        return this.type;
    }

    protected void setConnection(String type) {
        this.type = type;
    }

    public String getStatus() {
        return this.status;
    }

    protected void setStatus(String status) {
        this.status = status;
    }

    public String getAddress() {
        return this.address;
    }

    protected void setAddress(String address) {
        this.address = address;
    }

    public String toString() {
        return "DeviceState [key=" + this.serialNumber + ", connect type=" + this.type + ", status=" + this.status + ", address=" + this.address + "]";
    }

    private static boolean isUnValid(String string) {
        return string.trim().length() == 0;
    }
}


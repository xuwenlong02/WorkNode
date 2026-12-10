/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hdclib.ohos.devices;

final class DevicePreferences {
    public static final int MAX_PORT = 18999;
    private static int memDebugDefaultPort = 18900;

    DevicePreferences() {
    }

    protected static int getDebugPort() {
        return memDebugDefaultPort;
    }

    protected static void setDebugPort(int port) {
        memDebugDefaultPort = port;
    }
}


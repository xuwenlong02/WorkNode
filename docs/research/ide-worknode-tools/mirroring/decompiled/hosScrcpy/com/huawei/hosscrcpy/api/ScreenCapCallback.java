/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.hosscrcpy.api;

import java.nio.ByteBuffer;

public interface ScreenCapCallback {
    public void onData(ByteBuffer var1);

    public void onException(Throwable var1);

    public void onReady();
}


/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hdclib.ohos.client;

public abstract class CallBackReceiver {
    public abstract void processData(String var1);

    public void flush() {
    }

    public abstract void onThrowable(Exception var1);
}


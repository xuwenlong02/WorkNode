/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hdclib.ohos.client;

import com.huawei.deveco.hdclib.ohos.client.CallBackReceiver;

public abstract class CanCancelReceiver
extends CallBackReceiver {
    public abstract void cancel();

    public abstract boolean isCancelled();
}


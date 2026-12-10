/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.extensions.ExtensionPointName
 */
package com.huawei.deveco.hdclib.ohos.dfx;

import com.intellij.openapi.extensions.ExtensionPointName;

public interface NotifyListener {
    public static final ExtensionPointName<NotifyListener> EP = ExtensionPointName.create((String)"com.huawei.deveco.hdclib.ohos.utils.notifyListener");

    public void notifyHdcCommandException(String var1, String var2);
}


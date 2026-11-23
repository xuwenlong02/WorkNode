/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.extensions.ExtensionPointName
 */
package com.huawei.deveco.hos.login.extension;

import com.intellij.openapi.extensions.ExtensionPointName;

public interface LogoutActivity {
    public static final ExtensionPointName<LogoutActivity> EP = ExtensionPointName.create((String)"com.huawei.postLogoutSuccess");

    public void postLogoutSuccess();
}


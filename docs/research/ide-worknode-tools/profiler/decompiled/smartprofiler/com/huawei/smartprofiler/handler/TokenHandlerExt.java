/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 */
package com.huawei.smartprofiler.handler;

import com.intellij.openapi.project.Project;

public interface TokenHandlerExt {
    public String getToken();

    public Boolean hasLogin();

    public void login(Project var1);
}


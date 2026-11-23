/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hos.login.web;

public interface HttpRequestListener {
    public void requestStart();

    public void requestSuccessed(Object var1);

    public void requestFaild(String var1);
}


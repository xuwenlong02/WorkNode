/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hos.login.resource;

import com.huawei.deveco.hos.login.resource.ResourceBundleUtils;

public class IdePropertiesBase {
    private final ResourceBundleUtils bundle;

    public IdePropertiesBase(String path) {
        this.bundle = new ResourceBundleUtils(path);
    }

    public String getString(String key) {
        return this.bundle.getBundle().getString(key);
    }

    public boolean containsKey(String key) {
        return this.bundle.getBundle().containsKey(key);
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.reference.SoftReference
 */
package com.huawei.deveco.hos.login.resource;

import com.intellij.reference.SoftReference;
import java.lang.ref.Reference;
import java.util.ResourceBundle;

public class ResourceBundleUtils {
    private final String path;
    private Reference<ResourceBundle> messageBundle;

    public ResourceBundleUtils(String path) {
        this.path = path;
    }

    private ResourceBundle initBundle(String path) {
        ResourceBundle bundle = (ResourceBundle)SoftReference.dereference(this.messageBundle);
        if (bundle == null) {
            bundle = ResourceBundle.getBundle(path);
            this.messageBundle = new java.lang.ref.SoftReference<ResourceBundle>(bundle);
        }
        return bundle;
    }

    public ResourceBundle getBundle() {
        return this.initBundle(this.path);
    }

    public String getPath() {
        return this.path;
    }
}


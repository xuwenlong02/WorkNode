/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hos.login;

import com.huawei.deveco.hos.login.resource.ResourceBundleUtils;
import java.util.ResourceBundle;

public class CommonProperties {
    private static final ResourceBundleUtils BUNDLE = new ResourceBundleUtils("Common");

    public static String getProperty(String key) {
        return BUNDLE.getBundle().getString(key);
    }

    public static boolean getBoolean(String key) {
        ResourceBundle resBundle = BUNDLE.getBundle();
        if (resBundle.containsKey(key)) {
            return Boolean.parseBoolean(resBundle.getString(key));
        }
        return false;
    }
}


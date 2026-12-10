/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.DynamicBundle
 *  org.jetbrains.annotations.NonNls
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.hos.login.resource;

import com.intellij.DynamicBundle;
import org.jetbrains.annotations.NonNls;
import org.jetbrains.annotations.NotNull;

public class I18nBundle
extends DynamicBundle {
    public static final I18nBundle INSTANCE;
    @NonNls
    private static String i18nBundleName;

    private I18nBundle() {
        super(i18nBundleName);
    }

    public static String message(@NotNull String key, Object ... params) {
        if (key == null) {
            I18nBundle.$$$reportNull$$$0(0);
        }
        return INSTANCE.getMessage(key, params);
    }

    static {
        i18nBundleName = "messages.I18nBundle_en";
        if ("zh".equals(DynamicBundle.getLocale().getLanguage())) {
            i18nBundleName = "messages.I18nBundle_zh";
        }
        INSTANCE = new I18nBundle();
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "key", "com/huawei/deveco/hos/login/resource/I18nBundle", "message"));
    }
}


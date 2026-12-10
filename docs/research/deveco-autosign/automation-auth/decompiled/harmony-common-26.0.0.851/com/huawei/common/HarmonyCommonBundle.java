/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.DynamicBundle
 *  org.jetbrains.annotations.NonNls
 *  org.jetbrains.annotations.PropertyKey
 */
package com.huawei.common;

import com.intellij.DynamicBundle;
import org.jetbrains.annotations.NonNls;
import org.jetbrains.annotations.PropertyKey;

public final class HarmonyCommonBundle
extends DynamicBundle {
    @NonNls
    private static final String BUNDLE_NAME = "messages.HarmonyCommonBundle";
    private static final HarmonyCommonBundle INSTANCE = new HarmonyCommonBundle();

    private HarmonyCommonBundle() {
        super(BUNDLE_NAME);
    }

    public static String message(@PropertyKey(resourceBundle="messages.HarmonyCommonBundle") @PropertyKey(resourceBundle="messages.HarmonyCommonBundle") String key, Object ... params) {
        return INSTANCE.getMessage(key, params);
    }
}


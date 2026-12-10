/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.DynamicBundle
 *  org.jetbrains.annotations.Contract
 *  org.jetbrains.annotations.NonNls
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.PropertyKey
 */
package com.huawei.deveco.hdclib.ohos.utils;

import com.intellij.DynamicBundle;
import java.util.Locale;
import org.jetbrains.annotations.Contract;
import org.jetbrains.annotations.NonNls;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.PropertyKey;

public class HdcLibMessageBundle
extends DynamicBundle {
    @NonNls
    public static final HdcLibMessageBundle INSTANCE = new HdcLibMessageBundle();
    private static final String BUNDLE_NAME = "messages.HdcLibMessageBundle";

    private HdcLibMessageBundle() {
        super(BUNDLE_NAME);
    }

    public static String message(@NotNull @PropertyKey(resourceBundle="messages.HdcLibMessageBundle") @NotNull @PropertyKey(resourceBundle="messages.HdcLibMessageBundle") String key, Object ... params) {
        if (key == null) {
            HdcLibMessageBundle.$$$reportNull$$$0(0);
        }
        if (params == null) {
            HdcLibMessageBundle.$$$reportNull$$$0(1);
        }
        return INSTANCE.getMessage(key, params);
    }

    @Contract(pure=true)
    @NotNull
    public static String getBundleValue(@NotNull @PropertyKey(resourceBundle="messages.HdcLibMessageBundle") @NotNull @PropertyKey(resourceBundle="messages.HdcLibMessageBundle") String key, Object ... params) {
        if (key == null) {
            HdcLibMessageBundle.$$$reportNull$$$0(2);
        }
        if (params == null) {
            HdcLibMessageBundle.$$$reportNull$$$0(3);
        }
        String message = INSTANCE.getMessage(key, new Object[0]);
        String string = String.format(Locale.ENGLISH, message, params);
        if (string == null) {
            HdcLibMessageBundle.$$$reportNull$$$0(4);
        }
        return string;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 4 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "key";
                break;
            }
            case 1: 
            case 3: {
                objectArray2 = objectArray3;
                objectArray3[0] = "params";
                break;
            }
            case 4: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/deveco/hdclib/ohos/utils/HdcLibMessageBundle";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/deveco/hdclib/ohos/utils/HdcLibMessageBundle";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[1] = "getBundleValue";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "message";
                break;
            }
            case 2: 
            case 3: {
                objectArray = objectArray;
                objectArray[2] = "getBundleValue";
                break;
            }
            case 4: {
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 4 -> new IllegalStateException(string);
        };
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.DynamicBundle
 *  org.jetbrains.annotations.Nls
 *  org.jetbrains.annotations.NonNls
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.PropertyKey
 */
package com.huawei.deveco.screenmirroring.common.util;

import com.intellij.DynamicBundle;
import org.jetbrains.annotations.Nls;
import org.jetbrains.annotations.NonNls;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.PropertyKey;

public class KeyCodeMapBundle
extends DynamicBundle {
    @NonNls
    private static final String BUNDLE = "keycode.KeyCodeMapBundle";
    private static final KeyCodeMapBundle INSTANCE = new KeyCodeMapBundle();

    private KeyCodeMapBundle() {
        super(BUNDLE);
    }

    @NotNull
    @Nls
    public static String message(@NotNull @PropertyKey(resourceBundle="keycode.KeyCodeMapBundle") @NotNull @PropertyKey(resourceBundle="keycode.KeyCodeMapBundle") String key) {
        if (key == null) {
            KeyCodeMapBundle.$$$reportNull$$$0(0);
        }
        if (!INSTANCE.containsKey(key)) {
            return "";
        }
        String string = INSTANCE.getMessage(key, new Object[0]);
        if (string == null) {
            KeyCodeMapBundle.$$$reportNull$$$0(1);
        }
        return string;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 1 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "key";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/deveco/screenmirroring/common/util/KeyCodeMapBundle";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/deveco/screenmirroring/common/util/KeyCodeMapBundle";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[1] = "message";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "message";
                break;
            }
            case 1: {
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 1 -> new IllegalStateException(string);
        };
    }
}


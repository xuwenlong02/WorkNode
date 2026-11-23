/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.AbstractBundle
 *  com.intellij.reference.SoftReference
 *  org.jetbrains.annotations.NonNls
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.PropertyKey
 */
package com.huawei.deveco.projectmgmt.ohos.signature.common;

import com.intellij.AbstractBundle;
import com.intellij.reference.SoftReference;
import java.lang.ref.Reference;
import java.util.ResourceBundle;
import org.jetbrains.annotations.NonNls;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.PropertyKey;

public class OhosSignatureMgmtBundle {
    @NonNls
    private static final String BUNDLE_NAME = "OhosSignatureMgmtBundle";
    private static Reference<ResourceBundle> ourBundle;

    private static ResourceBundle getBundle() {
        ResourceBundle bundle = (ResourceBundle)SoftReference.dereference(ourBundle);
        if (bundle == null) {
            bundle = ResourceBundle.getBundle(BUNDLE_NAME);
            ourBundle = new java.lang.ref.SoftReference<ResourceBundle>(bundle);
        }
        return bundle;
    }

    public static String message(@NotNull @PropertyKey(resourceBundle="OhosSignatureMgmtBundle") @NotNull @PropertyKey(resourceBundle="OhosSignatureMgmtBundle") String key, Object ... params) {
        if (key == null) {
            OhosSignatureMgmtBundle.$$$reportNull$$$0(0);
        }
        if (params == null) {
            OhosSignatureMgmtBundle.$$$reportNull$$$0(1);
        }
        return AbstractBundle.message((ResourceBundle)OhosSignatureMgmtBundle.getBundle(), (String)key, (Object[])params);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[0] = "key";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[0] = "params";
                break;
            }
        }
        objectArray[1] = "com/huawei/deveco/projectmgmt/ohos/signature/common/OhosSignatureMgmtBundle";
        objectArray[2] = "message";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


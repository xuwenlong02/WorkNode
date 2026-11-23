/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.utils;

public final class StringUtils {
    private StringUtils() {
    }

    public static boolean isEmpty(CharSequence cs) {
        return cs == null || cs.length() == 0;
    }

    public static boolean containsIgnoreCase(String[] array, String str) {
        if (array == null) {
            return false;
        }
        for (String s : array) {
            if (s == null || !s.equalsIgnoreCase(str)) continue;
            return true;
        }
        return false;
    }
}


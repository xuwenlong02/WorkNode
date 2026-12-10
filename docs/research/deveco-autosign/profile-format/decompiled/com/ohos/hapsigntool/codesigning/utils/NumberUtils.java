/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.codesigning.utils;

public class NumberUtils {
    public static boolean isMultiple4K(long num) {
        return (num & 0xFFFL) == 0L;
    }
}


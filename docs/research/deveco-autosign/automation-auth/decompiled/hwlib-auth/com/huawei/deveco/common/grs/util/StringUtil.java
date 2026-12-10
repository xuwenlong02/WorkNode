/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.util;

public final class StringUtil {
    public static boolean isEmpty(String str) {
        return str == null || str.isEmpty();
    }

    public static String chars2Str(char[] chars) {
        StringBuilder sb = new StringBuilder(chars.length);
        for (char ch : chars) {
            sb.append(ch);
        }
        return sb.toString();
    }
}


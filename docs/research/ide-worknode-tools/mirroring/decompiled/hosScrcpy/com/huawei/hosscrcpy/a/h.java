/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.hosscrcpy.a;

import java.util.List;

public final class h {
    private static boolean d(String string) {
        int n2;
        if (string != null && (n2 = string.length()) != 0) {
            for (int i2 = 0; i2 < n2; ++i2) {
                if (Character.isWhitespace(string.charAt(i2))) continue;
                return false;
            }
        }
        return true;
    }

    public static boolean a(String string) {
        return !h.d(string);
    }

    public static boolean b(String string) {
        return string == null || string.isEmpty();
    }

    public static boolean c(String string) {
        return !h.b(string);
    }

    private static String a(List<String> list, String string) {
        if (list == null || list.isEmpty()) {
            return "";
        }
        StringBuilder stringBuilder = new StringBuilder();
        list.forEach(string2 -> stringBuilder.append((String)string2).append(string));
        return stringBuilder.substring(0, stringBuilder.lastIndexOf(string));
    }

    private static String e(String string) {
        if (string == null) {
            return "";
        }
        return string.replace("\r", "").replace("\n", "");
    }
}


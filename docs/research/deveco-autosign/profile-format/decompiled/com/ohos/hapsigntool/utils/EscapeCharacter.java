/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.utils;

public class EscapeCharacter {
    private static final int ESCAPE_STRING1_LEN = 1;
    private static final int ESCAPE_STRING2_LEN = 2;
    private static final int INTERCEPT1_LEN = 2;
    private static final int INTERCEPT2_LEN = 4;
    private static final int RADIX_NUM = 16;

    private EscapeCharacter() {
    }

    public static String unescape(String src) {
        StringBuilder tmp = new StringBuilder();
        tmp.ensureCapacity(src.length());
        int lastPos = 0;
        int pos = 0;
        while (lastPos < src.length()) {
            pos = src.indexOf(37, lastPos);
            if (pos == lastPos) {
                char ch;
                if (src.charAt(pos + 1) == 'u') {
                    ch = (char)Integer.parseInt(src.substring(pos + 2, pos + 2 + 4), 16);
                    tmp.append(ch);
                    lastPos = pos + 2 + 4;
                    continue;
                }
                ch = (char)Integer.parseInt(src.substring(pos + 1, pos + 1 + 2), 16);
                tmp.append(ch);
                lastPos = pos + 1 + 2;
                continue;
            }
            if (pos == -1) {
                tmp.append(src.substring(lastPos));
                lastPos = src.length();
                continue;
            }
            tmp.append(src.substring(lastPos, pos));
            lastPos = pos;
        }
        return tmp.toString();
    }
}


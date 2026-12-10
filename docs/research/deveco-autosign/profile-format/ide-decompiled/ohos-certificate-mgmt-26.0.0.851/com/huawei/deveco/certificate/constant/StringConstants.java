/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.certificate.constant;

import java.util.regex.Pattern;

public final class StringConstants {
    public static final String EMPTY_STR = "";
    public static final Pattern FULL_WIDTH_CHAR = FullWidthCharHolder.PATTERN;

    private static class FullWidthCharHolder {
        private static final Pattern PATTERN = Pattern.compile("[\\uFF00-\\uFFEF\\u3000]");

        private FullWidthCharHolder() {
        }
    }
}


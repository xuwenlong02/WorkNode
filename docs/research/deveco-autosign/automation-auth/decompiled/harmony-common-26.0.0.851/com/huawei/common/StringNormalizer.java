/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.common;

import java.text.Normalizer;

public class StringNormalizer {
    public static String normalize(String input) {
        if (input == null) {
            return null;
        }
        return Normalizer.normalize(input, Normalizer.Form.NFKC);
    }

    public static String normalizec(String input) {
        if (input == null) {
            return null;
        }
        return Normalizer.normalize(input, Normalizer.Form.NFC);
    }
}


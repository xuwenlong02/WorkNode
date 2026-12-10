/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.certificate.util;

import java.text.Normalizer;
import org.jetbrains.annotations.NotNull;

public class StringNormalizer {
    public static String normalize(String input) {
        if (input == null) {
            return "";
        }
        return Normalizer.normalize(input, Normalizer.Form.NFKC);
    }

    public static String encodeLeftAngleBrackets(@NotNull String content) {
        if (content == null) {
            StringNormalizer.$$$reportNull$$$0(0);
        }
        return content.replace("<", "&lt");
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "content", "com/huawei/deveco/certificate/util/StringNormalizer", "encodeLeftAngleBrackets"));
    }
}


/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.utils;

import com.ohos.hapsigntool.error.CustomException;
import com.ohos.hapsigntool.error.ERROR;

public final class ValidateUtils {
    private ValidateUtils() {
    }

    public static void throwIfNotMatches(boolean isMatch, ERROR error, String errorMsg) throws CustomException {
        if (!isMatch) {
            CustomException.throwException(error, errorMsg);
        }
    }

    public static void throwIfMatches(boolean isMatch, ERROR error, String errorMsg) throws CustomException {
        ValidateUtils.throwIfNotMatches(!isMatch, error, errorMsg);
    }
}


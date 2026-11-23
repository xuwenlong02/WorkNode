/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.error;

import com.ohos.hapsigntool.error.ERROR;

public class CustomException
extends RuntimeException {
    private ERROR error;
    private String message;

    CustomException(ERROR error, String message) {
        super(message);
        this.error = error;
        this.message = message;
    }

    public static void throwException(ERROR error, String message) {
        throw new CustomException(error, message);
    }

    public ERROR getError() {
        return this.error;
    }

    public void setError(ERROR error) {
        this.error = error;
    }

    @Override
    public String getMessage() {
        return this.message;
    }

    public void setMessage(String message) {
        this.message = message;
    }
}


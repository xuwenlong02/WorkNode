/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.codesigning.exception;

public class VerifyCodeSignException
extends Exception {
    private static final long serialVersionUID = -8922730964374794468L;

    public VerifyCodeSignException(String message) {
        super(message);
    }

    public VerifyCodeSignException(String message, Throwable cause) {
        super(message, cause);
    }
}


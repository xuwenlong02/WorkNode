/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.codesigning.exception;

public class CodeSignException
extends Exception {
    private static final long serialVersionUID = -281871003709431259L;

    public CodeSignException(String message) {
        super(message);
    }

    public CodeSignException(String message, Throwable cause) {
        super(message, cause);
    }
}


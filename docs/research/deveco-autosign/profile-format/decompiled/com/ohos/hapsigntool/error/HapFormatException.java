/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.error;

import com.ohos.hapsigntool.error.SignatureException;

public class HapFormatException
extends SignatureException {
    private static final long serialVersionUID = -8095203467304334741L;
    private static final int HAP_FORMAT_ERROR = 20001;

    public HapFormatException(String message) {
        super(20001, message);
    }

    public HapFormatException(String message, Throwable cause) {
        super(20001, message, cause);
    }

    public HapFormatException(int errorCode, String message) {
        super(errorCode, message);
    }

    public HapFormatException(int errorCode, String message, Throwable cause) {
        super(errorCode, message, cause);
    }
}


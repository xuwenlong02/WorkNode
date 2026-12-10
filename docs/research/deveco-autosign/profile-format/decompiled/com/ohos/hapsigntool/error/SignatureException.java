/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.error;

public class SignatureException
extends Exception {
    private static final long serialVersionUID = 1L;
    private int errorCode;

    public SignatureException(String message) {
        super(message);
    }

    public SignatureException(int errorCode, String message) {
        super(message);
        this.errorCode = errorCode;
    }

    public SignatureException(int errorCode, String message, Throwable cause) {
        super(message, cause);
        this.errorCode = errorCode;
    }

    public SignatureException(String message, Throwable cause) {
        super(message, cause);
    }

    @Override
    public String getMessage() {
        StringBuilder sb = new StringBuilder();
        sb.append("{");
        sb.append("errorcode:");
        sb.append(this.errorCode);
        sb.append(",");
        sb.append("message:");
        sb.append(super.getMessage());
        sb.append("}");
        return sb.toString();
    }
}


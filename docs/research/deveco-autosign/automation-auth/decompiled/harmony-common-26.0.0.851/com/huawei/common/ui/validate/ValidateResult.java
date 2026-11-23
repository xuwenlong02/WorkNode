/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.common.ui.validate;

import com.huawei.common.ui.validate.Severity;

public class ValidateResult {
    private final Severity severity;
    private final String message;

    public ValidateResult(Severity severity, String message) {
        this.severity = severity;
        this.message = message;
    }

    public static ValidateResult error(String error) {
        return new ValidateResult(Severity.ERROR, error);
    }

    public static ValidateResult info(String info) {
        return new ValidateResult(Severity.INFO, info);
    }

    public static ValidateResult warn(String warn) {
        return new ValidateResult(Severity.WARNING, warn);
    }

    public static ValidateResult correct(String msg) {
        return new ValidateResult(Severity.OK, msg);
    }

    public static ValidateResult correct() {
        return new ValidateResult(Severity.OK, "");
    }

    public Severity getSeverity() {
        return this.severity;
    }

    public String getMessage() {
        return this.message;
    }
}


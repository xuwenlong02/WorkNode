/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

public class CapabilitySubmitResult {
    private boolean success;
    private String errorMessage;

    public CapabilitySubmitResult() {
        this(false, "");
    }

    public CapabilitySubmitResult(boolean success, String errorMessage) {
        this.success = success;
        this.errorMessage = errorMessage != null ? errorMessage : "";
    }

    public static CapabilitySubmitResult successResult() {
        return new CapabilitySubmitResult(true, "");
    }

    public static CapabilitySubmitResult failureResult(String errorMessage) {
        return new CapabilitySubmitResult(false, errorMessage);
    }

    public boolean isSuccess() {
        return this.success;
    }

    public void setSuccess(boolean success) {
        this.success = success;
    }

    public String getErrorMessage() {
        return this.errorMessage;
    }

    public void setErrorMessage(String errorMessage) {
        this.errorMessage = errorMessage != null ? errorMessage : "";
    }
}


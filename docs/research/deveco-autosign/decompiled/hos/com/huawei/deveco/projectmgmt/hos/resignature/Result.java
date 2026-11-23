/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

public class Result<T> {
    private final boolean success;
    private final T data;
    private final String errorMessage;
    private int failedState = 0;
    private boolean ifUploadSymbol = false;

    private Result(boolean success, T data, String errorMessage) {
        this(success, data, errorMessage, 0);
    }

    private Result(boolean success, T data, String errorMessage, int failedState) {
        this.success = success;
        this.data = data;
        this.errorMessage = errorMessage == null ? "" : errorMessage;
        this.failedState = failedState;
    }

    private Result(boolean success, T data, String errorMessage, boolean ifUploadSymbol) {
        this.success = success;
        this.data = data;
        this.errorMessage = errorMessage == null ? "" : errorMessage;
        this.ifUploadSymbol = ifUploadSymbol;
    }

    public static <T> Result<T> success(T data) {
        return new Result<T>(true, data, null);
    }

    public static <T> Result<T> success(T data, boolean ifUploadSymbol) {
        return new Result<T>(true, data, null, ifUploadSymbol);
    }

    public static <T> Result<T> failure(String errorMessage, int failedState) {
        return new Result<Object>(false, null, errorMessage, failedState);
    }

    public static <T> Result<T> failure(String errorMessage) {
        return new Result<Object>(false, null, errorMessage, 1);
    }

    public boolean isSuccess() {
        return this.success;
    }

    public T getData() {
        return this.data;
    }

    public String getErrorMessage() {
        return this.errorMessage;
    }

    public int getFailedState() {
        return this.failedState;
    }

    public boolean getIfUploadSymbol() {
        return this.ifUploadSymbol;
    }
}


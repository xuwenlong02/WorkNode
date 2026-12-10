/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class CreateCerResp<T> {
    private boolean success;
    @Nullable
    private T data;
    @Nullable
    private String error;

    public CreateCerResp() {
    }

    public CreateCerResp(boolean success, @Nullable T data, @Nullable String error) {
        if (success && error != null) {
            throw new IllegalArgumentException("Invalid CreateCerResp state: error must be null when success=true");
        }
        if (!success && error == null) {
            throw new IllegalArgumentException("Invalid CreateCerResp state: error must not be null when success=false");
        }
        this.success = success;
        this.data = data;
        this.error = error;
    }

    public static <T> CreateCerResp<T> ok(@Nullable T data) {
        return new CreateCerResp<T>(true, data, null);
    }

    public static <T> CreateCerResp<T> fail(@NotNull String message) {
        if (message == null) {
            CreateCerResp.$$$reportNull$$$0(0);
        }
        return new CreateCerResp<Object>(false, null, message);
    }

    public boolean isSuccess() {
        return this.success;
    }

    @Nullable
    public T getData() {
        return this.data;
    }

    @Nullable
    public String getError() {
        return this.error;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "message", "com/huawei/deveco/projectmgmt/hos/resignature/CreateCerResp", "fail"));
    }
}


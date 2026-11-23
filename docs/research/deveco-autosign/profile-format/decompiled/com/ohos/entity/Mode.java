/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.entity;

public enum Mode {
    LOCAL_SIGN("localSign"),
    REMOTE_SIGN("remoteSign");

    private final String value;

    private Mode(String value) {
        this.value = value;
    }

    public String getValue() {
        return this.value;
    }
}


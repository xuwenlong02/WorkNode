/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.entity;

public enum SignCode {
    OPEN("1"),
    CLOSE("0");

    private final String value;

    private SignCode(String value) {
        this.value = value;
    }

    public String getValue() {
        return this.value;
    }
}


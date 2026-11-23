/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.entity;

public enum ProFileSigned {
    SIGNED("1"),
    UNSIGNED("0");

    private final String value;

    private ProFileSigned(String value) {
        this.value = value;
    }

    public String getValue() {
        return this.value;
    }
}


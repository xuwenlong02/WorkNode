/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.entity;

public enum InForm {
    ZIP("zip"),
    ELF("elf"),
    BIN("bin");

    private final String value;

    private InForm(String value) {
        this.value = value;
    }

    public String getValue() {
        return this.value;
    }
}


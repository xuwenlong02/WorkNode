/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hos.login.util;

public enum UpdateType {
    UPDATE_CHECK("1"),
    UPDATE("2");

    private String name;

    private UpdateType(String name) {
        this.name = name;
    }

    public String toString() {
        return this.name;
    }
}


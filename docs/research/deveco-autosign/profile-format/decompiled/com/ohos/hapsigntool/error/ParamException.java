/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.error;

public class ParamException
extends Exception {
    public ParamException(String key) {
        super("param " + key + " is null");
    }

    public ParamException(String key, String message) {
        super("param " + key + " " + message);
    }
}


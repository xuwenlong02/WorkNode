/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hdclib.ohos.client;

public class ShellCommandException
extends Exception {
    private static final long serialVersionUID = 1L;
    private final boolean isShellSend;

    ShellCommandException(String message) {
        super(message);
        this.isShellSend = "[Fail]ExecuteCommand need connect-key?".equals(message);
    }
}


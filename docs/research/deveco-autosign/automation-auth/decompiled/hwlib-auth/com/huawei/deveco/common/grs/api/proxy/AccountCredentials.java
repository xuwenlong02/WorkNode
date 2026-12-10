/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.api.proxy;

import java.util.Arrays;

public class AccountCredentials {
    private final String username;
    private final char[] password;

    public AccountCredentials(String username, char[] password) {
        this.username = username;
        this.password = password != null ? Arrays.copyOf(password, password.length) : null;
    }

    public String getUsername() {
        return this.username;
    }

    public char[] getPassword() {
        return this.password != null ? Arrays.copyOf(this.password, this.password.length) : this.password;
    }
}


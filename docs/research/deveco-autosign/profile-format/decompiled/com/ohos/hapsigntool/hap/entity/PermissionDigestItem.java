/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.entity;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.util.Objects;

public class PermissionDigestItem {
    private final int type;
    private final byte[] digest;

    public PermissionDigestItem(int type, byte[] digest) {
        Objects.requireNonNull(digest, "digest can not be null");
        this.type = type;
        this.digest = digest;
    }

    public byte[] toByteArray() throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream(this.digest.length + 4);
        out.write(this.type & 0xFF);
        out.write(this.type >>> 8 & 0xFF);
        out.write(this.type >>> 16 & 0xFF);
        out.write(this.type >>> 24 & 0xFF);
        out.write(this.digest);
        return out.toByteArray();
    }

    public byte[] getDigest() {
        return (byte[])this.digest.clone();
    }

    public int getType() {
        return this.type;
    }
}


/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.entity;

public class SigningBlock {
    private int type;
    private int length;
    private byte[] value;
    private int offset;

    public SigningBlock(int type, byte[] value) {
        this.type = type;
        this.length = value.length;
        this.value = value;
    }

    public SigningBlock(int type, byte[] value, int offset) {
        this.type = type;
        this.length = value.length;
        this.value = value;
        this.offset = offset;
    }

    public int getType() {
        return this.type;
    }

    public int getLength() {
        return this.length;
    }

    public byte[] getValue() {
        return this.value;
    }

    public int getOffset() {
        return this.offset;
    }
}


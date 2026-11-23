/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.entity;

class SignContentHash {
    private static final int CONTENT_HEAD_SIZE = 8;
    protected char type;
    protected char tag;
    protected short algId;
    protected int length;
    protected byte[] hash;
    protected int contentHashLen;

    SignContentHash(char type, char tag, short algId, int length, byte[] hash) {
        this.type = type;
        this.tag = tag;
        this.algId = algId;
        this.length = length;
        this.hash = hash;
        this.contentHashLen = 8 + this.hash.length;
    }
}


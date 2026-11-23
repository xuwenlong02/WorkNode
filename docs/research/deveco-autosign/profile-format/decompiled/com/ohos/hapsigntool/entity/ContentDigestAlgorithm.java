/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.entity;

public enum ContentDigestAlgorithm {
    SHA256("SHA-256", 32),
    SHA384("SHA-384", 48),
    SHA512("SHA-512", 64);

    private String digestAlgorithm;
    private int digestOutputByteSize;

    private ContentDigestAlgorithm(String digestAlgorithm, int digestOutputByteSize) {
        this.digestAlgorithm = digestAlgorithm;
        this.digestOutputByteSize = digestOutputByteSize;
    }

    public String getDigestAlgorithm() {
        return this.digestAlgorithm;
    }

    public int getDigestOutputByteSize() {
        return this.digestOutputByteSize;
    }
}


/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.codesigning.fsverity;

public enum FsVerityHashAlgorithm {
    SHA256(1, "SHA-256", 32),
    SHA512(2, "SHA-512", 64);

    private final byte id;
    private final String hashAlgorithm;
    private final int outputByteSize;

    private FsVerityHashAlgorithm(byte id, String hashAlgorithm, int outputByteSize) {
        this.id = id;
        this.hashAlgorithm = hashAlgorithm;
        this.outputByteSize = outputByteSize;
    }

    public byte getId() {
        return this.id;
    }

    public String getHashAlgorithm() {
        return this.hashAlgorithm;
    }

    public int getOutputByteSize() {
        return this.outputByteSize;
    }
}


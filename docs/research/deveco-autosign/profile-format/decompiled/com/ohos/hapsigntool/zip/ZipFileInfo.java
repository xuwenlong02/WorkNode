/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.zip;

import java.nio.ByteBuffer;

public class ZipFileInfo {
    private final long centralDirectoryOffset;
    private final int centralDirectorySize;
    private final int centralDirectoryEntryCount;
    private final long eocdOffset;
    private final ByteBuffer eocd;

    public ZipFileInfo(long centralDirectoryOffset, int centralDirectorySize, int centralDirectoryEntryCount, long eocdOffset, ByteBuffer eocd) {
        this.centralDirectoryOffset = centralDirectoryOffset;
        this.centralDirectorySize = centralDirectorySize;
        this.centralDirectoryEntryCount = centralDirectoryEntryCount;
        this.eocdOffset = eocdOffset;
        this.eocd = eocd;
    }

    public long getCentralDirectoryOffset() {
        return this.centralDirectoryOffset;
    }

    public int getCentralDirectorySize() {
        return this.centralDirectorySize;
    }

    public int getCentralDirectoryEntryCount() {
        return this.centralDirectoryEntryCount;
    }

    public long getEocdOffset() {
        return this.eocdOffset;
    }

    public ByteBuffer getEocd() {
        return this.eocd;
    }
}


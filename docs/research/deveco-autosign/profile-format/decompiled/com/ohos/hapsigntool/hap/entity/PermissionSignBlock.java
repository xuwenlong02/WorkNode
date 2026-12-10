/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.entity;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.Objects;

public class PermissionSignBlock {
    private static final int HEADER_SIZE = 18;
    private final long magicNumber;
    private final int signAlgId;
    private final byte[] digestContents;
    private final short digestCount;

    public PermissionSignBlock(int signAlgId, byte[] digestContents, int digestCount, long magicNumber) {
        Objects.requireNonNull(digestContents, "digestContents can not be null");
        if (digestCount > Short.MAX_VALUE || digestCount < 0) {
            throw new IllegalArgumentException("digestCount " + digestCount + " out of range");
        }
        this.signAlgId = signAlgId;
        this.digestContents = digestContents;
        this.digestCount = (short)digestCount;
        this.magicNumber = magicNumber;
    }

    public byte[] toByteArray() throws IOException {
        int size = 18 + this.digestContents.length;
        if (size < 0) {
            throw new IOException("Permission signing block size '" + size + "' out of range.");
        }
        ByteBuffer byteBuffer = ByteBuffer.allocate(size).order(ByteOrder.LITTLE_ENDIAN);
        byteBuffer.putLong(this.magicNumber);
        byteBuffer.putInt(this.signAlgId);
        byteBuffer.putInt(this.digestContents.length);
        byteBuffer.putShort(this.digestCount);
        byteBuffer.put(this.digestContents);
        if (byteBuffer.hasArray()) {
            return byteBuffer.array();
        }
        byteBuffer.flip();
        byte[] result = new byte[byteBuffer.remaining()];
        byteBuffer.get(result);
        return result;
    }
}


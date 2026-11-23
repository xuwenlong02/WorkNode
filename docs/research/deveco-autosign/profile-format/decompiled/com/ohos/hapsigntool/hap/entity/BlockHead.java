/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.entity;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;

public class BlockHead {
    public static final int BLOCK_LEN = 8;
    public static final int ELF_BLOCK_LEN = 12;
    private static final int BIT_SIZE = 8;
    private static final int DOUBLE_BIT_SIZE = 16;
    private static final int TRIPLE_BIT_SIZE = 24;

    public static int getBlockLen() {
        return 8;
    }

    public static int getElfBlockLen() {
        return 12;
    }

    public static byte[] getBlockHead(char type, char tag, short length, int offset) {
        return new byte[]{(byte)type, (byte)tag, (byte)(length >> 8 & 0xFF), (byte)(length & 0xFF), (byte)(offset >> 24 & 0xFF), (byte)(offset >> 16 & 0xFF), (byte)(offset >> 8 & 0xFF), (byte)(offset & 0xFF)};
    }

    public static byte[] getBlockHeadLittleEndian(char type, char tag, int length, int offset) {
        ByteBuffer bf = ByteBuffer.allocate(12).order(ByteOrder.LITTLE_ENDIAN);
        bf.putChar(type);
        bf.putChar(tag);
        bf.putInt(length);
        bf.putInt(offset);
        return bf.array();
    }
}


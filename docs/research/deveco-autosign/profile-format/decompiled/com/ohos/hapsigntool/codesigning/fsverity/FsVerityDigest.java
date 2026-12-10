/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.codesigning.fsverity;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;

public class FsVerityDigest {
    private static final String FSVERITY_DIGEST_MAGIC = "FSVerity";
    private static final int DIGEST_HEADER_SIZE = 12;

    public static byte[] getFsVerityDigest(byte algoID, byte[] digest) {
        int size = 12 + digest.length;
        ByteBuffer buffer = ByteBuffer.allocate(size).order(ByteOrder.LITTLE_ENDIAN);
        buffer.put(FSVERITY_DIGEST_MAGIC.getBytes(StandardCharsets.UTF_8));
        buffer.putShort(algoID);
        buffer.putShort((short)digest.length);
        buffer.put(digest);
        return buffer.array();
    }
}


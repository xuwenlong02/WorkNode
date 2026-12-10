/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.zip;

import com.ohos.hapsigntool.zip.ZipDataOutput;
import java.io.IOException;
import java.nio.ByteBuffer;

public interface ZipDataInput {
    public long size();

    public void copyTo(long var1, long var3, ZipDataOutput var5) throws IOException;

    public void copyTo(long var1, int var3, ByteBuffer var4) throws IOException;

    public ByteBuffer createByteBuffer(long var1, int var3) throws IOException;

    public ZipDataInput slice(long var1, long var3);
}


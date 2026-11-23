/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.zip;

import java.io.IOException;
import java.nio.ByteBuffer;

public interface ZipDataOutput {
    public void write(byte[] var1, int var2, int var3) throws IOException;

    public void write(ByteBuffer var1) throws IOException;
}


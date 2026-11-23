/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.codesigning.datastructure;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.Locale;

public class Extension {
    public static final int EXTENSION_HEADER_SIZE = 8;
    private final int type;
    private int size;

    public Extension(int type, int size) {
        this.type = type;
        this.size = size;
    }

    public int size() {
        return 8;
    }

    public void setSize(int size) {
        this.size = size;
    }

    public boolean isType(int type) {
        return this.type == type;
    }

    public byte[] toByteArray() {
        ByteBuffer bf = ByteBuffer.allocate(8).order(ByteOrder.LITTLE_ENDIAN);
        bf.putInt(this.type);
        bf.putInt(this.size);
        return bf.array();
    }

    public String toString() {
        return String.format(Locale.ROOT, "Extension: type[%d], size[%d]", this.type, this.size);
    }
}


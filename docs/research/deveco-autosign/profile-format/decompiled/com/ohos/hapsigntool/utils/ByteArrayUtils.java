/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.utils;

public class ByteArrayUtils {
    private static final int BIT_SIZE = 8;
    private static final int DOUBLE_BIT_SIZE = 16;
    private static final int TRIPLE_BIT_SIZE = 24;
    private static final int HALF_INTEGER_BYTES = 2;

    private ByteArrayUtils() {
    }

    public static int insertIntToByteArray(byte[] desByte, int index, int num) {
        if (desByte == null) {
            return -1;
        }
        if (index + 4 > desByte.length) {
            return -1;
        }
        int pos = index;
        desByte[pos] = (byte)(num >> 24 & 0xFF);
        desByte[++pos] = (byte)(num >> 16 & 0xFF);
        desByte[++pos] = (byte)(num >> 8 & 0xFF);
        desByte[++pos] = (byte)(num & 0xFF);
        return ++pos;
    }

    public static int insertShortToByteArray(byte[] desByte, int desByteLen, int index, short num) {
        if (desByte == null) {
            return -1;
        }
        if (index + 2 > desByteLen) {
            return -1;
        }
        int pos = index;
        desByte[pos] = (byte)(num >> 8 & 0xFF);
        desByte[++pos] = (byte)(num & 0xFF);
        return ++pos;
    }

    public static int insertByteToByteArray(byte[] des, int start, byte[] src, int srcLen) {
        if (src.length < srcLen) {
            return -1;
        }
        System.arraycopy(src, 0, des, start, srcLen);
        return start + srcLen;
    }

    public static int insertCharToByteArray(byte[] des, int start, char[] src) {
        if (des == null) {
            return -1;
        }
        if (start > des.length - src.length) {
            return -1;
        }
        for (int i = 0; i < src.length; ++i) {
            des[i + start] = (byte)src[i];
        }
        return start + src.length;
    }
}


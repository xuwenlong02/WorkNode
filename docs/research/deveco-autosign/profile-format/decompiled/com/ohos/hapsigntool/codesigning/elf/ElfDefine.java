/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.codesigning.elf;

public interface ElfDefine {
    public static final byte ELF_32_CLASS = 1;
    public static final byte ELF_64_CLASS = 2;
    public static final byte ELF_DATA_2_LSB = 1;
    public static final byte ELF_DATA_2_MSB = 2;
    public static final int ELF_PHEADER_32_LEN = 32;
    public static final int ELF_PHEADER_64_LEN = 56;
    public static final int EI_NIDENT_LEN = 16;
    public static final int ELF_HEADER_32_LEN = 52;
    public static final int ELF_HEADER_64_LEN = 64;
}


/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.entity;

public class ElfBlockData {
    int blockNum;
    int blockStart;

    public ElfBlockData(int blockNum, int blockStart) {
        this.blockNum = blockNum;
        this.blockStart = blockStart;
    }

    public int getBlockNum() {
        return this.blockNum;
    }

    public void setBlockNum(int blockNum) {
        this.blockNum = blockNum;
    }

    public int getBlockStart() {
        return this.blockStart;
    }

    public void setBlockStart(int blockStart) {
        this.blockStart = blockStart;
    }
}


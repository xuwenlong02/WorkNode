/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.entity;

import com.ohos.hapsigntool.utils.FileUtils;

public class SignBlockData {
    private char type;
    private byte[] blockHead;
    private byte[] signData;
    private String signFile;
    private long len;
    private boolean isByte;

    public SignBlockData(byte[] signData, char type) {
        this.signData = signData;
        this.type = type;
        this.len = signData == null ? 0L : (long)signData.length;
        this.isByte = true;
    }

    public SignBlockData(String signFile, char type) {
        this.signFile = signFile;
        this.type = type;
        this.len = FileUtils.getFileLen(signFile);
        this.isByte = false;
    }

    public char getType() {
        return this.type;
    }

    public void setType(char type) {
        this.type = type;
    }

    public byte[] getBlockHead() {
        return this.blockHead;
    }

    public void setBlockHead(byte[] blockHead) {
        this.blockHead = blockHead;
    }

    public byte[] getSignData() {
        return this.signData;
    }

    public void setSignData(byte[] signData) {
        this.signData = signData;
    }

    public String getSignFile() {
        return this.signFile;
    }

    public void setSignFile(String signFile) {
        this.signFile = signFile;
    }

    public long getLen() {
        return this.len;
    }

    public void setLen(long len) {
        this.len = len;
    }

    public boolean isByte() {
        return this.isByte;
    }

    public void setByte(boolean isByte) {
        this.isByte = isByte;
    }
}


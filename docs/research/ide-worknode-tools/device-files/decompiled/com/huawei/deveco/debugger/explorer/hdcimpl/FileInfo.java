/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.debugger.explorer.hdcimpl;

public enum FileInfo {
    PERMISSIONS("permission", 0),
    FILE_NUM("file num", 1),
    OWNER("owner", 2),
    GROUP("group", 3),
    SIZE("size", 4),
    DATE("date", 5),
    TIME("time", 6),
    NAME("name", 7);

    private final String info;
    private final int index;

    private FileInfo(String info, int index) {
        this.info = info;
        this.index = index;
    }

    public int getIndex() {
        return this.index;
    }
}


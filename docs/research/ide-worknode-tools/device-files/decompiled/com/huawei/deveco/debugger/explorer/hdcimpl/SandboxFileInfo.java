/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.debugger.explorer.hdcimpl;

public enum SandboxFileInfo {
    PERMISSIONS("permission", 0),
    FILE_NUM("file num", 1),
    OWNER("owner", 2),
    GROUP("group", 3),
    SIZE("size", 4),
    MONTH("month", 5),
    DATE("date", 6),
    TIME("time", 7),
    NAME("name", 8);

    private final String info;
    private final int index;

    private SandboxFileInfo(String info, int index) {
        this.info = info;
        this.index = index;
    }

    public int getIndex() {
        return this.index;
    }
}


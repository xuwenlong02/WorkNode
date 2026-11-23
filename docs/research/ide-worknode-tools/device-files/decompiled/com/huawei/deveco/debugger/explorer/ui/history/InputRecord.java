/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.util.xmlb.annotations.Tag
 */
package com.huawei.deveco.debugger.explorer.ui.history;

import com.intellij.util.xmlb.annotations.Tag;

@Tag(value="pathRecord")
public class InputRecord {
    private String text;
    private boolean favorite;
    private long createTime;

    public InputRecord() {
    }

    public InputRecord(String text) {
        this.text = text;
        this.createTime = System.currentTimeMillis();
    }

    public String getText() {
        return this.text;
    }

    public boolean isFavorite() {
        return this.favorite;
    }

    public void setFavorite(boolean favorite) {
        this.favorite = favorite;
    }

    public long getCreateTime() {
        return this.createTime;
    }

    public void setText(String text) {
        this.text = text;
    }

    public void setCreateTime(long createTime) {
        this.createTime = createTime;
    }
}


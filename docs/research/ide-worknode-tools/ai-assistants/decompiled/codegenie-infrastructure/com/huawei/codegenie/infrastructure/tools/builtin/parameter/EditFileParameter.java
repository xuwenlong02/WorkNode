/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.annotation.JSONField
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.tools.builtin.parameter;

import com.alibaba.fastjson2.annotation.JSONField;
import lombok.Generated;

public class EditFileParameter {
    @JSONField(name="file_path")
    private String filePath;
    @JSONField(name="old_string")
    private String oldString;
    @JSONField(name="new_string")
    private String newString;
    @JSONField(name="replace_all", defaultValue="false")
    private Boolean replaceAll;

    @Generated
    public EditFileParameter() {
    }

    @Generated
    public String getFilePath() {
        return this.filePath;
    }

    @Generated
    public String getOldString() {
        return this.oldString;
    }

    @Generated
    public String getNewString() {
        return this.newString;
    }

    @Generated
    public Boolean getReplaceAll() {
        return this.replaceAll;
    }

    @Generated
    public void setFilePath(String filePath) {
        this.filePath = filePath;
    }

    @Generated
    public void setOldString(String oldString) {
        this.oldString = oldString;
    }

    @Generated
    public void setNewString(String newString) {
        this.newString = newString;
    }

    @Generated
    public void setReplaceAll(Boolean replaceAll) {
        this.replaceAll = replaceAll;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof EditFileParameter)) {
            return false;
        }
        EditFileParameter other = (EditFileParameter)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Boolean this$replaceAll = this.getReplaceAll();
        Boolean other$replaceAll = other.getReplaceAll();
        if (this$replaceAll == null ? other$replaceAll != null : !((Object)this$replaceAll).equals(other$replaceAll)) {
            return false;
        }
        String this$filePath = this.getFilePath();
        String other$filePath = other.getFilePath();
        if (this$filePath == null ? other$filePath != null : !this$filePath.equals(other$filePath)) {
            return false;
        }
        String this$oldString = this.getOldString();
        String other$oldString = other.getOldString();
        if (this$oldString == null ? other$oldString != null : !this$oldString.equals(other$oldString)) {
            return false;
        }
        String this$newString = this.getNewString();
        String other$newString = other.getNewString();
        return !(this$newString == null ? other$newString != null : !this$newString.equals(other$newString));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof EditFileParameter;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Boolean $replaceAll = this.getReplaceAll();
        result = result * 59 + ($replaceAll == null ? 43 : ((Object)$replaceAll).hashCode());
        String $filePath = this.getFilePath();
        result = result * 59 + ($filePath == null ? 43 : $filePath.hashCode());
        String $oldString = this.getOldString();
        result = result * 59 + ($oldString == null ? 43 : $oldString.hashCode());
        String $newString = this.getNewString();
        result = result * 59 + ($newString == null ? 43 : $newString.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "EditFileParameter(filePath=" + this.getFilePath() + ", oldString=" + this.getOldString() + ", newString=" + this.getNewString() + ", replaceAll=" + this.getReplaceAll() + ")";
    }
}


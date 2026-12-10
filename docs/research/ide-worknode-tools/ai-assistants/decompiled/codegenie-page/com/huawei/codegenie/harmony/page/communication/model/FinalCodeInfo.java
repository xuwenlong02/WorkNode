/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONArray
 *  lombok.Generated
 */
package com.huawei.codegenie.harmony.page.communication.model;

import com.alibaba.fastjson2.JSONArray;
import lombok.Generated;

public class FinalCodeInfo {
    private JSONArray configFiles;
    private JSONArray codeFiles;
    private String name;

    @Generated
    public JSONArray getConfigFiles() {
        return this.configFiles;
    }

    @Generated
    public JSONArray getCodeFiles() {
        return this.codeFiles;
    }

    @Generated
    public String getName() {
        return this.name;
    }

    @Generated
    public void setConfigFiles(JSONArray configFiles) {
        this.configFiles = configFiles;
    }

    @Generated
    public void setCodeFiles(JSONArray codeFiles) {
        this.codeFiles = codeFiles;
    }

    @Generated
    public void setName(String name) {
        this.name = name;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof FinalCodeInfo)) {
            return false;
        }
        FinalCodeInfo other = (FinalCodeInfo)o;
        if (!other.canEqual(this)) {
            return false;
        }
        JSONArray this$configFiles = this.getConfigFiles();
        JSONArray other$configFiles = other.getConfigFiles();
        if (this$configFiles == null ? other$configFiles != null : !this$configFiles.equals(other$configFiles)) {
            return false;
        }
        JSONArray this$codeFiles = this.getCodeFiles();
        JSONArray other$codeFiles = other.getCodeFiles();
        if (this$codeFiles == null ? other$codeFiles != null : !this$codeFiles.equals(other$codeFiles)) {
            return false;
        }
        String this$name = this.getName();
        String other$name = other.getName();
        return !(this$name == null ? other$name != null : !this$name.equals(other$name));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof FinalCodeInfo;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        JSONArray $configFiles = this.getConfigFiles();
        result = result * 59 + ($configFiles == null ? 43 : $configFiles.hashCode());
        JSONArray $codeFiles = this.getCodeFiles();
        result = result * 59 + ($codeFiles == null ? 43 : $codeFiles.hashCode());
        String $name = this.getName();
        result = result * 59 + ($name == null ? 43 : $name.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "FinalCodeInfo(configFiles=" + String.valueOf(this.getConfigFiles()) + ", codeFiles=" + String.valueOf(this.getCodeFiles()) + ", name=" + this.getName() + ")";
    }

    @Generated
    public FinalCodeInfo(JSONArray configFiles, JSONArray codeFiles, String name) {
        this.configFiles = configFiles;
        this.codeFiles = codeFiles;
        this.name = name;
    }

    @Generated
    public FinalCodeInfo() {
    }
}


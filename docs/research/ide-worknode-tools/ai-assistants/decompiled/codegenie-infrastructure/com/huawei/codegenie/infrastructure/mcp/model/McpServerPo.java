/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.mcp.model;

import java.time.LocalDateTime;
import lombok.Generated;

public class McpServerPo {
    private String serverName;
    private String info;
    private LocalDateTime createdTime;

    @Generated
    public String getServerName() {
        return this.serverName;
    }

    @Generated
    public String getInfo() {
        return this.info;
    }

    @Generated
    public LocalDateTime getCreatedTime() {
        return this.createdTime;
    }

    @Generated
    public void setServerName(String serverName) {
        this.serverName = serverName;
    }

    @Generated
    public void setInfo(String info) {
        this.info = info;
    }

    @Generated
    public void setCreatedTime(LocalDateTime createdTime) {
        this.createdTime = createdTime;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof McpServerPo)) {
            return false;
        }
        McpServerPo other = (McpServerPo)o;
        if (!other.canEqual(this)) {
            return false;
        }
        String this$serverName = this.getServerName();
        String other$serverName = other.getServerName();
        if (this$serverName == null ? other$serverName != null : !this$serverName.equals(other$serverName)) {
            return false;
        }
        String this$info = this.getInfo();
        String other$info = other.getInfo();
        if (this$info == null ? other$info != null : !this$info.equals(other$info)) {
            return false;
        }
        LocalDateTime this$createdTime = this.getCreatedTime();
        LocalDateTime other$createdTime = other.getCreatedTime();
        return !(this$createdTime == null ? other$createdTime != null : !((Object)this$createdTime).equals(other$createdTime));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof McpServerPo;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        String $serverName = this.getServerName();
        result = result * 59 + ($serverName == null ? 43 : $serverName.hashCode());
        String $info = this.getInfo();
        result = result * 59 + ($info == null ? 43 : $info.hashCode());
        LocalDateTime $createdTime = this.getCreatedTime();
        result = result * 59 + ($createdTime == null ? 43 : ((Object)$createdTime).hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "McpServerPo(serverName=" + this.getServerName() + ", info=" + this.getInfo() + ", createdTime=" + String.valueOf(this.getCreatedTime()) + ")";
    }

    @Generated
    public McpServerPo() {
    }

    @Generated
    public McpServerPo(String serverName, String info, LocalDateTime createdTime) {
        this.serverName = serverName;
        this.info = info;
        this.createdTime = createdTime;
    }
}


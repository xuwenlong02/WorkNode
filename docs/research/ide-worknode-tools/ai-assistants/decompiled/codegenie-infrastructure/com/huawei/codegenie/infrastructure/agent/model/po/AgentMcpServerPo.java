/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.agent.model.po;

import lombok.Generated;

public class AgentMcpServerPo {
    private Integer id;
    private Integer agentId;
    private String serverName;

    @Generated
    public Integer getId() {
        return this.id;
    }

    @Generated
    public Integer getAgentId() {
        return this.agentId;
    }

    @Generated
    public String getServerName() {
        return this.serverName;
    }

    @Generated
    public void setId(Integer id) {
        this.id = id;
    }

    @Generated
    public void setAgentId(Integer agentId) {
        this.agentId = agentId;
    }

    @Generated
    public void setServerName(String serverName) {
        this.serverName = serverName;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof AgentMcpServerPo)) {
            return false;
        }
        AgentMcpServerPo other = (AgentMcpServerPo)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Integer this$id = this.getId();
        Integer other$id = other.getId();
        if (this$id == null ? other$id != null : !((Object)this$id).equals(other$id)) {
            return false;
        }
        Integer this$agentId = this.getAgentId();
        Integer other$agentId = other.getAgentId();
        if (this$agentId == null ? other$agentId != null : !((Object)this$agentId).equals(other$agentId)) {
            return false;
        }
        String this$serverName = this.getServerName();
        String other$serverName = other.getServerName();
        return !(this$serverName == null ? other$serverName != null : !this$serverName.equals(other$serverName));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof AgentMcpServerPo;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Integer $id = this.getId();
        result = result * 59 + ($id == null ? 43 : ((Object)$id).hashCode());
        Integer $agentId = this.getAgentId();
        result = result * 59 + ($agentId == null ? 43 : ((Object)$agentId).hashCode());
        String $serverName = this.getServerName();
        result = result * 59 + ($serverName == null ? 43 : $serverName.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "AgentMcpServerPo(id=" + this.getId() + ", agentId=" + this.getAgentId() + ", serverName=" + this.getServerName() + ")";
    }

    @Generated
    public AgentMcpServerPo(Integer id, Integer agentId, String serverName) {
        this.id = id;
        this.agentId = agentId;
        this.serverName = serverName;
    }
}


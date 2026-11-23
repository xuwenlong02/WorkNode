/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.annotation.JSONField
 *  dev.langchain4j.agent.tool.ToolSpecification
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.mcp.model;

import com.alibaba.fastjson2.annotation.JSONField;
import com.huawei.codegenie.infrastructure.mcp.model.McpMarketServer;
import dev.langchain4j.agent.tool.ToolSpecification;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import lombok.Generated;

public class McpServerInfo {
    private String name;
    private int connected;
    private boolean enabled;
    private List<Map<String, Object>> tools;
    @JSONField(serialize=false)
    private List<ToolSpecification> mcpTools;
    private McpMarketServer mcpMarketServer;

    public static McpServerInfo buildInitializeInfo(String serverName, boolean isEnable, McpMarketServer mcpMarketServer) {
        return McpServerInfo.builder().name(serverName).connected(0).enabled(isEnable).tools(new ArrayList<Map<String, Object>>()).mcpTools(new ArrayList<ToolSpecification>()).mcpMarketServer(mcpMarketServer).build();
    }

    @Generated
    public static McpServerInfoBuilder builder() {
        return new McpServerInfoBuilder();
    }

    @Generated
    public String getName() {
        return this.name;
    }

    @Generated
    public int getConnected() {
        return this.connected;
    }

    @Generated
    public boolean isEnabled() {
        return this.enabled;
    }

    @Generated
    public List<Map<String, Object>> getTools() {
        return this.tools;
    }

    @Generated
    public List<ToolSpecification> getMcpTools() {
        return this.mcpTools;
    }

    @Generated
    public McpMarketServer getMcpMarketServer() {
        return this.mcpMarketServer;
    }

    @Generated
    public void setName(String name) {
        this.name = name;
    }

    @Generated
    public void setConnected(int connected) {
        this.connected = connected;
    }

    @Generated
    public void setEnabled(boolean enabled) {
        this.enabled = enabled;
    }

    @Generated
    public void setTools(List<Map<String, Object>> tools) {
        this.tools = tools;
    }

    @Generated
    public void setMcpTools(List<ToolSpecification> mcpTools) {
        this.mcpTools = mcpTools;
    }

    @Generated
    public void setMcpMarketServer(McpMarketServer mcpMarketServer) {
        this.mcpMarketServer = mcpMarketServer;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof McpServerInfo)) {
            return false;
        }
        McpServerInfo other = (McpServerInfo)o;
        if (!other.canEqual(this)) {
            return false;
        }
        if (this.getConnected() != other.getConnected()) {
            return false;
        }
        if (this.isEnabled() != other.isEnabled()) {
            return false;
        }
        String this$name = this.getName();
        String other$name = other.getName();
        if (this$name == null ? other$name != null : !this$name.equals(other$name)) {
            return false;
        }
        List<Map<String, Object>> this$tools = this.getTools();
        List<Map<String, Object>> other$tools = other.getTools();
        if (this$tools == null ? other$tools != null : !((Object)this$tools).equals(other$tools)) {
            return false;
        }
        List<ToolSpecification> this$mcpTools = this.getMcpTools();
        List<ToolSpecification> other$mcpTools = other.getMcpTools();
        if (this$mcpTools == null ? other$mcpTools != null : !((Object)this$mcpTools).equals(other$mcpTools)) {
            return false;
        }
        McpMarketServer this$mcpMarketServer = this.getMcpMarketServer();
        McpMarketServer other$mcpMarketServer = other.getMcpMarketServer();
        return !(this$mcpMarketServer == null ? other$mcpMarketServer != null : !((Object)this$mcpMarketServer).equals(other$mcpMarketServer));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof McpServerInfo;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        result = result * 59 + this.getConnected();
        result = result * 59 + (this.isEnabled() ? 79 : 97);
        String $name = this.getName();
        result = result * 59 + ($name == null ? 43 : $name.hashCode());
        List<Map<String, Object>> $tools = this.getTools();
        result = result * 59 + ($tools == null ? 43 : ((Object)$tools).hashCode());
        List<ToolSpecification> $mcpTools = this.getMcpTools();
        result = result * 59 + ($mcpTools == null ? 43 : ((Object)$mcpTools).hashCode());
        McpMarketServer $mcpMarketServer = this.getMcpMarketServer();
        result = result * 59 + ($mcpMarketServer == null ? 43 : ((Object)$mcpMarketServer).hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "McpServerInfo(name=" + this.getName() + ", connected=" + this.getConnected() + ", enabled=" + this.isEnabled() + ", tools=" + String.valueOf(this.getTools()) + ", mcpTools=" + String.valueOf(this.getMcpTools()) + ", mcpMarketServer=" + String.valueOf(this.getMcpMarketServer()) + ")";
    }

    @Generated
    public McpServerInfo(String name, int connected, boolean enabled, List<Map<String, Object>> tools, List<ToolSpecification> mcpTools, McpMarketServer mcpMarketServer) {
        this.name = name;
        this.connected = connected;
        this.enabled = enabled;
        this.tools = tools;
        this.mcpTools = mcpTools;
        this.mcpMarketServer = mcpMarketServer;
    }

    @Generated
    public static class McpServerInfoBuilder {
        @Generated
        private String name;
        @Generated
        private int connected;
        @Generated
        private boolean enabled;
        @Generated
        private List<Map<String, Object>> tools;
        @Generated
        private List<ToolSpecification> mcpTools;
        @Generated
        private McpMarketServer mcpMarketServer;

        @Generated
        McpServerInfoBuilder() {
        }

        @Generated
        public McpServerInfoBuilder name(String name) {
            this.name = name;
            return this;
        }

        @Generated
        public McpServerInfoBuilder connected(int connected) {
            this.connected = connected;
            return this;
        }

        @Generated
        public McpServerInfoBuilder enabled(boolean enabled) {
            this.enabled = enabled;
            return this;
        }

        @Generated
        public McpServerInfoBuilder tools(List<Map<String, Object>> tools) {
            this.tools = tools;
            return this;
        }

        @Generated
        public McpServerInfoBuilder mcpTools(List<ToolSpecification> mcpTools) {
            this.mcpTools = mcpTools;
            return this;
        }

        @Generated
        public McpServerInfoBuilder mcpMarketServer(McpMarketServer mcpMarketServer) {
            this.mcpMarketServer = mcpMarketServer;
            return this;
        }

        @Generated
        public McpServerInfo build() {
            return new McpServerInfo(this.name, this.connected, this.enabled, this.tools, this.mcpTools, this.mcpMarketServer);
        }

        @Generated
        public String toString() {
            return "McpServerInfo.McpServerInfoBuilder(name=" + this.name + ", connected=" + this.connected + ", enabled=" + this.enabled + ", tools=" + String.valueOf(this.tools) + ", mcpTools=" + String.valueOf(this.mcpTools) + ", mcpMarketServer=" + String.valueOf(this.mcpMarketServer) + ")";
        }
    }
}


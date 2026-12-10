/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.annotation.Singleton
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.agent;

import com.huawei.codegenie.common.annotation.Singleton;
import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.huawei.codegenie.infrastructure.agent.model.AgentInfo;
import com.huawei.codegenie.infrastructure.agent.model.vo.AgentBasicConfigVo;
import com.huawei.codegenie.infrastructure.agent.model.vo.AgentDetailConfigVo;
import com.huawei.codegenie.infrastructure.agent.store.AgentConfigStore;
import com.huawei.codegenie.infrastructure.agentic.AgentInfoBuilder;
import com.huawei.codegenie.infrastructure.enums.TaskName;
import com.huawei.codegenie.infrastructure.llm.store.ModelConfigStore;
import com.huawei.codegenie.infrastructure.mcp.McpConfigManager;
import com.huawei.codegenie.infrastructure.mcp.McpServerManager;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Singleton
public class AgentConfigService {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(AgentConfigService.class);

    private AgentConfigService() {
    }

    public AgentBasicConfigVo addCustomAgent(AgentInfo agentInfo) {
        Integer agentId = AgentConfigStore.getInstance().insertAgentConfig(agentInfo);
        if (null == agentId) {
            throw new AIRuntimeException("Add custom agent failed, return agentId is null");
        }
        Integer modelId = agentInfo.getModelId();
        if (null == modelId) {
            throw new AIRuntimeException("Add custom agent failed, return modelId is null");
        }
        ModelConfigStore.getInstance().insertModelAgentIndex(modelId, agentId);
        return new AgentBasicConfigVo(agentId, agentInfo.getName());
    }

    public void removeCustomAgent(Integer agentId) {
        if (null == agentId) {
            throw new AIRuntimeException("Remove custom agent failed, invalid agent id provided");
        }
        AgentConfigStore.getInstance().deleteAgentConfig(agentId);
        ModelConfigStore.getInstance().deleteModelAgentIndex(agentId);
    }

    public AgentBasicConfigVo modifyAgent(AgentInfo agentInfo) {
        Integer agentId;
        log.info("Modify agent config: {}", (Object)agentInfo);
        if (-1 == agentInfo.getId() && !AgentConfigStore.getInstance().checkAgentNameExist(agentInfo.getName())) {
            Integer modelId = ModelConfigStore.getInstance().getModelIdByName(agentInfo.getModel());
            agentInfo.setModelId(modelId);
            log.info("Insert agent config");
            agentId = AgentConfigStore.getInstance().insertAgentConfig(agentInfo);
            ModelConfigStore.getInstance().insertModelAgentIndex(modelId, agentId);
        } else {
            String name = agentInfo.getName();
            if (-1 == agentInfo.getId() && name != null) {
                AgentInfo agentFromDb = AgentConfigStore.getInstance().getAgentConfigByName(name);
                if (agentFromDb != null) {
                    agentInfo.setId(agentFromDb.getId());
                } else {
                    log.warn("failed to find agent {} in db", (Object)name);
                }
            }
            agentId = AgentConfigStore.getInstance().modifyAgentConfig(agentInfo);
            ModelConfigStore.getInstance().deleteModelAgentIndex(agentId);
            ModelConfigStore.getInstance().insertModelAgentIndex(agentInfo.getModelId(), agentId);
        }
        return new AgentBasicConfigVo(agentId, agentInfo.getName());
    }

    public AgentDetailConfigVo getAgentInfos() {
        List<AgentInfo> customAgentInfoList = AgentConfigStore.getInstance().getCustomAgentConfigs();
        ArrayList<AgentInfo> builtInAgentInfoList = new ArrayList<AgentInfo>();
        for (TaskName taskName : TaskName.values()) {
            AgentInfo agentInfo = AgentConfigStore.getInstance().getAgentConfigByName(taskName.getType());
            if (null == agentInfo) {
                agentInfo = AgentInfoBuilder.generateAgentInfo(taskName);
            } else {
                Integer modelId = ModelConfigStore.getInstance().getModelIdByName(agentInfo.getModel());
                agentInfo.setModelId(modelId);
            }
            builtInAgentInfoList.add(agentInfo);
        }
        return AgentDetailConfigVo.builder().builtInAgents(builtInAgentInfoList).customAgents(customAgentInfoList).build();
    }

    public AgentInfo getAgentInfo(String agent) {
        if (agent == null) {
            throw new AIRuntimeException("get agentInfo failed, invalid agent provided");
        }
        return AgentConfigStore.getInstance().getCustomAgentConfigs().stream().filter(po -> agent.equals(po.getName())).findFirst().orElse(null);
    }

    public void deleteMcpServersByServerName(String serverName) {
        AgentConfigStore.getInstance().deleteMcpServersByServerName(serverName);
    }

    public synchronized void deleteMcpServerIfNotExists() {
        Set<String> serverNames = McpServerManager.getInstance().getAllServerNames();
        if (serverNames.isEmpty()) {
            serverNames = McpConfigManager.parseConfigFile().keySet();
        }
        AgentConfigStore.getInstance().deleteMcpServerIfNotExists(serverNames);
    }
}


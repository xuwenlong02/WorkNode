/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.util.VersionUtil
 */
package com.huawei.codegenie.infrastructure.agentic;

import com.huawei.codegenie.common.util.VersionUtil;
import com.huawei.codegenie.infrastructure.agent.BaseAgent;
import com.huawei.codegenie.infrastructure.agent.CustomAgent;
import com.huawei.codegenie.infrastructure.agent.model.AgentConfig;
import com.huawei.codegenie.infrastructure.agentic.inner.ChatAgent;
import com.huawei.codegenie.infrastructure.agentic.inner.ChatEnhancementAgent;
import com.huawei.codegenie.infrastructure.agentic.inner.ChatEnhancementSubAgent;
import com.huawei.codegenie.infrastructure.agentic.inner.RepairAgent;
import com.huawei.codegenie.infrastructure.agentic.inner.act.HarmonyOSAgentService;
import com.huawei.codegenie.infrastructure.enums.AgentType;
import com.huawei.codegenie.infrastructure.enums.BuiltInToolType;
import com.huawei.codegenie.infrastructure.tools.BuiltinToolManager;
import java.util.List;

public class AgentBuilder {
    public static BaseAgent createAgent(AgentConfig agentConfig) {
        AgentType agentType = AgentType.fromType(agentConfig.getType());
        switch (agentType) {
            case CUSTOM: {
                return new CustomAgent(agentConfig);
            }
            case HARMONYOS_ASK_AGENT: {
                return new ChatAgent(agentConfig);
            }
            case HARMONYOS_ASK_ENHANCEMENT_AGENT: {
                return new ChatEnhancementAgent(agentConfig);
            }
            case HARMONYOS_ASK_ENHANCEMENT_SUB_AGENT: {
                return new ChatEnhancementSubAgent(agentConfig);
            }
            case HARMONYOS_ACT_AGENT: {
                return AgentBuilder.createHarmonyOSAgent(agentConfig);
            }
            case REPAIR_AGENT: {
                return new RepairAgent(agentConfig);
            }
        }
        return null;
    }

    private static BaseAgent createHarmonyOSAgent(AgentConfig agentConfig) {
        List<String> tools = BuiltinToolManager.getAvailableTools();
        if (!VersionUtil.isInternal()) {
            tools.add(BuiltInToolType.RAG.getType());
        }
        HarmonyOSAgentService harmonyOSAgentService = HarmonyOSAgentService.builder().project(agentConfig.getProject()).modelParameter(agentConfig.getModelParameter()).tools(tools).mcpServers(null).build();
        return harmonyOSAgentService.build();
    }
}


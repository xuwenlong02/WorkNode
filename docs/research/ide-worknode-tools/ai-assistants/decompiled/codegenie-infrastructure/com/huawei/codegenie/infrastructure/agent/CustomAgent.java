/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  dev.langchain4j.agentic.Agent
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.agent;

import com.huawei.codegenie.infrastructure.agent.AbstractAgent;
import com.huawei.codegenie.infrastructure.agent.model.AgentConfig;
import com.huawei.codegenie.infrastructure.agent.model.AgentContext;
import com.huawei.codegenie.infrastructure.enums.AgentType;
import dev.langchain4j.agentic.Agent;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class CustomAgent
extends AbstractAgent {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(CustomAgent.class);

    public CustomAgent(AgentConfig agentConfig) {
        super(agentConfig);
    }

    @Override
    @Agent
    public final AgentContext executeTask(AgentContext context) {
        this.checkNeedRetrieve(context);
        if (this.type.equals((Object)AgentType.CUSTOM)) {
            context.writeState("TRACE_AGENT_TYPE", "custom");
        }
        return super.executeTask(context);
    }
}


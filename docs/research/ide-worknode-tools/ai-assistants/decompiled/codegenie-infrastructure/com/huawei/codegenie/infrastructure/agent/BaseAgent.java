/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.codegenie.infrastructure.agent;

import com.huawei.codegenie.infrastructure.agent.model.AgentContext;

public interface BaseAgent {
    public AgentContext createTask(String var1, Boolean var2);

    public AgentContext executeTask(AgentContext var1);

    public void cancelStreamingChat(AgentContext var1);

    public String name();

    public String description();
}


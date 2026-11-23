/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.agent;

import com.huawei.codegenie.infrastructure.agent.model.AgentContext;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class SessionManager {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(SessionManager.class);
    private static volatile SessionManager instance;
    private final Map<String, AgentContext> contextMap = new ConcurrentHashMap<String, AgentContext>();
    private final Map<String, String> agentModelKeyToChatIdMap = new ConcurrentHashMap<String, String>();

    private SessionManager() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static SessionManager getInstance() {
        if (instance != null) return instance;
        Class<SessionManager> clazz = SessionManager.class;
        synchronized (SessionManager.class) {
            if (instance != null) return instance;
            instance = new SessionManager();
            // ** MonitorExit[var0] (shouldn't be in output)
            return instance;
        }
    }

    public AgentContext getContext(String chatId) {
        return this.contextMap.get(chatId);
    }

    public void putContext(String chatId, AgentContext context) {
        this.contextMap.put(chatId, context);
    }

    public AgentContext removeContext(String chatId) {
        return this.contextMap.remove(chatId);
    }

    public void putAgentModelKeyToChatId(String agentModelKey, String chatId) {
        this.agentModelKeyToChatIdMap.put(agentModelKey, chatId);
    }

    public void clear(String agentModelKey) {
        String chatId = this.agentModelKeyToChatIdMap.remove(agentModelKey);
        if (null != chatId) {
            this.contextMap.remove(chatId);
        }
    }
}


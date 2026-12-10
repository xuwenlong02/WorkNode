/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.commons.collections.CollectionUtils
 *  org.apache.ibatis.session.SqlSession
 */
package com.huawei.codegenie.infrastructure.agent.store;

import com.huawei.codegenie.infrastructure.agent.model.AgentInfo;
import com.huawei.codegenie.infrastructure.agent.model.po.AgentMcpServerPo;
import com.huawei.codegenie.infrastructure.agent.model.po.AgentToolPo;
import com.huawei.codegenie.infrastructure.database.AgentConfigMapper;
import com.huawei.codegenie.infrastructure.database.DatabaseManager;
import com.huawei.codegenie.infrastructure.database.ModelConfigMapper;
import com.huawei.codegenie.infrastructure.enums.AgentType;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import org.apache.commons.collections.CollectionUtils;
import org.apache.ibatis.session.SqlSession;

public class AgentConfigStore {
    private static volatile AgentConfigStore agentConfigStore = null;

    private AgentConfigStore() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static AgentConfigStore getInstance() {
        if (agentConfigStore != null) return agentConfigStore;
        Class<AgentConfigStore> clazz = AgentConfigStore.class;
        synchronized (AgentConfigStore.class) {
            if (agentConfigStore != null) return agentConfigStore;
            agentConfigStore = new AgentConfigStore();
            // ** MonitorExit[var0] (shouldn't be in output)
            return agentConfigStore;
        }
    }

    public void createAgentConfigTale() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            mapper.createAgentConfigTale();
            session.commit();
        }
    }

    public void createAgentConfigToolTable() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            mapper.createAgentConfigToolTable();
            session.commit();
        }
    }

    public void createAgentConfigMcpServerTable() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            mapper.createAgentConfigMcpServerTable();
            session.commit();
        }
    }

    public Integer insertAgentConfig(AgentInfo agentInfo) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            mapper.insertAgentConfig(agentInfo);
            Integer agentId = agentInfo.getId();
            if (CollectionUtils.isNotEmpty(agentInfo.getBuiltInToolList())) {
                for (String name : agentInfo.getBuiltInToolList()) {
                    mapper.insertAgentTool(new AgentToolPo(null, agentId, name));
                }
            }
            if (CollectionUtils.isNotEmpty(agentInfo.getMcpServers())) {
                for (String mcpServerName : agentInfo.getMcpServers()) {
                    mapper.insertMcpServer(new AgentMcpServerPo(null, agentId, mcpServerName));
                }
            }
            session.commit();
            Integer n = agentId;
            return n;
        }
    }

    public Integer modifyAgentConfig(AgentInfo agentInfo) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            mapper.updateAgentConfig(agentInfo);
            Integer agentId = agentInfo.getId();
            mapper.deleteToolsByAgentId(agentId);
            if (CollectionUtils.isNotEmpty(agentInfo.getBuiltInToolList())) {
                for (String name : agentInfo.getBuiltInToolList()) {
                    mapper.insertAgentTool(new AgentToolPo(null, agentId, name));
                }
            }
            mapper.deleteMcpServersByAgentId(agentId);
            if (CollectionUtils.isNotEmpty(agentInfo.getMcpServers())) {
                for (String mcpServerName : agentInfo.getMcpServers()) {
                    mapper.insertMcpServer(new AgentMcpServerPo(null, agentId, mcpServerName));
                }
            }
            session.commit();
            Integer n = agentId;
            return n;
        }
    }

    public Optional<AgentInfo> getAgentConfigByAgentId(Integer agentId) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            AgentInfo agentInfo = mapper.selectAgentConfigById(agentId);
            if (agentInfo != null) {
                agentInfo.setBuiltInToolList(mapper.selectToolsByAgentId(agentId).stream().map(AgentToolPo::getName).toList());
                agentInfo.setMcpServers(mapper.selectMcpServersByAgentId(agentId));
            }
            Optional<AgentInfo> optional = Optional.ofNullable(agentInfo);
            return optional;
        }
    }

    public AgentInfo getAgentConfigByName(String name) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            AgentInfo agentInfo = mapper.selectAgentConfigByName(name);
            if (null != agentInfo) {
                Integer agentId = agentInfo.getId();
                agentInfo.setBuiltInToolList(mapper.selectToolsByAgentId(agentId).stream().map(AgentToolPo::getName).toList());
                agentInfo.setMcpServers(mapper.selectMcpServersByAgentId(agentId));
            }
            AgentInfo agentInfo2 = agentInfo;
            return agentInfo2;
        }
    }

    public List<AgentInfo> getCustomAgentConfigs() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper agentConfigMapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            List<AgentInfo> agentInfoList = agentConfigMapper.selectAllAgentConfigs();
            if (CollectionUtils.isEmpty(agentInfoList)) {
                List<AgentInfo> list = agentInfoList;
                return list;
            }
            ModelConfigMapper modelConfigMapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            ArrayList<AgentInfo> customAgentInfos = new ArrayList<AgentInfo>();
            for (AgentInfo agentInfo : agentInfoList) {
                Integer agentId = agentInfo.getId();
                agentInfo.setBuiltInToolList(agentConfigMapper.selectToolsByAgentId(agentId).stream().map(AgentToolPo::getName).toList());
                agentInfo.setModelId(modelConfigMapper.selectModelIdByName(agentInfo.getModel()));
                agentInfo.setMcpServers(agentConfigMapper.selectMcpServersByAgentId(agentId));
                if (!AgentType.CUSTOM.getType().equals(agentInfo.getType())) continue;
                customAgentInfos.add(agentInfo);
            }
            ArrayList<AgentInfo> arrayList = customAgentInfos;
            return arrayList;
        }
    }

    public void deleteAgentConfig(Integer agentId) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            mapper.deleteToolsByAgentId(agentId);
            mapper.deleteMcpServersByAgentId(agentId);
            mapper.deleteAgentConfigById(agentId);
            session.commit();
        }
    }

    public void insertAgentTool(Integer agentId, List<String> agentTools) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            for (String tool : agentTools) {
                mapper.insertAgentTool(new AgentToolPo(null, agentId, tool));
            }
            session.commit();
        }
    }

    public void insertMcpServer(Integer agentId, List<String> serverNames) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            for (String serverName : serverNames) {
                mapper.insertMcpServer(new AgentMcpServerPo(null, agentId, serverName));
            }
            session.commit();
        }
    }

    public void updateModelByAgentId(List<Integer> agentIds, String newModel) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            for (Integer agentId : agentIds) {
                mapper.updateModelByAgentId(agentId, newModel);
            }
            session.commit();
        }
    }

    public void modifyMcpServer(String oldServerName, String newServerName) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            mapper.modifyMcpServer(oldServerName, newServerName);
            session.commit();
        }
    }

    public void deleteMcpServersByServerName(String serverName) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            mapper.deleteMcpServersByServerName(serverName);
            session.commit();
        }
    }

    public void deleteMcpServerIfNotExists(Set<String> existServerNames) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            mapper.deleteMcpServerIfNotExists(existServerNames);
            session.commit();
        }
    }

    public boolean checkAgentNameExist(String name) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            AgentConfigMapper mapper = (AgentConfigMapper)session.getMapper(AgentConfigMapper.class);
            boolean bl = mapper.findAgentNameCount(name) > 0;
            return bl;
        }
    }
}


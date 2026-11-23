/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.ibatis.annotations.Delete
 *  org.apache.ibatis.annotations.Insert
 *  org.apache.ibatis.annotations.Options
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 *  org.apache.ibatis.annotations.Update
 */
package com.huawei.codegenie.infrastructure.database;

import com.huawei.codegenie.infrastructure.agent.model.AgentInfo;
import com.huawei.codegenie.infrastructure.agent.model.po.AgentMcpServerPo;
import com.huawei.codegenie.infrastructure.agent.model.po.AgentToolPo;
import java.util.List;
import java.util.Set;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Options;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

public interface AgentConfigMapper {
    @Update(value={"CREATE TABLE IF NOT EXISTS agent_config (id INTEGER PRIMARY KEY,name VARCHAR(32) NOT NULL UNIQUE,prompt TEXT,model VARCHAR(256),type VARCHAR(32) NOT NULL DEFAULT 'custom')"})
    public void createAgentConfigTale();

    @Update(value={"CREATE TABLE IF NOT EXISTS agent_tool (id INTEGER PRIMARY KEY,agent_id INTEGER NOT NULL,tool_name VARCHAR(64) NOT NULL,FOREIGN KEY (agent_id) REFERENCES agent_config(id) ON DELETE CASCADE)"})
    public void createAgentConfigToolTable();

    @Update(value={"CREATE TABLE IF NOT EXISTS agent_mcp_server (id INTEGER PRIMARY KEY,agent_id INTEGER NOT NULL,server_name VARCHAR(64) NOT NULL,FOREIGN KEY (agent_id) REFERENCES agent_config(id) ON DELETE CASCADE)"})
    public void createAgentConfigMcpServerTable();

    @Insert(value={"INSERT INTO agent_config(name, prompt, model, type) VALUES (#{agentConfig.name}, #{agentConfig.prompt}, #{agentConfig.model}, #{agentConfig.type})"})
    @Options(useGeneratedKeys=true, keyProperty="id")
    public Integer insertAgentConfig(@Param(value="agentConfig") AgentInfo var1);

    @Update(value={"UPDATE agent_config SET name = #{agentInfo.name}, prompt = #{agentInfo.prompt}, model = #{agentInfo.model}, type = #{agentInfo.type} WHERE id = #{agentInfo.id}"})
    public Integer updateAgentConfig(@Param(value="agentInfo") AgentInfo var1);

    @Select(value={"SELECT id,name,prompt,model,type FROM agent_config WHERE id = #{agentId} LIMIT 1"})
    public AgentInfo selectAgentConfigById(@Param(value="agentId") Integer var1);

    @Select(value={"SELECT id,name,prompt,model,type FROM agent_config WHERE name = #{name} LIMIT 1"})
    public AgentInfo selectAgentConfigByName(@Param(value="name") String var1);

    @Select(value={"SELECT id,name,prompt,model,type FROM agent_config ORDER BY id DESC"})
    public List<AgentInfo> selectAllAgentConfigs();

    @Delete(value={"DELETE FROM agent_config WHERE id = #{agentId}"})
    public Integer deleteAgentConfigById(@Param(value="agentId") Integer var1);

    @Insert(value={"INSERT INTO agent_tool(agent_id, tool_name) VALUES (#{agentTool.agentId}, #{agentTool.name})"})
    public Integer insertAgentTool(@Param(value="agentTool") AgentToolPo var1);

    @Select(value={"SELECT id,agent_id,tool_name FROM agent_tool WHERE agent_id = #{agentId}"})
    public List<AgentToolPo> selectToolsByAgentId(@Param(value="agentId") Integer var1);

    @Delete(value={"DELETE FROM agent_tool WHERE agent_id = #{agentId}"})
    public Integer deleteToolsByAgentId(@Param(value="agentId") Integer var1);

    @Insert(value={"INSERT INTO agent_mcp_server(agent_id, server_name) VALUES(#{serverName.agentId}, #{serverName.serverName})"})
    public Integer insertMcpServer(@Param(value="serverName") AgentMcpServerPo var1);

    @Select(value={"SELECT server_name FROM agent_mcp_server WHERE agent_id = #{agentId}"})
    public List<String> selectMcpServersByAgentId(@Param(value="agentId") Integer var1);

    @Delete(value={"DELETE FROM agent_mcp_server WHERE agent_id = #{agentId}"})
    public Integer deleteMcpServersByAgentId(@Param(value="agentId") Integer var1);

    @Select(value={"SELECT agent_id FROM model_agent WHERE model_id = #{modelId}"})
    public List<Integer> selectAgentIdByModelId(@Param(value="modelId") Integer var1);

    @Update(value={"UPDATE agent_config", "SET model = #{newModel}", "WHERE id = #{agentId}"})
    public Integer updateModelByAgentId(@Param(value="agentId") Integer var1, @Param(value="newModel") String var2);

    @Update(value={"UPDATE agent_mcp_server SET server_name = #{newServerName} where server_name = #{oldServerName}"})
    public void modifyMcpServer(@Param(value="oldServerName") String var1, @Param(value="newServerName") String var2);

    @Delete(value={"DELETE FROM agent_mcp_server WHERE server_name = #{serverName}"})
    public void deleteMcpServersByServerName(@Param(value="serverName") String var1);

    @Delete(value={"<script>DELETE FROM agent_mcp_server WHERE <if test='existServerNames != null and !existServerNames.isEmpty()'>  server_name NOT IN   <foreach item='item' collection='existServerNames' open='(' separator=',' close=')'>#{item}</foreach></if><if test='existServerNames == null or existServerNames.isEmpty()'>  1 = 1</if></script>"})
    public void deleteMcpServerIfNotExists(@Param(value="existServerNames") Set<String> var1);

    @Update(value={"ALTER TABLE agent_config ADD COLUMN type VARCHAR(32) NOT NULL DEFAULT 'custom'"})
    public void addTypeFieldColumnWithDefaultValue();

    @Select(value={"SELECT COUNT(name) FROM agent_config WHERE name = #{name}"})
    public int findAgentNameCount(@Param(value="name") String var1);
}


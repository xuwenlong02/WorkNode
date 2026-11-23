/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.codegenie.common.deveco.login.TokenManager
 *  com.huawei.codegenie.common.exception.AICheckedException
 *  com.huawei.codegenie.common.exception.JcefResponseException
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.huawei.codegenie.common.util.JsonUtil
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.mcp;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.common.deveco.login.TokenManager;
import com.huawei.codegenie.common.exception.AICheckedException;
import com.huawei.codegenie.common.exception.JcefResponseException;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.infrastructure.mcp.McpConfigStore;
import com.huawei.codegenie.infrastructure.mcp.model.McpServerConfig;
import com.huawei.codegenie.infrastructure.mcp.model.McpServerPo;
import com.huawei.codegenie.infrastructure.utils.EncryptUtil;
import com.huawei.codegenie.infrastructure.utils.JsonSchemaUtil;
import com.huawei.codegenie.infrastructure.utils.ResourceUtil;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class McpConfigManager {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(McpConfigManager.class);
    private static final String MCP_SERVERS_ROOT = "mcpServers";
    private static final String MCP_SCHEMA = ResourceUtil.readResource("json-schema/mcp-schema.json");

    public static void addMcpServerConfig(String addConfig) {
        McpConfigManager.validateServerConfig(addConfig);
        JSONObject serverConfig = JsonUtil.parseObject((String)addConfig).getJSONObject(MCP_SERVERS_ROOT);
        for (Map.Entry entry : serverConfig.entrySet()) {
            if (McpConfigManager.checkServerNameExist((String)entry.getKey())) {
                throw new JcefResponseException(I18nBundle.message((String)"mcp.server.name.duplicate", (Object[])new Object[0]));
            }
            McpConfigManager.addEncryptedMcpConfigToDB((String)entry.getKey(), entry.getValue().toString());
        }
    }

    public static void removeServerConfig(String serverName) {
        McpConfigStore.getInstance().deleteMcpConfig(serverName);
    }

    public static Map<String, McpServerConfig> parseConfigFile() {
        LinkedHashMap<String, McpServerConfig> serverConfigMap = new LinkedHashMap<String, McpServerConfig>();
        if (TokenManager.getInstance().getUserId() == null) {
            log.warn("userId is null");
            return serverConfigMap;
        }
        List<McpServerPo> allMcpServerInfo = McpConfigStore.getInstance().getAllEncryptedMcpServerInfo();
        allMcpServerInfo.forEach(mcpServerPo -> {
            String decryptedInfo = EncryptUtil.decrypt(mcpServerPo.getInfo());
            serverConfigMap.put(mcpServerPo.getServerName(), (McpServerConfig)JsonUtil.parseObject((String)decryptedInfo, McpServerConfig.class));
        });
        return serverConfigMap;
    }

    public static Map<String, McpServerConfig> parseConfig(String mcpConfig) {
        try {
            JsonSchemaUtil.validateJsonBySchema(mcpConfig, MCP_SCHEMA);
            LinkedHashMap<String, McpServerConfig> serverConfigMap = new LinkedHashMap<String, McpServerConfig>();
            JSONObject root = JsonUtil.parseObject((String)mcpConfig).getJSONObject(MCP_SERVERS_ROOT);
            for (String serverName : root.keySet()) {
                JSONObject server = root.getJSONObject(serverName);
                serverConfigMap.put(serverName, (McpServerConfig)JsonUtil.parseObject((JSONObject)server, McpServerConfig.class));
            }
            return serverConfigMap;
        }
        catch (AICheckedException e) {
            throw new JcefResponseException(I18nBundle.message((String)"mcp.server.config.invalid", (Object[])new Object[0]));
        }
    }

    public static void setServerEnabled(String serverName, boolean enabled) {
        String decryptedMcpServerInfo = McpConfigManager.getDecryptedMcpServerInfoByName(serverName);
        if (decryptedMcpServerInfo == null) {
            throw new JcefResponseException(I18nBundle.message((String)"mcp.server.not.exist", (Object[])new Object[0]));
        }
        JSONObject targetServer = JsonUtil.parseObject((String)decryptedMcpServerInfo);
        targetServer.put((Object)"enabled", (Object)enabled);
        McpConfigManager.updateMcpConfigToDB(serverName, targetServer.toString());
    }

    private static void addEncryptedMcpConfigToDB(String serverName, String info) {
        McpConfigStore.getInstance().addEncryptedMcpConfig(serverName, EncryptUtil.encrypt(info));
    }

    private static void updateMcpConfigToDB(String serverName, String info) {
        McpConfigStore.getInstance().updateEncryptedMcpConfig(serverName, EncryptUtil.encrypt(info));
    }

    private static boolean checkServerNameExist(String serverName) {
        return McpConfigStore.getInstance().checkServerNameExist(serverName);
    }

    private static String getDecryptedMcpServerInfoByName(String serverName) {
        String encryptedMcpServerInfo = McpConfigStore.getInstance().getEncryptedMcpServerInfoByName(serverName);
        return StringUtils.isEmpty((CharSequence)encryptedMcpServerInfo) ? null : EncryptUtil.decrypt(encryptedMcpServerInfo);
    }

    private static void validateServerConfig(String config) {
        try {
            JsonSchemaUtil.validateJsonBySchema(config, MCP_SCHEMA);
        }
        catch (AICheckedException e) {
            log.warn("valid mcp server failed :{}", (Object)e.getMessage());
            throw new JcefResponseException(I18nBundle.message((String)"mcp.server.config.invalid", (Object[])new Object[0]));
        }
    }
}


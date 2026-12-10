/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.codegenie.common.deveco.login.TokenManager
 *  com.huawei.codegenie.common.deveco.trace.TraceUtils
 *  com.huawei.codegenie.common.exception.AICheckedException
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  com.huawei.codegenie.common.exception.JcefResponseException
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.huawei.codegenie.common.jcefcallback.NotifyCallback
 *  com.huawei.codegenie.common.util.NotificationUtil
 *  com.huawei.codegenie.common.util.PluginInfoUtils
 *  com.huawei.codegenie.common.util.ProjectUtils
 *  com.huawei.codegenie.common.util.SingletonUtil
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.fileChooser.FileChooser
 *  com.intellij.openapi.fileChooser.FileChooserDescriptor
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.SystemInfo
 *  com.intellij.openapi.vfs.VirtualFile
 *  dev.langchain4j.agent.tool.ToolExecutionRequest
 *  dev.langchain4j.agent.tool.ToolSpecification
 *  dev.langchain4j.mcp.client.McpClient
 *  dev.langchain4j.service.tool.ToolExecutionResult
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.cef.callback.CefQueryCallback
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.mcp;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.codegenie.common.deveco.login.TokenManager;
import com.huawei.codegenie.common.deveco.trace.TraceUtils;
import com.huawei.codegenie.common.exception.AICheckedException;
import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.huawei.codegenie.common.exception.JcefResponseException;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.common.jcefcallback.NotifyCallback;
import com.huawei.codegenie.common.util.NotificationUtil;
import com.huawei.codegenie.common.util.PluginInfoUtils;
import com.huawei.codegenie.common.util.ProjectUtils;
import com.huawei.codegenie.common.util.SingletonUtil;
import com.huawei.codegenie.infrastructure.agent.AgentConfigService;
import com.huawei.codegenie.infrastructure.agent.store.AgentConfigStore;
import com.huawei.codegenie.infrastructure.mcp.McpConfigManager;
import com.huawei.codegenie.infrastructure.mcp.McpEnvStore;
import com.huawei.codegenie.infrastructure.mcp.McpMarketConfigManager;
import com.huawei.codegenie.infrastructure.mcp.McpServerConnector;
import com.huawei.codegenie.infrastructure.mcp.model.McpMarketServer;
import com.huawei.codegenie.infrastructure.mcp.model.McpServerConfig;
import com.huawei.codegenie.infrastructure.mcp.model.McpServerInfo;
import com.huawei.codegenie.infrastructure.utils.JsonSchemaUtil;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.fileChooser.FileChooser;
import com.intellij.openapi.fileChooser.FileChooserDescriptor;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.openapi.vfs.VirtualFile;
import dev.langchain4j.agent.tool.ToolExecutionRequest;
import dev.langchain4j.agent.tool.ToolSpecification;
import dev.langchain4j.mcp.client.McpClient;
import dev.langchain4j.service.tool.ToolExecutionResult;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.regex.Pattern;
import java.util.stream.Stream;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.cef.callback.CefQueryCallback;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class McpServerManager {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(McpServerManager.class);
    private static final Map<String, McpClient> CLIENT_MAP = new ConcurrentHashMap<String, McpClient>();
    private static final Map<String, McpServerInfo> SERVER_INFO_MAP = Collections.synchronizedMap(new LinkedHashMap());
    private static final Map<String, String> ACTIVE_TOOLS_MAP = Collections.synchronizedMap(new LinkedHashMap());
    private static final Map<String, Map<String, String>> TOOLS_PARAMETER_MAP = new ConcurrentHashMap<String, Map<String, String>>();
    private static final Pattern SERVER_NAME_PATTERN = Pattern.compile("^[^\\s].*[^\\s]$|^[^\\s]$");
    private static final String COLONS = ":";
    private static final List<String> ENV_LIST = List.of("npx", "uvx");
    private static final String NPX = "npx";
    private static final String UVX = "uvx";
    private static final String PATH_SELECTOR = "Path Selector";
    private static final int ZERO = 0;
    private static volatile McpServerManager instance;

    private McpServerManager() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static McpServerManager getInstance() {
        if (instance != null) return instance;
        Class<McpServerManager> clazz = McpServerManager.class;
        synchronized (McpServerManager.class) {
            if (instance != null) return instance;
            instance = new McpServerManager();
            // ** MonitorExit[var0] (shouldn't be in output)
            return instance;
        }
    }

    public synchronized void refreshServers(Project project) {
        CLIENT_MAP.clear();
        SERVER_INFO_MAP.clear();
        Map<String, McpServerConfig> serverConfigMap = McpConfigManager.parseConfigFile();
        if (TokenManager.getInstance().hasLogin()) {
            ((AgentConfigService)SingletonUtil.getInstance(AgentConfigService.class, (Object[])new Object[0])).deleteMcpServerIfNotExists();
        }
        Map<String, McpMarketServer> mcpMarketServerMap = McpMarketConfigManager.getAllMcpServerInfo();
        for (Map.Entry<String, McpServerConfig> entry : serverConfigMap.entrySet()) {
            String serverName = entry.getKey();
            McpServerConfig serverConfig = entry.getValue();
            McpMarketServer mcpMarketServer = mcpMarketServerMap.getOrDefault(serverName, null);
            SERVER_INFO_MAP.put(serverName, McpServerInfo.buildInitializeInfo(serverName, serverConfig.isEnabled(), mcpMarketServer));
            this.buildMcpClientAndServerAsync(project, serverName, serverConfig, mcpMarketServer);
        }
    }

    public synchronized void initMcpServersWhenStart(Project project) {
        try {
            if (ProjectUtils.isProjectChinaCountryCode() && SERVER_INFO_MAP.isEmpty()) {
                this.refreshServers(project);
            }
        }
        catch (AIRuntimeException e) {
            log.warn("Failed to init mcp servers when start, cause {}", (Object)e.getMessage());
        }
    }

    public synchronized void clearMcpServersWhenSignOut(Project project) {
        log.info("clear mcpServers when sign out.");
        CLIENT_MAP.clear();
        SERVER_INFO_MAP.clear();
    }

    public synchronized void refreshServer(Project project, String serverName) {
        this.checkInit(serverName);
        Map<String, McpServerConfig> serverConfigs = McpConfigManager.parseConfigFile();
        McpServerConfig config = serverConfigs.get(serverName);
        McpMarketServer mcpServerInfo = McpMarketConfigManager.getMcpServerInfo(serverName);
        SERVER_INFO_MAP.put(serverName, McpServerInfo.buildInitializeInfo(serverName, config.isEnabled(), mcpServerInfo));
        this.buildMcpClientAndServerAsync(project, serverName, config, mcpServerInfo);
    }

    public synchronized McpServerInfo addServer(Project project, String config, McpMarketServer mcpMarketServer) {
        McpServerInfo mcpServerInfo = null;
        try {
            mcpServerInfo = this.updateServerInfo(project, config, this.getValidatedServerConfig(config, null), mcpMarketServer);
        }
        catch (JcefResponseException e) {
            TraceUtils.trace((String)"ADD_MCP_SERVER", (String)new JSONObject().fluentPut("SUCCESS", (Object)false).fluentPut("FAIL_REASON", (Object)e.getMessage()).fluentPut("FROM_MCP_MARKET", (Object)(mcpMarketServer != null ? 1 : 0)).toJSONString(new JSONWriter.Feature[0]));
            throw e;
        }
        return mcpServerInfo;
    }

    public synchronized void serverEnvCheck(Project project, String config) {
        McpServerConfig serverConfig = McpConfigManager.parseConfig(config).entrySet().iterator().next().getValue();
        String envPath = serverConfig.getCommand();
        if (!StringUtils.isEmpty((CharSequence)envPath) && (envPath.toLowerCase(Locale.ROOT).endsWith(NPX) || envPath.toLowerCase(Locale.ROOT).endsWith(UVX))) {
            String type = envPath.substring(envPath.length() - 3).toLowerCase(Locale.ROOT);
            String settingPath = McpEnvStore.getInstance().getMcpEnv(type);
            if (!StringUtils.isEmpty((CharSequence)settingPath) && settingPath.contains(envPath)) {
                envPath = settingPath;
            }
            McpServerConnector.envCheck(project, envPath, serverConfig.getCommand(), "notifyMcpServerCheck", serverConfig);
        } else {
            JSONObject jsonObject = new JSONObject().fluentPut("type", (Object)"notifyMcpServerCheck").fluentPut("value", null);
            NotifyCallback.getInstance((Project)project).sendMessage(jsonObject.toJSONString(new JSONWriter.Feature[0]));
        }
    }

    public synchronized McpServerInfo modifyServer(Project project, String oldServerName, String config, McpMarketServer mcpMarketServer) {
        McpServerInfo mcpServerInfo = null;
        try {
            this.checkInit(oldServerName);
            Map.Entry<String, McpServerConfig> newServerConfig = this.getValidatedServerConfig(config, oldServerName);
            this.removeServer(oldServerName);
            mcpServerInfo = this.updateServerInfo(project, config, newServerConfig, mcpMarketServer);
            AgentConfigStore.getInstance().modifyMcpServer(oldServerName, mcpServerInfo.getName());
        }
        catch (JcefResponseException e) {
            TraceUtils.trace((String)"ADD_MCP_SERVER", (String)new JSONObject().fluentPut("SUCCESS", (Object)false).fluentPut("FAIL_REASON", (Object)e.getMessage()).fluentPut("FROM_MCP_MARKET", (Object)(mcpMarketServer != null ? 1 : 0)).toJSONString(new JSONWriter.Feature[0]));
            throw e;
        }
        return mcpServerInfo;
    }

    private synchronized Map.Entry<String, McpServerConfig> getValidatedServerConfig(String config, String oldServerName) {
        Map<String, McpServerConfig> serverConfigMap = McpConfigManager.parseConfig(config);
        if (serverConfigMap.size() != 1) {
            throw new JcefResponseException(I18nBundle.message((String)"mcp.add.one.server.one.time", (Object[])new Object[0]));
        }
        Map.Entry<String, McpServerConfig> entry = serverConfigMap.entrySet().iterator().next();
        String newServerName = entry.getKey();
        boolean matches = SERVER_NAME_PATTERN.matcher(newServerName).matches();
        if (!matches) {
            throw new JcefResponseException(I18nBundle.message((String)"mcp.server.config.invalid", (Object[])new Object[0]));
        }
        if ((StringUtils.isEmpty((CharSequence)oldServerName) || !Objects.equals(oldServerName, newServerName)) && SERVER_INFO_MAP.containsKey(newServerName)) {
            throw new JcefResponseException(I18nBundle.message((String)"mcp.server.name.duplicate", (Object[])new Object[0]));
        }
        return entry;
    }

    private synchronized McpServerInfo updateServerInfo(Project project, String config, Map.Entry<String, McpServerConfig> validatedServerConfig, McpMarketServer mcpMarketServer) {
        String serverName = validatedServerConfig.getKey();
        McpServerConfig serverConfig = validatedServerConfig.getValue();
        this.checkInit(serverName);
        McpConfigManager.addMcpServerConfig(config);
        if (mcpMarketServer != null && StringUtils.isEmpty((CharSequence)mcpMarketServer.getServerName())) {
            mcpMarketServer.setServerName(serverName);
        }
        McpMarketConfigManager.addMcpServerConfig(mcpMarketServer);
        SERVER_INFO_MAP.put(serverName, McpServerInfo.buildInitializeInfo(serverName, serverConfig.isEnabled(), mcpMarketServer));
        this.buildMcpClientAndServerAsync(project, serverName, serverConfig, mcpMarketServer);
        TraceUtils.trace((String)"ADD_MCP_SERVER", (String)new JSONObject().fluentPut("SERVER_NAME", (Object)serverName).fluentPut("SUCCESS", (Object)true).fluentPut("FROM_MCP_MARKET", (Object)(mcpMarketServer != null ? 1 : 0)).toJSONString(new JSONWriter.Feature[0]));
        return SERVER_INFO_MAP.get(serverName);
    }

    public synchronized void removeServer(String serverName) {
        this.checkInit(serverName);
        McpConfigManager.removeServerConfig(serverName);
        McpMarketConfigManager.removeServerConfig(serverName);
        this.removeConnection(serverName);
        SERVER_INFO_MAP.remove(serverName);
    }

    public synchronized List<McpServerInfo> getServerList() {
        ArrayList<McpServerInfo> serverInfoList = new ArrayList<McpServerInfo>(SERVER_INFO_MAP.values().stream().toList());
        Collections.reverse(serverInfoList);
        return serverInfoList;
    }

    public synchronized McpServerInfo getServerInfo(String serverName) {
        return SERVER_INFO_MAP.get(serverName);
    }

    public synchronized void setServerEnabled(String serverName, boolean enabled) {
        McpConfigManager.setServerEnabled(serverName, enabled);
        SERVER_INFO_MAP.get(serverName).setEnabled(enabled);
    }

    public synchronized String getServerConfig(String serverName) {
        Map<String, McpServerConfig> serverConfigMap = McpConfigManager.parseConfigFile();
        McpServerConfig config = serverConfigMap.get(serverName);
        JSONObject configJson = new JSONObject().fluentPut(serverName, (Object)config);
        JSONObject rootConfig = new JSONObject().fluentPut("mcpServers", (Object)configJson);
        return rootConfig.toJSONString(new JSONWriter.Feature[0]);
    }

    public synchronized List<ToolSpecification> getMcpTools(List<String> serverNames) {
        return serverNames.stream().flatMap(serverName -> {
            McpServerInfo serverInfo = SERVER_INFO_MAP.get(serverName);
            if (serverInfo == null) {
                return Stream.empty();
            }
            ArrayList toolSpecificationList = serverInfo.isEnabled() ? serverInfo.getMcpTools() : new ArrayList();
            toolSpecificationList.forEach(tool -> {
                ACTIVE_TOOLS_MAP.putIfAbsent(tool.name(), (String)serverName);
                TOOLS_PARAMETER_MAP.put(this.combineServerAndToolName((String)serverName, tool.name()), JsonSchemaUtil.extractParamTypeMap(tool));
            });
            return toolSpecificationList.stream();
        }).distinct().toList();
    }

    public Map<String, String> getToolParameterInfo(String toolName) {
        String serverName = ACTIVE_TOOLS_MAP.get(toolName);
        if (StringUtils.isEmpty((CharSequence)serverName)) {
            return new HashMap<String, String>();
        }
        return TOOLS_PARAMETER_MAP.get(this.combineServerAndToolName(serverName, toolName));
    }

    private String combineServerAndToolName(String serverName, String toolName) {
        return serverName + COLONS + toolName;
    }

    public synchronized CompletableFuture<ToolExecutionResult> callTool(String toolName, ToolExecutionRequest request) throws AICheckedException {
        McpClient client = CLIENT_MAP.get(ACTIVE_TOOLS_MAP.get(toolName));
        if (client == null) {
            throw new AICheckedException("server is not connected");
        }
        return CompletableFuture.supplyAsync(() -> client.executeTool(request));
    }

    public synchronized Set<String> getAllServerNames() {
        return SERVER_INFO_MAP.keySet();
    }

    public synchronized void selectEnvPath(Project project, String type, CefQueryCallback callback) {
        ApplicationManager.getApplication().invokeLater(() -> {
            Path path;
            FileChooserDescriptor descriptor = new FileChooserDescriptor(false, true, false, false, false, false);
            descriptor.setTitle(PATH_SELECTOR);
            descriptor.withFileFilter(virtualFile -> {
                if (NPX.equals(type)) {
                    if (SystemInfo.isWindows) {
                        return Arrays.stream(virtualFile.getChildren()).anyMatch(file -> file.getName().equals(NPX));
                    }
                    return Arrays.stream(virtualFile.getChildren()).anyMatch(file -> file.getName().equals("npx-cli.js"));
                }
                return Arrays.stream(virtualFile.getChildren()).anyMatch(file -> file.getName().equals(UVX));
            });
            VirtualFile virtualFile2 = FileChooser.chooseFile((FileChooserDescriptor)descriptor, (Project)project, null);
            if (virtualFile2 == null) {
                callback.success(null);
                return;
            }
            if (NPX.equals(type)) {
                path = SystemInfo.isMac ? Path.of(virtualFile2.getPath(), new String[0]).resolve("npx-cli.js") : Path.of(virtualFile2.getPath(), new String[0]).resolve(NPX);
            } else if (UVX.equals(type)) {
                path = Path.of(virtualFile2.getPath(), new String[0]).resolve(UVX);
            } else {
                throw new AIRuntimeException("Unsupported environment type: " + type);
            }
            if (!Files.isExecutable(path)) {
                NotificationUtil.warn((Project)project, (String)PluginInfoUtils.getPluginName(), (String)I18nBundle.message((String)"mcp.env.select.failed", (Object[])new Object[]{SystemInfo.isMac && NPX.equals(type) ? "npx-cli.js" : type}), null);
            }
            McpServerConnector.envCheck(project, path.toString(), type, "notifyMcpServerEnvVersion", null);
            callback.success(new JSONObject().fluentPut("data", (Object)path).toString());
        });
    }

    public synchronized void delServerEnv(Project project, String type) {
        McpEnvStore.getInstance().deleteMcpEnv(type);
        McpServerConnector.envCheck(project, null, type, "notifyMcpServerEnvVersion", null);
    }

    public synchronized void getEnvInfo(Project project) {
        for (String type : ENV_LIST) {
            String path = McpEnvStore.getInstance().getMcpEnv(type);
            McpServerConnector.envCheck(project, path, type, "notifyMcpServerEnvVersion", null);
        }
    }

    public synchronized String getServerNameByEnName(String enName) {
        String serverName = McpMarketConfigManager.getServerNameByEnName(enName);
        if (StringUtils.isEmpty((CharSequence)serverName)) {
            log.error("can not find serverName by enName, enName: {}", (Object)enName);
            return "";
        }
        return serverName;
    }

    private void buildMcpClientAndServer(Project project, String serverName, McpServerConfig serverConfig, String userId, McpMarketServer mcpMarketServer) {
        McpClient client = McpServerConnector.buildMcpClient(serverConfig);
        McpServerInfo serverInfo = this.buildMcpServerInfo(serverName, client, serverConfig.isEnabled(), mcpMarketServer);
        if (!Objects.equals(TokenManager.getInstance().getUserId(), userId)) {
            return;
        }
        if (client != null) {
            CLIENT_MAP.put(serverName, client);
        }
        SERVER_INFO_MAP.put(serverName, serverInfo);
        JSONObject jsonObject = new JSONObject().fluentPut("type", (Object)"notifyMcpConfigChanged").fluentPut("value", (Object)serverInfo);
        String message = JSON.toJSONString((Object)jsonObject);
        NotifyCallback.getInstance((Project)project).sendMessage(message);
    }

    private void buildMcpClientAndServerAsync(Project project, String serverName, McpServerConfig serverConfig, McpMarketServer mcpMarketServer) {
        String currentUserId = TokenManager.getInstance().getUserId();
        CompletableFuture.runAsync(() -> this.buildMcpClientAndServer(project, serverName, serverConfig, currentUserId, mcpMarketServer));
    }

    private void checkInit(String serverName) {
        if (SERVER_INFO_MAP.containsKey(serverName) && SERVER_INFO_MAP.get(serverName).getConnected() == 0) {
            throw new JcefResponseException(I18nBundle.message((String)"mcp.initialization.in.progress", (Object[])new Object[0]));
        }
    }

    private McpServerInfo buildMcpServerInfo(String serverName, McpClient client, boolean enabled, McpMarketServer mcpMarketServer) {
        if (client == null) {
            return new McpServerInfo(serverName, -1, enabled, new ArrayList<Map<String, Object>>(), new ArrayList<ToolSpecification>(), mcpMarketServer);
        }
        List tools = null;
        try {
            tools = client.listTools();
        }
        catch (Exception e) {
            log.warn("Failed to get tools from mcp server {}", (Object)serverName, (Object)e);
        }
        if (tools == null) {
            return new McpServerInfo(serverName, -1, enabled, new ArrayList<Map<String, Object>>(), new ArrayList<ToolSpecification>(), mcpMarketServer);
        }
        ArrayList<Map<String, Object>> uniqueTools = new ArrayList<Map<String, Object>>();
        ArrayList<ToolSpecification> uniqueMcpTools = new ArrayList<ToolSpecification>();
        for (ToolSpecification tool : tools) {
            uniqueTools.add(JsonSchemaUtil.schemaToMap(tool, serverName));
            uniqueMcpTools.add(ToolSpecification.builder().name(tool.name()).description(tool.description()).parameters(tool.parameters()).build());
        }
        return new McpServerInfo(serverName, 1, enabled, uniqueTools, uniqueMcpTools, mcpMarketServer);
    }

    private void removeConnection(String serverName) {
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            try {
                McpClient client = CLIENT_MAP.get(serverName);
                if (null != client) {
                    client.close();
                }
            }
            catch (Exception e) {
                log.warn("Cannot close MCP transport", (Throwable)e);
            }
            finally {
                CLIENT_MAP.remove(serverName);
            }
        });
    }
}


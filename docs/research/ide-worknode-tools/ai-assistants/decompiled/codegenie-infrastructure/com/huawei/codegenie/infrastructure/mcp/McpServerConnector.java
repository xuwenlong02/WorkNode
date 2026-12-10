/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  com.huawei.codegenie.common.jcefcallback.NotifyCallback
 *  com.intellij.execution.ExecutionException
 *  com.intellij.execution.configurations.GeneralCommandLine
 *  com.intellij.execution.process.CapturingProcessHandler
 *  com.intellij.execution.process.ProcessOutput
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.SystemInfo
 *  dev.langchain4j.mcp.client.DefaultMcpClient$Builder
 *  dev.langchain4j.mcp.client.McpClient
 *  dev.langchain4j.mcp.client.transport.McpTransport
 *  dev.langchain4j.mcp.client.transport.http.HttpMcpTransport
 *  dev.langchain4j.mcp.client.transport.http.HttpMcpTransport$Builder
 *  dev.langchain4j.mcp.client.transport.http.StreamableHttpMcpTransport
 *  dev.langchain4j.mcp.client.transport.http.StreamableHttpMcpTransport$Builder
 *  dev.langchain4j.mcp.client.transport.stdio.StdioMcpTransport
 *  dev.langchain4j.mcp.client.transport.stdio.StdioMcpTransport$Builder
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.Nullable
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.mcp;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.huawei.codegenie.common.jcefcallback.NotifyCallback;
import com.huawei.codegenie.infrastructure.mcp.McpEnvStore;
import com.huawei.codegenie.infrastructure.mcp.model.McpServerConfig;
import com.huawei.codegenie.infrastructure.mcp.model.McpServerEnv;
import com.intellij.execution.configurations.GeneralCommandLine;
import com.intellij.execution.process.CapturingProcessHandler;
import com.intellij.execution.process.ProcessOutput;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.SystemInfo;
import dev.langchain4j.mcp.client.DefaultMcpClient;
import dev.langchain4j.mcp.client.McpClient;
import dev.langchain4j.mcp.client.transport.McpTransport;
import dev.langchain4j.mcp.client.transport.http.HttpMcpTransport;
import dev.langchain4j.mcp.client.transport.http.StreamableHttpMcpTransport;
import dev.langchain4j.mcp.client.transport.stdio.StdioMcpTransport;
import java.io.File;
import java.nio.file.Path;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.Nullable;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class McpServerConnector {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(McpServerConnector.class);

    @Nullable
    public static McpClient buildMcpClient(McpServerConfig config) {
        log.info("MCP client build start");
        try {
            if (StringUtils.isEmpty((CharSequence)config.getUrl())) {
                return McpServerConnector.buildStdioClient(config);
            }
            return McpServerConnector.buildHttpClient(config);
        }
        catch (Exception e) {
            log.warn("build mcp connection failed:{}", (Object)e.getMessage());
            return null;
        }
    }

    private static McpClient buildHttpClient(McpServerConfig config) {
        CompletableFuture<McpClient> httpFuture = McpServerConnector.createHttpTransportFuture(config);
        CompletableFuture<McpClient> streamableFuture = McpServerConnector.createStreamableHttpTransportFuture(config);
        return McpServerConnector.handleClientCreation(httpFuture, streamableFuture, config);
    }

    private static CompletableFuture<McpClient> createHttpTransportFuture(McpServerConfig config) {
        return CompletableFuture.supplyAsync(() -> {
            try {
                HttpMcpTransport httpTransport = new HttpMcpTransport.Builder().sseUrl(config.getUrl()).customHeaders(null == config.getHeaders() ? Map.of() : config.getHeaders()).build();
                return new DefaultMcpClient.Builder().transport((McpTransport)httpTransport).toolExecutionTimeout(Duration.ofSeconds(300L)).initializationTimeout(null == config.getTimeout() ? Duration.ofSeconds(30L) : Duration.ofSeconds(config.getTimeout())).logHandler(null).build();
            }
            catch (Exception e) {
                log.debug("HttpMcpTransport connect failed: {}", (Object)e.getMessage());
                throw new AIRuntimeException("HttpMcpTransport connect failed");
            }
        });
    }

    private static CompletableFuture<McpClient> createStreamableHttpTransportFuture(McpServerConfig config) {
        return CompletableFuture.supplyAsync(() -> {
            try {
                StreamableHttpMcpTransport streamableHttpTransport = new StreamableHttpMcpTransport.Builder().url(config.getUrl()).customHeaders(null == config.getHeaders() ? Map.of() : config.getHeaders()).build();
                return new DefaultMcpClient.Builder().transport((McpTransport)streamableHttpTransport).toolExecutionTimeout(Duration.ofSeconds(300L)).initializationTimeout(null == config.getTimeout() ? Duration.ofSeconds(30L) : Duration.ofSeconds(config.getTimeout())).logHandler(null).build();
            }
            catch (Exception e) {
                log.debug("StreamableHttpMcpTransport connect failed: {}", (Object)e.getMessage());
                throw new AIRuntimeException("StreamableHttpMcpTransport connect failed");
            }
        });
    }

    private static McpClient handleClientCreation(CompletableFuture<McpClient> httpFuture, CompletableFuture<McpClient> streamableFuture, McpServerConfig config) {
        CompletableFuture<McpClient> safeHttpFuture = McpServerConnector.handleFutureCompletion(httpFuture);
        CompletableFuture<McpClient> safeStreamableFuture = McpServerConnector.handleFutureCompletion(streamableFuture);
        CompletionStage anyCompleteFuture = CompletableFuture.anyOf(safeHttpFuture, safeStreamableFuture).thenApply(result -> {
            McpClient mcpClient;
            return result instanceof McpClient ? (mcpClient = (McpClient)result) : null;
        });
        try {
            McpClient client = (McpClient)((CompletableFuture)anyCompleteFuture).get(config.getTimeout() != null ? config.getTimeout() : 30L, TimeUnit.SECONDS);
            if (client != null) {
                log.info("MCP client build success");
                return client;
            }
            return McpServerConnector.getSuccessfulClient(safeHttpFuture, safeStreamableFuture);
        }
        catch (TimeoutException e) {
            log.warn("MCP connect timeout");
            return null;
        }
        catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            log.warn("MCP connect interrupted");
            return null;
        }
        catch (ExecutionException e) {
            log.warn("MCP connect execution failed: {}", (Object)e.getMessage());
            return null;
        }
    }

    private static CompletableFuture<McpClient> handleFutureCompletion(CompletableFuture<McpClient> future) {
        return future.handle((result, ex) -> {
            if (ex != null) {
                return null;
            }
            return result;
        });
    }

    private static McpClient getSuccessfulClient(CompletableFuture<McpClient> httpFuture, CompletableFuture<McpClient> streamableFuture) {
        try {
            McpClient httpClient = httpFuture.get();
            if (httpClient != null) {
                return httpClient;
            }
        }
        catch (Exception httpClient) {
            // empty catch block
        }
        try {
            McpClient streamableClient = streamableFuture.get();
            if (streamableClient != null) {
                return streamableClient;
            }
        }
        catch (Exception exception) {
            // empty catch block
        }
        log.warn("Both MCP transport connect failed");
        return null;
    }

    public static McpClient buildStdioClient(McpServerConfig config) {
        HashMap<String, String> env = new HashMap<String, String>(Optional.ofNullable(config.getEnv()).orElse(Collections.emptyMap()));
        String mcpEnv = McpEnvStore.getInstance().getMcpEnv(config.getCommand());
        String workDir = Path.of(config.getCommand(), new String[0]).toString().contains(File.separator) ? Path.of(config.getCommand(), new String[0]).getParent().toString() : (!StringUtils.isEmpty((CharSequence)mcpEnv) ? Path.of(mcpEnv, new String[0]).getParent().toString() : "");
        if (SystemInfo.isMac) {
            env.compute("PATH", (k, currentPath) -> {
                String path = currentPath;
                path = String.join((CharSequence)":", "/usr/local/bin:/usr/bin:/bin", path);
                if (!StringUtils.isEmpty((CharSequence)workDir)) {
                    path = String.join((CharSequence)":", workDir, path);
                }
                if (!StringUtils.isEmpty((CharSequence)path) && path.startsWith(":")) {
                    path = path.substring(1);
                }
                return path;
            });
        } else if (SystemInfo.isWindows) {
            env.compute("PATH", (k, currentPath) -> {
                String path = currentPath;
                if (!StringUtils.isEmpty((CharSequence)workDir)) {
                    path = String.join((CharSequence)";", workDir, path);
                }
                if (!StringUtils.isEmpty((CharSequence)path) && path.startsWith(";")) {
                    path = path.substring(1);
                }
                return path;
            });
        }
        StdioMcpTransport stdioTransport = new StdioMcpTransport.Builder().command(McpServerConnector.buildCommand(config)).environment(env).build();
        return new DefaultMcpClient.Builder().transport((McpTransport)stdioTransport).toolExecutionTimeout(Duration.ofSeconds(300L)).initializationTimeout(null == config.getTimeout() ? Duration.ofSeconds(30L) : Duration.ofSeconds(config.getTimeout())).logHandler(null).build();
    }

    private static List<String> buildCommand(McpServerConfig config) {
        ArrayList<String> command = new ArrayList<String>();
        if (SystemInfo.isWindows && !"cmd".equalsIgnoreCase(config.getCommand())) {
            command.addAll(List.of("cmd", "/c"));
        }
        String mcpEnv = McpEnvStore.getInstance().getMcpEnv(config.getCommand());
        if (!Path.of(config.getCommand(), new String[0]).toString().contains(File.separator) && !StringUtils.isEmpty((CharSequence)mcpEnv)) {
            command.add(mcpEnv);
        } else {
            command.add(config.getCommand());
        }
        command.addAll(config.getArgs());
        return command;
    }

    private static String getVersion(String path, String type, McpServerConfig serverConfig) {
        ArrayList<String> command = new ArrayList<String>();
        if (SystemInfo.isWindows && !"cmd".equalsIgnoreCase(type)) {
            command.addAll(List.of("cmd", "/c"));
        }
        command.add(path);
        command.add("--version");
        GeneralCommandLine cmd = new GeneralCommandLine(command);
        cmd.withEnvironment(serverConfig == null ? null : serverConfig.getEnv());
        cmd.withWorkDirectory(PathManager.getHomePath());
        String version = "-1";
        CapturingProcessHandler handler = null;
        try {
            handler = new CapturingProcessHandler(cmd);
        }
        catch (com.intellij.execution.ExecutionException e) {
            log.warn("Failed to get {} version, cause {}", (Object)type, (Object)e.getMessage());
            return version;
        }
        ProcessOutput processOutput = handler.runProcess();
        if (processOutput.getExitCode() == 0 && path.contains(type)) {
            version = processOutput.getStdout().strip();
        }
        return version;
    }

    private static void getSysEnvPath(String type, CompletableFuture<String> future) {
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            ArrayList<String> command = new ArrayList<String>();
            if (SystemInfo.isWindows && !"cmd".equalsIgnoreCase(type)) {
                command.addAll(List.of("cmd", "/c"));
            }
            command.add(SystemInfo.isMac ? "which" : "where");
            command.add(type);
            GeneralCommandLine cmd = new GeneralCommandLine(command);
            try {
                CapturingProcessHandler handler = new CapturingProcessHandler(cmd);
                ProcessOutput processOutput = handler.runProcess();
                if (processOutput.getExitCode() == 0) {
                    processOutput.getStdout().lines().findFirst().ifPresent(future::complete);
                }
            }
            catch (com.intellij.execution.ExecutionException e) {
                log.warn("Failed to get {} path, cause {}", (Object)type, (Object)e.getMessage());
            }
        });
    }

    public static void envCheck(Project project, String configPath, String type, String messageType, McpServerConfig serverConfig) {
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            JSONObject jsonObject = new JSONObject().fluentPut("type", (Object)messageType);
            McpServerEnv env = new McpServerEnv();
            env.setEnv(type);
            String relativePath = configPath;
            String version = McpServerConnector.getAvailableEnv(configPath, type, serverConfig, relativePath, env);
            env.setVersion(version);
            jsonObject.put((Object)"value", (Object)env);
            String message = JSON.toJSONString((Object)jsonObject);
            NotifyCallback.getInstance((Project)project).sendMessage(message);
            if (!"-1".equals(version) && "notifyMcpServerEnvVersion".equals(messageType)) {
                McpEnvStore.getInstance().deleteMcpEnv(type);
                McpEnvStore.getInstance().addEnv(type, env.getPath());
            }
        });
    }

    private static String getAvailableEnv(String configPath, String type, McpServerConfig serverConfig, String relativePath, McpServerEnv env) {
        if (!StringUtils.isEmpty((CharSequence)relativePath)) {
            env.setPath(configPath);
            String version = McpServerConnector.getVersion(relativePath, type, serverConfig);
            return version;
        }
        String version = McpServerConnector.getDefaultEnv(type);
        if (!"-1".equals(version)) {
            env.setPath(PathManager.getHomePath() + File.separator + (SystemInfo.isWindows ? "tools\\node\\npx" : "tools/node/lib/node_modules/npm/bin/npx-cli.js"));
            return version;
        }
        version = McpServerConnector.getVersion(type, type, serverConfig);
        try {
            if (!"-1".equals(version)) {
                CompletableFuture<String> pathFuture = new CompletableFuture<String>();
                McpServerConnector.getSysEnvPath(type, pathFuture);
                env.setPath(pathFuture.get(3L, TimeUnit.SECONDS));
            }
        }
        catch (InterruptedException | ExecutionException | TimeoutException e) {
            log.error("Failed to check {} version", (Object)type);
        }
        return version;
    }

    private static String getDefaultEnv(String type) {
        if (!"npx".equals(type)) {
            log.warn("Failed to check {} version", (Object)type);
            return "-1";
        }
        return McpServerConnector.getVersion(SystemInfo.isWindows ? "tools\\node\\npx" : "tools/node/lib/node_modules/npm/bin/npx-cli.js", type, null);
    }
}


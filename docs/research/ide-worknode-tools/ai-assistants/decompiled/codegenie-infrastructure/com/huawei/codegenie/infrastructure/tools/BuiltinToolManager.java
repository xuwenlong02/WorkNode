/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.common.collect.ImmutableSet
 *  com.google.common.reflect.ClassPath
 *  com.google.common.reflect.ClassPath$ClassInfo
 *  com.huawei.codegenie.common.exception.AICheckedException
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  dev.langchain4j.agent.tool.ToolSpecification
 *  lombok.Generated
 *  org.apache.commons.collections.CollectionUtils
 *  org.apache.commons.lang3.StringUtils
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.tools;

import com.google.common.collect.ImmutableSet;
import com.google.common.reflect.ClassPath;
import com.huawei.codegenie.common.exception.AICheckedException;
import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.huawei.codegenie.infrastructure.enums.BuiltInTool;
import com.huawei.codegenie.infrastructure.enums.BuiltInToolType;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolCallBackEvent;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteRequest;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteResponse;
import com.huawei.codegenie.infrastructure.tools.builtin.ToolType;
import com.huawei.codegenie.infrastructure.tools.builtin.model.BuiltInToolInfo;
import com.huawei.codegenie.infrastructure.tools.builtin.model.BuiltinToolResponse;
import com.huawei.codegenie.infrastructure.tools.builtin.toolset.BaseBuiltinTool;
import dev.langchain4j.agent.tool.ToolSpecification;
import java.io.IOException;
import java.lang.reflect.InvocationTargetException;
import java.net.URI;
import java.net.URL;
import java.net.URLClassLoader;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Enumeration;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.stream.Stream;
import lombok.Generated;
import org.apache.commons.collections.CollectionUtils;
import org.apache.commons.lang3.StringUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class BuiltinToolManager {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(BuiltinToolManager.class);
    private static final String SCAN_PATH = BuiltinToolManager.class.getPackageName();
    private static final Map<String, BaseBuiltinTool> BUILTIN_INSTANCE_MAP = new HashMap<String, BaseBuiltinTool>();
    private static final Map<String, String> BUILTIN_TOOLS_TYPE_NAME_MAP = new HashMap<String, String>();
    private static final Map<BuiltInToolType, List<ToolSpecification>> BUILTIN_TOOLS_TYPE_MAP = new HashMap<BuiltInToolType, List<ToolSpecification>>();

    public static List<ToolSpecification> indexTools(List<String> builtinTools) {
        if (CollectionUtils.isEmpty(builtinTools)) {
            return new ArrayList<ToolSpecification>();
        }
        ArrayList<ToolSpecification> allTools = new ArrayList<ToolSpecification>();
        for (String agentTool : builtinTools) {
            BuiltInToolType agentToolType = BuiltInToolType.fromType(agentTool);
            List<ToolSpecification> tools = BuiltinToolManager.getToolsByType(agentToolType, agentTool);
            allTools.addAll(tools);
        }
        return allTools;
    }

    private static List<ToolSpecification> getToolsByType(BuiltInToolType toolType, String toolName) {
        return switch (toolType) {
            case BuiltInToolType.FILE_SYSTEM, BuiltInToolType.TERMINAL, BuiltInToolType.RULES, BuiltInToolType.COMPILE, BuiltInToolType.RAG, BuiltInToolType.DEEP_READ, BuiltInToolType.WRITE_TODO, BuiltInToolType.MOCKED_NULL_TOOL, BuiltInToolType.COMPILE_FIX, BuiltInToolType.SKILL_TOOL, BuiltInToolType.UI_VERIFICATION, BuiltInToolType.AI_COMMAND, BuiltInToolType.MEMORY_TOOL, BuiltInToolType.CHECK_ARKTS_TOOL -> BUILTIN_TOOLS_TYPE_MAP.get((Object)toolType);
            case BuiltInToolType.DEEP_READ_AGENT -> BuiltinToolManager.getDeepReadAgentTools();
            default -> throw new AIRuntimeException(String.format("Unsupported builtin tool: %s", toolName));
        };
    }

    private static ImmutableSet<ClassPath.ClassInfo> getClassInfoInJar(URL url, String packageName) throws IOException {
        if (!"jar".equals(url.getProtocol())) {
            log.warn("current URL is not jar protocol");
            throw new AIRuntimeException("current URL is not jar protocol");
        }
        int jarUrlIndex = url.getPath().lastIndexOf("!/");
        URL scanUrl = jarUrlIndex >= 0 ? URI.create(url.getPath().substring(0, jarUrlIndex)).toURL() : null;
        try (URLClassLoader classLoader = URLClassLoader.newInstance(new URL[]{scanUrl}, BuiltinToolManager.class.getClassLoader());){
            ImmutableSet immutableSet = ClassPath.from((ClassLoader)classLoader).getTopLevelClassesRecursive(packageName);
            return immutableSet;
        }
    }

    private static List<ToolSpecification> getDeepReadAgentTools() {
        Set<String> filterMap = BuiltInTool.getDeepReadAgentFilterMap();
        return Stream.of(BuiltInToolType.FILE_SYSTEM, BuiltInToolType.RAG).map(BUILTIN_TOOLS_TYPE_MAP::get).flatMap(Collection::stream).filter(tool -> !filterMap.contains(tool.name())).toList();
    }

    public static Set<String> getBuiltinToolNameSet() {
        return Collections.unmodifiableSet(BUILTIN_INSTANCE_MAP.keySet());
    }

    public static ToolExecuteResponse callTool(ToolExecuteRequest request) {
        if (request == null) {
            throw new AIRuntimeException("Failed to call builtin tool, request is null");
        }
        String toolName = request.getName();
        if (StringUtils.isEmpty((CharSequence)toolName)) {
            throw new AIRuntimeException("Failed to call builtin tool, tool name in ToolExecutionRequest is empty");
        }
        BaseBuiltinTool builtinTool = BUILTIN_INSTANCE_MAP.get(toolName);
        if (builtinTool == null) {
            throw new AIRuntimeException(String.format("Failed to call builtin tool, unsupported tool: %s", toolName));
        }
        try {
            builtinTool.init(request.getProject());
            builtinTool.validate(request.getParameters());
            BuiltinToolResponse toolResponse = builtinTool.execute(request);
            builtinTool.destroy();
            ToolExecuteResponse response = ToolExecuteResponse.success(request.getProject(), null, toolName, request.getToolCallId(), Objects.toString(toolResponse.getModelMessage()));
            response.setResultType(builtinTool.getResultType());
            response.setFrontMessage(toolResponse.getFrontMessage());
            response.setToolType(BUILTIN_TOOLS_TYPE_NAME_MAP.get(toolName));
            return response;
        }
        catch (AICheckedException | AIRuntimeException e) {
            log.error("Failed to invoke builtin tool: {}, Exception occurred: {}", (Object)toolName, (Object)e.getMessage());
            return ToolExecuteResponse.failed(request.getProject(), null, toolName, request.getToolCallId(), e.getMessage());
        }
        catch (Exception e) {
            log.error("Failed to invoke builtin tool: {}", (Object)toolName);
            return ToolExecuteResponse.failed(request.getProject(), null, toolName, request.getToolCallId(), e.getMessage());
        }
    }

    public static String getBuiltinToolResType(String toolName) {
        BaseBuiltinTool builtinTool = BUILTIN_INSTANCE_MAP.get(toolName);
        return builtinTool == null ? "toolCall" : builtinTool.getResultType();
    }

    public static Boolean checkBuiltinToolAuthorization(ToolCallBackEvent event) {
        BaseBuiltinTool builtinTool = BUILTIN_INSTANCE_MAP.get(event.getName());
        return builtinTool == null || builtinTool.needAuthorize(event);
    }

    public static List<String> getDefaultParameters(String toolName) {
        BaseBuiltinTool builtinTool = BUILTIN_INSTANCE_MAP.get(toolName);
        if (null == builtinTool) {
            return List.of();
        }
        return builtinTool.getDefaultParameters();
    }

    public static List<String> getAvailableTools() {
        ArrayList<String> availableTools = new ArrayList<String>(List.of(BuiltInToolType.FILE_SYSTEM.getType(), BuiltInToolType.TERMINAL.getType(), BuiltInToolType.COMPILE.getType(), BuiltInToolType.RULES.getType(), BuiltInToolType.DEEP_READ.getType(), BuiltInToolType.WRITE_TODO.getType(), BuiltInToolType.SKILL_TOOL.getType(), BuiltInToolType.UI_VERIFICATION.getType(), BuiltInToolType.AI_COMMAND.getType()));
        return availableTools;
    }

    static {
        try {
            Enumeration<URL> resources = BuiltinToolManager.class.getClassLoader().getResources(SCAN_PATH.replaceAll("\\.", "/") + "/builtin/toolset");
            while (resources.hasMoreElements()) {
                URL url = resources.nextElement();
                ImmutableSet<ClassPath.ClassInfo> classInfos = BuiltinToolManager.getClassInfoInJar(url, SCAN_PATH + ".builtin.toolset");
                for (ClassPath.ClassInfo classInfo : classInfos) {
                    Class<?> clazz = Class.forName(classInfo.getName());
                    if (!clazz.isAnnotationPresent(ToolType.class) || !BaseBuiltinTool.class.isAssignableFrom(clazz)) continue;
                    Object instance = null;
                    try {
                        instance = clazz.getDeclaredConstructor(new Class[0]).newInstance(new Object[0]);
                    }
                    catch (IllegalAccessException | InstantiationException | NoSuchMethodException | InvocationTargetException e) {
                        log.warn("Failed to create instance of tool: {}, Exception occurred: {}", (Object)clazz.getName(), (Object)e.getMessage());
                    }
                    if (!(instance instanceof BaseBuiltinTool)) continue;
                    BaseBuiltinTool builtinTool = instance;
                    BuiltInToolInfo toolInfo = builtinTool.getDescription();
                    ToolSpecification toolSpecification = ToolSpecification.builder().name(toolInfo.getToolName()).description(toolInfo.getDescription()).parameters(toolInfo.getParameters()).build();
                    BUILTIN_INSTANCE_MAP.putIfAbsent(toolInfo.getToolName(), builtinTool);
                    BuiltInToolType toolType = clazz.getAnnotation(ToolType.class).value();
                    BUILTIN_TOOLS_TYPE_NAME_MAP.putIfAbsent(toolInfo.getToolName(), toolType.name());
                    List<ToolSpecification> toolSpecifications = BUILTIN_TOOLS_TYPE_MAP.get((Object)toolType);
                    if (toolSpecifications != null) {
                        toolSpecifications.add(toolSpecification);
                        continue;
                    }
                    BUILTIN_TOOLS_TYPE_MAP.put(toolType, new ArrayList<ToolSpecification>(Collections.singletonList(toolSpecification)));
                }
            }
        }
        catch (IOException e) {
            log.warn("Failed to scan builtin tools: {}", (Object)e.getMessage());
        }
        catch (ClassNotFoundException e) {
            log.warn("Failed to find tool class: {}", (Object)e.getMessage());
        }
    }
}


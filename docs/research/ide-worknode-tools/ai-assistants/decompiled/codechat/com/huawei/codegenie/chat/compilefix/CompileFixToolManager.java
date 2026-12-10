/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.compilefix;

import com.huawei.codegenie.chat.model.compilefix.CompileFixConstants;
import com.huawei.codegenie.chat.util.compilefix.strategy.CheckCompilationToolUse;
import com.huawei.codegenie.chat.util.compilefix.strategy.DisplayDirectoryHierarchyToolUse;
import com.huawei.codegenie.chat.util.compilefix.strategy.EditFileToolUse;
import com.huawei.codegenie.chat.util.compilefix.strategy.ExtractFuncsToolUse;
import com.huawei.codegenie.chat.util.compilefix.strategy.FindSpecificFileToolUse;
import com.huawei.codegenie.chat.util.compilefix.strategy.GrepSearchToolUse;
import com.huawei.codegenie.chat.util.compilefix.strategy.ReadFromFileToolUse;
import com.huawei.codegenie.chat.util.compilefix.strategy.RemoveFileToolUse;
import com.huawei.codegenie.chat.util.compilefix.strategy.ToolUseStrategy;
import com.huawei.codegenie.chat.util.compilefix.strategy.ValidateJsonToolUse;
import com.huawei.codegenie.chat.util.compilefix.strategy.WriteToFileToolUse;
import com.intellij.openapi.project.Project;
import java.lang.reflect.Constructor;
import java.lang.reflect.InvocationTargetException;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class CompileFixToolManager {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(CompileFixToolManager.class);
    private static final Map<String, Class<? extends ToolUseStrategy>> TOOL_ID_TO_STRATEGY = Map.ofEntries(Map.entry("read_from_file", ReadFromFileToolUse.class), Map.entry("display_directory_hierarchy", DisplayDirectoryHierarchyToolUse.class), Map.entry("find_specific_file", FindSpecificFileToolUse.class), Map.entry("grep_search", GrepSearchToolUse.class), Map.entry("write_to_file", WriteToFileToolUse.class), Map.entry("edit_file", EditFileToolUse.class), Map.entry("remove_file", RemoveFileToolUse.class), Map.entry("check_compilation", CheckCompilationToolUse.class), Map.entry("json_validate", ValidateJsonToolUse.class), Map.entry("search_function", ExtractFuncsToolUse.class));
    private static final Map<String, String> TOOL_ID_TO_CATEGORY = Map.ofEntries(Map.entry("read_from_file", "Analysis"), Map.entry("display_directory_hierarchy", "Analysis"), Map.entry("find_specific_file", "Analysis"), Map.entry("grep_search", "Analysis"), Map.entry("json_validate", "Analysis"), Map.entry("search_function", "Analysis"), Map.entry("write_to_file", "Fix"), Map.entry("edit_file", "Fix"), Map.entry("remove_file", "Fix"), Map.entry("check_compilation", "Validation"), Map.entry("summary", "Summary"));

    private CompileFixToolManager() {
    }

    public static String convertToolIdToCategory(String toolId) {
        return TOOL_ID_TO_CATEGORY.getOrDefault(toolId, "Analysis");
    }

    public static ToolUseStrategy createTool(String toolId, @NotNull Project project, AtomicBoolean fixResult) {
        if (project == null) {
            CompileFixToolManager.$$$reportNull$$$0(0);
        }
        ToolUseStrategy instance = null;
        try {
            Class<? extends ToolUseStrategy> toolClass = TOOL_ID_TO_STRATEGY.get(toolId);
            if (toolClass == null) {
                log.error("[AI FIX] Create tool failed: Unknown toolId: {}", (Object)toolId);
                return null;
            }
            Object[] args = CompileFixToolManager.getToolArguments(toolId, project, fixResult);
            Constructor<? extends ToolUseStrategy> constructor = toolClass.getConstructor(CompileFixToolManager.getParameterTypes(args));
            instance = constructor.newInstance(args);
        }
        catch (IllegalAccessException | IllegalArgumentException | InstantiationException | NoSuchMethodException | InvocationTargetException e) {
            log.error("[AI FIX] Create tool failed: {}", (Object)e.getMessage());
        }
        return instance;
    }

    public static boolean isCompilationToolId(String toolId) {
        if (StringUtils.isEmpty((CharSequence)toolId)) {
            log.error("[AI FIX] toolId is empty or null, cannot determine if it is a compilation tool.");
            return false;
        }
        return "check_compilation".equals(toolId);
    }

    public static boolean isFixToolId(String toolId) {
        if (StringUtils.isEmpty((CharSequence)toolId)) {
            log.error("[AI FIX] toolId is empty or null, cannot determine if it is a fix tool.");
            return false;
        }
        return "write_to_file".equals(toolId) || "edit_file".equals(toolId) || "remove_file".equals(toolId);
    }

    private static Class<?>[] getParameterTypes(Object ... args) {
        Class[] parameterTypes = new Class[args.length];
        for (int i = 0; i < args.length; ++i) {
            parameterTypes[i] = args[i].getClass();
            parameterTypes[i] = CompileFixConstants.INTERFACE_MAPPING.getOrDefault(parameterTypes[i], parameterTypes[i]);
        }
        return parameterTypes;
    }

    private static Object[] getToolArguments(String toolId, @NotNull Project project, AtomicBoolean fixResult) {
        Object[] objectArray;
        if (project == null) {
            CompileFixToolManager.$$$reportNull$$$0(1);
        }
        switch (toolId) {
            case "write_to_file": 
            case "remove_file": 
            case "edit_file": 
            case "search_function": {
                Object[] objectArray2 = new Object[1];
                objectArray = objectArray2;
                objectArray2[0] = project;
                break;
            }
            case "check_compilation": {
                Object[] objectArray3 = new Object[2];
                objectArray3[0] = fixResult;
                objectArray = objectArray3;
                objectArray3[1] = project;
                break;
            }
            case "json_validate": {
                objectArray = new Object[]{};
                break;
            }
            default: {
                objectArray = new Object[]{};
            }
        }
        return objectArray;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        objectArray2[0] = "project";
        objectArray2[1] = "com/huawei/codegenie/chat/compilefix/CompileFixToolManager";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "createTool";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "getToolArguments";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


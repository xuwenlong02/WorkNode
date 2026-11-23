/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.externalSystem.ExternalSystemModulePropertyManager
 *  com.intellij.openapi.module.Module
 *  com.intellij.openapi.module.ModuleManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.roots.ModuleRootManager
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VirtualFile
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.common;

import com.huawei.common.ConfigJson;
import com.huawei.common.ConfigJsonManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.externalSystem.ExternalSystemModulePropertyManager;
import com.intellij.openapi.module.Module;
import com.intellij.openapi.module.ModuleManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.roots.ModuleRootManager;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VirtualFile;
import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class ModuleUtil {
    public static final String FD_SRC = "src";
    public static final String FD_MAIN = "main";
    public static final String FD_TEST = "test";
    public static final String FD_JS = "js";
    public static final String FD_JAVA = "java";
    private static final String FD_RESOURCE = "resources";
    private static final Logger LOGGER = Logger.getInstance(ModuleUtil.class);
    private static final String EMPTY_STRING = "";

    public static Optional<String> getModulePackageName(@NotNull Module module) {
        if (module == null) {
            ModuleUtil.$$$reportNull$$$0(0);
        }
        Objects.requireNonNull(module, "module should not be null");
        String modulePath = ModuleUtil.getModulePath(module);
        if (StringUtil.isEmpty((String)modulePath)) {
            return Optional.empty();
        }
        File jsonFile = ConfigJsonManager.getConfigJsonFile(modulePath);
        if (!jsonFile.isFile()) {
            return Optional.empty();
        }
        return Optional.ofNullable(new ConfigJson(jsonFile).getPackage());
    }

    public static Optional<String> getModuleResourcePath(@NotNull Module module, ResourceType resourceType) {
        if (module == null) {
            ModuleUtil.$$$reportNull$$$0(1);
        }
        Objects.requireNonNull(module, "module should not be null");
        String modulePath = ModuleUtil.getModulePath(module);
        if (StringUtil.isEmpty((String)modulePath)) {
            return Optional.empty();
        }
        String resourcePath = modulePath + File.separator + FD_SRC + File.separator + (switch (resourceType.ordinal()) {
            case 1 -> FD_TEST;
            default -> FD_MAIN;
        }) + File.separator + FD_RESOURCE;
        return Optional.of(FileUtil.toSystemIndependentName((String)resourcePath));
    }

    public static Optional<VirtualFile> getModuleResourceFile(@NotNull Module module, ResourceType resourceType) {
        if (module == null) {
            ModuleUtil.$$$reportNull$$$0(2);
        }
        Objects.requireNonNull(module, "module should not be null");
        Optional<String> resourcePath = ModuleUtil.getModuleResourcePath(module, resourceType);
        if (!resourcePath.isPresent()) {
            return Optional.empty();
        }
        VirtualFile resourceVirtualFile = LocalFileSystem.getInstance().refreshAndFindFileByPath(resourcePath.get());
        return Optional.ofNullable(resourceVirtualFile);
    }

    @NotNull
    public static Module[] getModuleDependencies(@NotNull Module module) {
        if (module == null) {
            ModuleUtil.$$$reportNull$$$0(3);
        }
        Objects.requireNonNull(module, "module should not be null");
        ModuleRootManager moduleRootManager = ModuleRootManager.getInstance((Module)module);
        Module[] moduleArray = moduleRootManager.getDependencies();
        if (moduleArray == null) {
            ModuleUtil.$$$reportNull$$$0(4);
        }
        return moduleArray;
    }

    @NotNull
    public static String getModulePath(Module module) {
        if (module == null) {
            return EMPTY_STRING;
        }
        VirtualFile moduleRootVirtualFile = ModuleUtil.getModuleRootVirtualFile(module);
        if (moduleRootVirtualFile == null) {
            return EMPTY_STRING;
        }
        String modulePath = moduleRootVirtualFile.getCanonicalPath();
        String string = StringUtil.isEmpty((String)modulePath) ? EMPTY_STRING : modulePath;
        if (string == null) {
            ModuleUtil.$$$reportNull$$$0(5);
        }
        return string;
    }

    public static String getModuleName(Module module) {
        if (module == null) {
            return EMPTY_STRING;
        }
        VirtualFile moduleRootVirtualFile = ModuleUtil.getModuleRootVirtualFile(module);
        if (moduleRootVirtualFile == null) {
            List<String> moduleName = Arrays.asList(module.getName().split("-"));
            return moduleName.get(moduleName.size() - 1);
        }
        return moduleRootVirtualFile.getName();
    }

    public static boolean isRootModule(Module module) {
        if (module == null || StringUtil.isEmpty((String)module.getProject().getBasePath())) {
            return false;
        }
        String projectPath = module.getProject().getBasePath();
        if (StringUtil.isEmpty((String)projectPath)) {
            return false;
        }
        String modulePath = ExternalSystemModulePropertyManager.getInstance((Module)module).getLinkedProjectPath();
        return projectPath.equals(modulePath);
    }

    public static List<Module> getTargetDeviceEntryModule(Project project, String deviceType) {
        ArrayList<Module> targetModuleList = new ArrayList<Module>();
        if (project == null || project.isDefault() || StringUtil.isEmpty((String)deviceType)) {
            return targetModuleList;
        }
        for (Module module : ModuleManager.getInstance((Project)project).getModules()) {
            ConfigJson configJson;
            File file = ConfigJsonManager.getConfigJsonFile(ModuleUtil.getModulePath(module));
            if (!file.isFile() || !"entry".equals((configJson = new ConfigJson(file)).getModuleType()) || !configJson.getDeviceType().contains(deviceType)) continue;
            targetModuleList.add(module);
        }
        return targetModuleList;
    }

    @Nullable
    private static VirtualFile getModuleRootVirtualFile(Module module) {
        VirtualFile[] moduleRootVirtualFiles = ModuleRootManager.getInstance((Module)module).getContentRoots();
        if (moduleRootVirtualFiles.length == 0) {
            return null;
        }
        return moduleRootVirtualFiles[0];
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 4, 5 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "module";
                break;
            }
            case 4: 
            case 5: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/common/ModuleUtil";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/common/ModuleUtil";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[1] = "getModuleDependencies";
                break;
            }
            case 5: {
                objectArray = objectArray2;
                objectArray2[1] = "getModulePath";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "getModulePackageName";
                break;
            }
            case 1: {
                objectArray = objectArray;
                objectArray[2] = "getModuleResourcePath";
                break;
            }
            case 2: {
                objectArray = objectArray;
                objectArray[2] = "getModuleResourceFile";
                break;
            }
            case 3: {
                objectArray = objectArray;
                objectArray[2] = "getModuleDependencies";
                break;
            }
            case 4: 
            case 5: {
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 4, 5 -> new IllegalStateException(string);
        };
    }

    public static enum ResourceType {
        MAIN_RESOURCES,
        TEST_RESOURCES;

    }
}


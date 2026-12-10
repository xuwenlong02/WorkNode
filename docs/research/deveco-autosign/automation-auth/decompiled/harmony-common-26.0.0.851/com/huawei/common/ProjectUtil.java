/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.common.collect.ImmutableSet
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VfsUtil
 *  com.intellij.openapi.vfs.VirtualFile
 */
package com.huawei.common;

import com.google.common.collect.ImmutableSet;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VfsUtil;
import com.intellij.openapi.vfs.VirtualFile;
import java.io.IOException;

public final class ProjectUtil {
    private static final Logger LOGGER = Logger.getInstance(ProjectUtil.class);
    public static final String GRADLE_HAP_PLUGIN = "com.huawei.ohos.hap";
    public static final String GRADLE_LIBRARY_PLUGIN = "com.huawei.ohos.library";
    public static final String GRADLE_APP_PLUGIN = "com.huawei.ohos.app";
    public static final String GRADLE_ACE_PLUGIN = "com.huawei.ace.hap";
    public static final String GRADLE_DECCTEST_PLUGIN = "com.huawei.ohos.decctest";
    public static final String GRADLE_JAVA_LIB_PLUGIN = "java-library";

    public static boolean isHarmonyProject(String projectPath) {
        if (StringUtil.isEmpty((String)projectPath)) {
            return false;
        }
        VirtualFile projectVirtueFile = LocalFileSystem.getInstance().refreshAndFindFileByPath(projectPath);
        return ProjectUtil.isHarmonyProject(projectVirtueFile);
    }

    public static boolean isHarmonyProject(VirtualFile projectRootFile) {
        if (projectRootFile == null) {
            return false;
        }
        VirtualFile settingsGradle = VfsUtil.refreshAndFindChild((VirtualFile)projectRootFile, (String)"settings.gradle");
        if (settingsGradle == null || !settingsGradle.isValid() || settingsGradle.isDirectory()) {
            return false;
        }
        VirtualFile buildGradle = VfsUtil.refreshAndFindChild((VirtualFile)projectRootFile, (String)"build.gradle");
        if (buildGradle == null || !buildGradle.isValid() || buildGradle.isDirectory()) {
            return false;
        }
        try {
            String plugin = ProjectUtil.removeBrackets(VfsUtil.loadText((VirtualFile)buildGradle));
            if (ProjectUtil.isHarmonyGradlePlugin(plugin)) {
                return true;
            }
        }
        catch (IOException exception) {
            LOGGER.warn("Fail to load  +" + buildGradle.getCanonicalPath());
        }
        return false;
    }

    /*
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static boolean isHarmonyGradlePlugin(String plugin) {
        ImmutableSet packageSet = ImmutableSet.of((Object)GRADLE_HAP_PLUGIN, (Object)GRADLE_APP_PLUGIN, (Object)GRADLE_ACE_PLUGIN, (Object)GRADLE_LIBRARY_PLUGIN);
        if (!StringUtil.isNotEmpty((String)plugin)) return false;
        if (!packageSet.stream().anyMatch(plugin::contains)) return false;
        return true;
    }

    private static String removeBrackets(String string) {
        StringBuilder builder = new StringBuilder(string);
        char[] chars = string.toCharArray();
        int rightBracket = 0;
        int bracketsCount = 0;
        for (int i = chars.length - 1; i > 0; --i) {
            if (chars[i] == '}') {
                if (bracketsCount == 0) {
                    rightBracket = i;
                }
                ++bracketsCount;
                continue;
            }
            if (chars[i] != '{') continue;
            if (--bracketsCount == 0) {
                builder.replace(i, rightBracket + 1, "");
            }
            if (bracketsCount < 0) break;
        }
        return builder.toString();
    }
}


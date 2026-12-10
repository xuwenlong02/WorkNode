/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.WriteAction
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VfsUtil
 *  com.intellij.openapi.vfs.VirtualFile
 */
package com.huawei.common;

import com.huawei.common.ProjectUtil;
import com.intellij.openapi.application.WriteAction;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VfsUtil;
import com.intellij.openapi.vfs.VirtualFile;
import java.io.IOException;
import java.util.Arrays;
import java.util.Collection;
import java.util.Objects;
import java.util.stream.Collectors;

public class HarmonyProjectDetector {
    private static final Logger LOG = Logger.getInstance(HarmonyProjectDetector.class);

    public static boolean containsHarmonyGradlePlugin(String projectPath, boolean doRefresh) {
        if (StringUtil.isEmpty((String)projectPath)) {
            return false;
        }
        VirtualFile projectVirtueFile = LocalFileSystem.getInstance().refreshAndFindFileByPath(projectPath);
        return HarmonyProjectDetector.containsHarmonyGradlePlugin(projectVirtueFile, doRefresh);
    }

    public static boolean isHarmonyProject(VirtualFile projectRootFile, boolean doRefresh) {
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
            String plugin;
            if (doRefresh) {
                WriteAction.run(() -> buildGradle.refresh(false, false));
            }
            if (ProjectUtil.isHarmonyGradlePlugin(plugin = HarmonyProjectDetector.removeBrackets(VfsUtil.loadText((VirtualFile)buildGradle)))) {
                return true;
            }
        }
        catch (IOException e) {
            LOG.warn("Fail to load  +" + buildGradle.getCanonicalPath());
        }
        return false;
    }

    public static boolean containsHarmonyGradlePlugin(VirtualFile projectRootFile, boolean doRefresh) {
        if (projectRootFile == null) {
            return false;
        }
        return HarmonyProjectDetector.containsHarmony(projectRootFile, doRefresh);
    }

    private static boolean containsHarmony(VirtualFile projectRootFile, boolean doRefresh) {
        Collection files = Arrays.stream(projectRootFile.getChildren()).filter(VirtualFile::isDirectory).map(file -> VfsUtil.refreshAndFindChild((VirtualFile)file, (String)"build.gradle")).filter(Objects::nonNull).filter(VirtualFile::isValid).filter(file -> !file.isDirectory()).collect(Collectors.toList());
        VirtualFile rootBuildGradle = VfsUtil.refreshAndFindChild((VirtualFile)projectRootFile, (String)"build.gradle");
        if (rootBuildGradle != null && rootBuildGradle.isValid() && !rootBuildGradle.isDirectory()) {
            files.add(rootBuildGradle);
        }
        if (files.isEmpty()) {
            LOG.warn("build.gradle not found!");
            return false;
        }
        for (VirtualFile virtualFile : files) {
            try {
                String plugin;
                if (doRefresh) {
                    WriteAction.run(() -> virtualFile.refresh(false, false));
                }
                if (!ProjectUtil.isHarmonyGradlePlugin(plugin = HarmonyProjectDetector.removeBrackets(VfsUtil.loadText((VirtualFile)virtualFile)))) continue;
                return true;
            }
            catch (IOException e) {
                LOG.warn("Fail to load  +" + virtualFile.getCanonicalPath());
            }
        }
        return false;
    }

    private static String removeBrackets(String string) {
        StringBuilder builder = new StringBuilder(string);
        char[] chars = string.toCharArray();
        int rightBracket = 0;
        int brackets = 0;
        for (int i = chars.length - 1; 0 < i; --i) {
            if (chars[i] == '}') {
                if (brackets == 0) {
                    rightBracket = i;
                }
                ++brackets;
                continue;
            }
            if (chars[i] != '{') continue;
            if (--brackets == 0) {
                builder.replace(i, rightBracket + 1, "");
            }
            if (brackets < 0) break;
        }
        return builder.toString();
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.BrowserUtil
 *  com.intellij.openapi.module.Module
 *  com.intellij.openapi.module.ModuleManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.util.ui.UIUtil
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hos.login.util;

import com.intellij.ide.BrowserUtil;
import com.intellij.openapi.module.Module;
import com.intellij.openapi.module.ModuleManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.util.ui.UIUtil;
import java.awt.Color;
import java.awt.Component;
import java.io.File;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import javax.swing.Icon;
import javax.swing.JLabel;
import org.apache.commons.lang3.StringUtils;

public class BaseCommonUtils {
    public static List<String> getModuleNames(Project project) {
        ArrayList<String> result = new ArrayList<String>();
        String basePath = project.getBasePath();
        for (Module module : ModuleManager.getInstance((Project)project).getModules()) {
            File moduleDir = Paths.get(basePath, module.getName()).toFile();
            if (!moduleDir.isDirectory() || !moduleDir.exists()) continue;
            result.add(module.getName());
        }
        if (result.size() > 1) {
            Collections.sort(result);
        }
        return result;
    }

    public static List<Module> getAllModuleList(Project project) {
        ArrayList<Module> moduleList = new ArrayList<Module>();
        for (Module module : ModuleManager.getInstance((Project)project).getSortedModules()) {
            VirtualFile moduleFile = module.getModuleFile();
            if (moduleFile == null || moduleFile.getParent() == null) continue;
            String moduleDir = moduleFile.getParent().getPath();
            File srcDir = Paths.get(moduleDir, "src").toFile();
            File buildGradleFile = Paths.get(moduleDir, "build.gradle").toFile();
            if (!srcDir.exists() || !buildGradleFile.exists()) continue;
            moduleList.add(module);
        }
        if (moduleList.size() > 1) {
            Collections.sort(moduleList, new Comparator<Module>(){

                @Override
                public int compare(Module o1, Module o2) {
                    return o1.getName().compareTo(o2.getName());
                }
            });
        }
        return moduleList;
    }

    public static void setPanelColor(Component jPanel, Color darculaColor, Color notDarculaColor) {
        if (UIUtil.isUnderDarcula()) {
            jPanel.setBackground(darculaColor);
        } else {
            jPanel.setBackground(notDarculaColor);
        }
    }

    public static void switchImageByTheme(JLabel jLabel, Icon darculaIcon, Icon notDarculaIcon) {
        if (UIUtil.isUnderDarcula()) {
            jLabel.setIcon(darculaIcon);
        } else {
            jLabel.setIcon(notDarculaIcon);
        }
    }

    public static void openURL(String str) {
        if (StringUtils.isEmpty((CharSequence)str)) {
            return;
        }
        BrowserUtil.open((String)str);
    }

    public static boolean isNotEmpty(String str) {
        return !BaseCommonUtils.isEmpty(str);
    }

    public static boolean isEmpty(String str) {
        return str == null || str.trim().length() == 0;
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.plugins.IdeaPluginDescriptor
 *  com.intellij.ide.plugins.PluginManager
 *  com.intellij.openapi.extensions.PluginId
 */
package com.huawei.deveco.hos.login.util;

import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.util.UpdateType;
import com.intellij.ide.plugins.IdeaPluginDescriptor;
import com.intellij.ide.plugins.PluginManager;
import com.intellij.openapi.extensions.PluginId;
import java.util.List;

public class VersionUtil {
    public static final String PLUGIN_ID = IdeProperties.getProperty("hiai.plugin.id");
    private static final String DEFAULT_VERSION = "0.0.0";
    private static boolean isUpdate = true;
    private static UpdateType updateType = UpdateType.UPDATE_CHECK;

    public static boolean isUpdate() {
        return isUpdate;
    }

    public static void setIsUpdate(boolean isUpdate) {
        VersionUtil.isUpdate = isUpdate;
    }

    public static UpdateType getUpdateType() {
        return updateType;
    }

    public static void setUpdateType(UpdateType type) {
        updateType = type;
    }

    public static String getCurrentVersion() {
        IdeaPluginDescriptor[] pluginDescriptors = PluginManager.getPlugins();
        if (pluginDescriptors == null || pluginDescriptors.length == 0) {
            return DEFAULT_VERSION;
        }
        for (IdeaPluginDescriptor pluginDescriptor : pluginDescriptors) {
            if (!pluginDescriptor.getPluginId().equals((Object)PluginId.getId((String)PLUGIN_ID))) continue;
            return pluginDescriptor.getVersion();
        }
        return DEFAULT_VERSION;
    }

    private static void addPlugin(List<IdeaPluginDescriptor> pluginDescriptors, List<IdeaPluginDescriptor> myPluginDescriptors) {
        for (IdeaPluginDescriptor pluginDescriptor : pluginDescriptors) {
            PluginId pluginId = pluginDescriptor.getPluginId();
            if (pluginId == null) continue;
            myPluginDescriptors.add(pluginDescriptor);
        }
        myPluginDescriptors.sort((o1, o2) -> o2.getVersion().compareTo(o1.getVersion()));
    }
}


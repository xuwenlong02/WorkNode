/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONObject
 *  com.google.gson.Gson
 *  com.google.gson.GsonBuilder
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.ProjectManager
 *  com.intellij.openapi.vfs.VirtualFileManager
 */
package com.huawei.common;

import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONObject;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.huawei.common.ConfigJson;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.ProjectManager;
import com.intellij.openapi.vfs.VirtualFileManager;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.OpenOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Consumer;
import java.util.stream.Collectors;

public enum ConfigJsonManager {
    INSTANCE;

    private static final Logger LOG;
    private static final String CONFIG_JSON = "config.json";
    private final Map<String, ConfigJson> jsonMap = new LinkedHashMap<String, ConfigJson>(10, 0.9f, true){
        private static final long serialVersionUID = -5591308862919548168L;

        @Override
        protected boolean removeEldestEntry(Map.Entry<String, ConfigJson> eldest) {
            return this.size() > 50;
        }
    };
    private final Object jsonMapLock = new Object();
    private final Gson gson = new GsonBuilder().setPrettyPrinting().create();

    public static File getConfigJsonFile(String modulePath) {
        return Paths.get(modulePath, "src", "main", CONFIG_JSON).toFile();
    }

    public void updateJson(File jsonFile, Consumer<ConfigJson> consumer) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        consumer.accept(configJson);
        try {
            Files.write(configJson.getConfigFile(), this.gson.toJson((Object)configJson.getRootJsonObj()).getBytes(StandardCharsets.UTF_8), new OpenOption[0]);
            VirtualFileManager virtualFileManager = VirtualFileManager.getInstance();
            if (virtualFileManager != null) {
                virtualFileManager.syncRefresh();
                this.updateJsonMap(jsonFile);
            }
        }
        catch (IOException e) {
            LOG.error(e.getMessage());
        }
    }

    public String getModuleName(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        if (configJson == null) {
            return "";
        }
        return configJson.getModuleName();
    }

    public JSONObject updateJsonWithOutWriting(File jsonFile, Consumer<ConfigJson> consumer) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        consumer.accept(configJson);
        return configJson.getRootJsonObj();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void updateJsonMap(File jsonFile) {
        Object object = this.jsonMapLock;
        synchronized (object) {
            try {
                ConfigJson configJson = new ConfigJson(jsonFile);
                if (configJson.getRootJsonObj() != null) {
                    this.jsonMap.put(jsonFile.getCanonicalPath(), configJson);
                }
            }
            catch (IOException e) {
                LOG.error(e.getMessage());
            }
        }
    }

    public boolean isWearableModule(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.isWearableModule();
    }

    public boolean isLiteWearableModule(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.isLiteWearableModule();
    }

    public boolean isLiteModule(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.isLiteModule();
    }

    public boolean isEntryModule(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.isEntryModule();
    }

    public boolean isHarModule(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.isHarModule();
    }

    public String getDeviceType(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.getDeviceType();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private ConfigJson getJsonObject(File jsonFile) {
        String jsonFilePath = jsonFile.toPath().normalize().toString();
        Object object = this.jsonMapLock;
        synchronized (object) {
            return this.jsonMap.computeIfAbsent(jsonFilePath, key -> new ConfigJson(jsonFile));
        }
    }

    public String getModuleType(File file) {
        ConfigJson configJson = this.getJsonObject(file);
        return configJson.getModuleType();
    }

    public String getPackage(File file) {
        ConfigJson configJson = this.getJsonObject(file);
        return configJson.getPackage();
    }

    public boolean isAceModule(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.isAceModule();
    }

    public boolean isEtsModule(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.isEtsModule();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void syncConfigMap() {
        Object object = this.jsonMapLock;
        synchronized (object) {
            for (Map.Entry<String, ConfigJson> entry : this.jsonMap.entrySet()) {
                File configFile = new File(entry.getKey());
                if (!configFile.exists()) continue;
                entry.setValue(new ConfigJson(configFile));
            }
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void removeDisaposedProject() {
        List openProjectsPath = Arrays.stream(ProjectManager.getInstance().getOpenProjects()).map(project -> Paths.get(project.getBasePath(), new String[0]).normalize()).collect(Collectors.toList());
        Object object = this.jsonMapLock;
        synchronized (object) {
            this.jsonMap.entrySet().removeIf(entry -> this.canBeRemove(openProjectsPath, Paths.get((String)entry.getKey(), new String[0])));
        }
    }

    private boolean canBeRemove(List<Path> openProjectsPath, Path candicatePath) {
        for (Path path : openProjectsPath) {
            if (!candicatePath.startsWith(path)) continue;
            return false;
        }
        return true;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void removeDisposedModule() {
        Object object = this.jsonMapLock;
        synchronized (object) {
            this.jsonMap.entrySet().removeIf(entry -> !new File((String)entry.getKey()).exists());
        }
    }

    public boolean isInputModule(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.isInputModule();
    }

    public JSONArray getAbilityArray(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.getAbilityArray();
    }

    public List<String> getPageAbilityNames(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.getPageAbilityNames();
    }

    public boolean isTargetAbilityContainsForms(File jsonFile, String targetAbilityName) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.isTargetAbilityContainsForms(targetAbilityName);
    }

    public String getTargetAbilityFormsType(File jsonFile, String targetAbilityName) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.getTargetAbilityFormsType(targetAbilityName);
    }

    public int getFormsNum(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.getFormsNum();
    }

    public Set<String> getFormsNameSet(File jsonFile) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.getFormsNameSet();
    }

    public boolean isBaliServiceWidget(File jsonFile, String widgetName) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.isBaliServiceWidget(widgetName);
    }

    public String getSrcPathByAbilityName(File jsonFile, String abilityName) {
        ConfigJson configJson = this.getJsonObject(jsonFile);
        return configJson.getSrcPathByAbilityName(abilityName);
    }

    static {
        LOG = Logger.getInstance(ConfigJsonManager.class);
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 */
package com.huawei.deveco.projectmgmt.ohos.signature.common;

import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

public final class SignConfigManager {
    private static final Logger LOGGER = Logger.getInstance(SignConfigManager.class);
    private static final SignConfigManager INSTANCE = new SignConfigManager();
    private Project project;
    private HvigorProjectModelV2<?> projectModel;
    private boolean isInstallationFree;
    private Set<String> reqPermissions = new HashSet<String>();
    private boolean isShowSigningConfigs = false;
    private String repeatBundleName = "";
    private Map<String, String> repeatKey = new HashMap<String, String>();

    private SignConfigManager() {
    }

    public static SignConfigManager getInstance() {
        return INSTANCE;
    }

    public Project getProject() {
        return this.project;
    }

    public void setProject(Project project) {
        this.project = project;
    }

    public HvigorProjectModelV2<?> getProjectModel() {
        return this.projectModel;
    }

    public void setProjectModel(HvigorProjectModelV2<?> projectModel) {
        this.projectModel = projectModel;
    }

    public boolean isInstallationFree() {
        return this.isInstallationFree;
    }

    public void setInstallationFree(boolean isInstallationFree) {
        this.isInstallationFree = isInstallationFree;
    }

    public Set<String> getReqPermissions() {
        return this.reqPermissions;
    }

    public void setReqPermissions(Set<String> reqPermissions) {
        if (reqPermissions == null) {
            LOGGER.warn("reqPermissions is null, using empty set");
            this.reqPermissions = new HashSet<String>();
        } else {
            this.reqPermissions = reqPermissions;
        }
    }

    public boolean isShowSigningConfigs() {
        return this.isShowSigningConfigs;
    }

    public void setShowSigningConfigs(boolean isShowSigningConfigs) {
        this.isShowSigningConfigs = isShowSigningConfigs;
    }

    public String getRepeatBundleName() {
        return this.repeatBundleName;
    }

    public void setRepeatBundleName(String repeatBundleName) {
        this.repeatBundleName = repeatBundleName;
    }

    public Map<String, String> getRepeatKey() {
        return this.repeatKey;
    }
}


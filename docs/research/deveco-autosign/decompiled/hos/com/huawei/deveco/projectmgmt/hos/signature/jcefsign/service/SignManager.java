/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.intellij.openapi.project.Project
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.intellij.openapi.project.Project;
import java.awt.Component;
import java.util.Set;

public final class SignManager {
    private static final SignManager INSTANCE = new SignManager();
    private Project project;
    private ProjectModel projectModel;
    private boolean isInstallFree;
    private String repeatBundleName = "";
    private String repeatKey = "";
    private Set<String> duplicatePermissionModules;
    private Component rootPanel;

    private SignManager() {
    }

    public Component getRootPanel() {
        return this.rootPanel;
    }

    public void setRootPanel(Component rootPanel) {
        this.rootPanel = rootPanel;
    }

    public static SignManager getInstance() {
        return INSTANCE;
    }

    public Project getProject() {
        return this.project;
    }

    public void setProject(Project project) {
        this.project = project;
    }

    public ProjectModel getProjectModel() {
        return this.projectModel;
    }

    public void setProjectModel(ProjectModel projectModel) {
        this.projectModel = projectModel;
    }

    public boolean isInstallFree() {
        return this.isInstallFree;
    }

    public void setInstallFree(boolean isInstallFreeFlag) {
        this.isInstallFree = isInstallFreeFlag;
    }

    public String getRepeatBundleName() {
        return this.repeatBundleName;
    }

    public void setRepeatBundleName(String repeatBundleName) {
        this.repeatBundleName = repeatBundleName;
    }

    public String getRepeatKey() {
        return this.repeatKey;
    }

    public void setRepeatKey(String repeatKey) {
        this.repeatKey = repeatKey;
    }

    public Set<String> getDuplicatePermissionModules() {
        return this.duplicatePermissionModules;
    }

    public void setDuplicatePermissionModules(Set<String> duplicatePermissionModules) {
        this.duplicatePermissionModules = duplicatePermissionModules;
    }
}


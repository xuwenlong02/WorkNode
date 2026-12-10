/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.CapabilityService;
import java.util.Collections;
import java.util.List;
import java.util.Set;

public final class AutoSignParam {
    private static AutoSignParam instance;
    private String teamId = "";
    private String bundleName = "";
    private String configName = "";
    private String path = "";
    private String triggerType = "unknown";
    private boolean enableCapability = false;
    private String appId = "";
    private String projectId = "";
    private boolean containsApplyingAclPermission = false;
    private Set<String> aclPermissionSet = Collections.emptySet();
    private List<CapabilityService.Service> capabilities = Collections.emptyList();
    private boolean fromSigningView = false;

    public static synchronized AutoSignParam getInstance() {
        if (instance == null) {
            instance = new AutoSignParam();
        }
        return instance;
    }

    public String getTeamId() {
        return this.teamId;
    }

    public void setTeamId(String teamId) {
        this.teamId = teamId;
    }

    public String getBundleName() {
        return this.bundleName;
    }

    public void setBundleName(String bundleName) {
        this.bundleName = bundleName;
    }

    public String getPath() {
        return this.path;
    }

    public String getTriggerType() {
        return this.triggerType;
    }

    public void setTriggerType(String triggerType) {
        this.triggerType = triggerType;
    }

    public void setPath(String path) {
        this.path = path;
    }

    public String getConfigName() {
        return this.configName;
    }

    public void setConfigName(String configName) {
        this.configName = configName;
    }

    public boolean isEnableCapability() {
        return this.enableCapability;
    }

    public void setEnableCapability(boolean enableCapability) {
        this.enableCapability = enableCapability;
    }

    public String getAppId() {
        return this.appId;
    }

    public void setAppId(String appId) {
        this.appId = appId;
    }

    public String getProjectId() {
        return this.projectId;
    }

    public void setProjectId(String projectId) {
        this.projectId = projectId;
    }

    public boolean isContainsApplyingAclPermission() {
        return this.containsApplyingAclPermission;
    }

    public void setContainsApplyingAclPermission(boolean containsApplyingAclPermission) {
        this.containsApplyingAclPermission = containsApplyingAclPermission;
    }

    public Set<String> getAclPermissionSet() {
        return this.aclPermissionSet;
    }

    public void setAclPermissionSet(Set<String> aclPermissionSet) {
        this.aclPermissionSet = aclPermissionSet;
    }

    public List<CapabilityService.Service> getCapabilities() {
        return this.capabilities;
    }

    public void setCapabilities(List<CapabilityService.Service> capabilities) {
        this.capabilities = capabilities;
    }

    public void copyFrom(AutoSignParam other) {
        if (other == null) {
            return;
        }
        this.teamId = other.teamId;
        this.bundleName = other.bundleName;
        this.configName = other.configName;
        this.path = other.path;
        this.triggerType = other.triggerType;
        this.enableCapability = other.enableCapability;
        this.appId = other.appId;
        this.projectId = other.projectId;
        this.containsApplyingAclPermission = other.containsApplyingAclPermission;
        this.aclPermissionSet = other.aclPermissionSet;
        this.capabilities = other.capabilities;
        this.fromSigningView = other.fromSigningView;
    }

    public void clear() {
        this.teamId = "";
        this.bundleName = "";
        this.configName = "";
        this.path = "";
        this.triggerType = "unknown";
        this.enableCapability = false;
        this.appId = "";
        this.projectId = "";
        this.containsApplyingAclPermission = false;
        this.aclPermissionSet = Collections.emptySet();
        this.capabilities = Collections.emptyList();
        this.fromSigningView = false;
    }

    public boolean isFromSigningView() {
        return this.fromSigningView;
    }

    public void setFromSigningView(boolean fromSigningView) {
        this.fromSigningView = fromSigningView;
    }
}


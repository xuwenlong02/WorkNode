/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.RemoteAclDetail;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.RemoteAclScene;
import java.util.List;
import lombok.Generated;

public class DisplayAclDetail {
    private String permissionName;
    private List<LocalAclConfig> localConfigs;
    private RemoteAclDetail.AclCloudInfo cloudInfo;
    private boolean aclFlag;
    private List<RemoteAclScene.AclScene> scenarioList;

    public DisplayAclDetail(String permissionName, String grantType, List<LocalAclConfig> localConfig, RemoteAclDetail.AclCloudInfo cloudInfo, boolean aclFlag) {
        this.permissionName = permissionName;
        this.cloudInfo = cloudInfo;
        this.cloudInfo.setGrantType(grantType);
        this.localConfigs = localConfig;
        this.aclFlag = aclFlag;
    }

    @Generated
    public String getPermissionName() {
        return this.permissionName;
    }

    @Generated
    public List<LocalAclConfig> getLocalConfigs() {
        return this.localConfigs;
    }

    @Generated
    public RemoteAclDetail.AclCloudInfo getCloudInfo() {
        return this.cloudInfo;
    }

    @Generated
    public boolean isAclFlag() {
        return this.aclFlag;
    }

    @Generated
    public List<RemoteAclScene.AclScene> getScenarioList() {
        return this.scenarioList;
    }

    @Generated
    public void setPermissionName(String permissionName) {
        this.permissionName = permissionName;
    }

    @Generated
    public void setLocalConfigs(List<LocalAclConfig> localConfigs) {
        this.localConfigs = localConfigs;
    }

    @Generated
    public void setCloudInfo(RemoteAclDetail.AclCloudInfo cloudInfo) {
        this.cloudInfo = cloudInfo;
    }

    @Generated
    public void setAclFlag(boolean aclFlag) {
        this.aclFlag = aclFlag;
    }

    @Generated
    public void setScenarioList(List<RemoteAclScene.AclScene> scenarioList) {
        this.scenarioList = scenarioList;
    }

    public static class AclPermissionAbility {
        private String abilityName;
        private boolean valid;

        public AclPermissionAbility(String abilityName, boolean valid) {
            this.abilityName = abilityName;
            this.valid = valid;
        }

        @Generated
        public String getAbilityName() {
            return this.abilityName;
        }

        @Generated
        public boolean isValid() {
            return this.valid;
        }

        @Generated
        public void setAbilityName(String abilityName) {
            this.abilityName = abilityName;
        }

        @Generated
        public void setValid(boolean valid) {
            this.valid = valid;
        }
    }

    public static class AclPermissionReason {
        private String reasonName;
        private String reasonValue;
        private boolean valid;

        public AclPermissionReason(String reasonName, String reasonValue, boolean valid) {
            this.reasonName = reasonName;
            this.reasonValue = reasonValue;
            this.valid = valid;
        }

        @Generated
        public String getReasonName() {
            return this.reasonName;
        }

        @Generated
        public String getReasonValue() {
            return this.reasonValue;
        }

        @Generated
        public boolean isValid() {
            return this.valid;
        }

        @Generated
        public void setReasonName(String reasonName) {
            this.reasonName = reasonName;
        }

        @Generated
        public void setReasonValue(String reasonValue) {
            this.reasonValue = reasonValue;
        }

        @Generated
        public void setValid(boolean valid) {
            this.valid = valid;
        }
    }

    public static class LocalAclConfig {
        private String moduleName;
        private AclPermissionReason reason;
        private List<AclPermissionAbility> abilities;
        private String when;

        @Generated
        public String getModuleName() {
            return this.moduleName;
        }

        @Generated
        public AclPermissionReason getReason() {
            return this.reason;
        }

        @Generated
        public List<AclPermissionAbility> getAbilities() {
            return this.abilities;
        }

        @Generated
        public String getWhen() {
            return this.when;
        }

        @Generated
        public void setModuleName(String moduleName) {
            this.moduleName = moduleName;
        }

        @Generated
        public void setReason(AclPermissionReason reason) {
            this.reason = reason;
        }

        @Generated
        public void setAbilities(List<AclPermissionAbility> abilities) {
            this.abilities = abilities;
        }

        @Generated
        public void setWhen(String when) {
            this.when = when;
        }
    }
}


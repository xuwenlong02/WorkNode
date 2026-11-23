/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.RemoteAclScene;
import java.util.List;
import lombok.Generated;

public class RemoteAclDetail {
    private String permissionName;
    private String grantType;
    private List<AclCloudInfo> permissionLanguages;
    private List<RemoteAclScene.AclScene> scenarioList;

    @Generated
    public String getPermissionName() {
        return this.permissionName;
    }

    @Generated
    public String getGrantType() {
        return this.grantType;
    }

    @Generated
    public List<AclCloudInfo> getPermissionLanguages() {
        return this.permissionLanguages;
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
    public void setGrantType(String grantType) {
        this.grantType = grantType;
    }

    @Generated
    public void setPermissionLanguages(List<AclCloudInfo> permissionLanguages) {
        this.permissionLanguages = permissionLanguages;
    }

    @Generated
    public void setScenarioList(List<RemoteAclScene.AclScene> scenarioList) {
        this.scenarioList = scenarioList;
    }

    public static class AclCloudInfo {
        private String language;
        private String desc;
        private String briefInfo;
        private String grantType;
        private String reasonTemplate;
        private String reasonPrompt;
        private boolean applied;
        private boolean applying;

        @Generated
        public String getLanguage() {
            return this.language;
        }

        @Generated
        public String getDesc() {
            return this.desc;
        }

        @Generated
        public String getBriefInfo() {
            return this.briefInfo;
        }

        @Generated
        public String getGrantType() {
            return this.grantType;
        }

        @Generated
        public String getReasonTemplate() {
            return this.reasonTemplate;
        }

        @Generated
        public String getReasonPrompt() {
            return this.reasonPrompt;
        }

        @Generated
        public boolean isApplied() {
            return this.applied;
        }

        @Generated
        public boolean isApplying() {
            return this.applying;
        }

        @Generated
        public void setLanguage(String language) {
            this.language = language;
        }

        @Generated
        public void setDesc(String desc) {
            this.desc = desc;
        }

        @Generated
        public void setBriefInfo(String briefInfo) {
            this.briefInfo = briefInfo;
        }

        @Generated
        public void setGrantType(String grantType) {
            this.grantType = grantType;
        }

        @Generated
        public void setReasonTemplate(String reasonTemplate) {
            this.reasonTemplate = reasonTemplate;
        }

        @Generated
        public void setReasonPrompt(String reasonPrompt) {
            this.reasonPrompt = reasonPrompt;
        }

        @Generated
        public void setApplied(boolean applied) {
            this.applied = applied;
        }

        @Generated
        public void setApplying(boolean applying) {
            this.applying = applying;
        }
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

import java.util.List;
import lombok.Generated;

public class RemoteAclScene {
    private String permissionName;
    private List<AclScene> scenarioList;

    @Generated
    public String getPermissionName() {
        return this.permissionName;
    }

    @Generated
    public List<AclScene> getScenarioList() {
        return this.scenarioList;
    }

    @Generated
    public void setPermissionName(String permissionName) {
        this.permissionName = permissionName;
    }

    @Generated
    public void setScenarioList(List<AclScene> scenarioList) {
        this.scenarioList = scenarioList;
    }

    public static class AclScene {
        private String key;
        private String value;

        @Generated
        public String getKey() {
            return this.key;
        }

        @Generated
        public String getValue() {
            return this.value;
        }

        @Generated
        public void setKey(String key) {
            this.key = key;
        }

        @Generated
        public void setValue(String value) {
            this.value = value;
        }
    }
}


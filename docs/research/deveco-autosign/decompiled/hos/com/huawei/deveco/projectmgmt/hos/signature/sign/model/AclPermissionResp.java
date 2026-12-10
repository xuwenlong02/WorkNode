/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import java.util.Set;

public class AclPermissionResp {
    private String name;
    private Set<String> modules;

    public AclPermissionResp() {
    }

    public AclPermissionResp(String name, Set<String> modules) {
        this.name = name;
        this.modules = modules;
    }

    public String getName() {
        return this.name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public Set<String> getModules() {
        return this.modules;
    }

    public void setModules(Set<String> modules) {
        this.modules = modules;
    }
}


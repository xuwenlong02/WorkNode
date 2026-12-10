/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.ohos.signature.model;

public class SigningConfigsReq {
    private String name;
    private String bundleName;
    private Object material;
    private String type;
    private String errorMessage;

    public SigningConfigsReq(String name, String bundleName, Object material, String type) {
        this.name = name;
        this.bundleName = bundleName;
        this.material = material;
        this.type = type;
    }

    public String getName() {
        return this.name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public String getBundleName() {
        return this.bundleName;
    }

    public void setBundleName(String bundleName) {
        this.bundleName = bundleName;
    }

    public Object getMaterial() {
        return this.material;
    }

    public void setMaterial(Object material) {
        this.material = material;
    }

    public String getType() {
        return this.type;
    }

    public void setType(String type) {
        this.type = type;
    }

    public String getErrorMessage() {
        return this.errorMessage;
    }

    public void setErrorMessage(String errorMessage) {
        this.errorMessage = errorMessage;
    }
}


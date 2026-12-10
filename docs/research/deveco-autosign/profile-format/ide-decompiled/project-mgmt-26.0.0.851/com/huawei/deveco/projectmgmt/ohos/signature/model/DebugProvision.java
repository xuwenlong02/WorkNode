/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.gson.annotations.SerializedName
 */
package com.huawei.deveco.projectmgmt.ohos.signature.model;

import com.google.gson.annotations.SerializedName;
import com.huawei.deveco.projectmgmt.ohos.signature.model.AclList;
import com.huawei.deveco.projectmgmt.ohos.signature.model.BundleInfo;
import com.huawei.deveco.projectmgmt.ohos.signature.model.RestrictedPermission;
import com.huawei.deveco.projectmgmt.ohos.signature.model.Validity;

public class DebugProvision {
    @SerializedName(value="version-name")
    private String versionName;
    @SerializedName(value="version-code")
    private int versioncode;
    @SerializedName(value="app-distribution-type")
    private String distributionType;
    @SerializedName(value="uuid")
    private String uuid;
    @SerializedName(value="validity")
    private Validity validity;
    @SerializedName(value="type")
    private String type;
    @SerializedName(value="bundle-info")
    private BundleInfo bundleInfo;
    @SerializedName(value="acls")
    private AclList acls;
    @SerializedName(value="permissions")
    private RestrictedPermission permission;
    @SerializedName(value="issuer")
    private String issuer;

    public String getVersionName() {
        return this.versionName;
    }

    public void setVersionName(String versionName) {
        this.versionName = versionName;
    }

    public int getVersioncode() {
        return this.versioncode;
    }

    public void setVersioncode(int versioncode) {
        this.versioncode = versioncode;
    }

    public String getUuid() {
        return this.uuid;
    }

    public void setUuid(String uuid) {
        this.uuid = uuid;
    }

    public Validity getValidity() {
        return this.validity;
    }

    public void setValidity(Validity validity) {
        this.validity = validity;
    }

    public String getType() {
        return this.type;
    }

    public void setType(String type) {
        this.type = type;
    }

    public BundleInfo getBundleInfo() {
        return this.bundleInfo;
    }

    public void setBundleInfo(BundleInfo bundleInfo) {
        this.bundleInfo = bundleInfo;
    }

    public AclList getAcls() {
        return this.acls;
    }

    public void setAcls(AclList acls) {
        this.acls = acls;
    }

    public RestrictedPermission getPermission() {
        return this.permission;
    }

    public void setPermission(RestrictedPermission permission) {
        this.permission = permission;
    }

    public String getIssuer() {
        return this.issuer;
    }

    public void setIssuer(String issuer) {
        this.issuer = issuer;
    }

    public String getDistributionType() {
        return this.distributionType;
    }

    public void setDistributionType(String distributionType) {
        this.distributionType = distributionType;
    }
}


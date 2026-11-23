/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.annotation.JSONField
 */
package com.huawei.deveco.projectmgmt.ohos.signature.model;

import com.alibaba.fastjson2.annotation.JSONField;
import java.util.ArrayList;
import java.util.List;

public class ProfileInfo {
    private final DateInfo dateInfo = new DateInfo();
    private final BundleNameInfo bundleNameInfo = new BundleNameInfo();
    private final AclsInfo aclsInfo = new AclsInfo();
    private final KitsInfo kitsInfo = new KitsInfo();
    private String commonName = "";
    private List<String> deviceIds = new ArrayList<String>();

    public DateInfo getDateInfo() {
        return this.dateInfo;
    }

    public void setDateInfo(String createDate, String expireDate, boolean isExpired) {
        this.dateInfo.setCreateDate(createDate);
        this.dateInfo.setExpireDate(expireDate);
        this.dateInfo.setExpired(isExpired);
    }

    public BundleNameInfo getBundleNameInfo() {
        return this.bundleNameInfo;
    }

    public void setBundleNameInfo(String bundleName, String developId, boolean isMatched) {
        this.bundleNameInfo.setBundleName(bundleName);
        this.bundleNameInfo.setDevelopId(developId);
        this.bundleNameInfo.setMatched(isMatched);
    }

    public AclsInfo getAclsInfo() {
        return this.aclsInfo;
    }

    public void setAclsInfo(List<String> localAcls, List<String> p7bAcls) {
        this.aclsInfo.setLocalAcls(localAcls);
        this.aclsInfo.setP7bAcls(p7bAcls);
    }

    public void setKitsInfo(List<Capability> localKits, List<Capability> p7bKits) {
        this.kitsInfo.setLocalKits(localKits);
        this.kitsInfo.setP7bKits(p7bKits);
    }

    public KitsInfo getKitsInfo() {
        return this.kitsInfo;
    }

    public String getCommonName() {
        return this.commonName;
    }

    public void setCommonName(String commonName) {
        this.commonName = commonName;
    }

    public List<String> getDeviceIds() {
        return this.deviceIds;
    }

    public void setDeviceIds(List<String> deviceIds) {
        this.deviceIds = deviceIds;
    }

    public static class DateInfo {
        private String createDate;
        private String expireDate;
        @JSONField(name="isExpired")
        private boolean isExpired;

        public String getExpireDate() {
            return this.expireDate;
        }

        public void setExpireDate(String expireDate) {
            this.expireDate = expireDate;
        }

        public String getCreateDate() {
            return this.createDate;
        }

        public void setCreateDate(String createDate) {
            this.createDate = createDate;
        }

        public boolean isExpired() {
            return this.isExpired;
        }

        public void setExpired(boolean expired) {
            this.isExpired = expired;
        }
    }

    public static class BundleNameInfo {
        private String bundleName;
        private String developId;
        private boolean isMatched;

        public String getBundleName() {
            return this.bundleName;
        }

        public void setBundleName(String bundleName) {
            this.bundleName = bundleName;
        }

        public String getDevelopId() {
            return this.developId;
        }

        public void setDevelopId(String developId) {
            this.developId = developId;
        }

        public boolean isMatched() {
            return this.isMatched;
        }

        public void setMatched(boolean matched) {
            this.isMatched = matched;
        }
    }

    public static class AclsInfo {
        private List<String> localAcls;
        private List<String> p7bAcls;

        public List<String> getLocalAcls() {
            return this.localAcls;
        }

        public void setLocalAcls(List<String> localAcls) {
            this.localAcls = localAcls;
        }

        public List<String> getP7bAcls() {
            return this.p7bAcls;
        }

        public void setP7bAcls(List<String> p7bAcls) {
            this.p7bAcls = p7bAcls;
        }
    }

    public static class KitsInfo {
        private List<Capability> localKits;
        private List<Capability> p7bKits;

        public List<Capability> getLocalKits() {
            return this.localKits;
        }

        public void setLocalKits(List<Capability> localKits) {
            this.localKits = localKits;
        }

        public List<Capability> getP7bKits() {
            return this.p7bKits;
        }

        public void setP7bKits(List<Capability> p7bKits) {
            this.p7bKits = p7bKits;
        }
    }

    public static class Capability {
        private String capability;
        private String name;

        public Capability(String capability, String name) {
            this.capability = capability;
            this.name = name;
        }

        public String getCapability() {
            return this.capability;
        }

        public void setCapability(String capability) {
            this.capability = capability;
        }

        public String getName() {
            return this.name;
        }

        public void setName(String name) {
            this.name = name;
        }
    }
}


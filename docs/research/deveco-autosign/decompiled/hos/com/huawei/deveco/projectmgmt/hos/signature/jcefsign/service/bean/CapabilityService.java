/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

import java.util.List;

public class CapabilityService {
    private Ret ret;
    private List<Service> services;

    public List<Service> getServices() {
        return this.services;
    }

    public void setServices(List<Service> services) {
        this.services = services;
    }

    public static class Language {
        private String language;
        private String name;
        private String shortDesc;
        private String documentUrl;
        private String iconUrl;

        public String getLanguage() {
            return this.language;
        }

        public void setLanguage(String language) {
            this.language = language;
        }

        public String getName() {
            return this.name;
        }

        public void setName(String name) {
            this.name = name;
        }

        public String getShortDesc() {
            return this.shortDesc;
        }

        public void setShortDesc(String shortDesc) {
            this.shortDesc = shortDesc;
        }

        public String getDocumentUrl() {
            return this.documentUrl;
        }

        public void setDocumentUrl(String documentUrl) {
            this.documentUrl = documentUrl;
        }

        public String getIconUrl() {
            return this.iconUrl;
        }

        public void setIconUrl(String iconUrl) {
            this.iconUrl = iconUrl;
        }
    }

    public static class Service
    extends SubService {
        private String id;
        private String code;
        private int classification;
        private String hideSwitch;
        private String configPageUrl;
        private String serviceItem;
        private String permission;
        private String api;
        private List<SubService> subServices;
        private String serviceDescription;

        public String getId() {
            return this.id;
        }

        public void setId(String id) {
            this.id = id;
        }

        public String getCode() {
            return this.code;
        }

        public void setCode(String code) {
            this.code = code;
        }

        public int getClassification() {
            return this.classification;
        }

        public void setClassification(int classification) {
            this.classification = classification;
        }

        public String getHideSwitch() {
            return this.hideSwitch;
        }

        public void setHideSwitch(String hideSwitch) {
            this.hideSwitch = hideSwitch;
        }

        public String getConfigPageUrl() {
            return this.configPageUrl;
        }

        public void setConfigPageUrl(String configPageUrl) {
            this.configPageUrl = configPageUrl;
        }

        public String getServiceItem() {
            return this.serviceItem;
        }

        public void setServiceItem(String serviceItem) {
            this.serviceItem = serviceItem;
        }

        public List<SubService> getSubServices() {
            return this.subServices;
        }

        public void setSubServices(List<SubService> subServices) {
            this.subServices = subServices;
        }

        public String getPermission() {
            return this.permission;
        }

        public void setPermission(String permission) {
            this.permission = permission;
        }

        public String getApi() {
            return this.api;
        }

        public void setApi(String api) {
            this.api = api;
        }

        public String getServiceDescription() {
            return this.serviceDescription;
        }

        public void setServiceDescription(String serviceDescription) {
            this.serviceDescription = serviceDescription;
        }
    }

    public static class SubService {
        private List<Language> languages;
        private String serviceType;
        private String serviceName;
        private String agrType;
        private int status;
        private int apply;
        private String capabilityKey;
        private String showName;
        private String reasonTemplate;
        private String reasonPrompt;
        private String titlePrompt;
        private String uploadPrompt;
        private String agreementURL;
        private String sampleAddress;
        private int needUpload;
        private String categoryLabel;
        private String usagePurpose;
        private boolean uploadAttachment;
        private String noApprovalDesc;
        private int allowOpenInIDE;
        private Integer approvalStatus;

        public String getNoApprovalDesc() {
            return this.noApprovalDesc;
        }

        public void setNoApprovalDesc(String noApprovalDesc) {
            this.noApprovalDesc = noApprovalDesc;
        }

        public int getAllowOpenInIDE() {
            return this.allowOpenInIDE;
        }

        public void setAllowOpenInIDE(int allowOpenInIDE) {
            this.allowOpenInIDE = allowOpenInIDE;
        }

        public String getAgrType() {
            return this.agrType;
        }

        public void setAgrType(String agrType) {
            this.agrType = agrType;
        }

        public List<Language> getLanguages() {
            return this.languages;
        }

        public void setLanguages(List<Language> languages) {
            this.languages = languages;
        }

        public String getServiceType() {
            return this.serviceType;
        }

        public void setServiceType(String serviceType) {
            this.serviceType = serviceType;
        }

        public String getServiceName() {
            return this.serviceName;
        }

        public void setServiceName(String serviceName) {
            this.serviceName = serviceName;
        }

        public int getStatus() {
            return this.status;
        }

        public void setStatus(int status) {
            this.status = status;
        }

        public int getApply() {
            return this.apply;
        }

        public void setApply(int apply) {
            this.apply = apply;
        }

        public String getCapabilityKey() {
            return this.capabilityKey;
        }

        public void setCapabilityKey(String capabilityKey) {
            this.capabilityKey = capabilityKey;
        }

        public String getShowName() {
            return this.showName;
        }

        public void setShowName(String showName) {
            this.showName = showName;
        }

        public String getReasonTemplate() {
            return this.reasonTemplate;
        }

        public void setReasonTemplate(String reasonTemplate) {
            this.reasonTemplate = reasonTemplate;
        }

        public String getReasonPrompt() {
            return this.reasonPrompt;
        }

        public void setReasonPrompt(String reasonPrompt) {
            this.reasonPrompt = reasonPrompt;
        }

        public String getTitlePrompt() {
            return this.titlePrompt;
        }

        public void setTitlePrompt(String titlePrompt) {
            this.titlePrompt = titlePrompt;
        }

        public String getUploadPrompt() {
            return this.uploadPrompt;
        }

        public void setUploadPrompt(String uploadPrompt) {
            this.uploadPrompt = uploadPrompt;
        }

        public String getAgreementURL() {
            return this.agreementURL;
        }

        public void setAgreementURL(String agreementURL) {
            this.agreementURL = agreementURL;
        }

        public String getSampleAddress() {
            return this.sampleAddress;
        }

        public void setSampleAddress(String sampleAddress) {
            this.sampleAddress = sampleAddress;
        }

        public int getNeedUpload() {
            return this.needUpload;
        }

        public void setNeedUpload(int needUpload) {
            this.needUpload = needUpload;
        }

        public String getCategoryLabel() {
            return this.categoryLabel;
        }

        public void setCategoryLabel(String categoryLabel) {
            this.categoryLabel = categoryLabel;
        }

        public String getUsagePurpose() {
            return this.usagePurpose;
        }

        public void setUsagePurpose(String usagePurpose) {
            this.usagePurpose = usagePurpose;
        }

        public boolean isUploadAttachment() {
            return this.uploadAttachment;
        }

        public void setUploadAttachment(boolean uploadAttachment) {
            this.uploadAttachment = uploadAttachment;
        }

        public Integer getApprovalStatus() {
            return this.approvalStatus;
        }

        public void setApprovalStatus(Integer approvalStatus) {
            this.approvalStatus = approvalStatus;
        }
    }

    public static class Ret {
        private int code;
        private String msg;

        public int getCode() {
            return this.code;
        }

        public void setCode(int code) {
            this.code = code;
        }

        public String getMsg() {
            return this.msg;
        }

        public void setMsg(String msg) {
            this.msg = msg;
        }
    }
}


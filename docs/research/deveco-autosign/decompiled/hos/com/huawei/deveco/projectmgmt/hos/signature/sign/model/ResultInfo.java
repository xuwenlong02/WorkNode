/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.SignatureCodeInfo;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class ResultInfo {
    private List<String> result = new ArrayList<String>();
    private boolean isSuccess = true;
    private String resultContent = "";
    private boolean isRefreshProfile = true;
    private List<String> deviceList = new ArrayList<String>();
    private List<String> certList = new ArrayList<String>();
    private Map<String, String> deviceInfoMap = new HashMap<String, String>();
    private Map<String, String> teamMap = new HashMap<String, String>();
    private String appId = "";
    private int errorCode = 0;
    private String code = SignatureCodeInfo.DEFAULT_SUCCESS.getCode();
    private String provisionId = "";
    private String provisionName = "";

    public List<String> getResult() {
        return this.result;
    }

    public void setResult(List<String> result2) {
        this.result = result2;
    }

    public boolean isSuccess() {
        return this.isSuccess;
    }

    public void setSuccess(boolean isSuccess) {
        this.isSuccess = isSuccess;
    }

    public String getResultContent() {
        return this.resultContent;
    }

    public void setResultContent(String resultContent) {
        this.resultContent = resultContent;
    }

    public boolean isRefreshProfile() {
        return this.isRefreshProfile;
    }

    public void setRefreshProfile(boolean isRefresh) {
        this.isRefreshProfile = isRefresh;
    }

    public List<String> getDeviceList() {
        return this.deviceList;
    }

    public void setDeviceList(List<String> deviceList) {
        this.deviceList = deviceList;
    }

    public List<String> getCertList() {
        return this.certList;
    }

    public void setCertList(List<String> certList) {
        this.certList = certList;
    }

    public Map<String, String> getDeviceInfoMap() {
        return this.deviceInfoMap;
    }

    public void setDeviceInfoMap(Map<String, String> deviceInfoMap) {
        this.deviceInfoMap = deviceInfoMap;
    }

    public String getAppId() {
        return this.appId;
    }

    public void setAppId(String appId) {
        this.appId = appId;
    }

    public Map<String, String> getTeamMap() {
        return this.teamMap;
    }

    public void setTeamMap(Map<String, String> teamMap) {
        this.teamMap = teamMap;
    }

    public int getErrorCode() {
        return this.errorCode;
    }

    public void setErrorCode(int errorCode) {
        this.errorCode = errorCode;
    }

    public String getCode() {
        return this.code;
    }

    public void setCode(String code) {
        this.code = code;
    }

    public String getProvisionId() {
        return this.provisionId;
    }

    public void setProvisionId(String provisionId) {
        this.provisionId = provisionId;
    }

    public String getProvisionName() {
        return this.provisionName;
    }

    public void setProvisionName(String provisionName) {
        this.provisionName = provisionName;
    }
}


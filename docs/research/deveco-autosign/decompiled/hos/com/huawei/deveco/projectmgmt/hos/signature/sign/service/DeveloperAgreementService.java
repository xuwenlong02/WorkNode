/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.hos.login.http.HttpClient
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.client.methods.CloseableHttpResponse
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.service;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.http.HttpClient;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.AgreementContentResult;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.JsonUtil;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import java.io.IOException;
import java.util.HashMap;
import java.util.Locale;
import java.util.Optional;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.client.methods.CloseableHttpResponse;

public class DeveloperAgreementService {
    private static final Logger LOGGER = Logger.getInstance(DeveloperAgreementService.class);
    private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();

    public ResultInfo getBasicServiceAgrInfo(Project project) {
        String agreementUrl = CommonUtil.getAgrCloudRequestUrl("space.agr.url");
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("accessToken", LoginAccount.getInstance().getAccessToken());
        Optional closeableHttpResponse = HttpClient.getInstance().doGet(agreementUrl, header, new HashMap(), HttpClient.getInstance().getRequestConfig(false, agreementUrl));
        ResultInfo resultInfo = new ResultInfo();
        if (!closeableHttpResponse.isPresent()) {
            LOGGER.info("getBasicServiceAgrInfo_closeableHttpResponse is null");
            resultInfo.setSuccess(false);
            return resultInfo;
        }
        String responseContent = SERVICE.buildGetResponseContent((CloseableHttpResponse)closeableHttpResponse.get(), project, agreementUrl, header);
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.info("getBasicServiceAgrInfo_response is null.");
            resultInfo.setSuccess(false);
            return resultInfo;
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (jsonObject == null || jsonObject.isEmpty()) {
            LOGGER.info("getBasicServiceAgrInfo_jsonObject is null.");
            resultInfo.setSuccess(false);
            return resultInfo;
        }
        Object resultCode = jsonObject.get("success");
        if (resultCode != null && "true".equals(resultCode.toString())) {
            Object resultObject = jsonObject.get("body");
            AgreementContentResult content = JsonUtil.fromJson(JsonUtil.toJson(resultObject), AgreementContentResult.class);
            if (content == null) {
                resultInfo.setSuccess(false);
                return resultInfo;
            }
            LOGGER.info(String.format(Locale.ENGLISH, "getBasicServiceAgrInfo_result:%s", content));
            if (content.isSignedFlag() && content.isSignLastestFlag()) {
                resultInfo.setRefreshProfile(false);
            } else {
                resultInfo.setRefreshProfile(true);
            }
        } else {
            LOGGER.info(String.format(Locale.ENGLISH, "getBasicServiceAgrInfo_resultCode:%s", resultCode));
            resultInfo.setSuccess(false);
        }
        return resultInfo;
    }

    public ResultInfo developerSignAgr(Project project) {
        String agreementUrl = CommonUtil.getAgrCloudRequestUrl("space.agr.url");
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("accessToken", LoginAccount.getInstance().getAccessToken());
        CloseableHttpResponse response = null;
        ResultInfo resultInfo = new ResultInfo();
        try {
            response = HttpClient.getInstance().doPost(agreementUrl, header, new HashMap(), HttpClient.getInstance().getRequestConfig(false, agreementUrl));
            String responseContent = SERVICE.buildPostResponseContent(response, project, agreementUrl, header, new HashMap<String, Object>());
            if (StringUtils.isEmpty((CharSequence)responseContent) || !responseContent.contains("\"code\":200")) {
                resultInfo.setSuccess(false);
                return resultInfo;
            }
        }
        catch (IOException e) {
            LOGGER.info(String.format(Locale.ENGLISH, "developerSignAgr post IO error, url:%s", e.getMessage()));
            resultInfo.setSuccess(false);
            return resultInfo;
        }
        LOGGER.info("developerSignAgr is success");
        return resultInfo;
    }
}


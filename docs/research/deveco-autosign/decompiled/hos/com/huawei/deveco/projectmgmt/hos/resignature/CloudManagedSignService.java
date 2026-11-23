/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.Pair
 *  org.apache.http.HttpEntity
 *  org.apache.http.client.methods.CloseableHttpResponse
 *  org.apache.http.entity.StringEntity
 *  org.apache.http.util.EntityUtils
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.resignature.CloudManagedSignReq;
import com.huawei.deveco.projectmgmt.hos.resignature.CloudManagedSignResp;
import com.huawei.deveco.projectmgmt.hos.resignature.GetProfileAndCertReq;
import com.huawei.deveco.projectmgmt.hos.resignature.GetProfileAndCertResp;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.JsonUtil;
import com.huawei.deveco.projectmgmt.hos.utils.PathSecurityUtil;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.Pair;
import java.io.File;
import java.io.IOException;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.util.Base64;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import org.apache.http.HttpEntity;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.apache.http.entity.StringEntity;
import org.apache.http.util.EntityUtils;

public class CloudManagedSignService {
    private static final Logger LOGGER = Logger.getInstance(CloudManagedSignService.class);
    private static final int MAX_RETRY = 3;
    private static final int RETRY_INTERVAL = 2000;

    private CloudManagedSignService() {
    }

    public static CloudManagedSignService getInstance() {
        return Holder.INSTANCE;
    }

    public Pair<String, String> getProfileAndCert(String appId, String bundleName, String teamId) throws IOException, InterruptedException {
        if (appId == null || appId.isEmpty()) {
            throw new IllegalArgumentException("appId cannot be empty");
        }
        if (bundleName == null || bundleName.isEmpty()) {
            throw new IllegalArgumentException("bundleName cannot be empty");
        }
        if (teamId == null || teamId.isEmpty()) {
            throw new IllegalArgumentException("teamId cannot be empty");
        }
        GetProfileAndCertReq request = new GetProfileAndCertReq();
        request.setAppId(appId);
        request.setReqSource("IDE");
        String requestBody = JsonUtil.toJson(request);
        return this.executeWithRetry("Get Profile and certificate", () -> {
            String response = this.sendHttpRequest(requestBody, teamId);
            GetProfileAndCertResp resp = JsonUtil.fromJson(response, GetProfileAndCertResp.class);
            this.validateGetProfileAndCertResp(resp);
            String profileUrl = resp.getSignInfo().getProvisionFileUrl();
            String profilePath = this.downloadProfileFile(profileUrl, bundleName);
            String certPath = this.downloadCertFile(resp.getSignInfo().getCertFileUrl());
            return Pair.create((Object)profilePath, (Object)certPath);
        });
    }

    public Pair<String, String> getSignature(String appId, byte[] payload, String localProvisionSha256, String teamId) throws IOException, InterruptedException {
        if (appId == null || appId.isEmpty()) {
            throw new IllegalArgumentException("appId cannot be empty");
        }
        if (payload == null || payload.length == 0) {
            throw new IllegalArgumentException("payload cannot be empty");
        }
        if (teamId == null || teamId.isEmpty()) {
            throw new IllegalArgumentException("teamId cannot be empty");
        }
        CloudManagedSignReq request = new CloudManagedSignReq();
        request.setAppId(appId);
        request.setPayload(Base64.getUrlEncoder().encodeToString(payload));
        request.setLocalProvisionSha256(localProvisionSha256);
        request.setReqSource("IDE");
        String requestBody = JsonUtil.toJson(request);
        return this.executeWithRetry("Get signature", () -> {
            String response = this.sendHttpRequest(requestBody, teamId);
            CloudManagedSignResp resp = JsonUtil.fromJson(response, CloudManagedSignResp.class);
            this.validateGetSignatureResp(resp);
            return Pair.create((Object)resp.getSignInfo().getSignature(), (Object)resp.getSignInfo().getCertChain());
        });
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private String sendHttpRequest(String requestBody, String teamId) throws IOException {
        String accessToken;
        String url = CommonUtil.getCloudRequestUrl("cloud.managed.sign");
        if (url == null || url.isEmpty()) {
            throw new IOException("get cloud sign URL failed");
        }
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("uid", LoginAccount.getInstance().getUserId());
        Map httpHeaders = HttpHeader.getInstance().getHeaders();
        String string = accessToken = httpHeaders != null ? (String)httpHeaders.get("accessToken") : null;
        if (accessToken == null) {
            throw new IOException("accessToken is null");
        }
        header.put("oauth2Token", accessToken);
        header.put("teamId", teamId);
        header.put("Content-Type", "application/json");
        StringEntity entity = new StringEntity(requestBody, StandardCharsets.UTF_8);
        CloseableHttpResponse response = null;
        try {
            response = RequestAdapter.getInstance().doPostEntity(url, (HttpEntity)entity, header);
            if (response == null) {
                throw new IOException("HTTP request failed");
            }
            int statusCode = response.getStatusLine().getStatusCode();
            LOGGER.info(String.format(Locale.ENGLISH, "HTTP response: statusCode=%d", statusCode));
            String string2 = EntityUtils.toString((HttpEntity)response.getEntity(), (Charset)StandardCharsets.UTF_8);
            return string2;
        }
        finally {
            if (response != null) {
                try {
                    response.close();
                }
                catch (IOException e) {
                    LOGGER.warn("Failed to close HTTP response: " + e.getMessage(), (Throwable)e);
                }
            }
        }
    }

    private String downloadProfileFile(String url, String bundleName) {
        return this.handleFileDownload(url, "profile", "temp_profile.p7b");
    }

    private String downloadCertFile(String url) {
        return this.handleFileDownload(url, "cert", "temp_cert");
    }

    private String handleFileDownload(String url, String fileType, String defaultFileName) {
        if (url == null || url.isEmpty()) {
            throw new IllegalArgumentException("Download URL cannot be empty");
        }
        LOGGER.info(String.format(Locale.ENGLISH, "Download %s file from URL: %s", fileType, url));
        String fileName = url.substring(url.lastIndexOf("/") + 1);
        if (fileName.isEmpty() || !PathSecurityUtil.isFileNameSafe(fileName)) {
            fileName = defaultFileName;
        }
        String extension = "";
        if (fileName.contains("?")) {
            fileName = fileName.substring(0, fileName.indexOf("?"));
        }
        if (fileName.contains(".")) {
            extension = fileName.substring(fileName.lastIndexOf("."));
        }
        String uniqueSuffix = "_" + System.currentTimeMillis() + "_" + CommonUtil.getDebugData();
        String baseFileName = fileName.contains(".") ? fileName.substring(0, fileName.lastIndexOf(".")) : fileName;
        String finalFileName = baseFileName + uniqueSuffix + extension;
        String tempDir = PathManager.getSystemPath();
        String filePath = tempDir + File.separator + finalFileName;
        LOGGER.info(String.format(Locale.ENGLISH, "Download %s file to: %s", fileType, filePath));
        boolean success = CommonUtil.downloadFile(url, filePath);
        if (!success) {
            throw new IllegalStateException(String.format("Download %s file failed: %s", fileType, url));
        }
        LOGGER.info(String.format(Locale.ENGLISH, "%s file downloaded successfully: %s", fileType.substring(0, 1).toUpperCase(Locale.ENGLISH) + fileType.substring(1), filePath));
        return filePath;
    }

    private <T> T executeWithRetry(String operationName, ExceptionalSupplier<T> operation) throws IOException, InterruptedException {
        int retryCount = 0;
        Exception lastException = null;
        while (retryCount < 3) {
            try {
                return operation.get();
            }
            catch (InterruptedException e) {
                throw e;
            }
            catch (Exception e) {
                lastException = e;
                if (++retryCount >= 3) continue;
                LOGGER.warn(String.format(Locale.ENGLISH, "%s failed, retrying (%d/%d): %s", operationName, retryCount, 3, e.getMessage()));
                this.sleepWithInterruptCheck(operationName);
            }
        }
        throw new IllegalStateException(String.format(Locale.ROOT, "%s failed, retried %d times", operationName, 3), lastException);
    }

    private void sleepWithInterruptCheck(String operationName) throws InterruptedException {
        Thread.sleep(2000L);
    }

    private void validateResponseCode(GetProfileAndCertResp resp, String operationName) {
        if (resp == null || resp.getRet() == null || resp.getRet().getCode() != 0) {
            String errorMsg = resp != null && resp.getRet() != null ? String.valueOf(resp.getRet().getCode()) : "Unknown error";
            throw new IllegalStateException(operationName + " failed: " + errorMsg);
        }
    }

    private void validateResponseCode(CloudManagedSignResp resp, String operationName) {
        if (resp == null || resp.getRet() == null || resp.getRet().getCode() != 0) {
            String errorMsg = resp != null && resp.getRet() != null ? String.valueOf(resp.getRet().getCode()) : "Unknown error";
            throw new IllegalStateException(operationName + " failed: " + errorMsg);
        }
    }

    private void validateSignInfo(GetProfileAndCertResp.SignInfo signInfo) {
        if (signInfo == null) {
            throw new IllegalStateException("SignInfo is null");
        }
    }

    private void validateUrlNotEmpty(String url, String fieldName) {
        if (url == null || url.isEmpty()) {
            throw new IllegalStateException(fieldName + " is empty");
        }
    }

    private void validateGetProfileAndCertResp(GetProfileAndCertResp resp) {
        this.validateResponseCode(resp, "Get Profile and certificate");
        GetProfileAndCertResp.SignInfo signInfo = resp.getSignInfo();
        this.validateSignInfo(signInfo);
        this.validateUrlNotEmpty(signInfo.getProvisionFileUrl(), "Profile URL");
        this.validateUrlNotEmpty(signInfo.getCertFileUrl(), "Certificate URL");
    }

    private void validateGetCertResp(GetProfileAndCertResp resp) {
        this.validateResponseCode(resp, "Get certificate");
        GetProfileAndCertResp.SignInfo signInfo = resp.getSignInfo();
        this.validateSignInfo(signInfo);
        this.validateUrlNotEmpty(signInfo.getCertFileUrl(), "Certificate URL");
    }

    private void validateGetProfileResp(GetProfileAndCertResp resp) {
        this.validateResponseCode(resp, "Get Profile");
        GetProfileAndCertResp.SignInfo signInfo = resp.getSignInfo();
        this.validateSignInfo(signInfo);
        this.validateUrlNotEmpty(signInfo.getProvisionFileUrl(), "Profile URL");
    }

    private void validateGetSignatureResp(CloudManagedSignResp resp) {
        this.validateResponseCode(resp, "Get signature");
        if (resp.getSignInfo() == null || resp.getSignInfo().getSignature() == null) {
            throw new IllegalStateException("Signature is empty");
        }
    }

    private static class Holder {
        private static final CloudManagedSignService INSTANCE = new CloudManagedSignService();

        private Holder() {
        }
    }

    @FunctionalInterface
    private static interface ExceptionalSupplier<T> {
        public T get() throws Exception;
    }
}


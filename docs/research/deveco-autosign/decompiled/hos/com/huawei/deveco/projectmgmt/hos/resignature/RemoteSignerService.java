/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonSyntaxException;
import com.huawei.deveco.projectmgmt.hos.resignature.CloudManagedSignResp;
import java.io.IOException;
import java.util.Base64;
import java.util.Locale;
import java.util.concurrent.TimeUnit;
import okhttp3.MediaType;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.RequestBody;
import okhttp3.Response;

public class RemoteSignerService {
    private static final int MAX_RETRY = 3;
    private static final int RETRY_INTERVAL = 1000;
    private static final int CONNECT_TIMEOUT = 10000;
    private static final int READ_TIMEOUT = 30000;
    private static final MediaType JSON = MediaType.parse("application/json; charset=utf-8");
    private static final String HTTPS_PREFIX = "https://";
    private static final OkHttpClient HTTP_CLIENT = new OkHttpClient.Builder().connectTimeout(10000L, TimeUnit.MILLISECONDS).readTimeout(30000L, TimeUnit.MILLISECONDS).writeTimeout(30000L, TimeUnit.MILLISECONDS).build();
    private static final Gson GSON = new Gson();

    private RemoteSignerService() {
    }

    public static RemoteSignerService getInstance() {
        return Holder.INSTANCE;
    }

    public Pair<String, String> getSignature(SignRequestParams params) throws IOException, InterruptedException {
        this.validateGetSignatureParams(params);
        String requestBody = this.buildSignRequestJson(params.getAppId(), params.getPayload(), params.getLocalProvisionSha256());
        GetSignatureContext context = new GetSignatureContext(requestBody, params.getTeamId(), params.getOauth2Token(), params.getUid(), params.getApiUrl());
        return this.executeGetSignatureWithRetry(context);
    }

    private void validateGetSignatureParams(SignRequestParams params) {
        if (params.getAppId() == null || params.getAppId().isEmpty()) {
            throw new IllegalArgumentException("appId cannot be empty");
        }
        if (params.getPayload() == null || params.getPayload().length == 0) {
            throw new IllegalArgumentException("payload cannot be empty");
        }
        if (params.getTeamId() == null || params.getTeamId().isEmpty()) {
            throw new IllegalArgumentException("teamId cannot be empty");
        }
        if (params.getOauth2Token() == null || params.getOauth2Token().isEmpty()) {
            throw new IllegalArgumentException("oauth2Token cannot be empty");
        }
        if (params.getUid() == null || params.getUid().isEmpty()) {
            throw new IllegalArgumentException("uid cannot be empty");
        }
        if (params.getApiUrl() == null || params.getApiUrl().isEmpty()) {
            throw new IllegalArgumentException("apiUrl cannot be empty");
        }
        if (!params.getApiUrl().toLowerCase().startsWith(HTTPS_PREFIX)) {
            throw new IllegalArgumentException("apiUrl must use HTTPS to protect credentials in transit");
        }
    }

    private Pair<String, String> executeGetSignatureWithRetry(GetSignatureContext context) throws IOException, InterruptedException {
        int retryCount = 0;
        Exception lastException = null;
        while (retryCount < 3) {
            try {
                String response = this.sendHttpRequest(context.requestBody, context.teamId, context.oauth2Token, context.uid, context.apiUrl);
                return this.parseAndValidateSignResponse(response);
            }
            catch (IOException e) {
                lastException = e;
                if (++retryCount >= 3) continue;
                this.sleepWithInterruptCheck();
            }
            catch (IllegalStateException e) {
                lastException = e;
                if (++retryCount >= 3) continue;
                this.sleepWithInterruptCheck();
            }
        }
        throw new IllegalStateException(String.format(Locale.ROOT, "Get signature failed, retried %d times", 3), lastException);
    }

    private Pair<String, String> parseAndValidateSignResponse(String response) throws IOException {
        CloudManagedSignResp resp = this.parseSignResponse(response);
        if (resp == null || resp.getRet() == null || resp.getRet().getCode() != 0) {
            String errorMsg = resp != null && resp.getRet() != null ? String.valueOf(resp.getRet().getCode()) : "Unknown error";
            throw new IllegalStateException("Get signature failed: " + errorMsg);
        }
        if (resp.getSignInfo() == null || resp.getSignInfo().getSignature() == null) {
            throw new IllegalStateException("Signature is empty");
        }
        return new Pair<String, String>(resp.getSignInfo().getSignature(), resp.getSignInfo().getCertChain());
    }

    private void sleepWithInterruptCheck() throws InterruptedException {
        Thread.sleep(1000L);
    }

    private String sendHttpRequest(String requestBody, String teamId, String oauth2Token, String uid, String apiUrl) throws IOException {
        RequestBody body = RequestBody.create(requestBody, JSON);
        Request request = new Request.Builder().url(apiUrl).addHeader("uid", uid).addHeader("oauth2Token", oauth2Token).addHeader("teamId", teamId).addHeader("Content-Type", "application/json").post(body).build();
        try (Response response = HTTP_CLIENT.newCall(request).execute();){
            if (!response.isSuccessful()) {
                throw new IOException("HTTP request failed with code: " + response.code());
            }
            String string = response.body().string();
            return string;
        }
    }

    private String buildSignRequestJson(String appId, byte[] payload, String localProvisionSha256) {
        JsonObject jsonObject = new JsonObject();
        jsonObject.addProperty("appId", appId);
        jsonObject.addProperty("payload", Base64.getUrlEncoder().encodeToString(payload));
        jsonObject.addProperty("localProvisionSha256", localProvisionSha256);
        jsonObject.addProperty("reqSource", "IDE");
        return GSON.toJson(jsonObject);
    }

    private CloudManagedSignResp parseSignResponse(String response) {
        try {
            JsonObject signInfoObj;
            JsonObject retObj;
            JsonObject jsonObject = GSON.fromJson(response, JsonObject.class);
            if (jsonObject == null) {
                return null;
            }
            CloudManagedSignResp resp = new CloudManagedSignResp();
            if (jsonObject.has("ret") && (retObj = jsonObject.getAsJsonObject("ret")) != null) {
                CloudManagedSignResp.RetInfo ret = new CloudManagedSignResp.RetInfo();
                ret.setCode(retObj.get("code").getAsInt());
                ret.setMsg(retObj.has("msg") ? retObj.get("msg").getAsString() : "");
                resp.setRet(ret);
            }
            if (jsonObject.has("signInfo") && (signInfoObj = jsonObject.getAsJsonObject("signInfo")) != null) {
                CloudManagedSignResp.SignInfo signInfo = new CloudManagedSignResp.SignInfo();
                signInfo.setSignature(signInfoObj.has("signature") ? signInfoObj.get("signature").getAsString() : "");
                signInfo.setCertChain(signInfoObj.has("certChain") ? signInfoObj.get("certChain").getAsString() : "");
                resp.setSignInfo(signInfo);
            }
            return resp;
        }
        catch (JsonSyntaxException e) {
            throw new IllegalStateException("parsed response failed: " + e.getMessage(), e);
        }
    }

    private static class Holder {
        private static final RemoteSignerService INSTANCE = new RemoteSignerService();

        private Holder() {
        }
    }

    public static class SignRequestParams {
        private final String appId;
        private final byte[] payload;
        private final String localProvisionSha256;
        private final String teamId;
        private final String oauth2Token;
        private final String uid;
        private final String apiUrl;

        public SignRequestParams(String appId, byte[] payload, String localProvisionSha256, String teamId, String oauth2Token, String uid, String apiUrl) {
            this.appId = appId;
            this.payload = payload;
            this.localProvisionSha256 = localProvisionSha256;
            this.teamId = teamId;
            this.oauth2Token = oauth2Token;
            this.uid = uid;
            this.apiUrl = apiUrl;
        }

        public String getAppId() {
            return this.appId;
        }

        public byte[] getPayload() {
            return this.payload;
        }

        public String getLocalProvisionSha256() {
            return this.localProvisionSha256;
        }

        public String getTeamId() {
            return this.teamId;
        }

        public String getOauth2Token() {
            return this.oauth2Token;
        }

        public String getUid() {
            return this.uid;
        }

        public String getApiUrl() {
            return this.apiUrl;
        }
    }

    private static class GetSignatureContext {
        final String requestBody;
        final String teamId;
        final String oauth2Token;
        final String uid;
        final String apiUrl;

        GetSignatureContext(String requestBody, String teamId, String oauth2Token, String uid, String apiUrl) {
            this.requestBody = requestBody;
            this.teamId = teamId;
            this.oauth2Token = oauth2Token;
            this.uid = uid;
            this.apiUrl = apiUrl;
        }
    }

    public static class Pair<A, B> {
        private final A first;
        private final B second;

        public Pair(A first, B second) {
            this.first = first;
            this.second = second;
        }

        public A getFirst() {
            return this.first;
        }

        public B getSecond() {
            return this.second;
        }
    }
}


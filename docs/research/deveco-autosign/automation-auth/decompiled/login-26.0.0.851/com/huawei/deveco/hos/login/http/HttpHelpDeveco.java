/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  org.apache.http.HttpResponse
 *  org.apache.http.client.methods.CloseableHttpResponse
 */
package com.huawei.deveco.hos.login.http;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.http.HttpClient;
import com.huawei.deveco.hos.login.util.CommonUtils;
import java.io.Closeable;
import java.io.IOException;
import java.util.Map;
import java.util.Optional;
import org.apache.http.HttpResponse;
import org.apache.http.client.methods.CloseableHttpResponse;

public class HttpHelpDeveco
extends HttpClient {
    public HttpHelpDeveco(String proxyHost, int proxyPort, String proxyUsername, String proxyPassword) {
        super(proxyHost, proxyPort, proxyUsername, proxyPassword);
    }

    public String authNewDeveco(Map<String, String> params) throws IOException {
        String tempTokenUrl = IdeProperties.getLoginServiceDeveco("new.check.temptoken.url");
        CloseableHttpResponse response = null;
        Optional<CloseableHttpResponse> responseOptional = this.doGet(tempTokenUrl, null, params, this.getRequestConfig(false, tempTokenUrl));
        if (responseOptional.isPresent()) {
            response = responseOptional.get();
            String responseStr = this.getString((HttpResponse)response);
            CommonUtils.closeStream((Closeable)response);
            return responseStr;
        }
        return "";
    }

    public Optional<JSONObject> checkNewToken(Map<String, String> header) {
        String checkJwtUrl = IdeProperties.getLoginServiceDeveco("new.check.jwttoken.url");
        CloseableHttpResponse response = null;
        Optional<CloseableHttpResponse> responseOptional = this.doGet(checkJwtUrl, header, null, this.getRequestConfig(false, checkJwtUrl));
        if (responseOptional.isPresent() && (response = responseOptional.get()).getStatusLine().getStatusCode() == 200) {
            String responseStr = this.getString((HttpResponse)response);
            CommonUtils.closeStream((Closeable)response);
            return Optional.ofNullable(JSONObject.parseObject((String)responseStr));
        }
        return Optional.empty();
    }
}


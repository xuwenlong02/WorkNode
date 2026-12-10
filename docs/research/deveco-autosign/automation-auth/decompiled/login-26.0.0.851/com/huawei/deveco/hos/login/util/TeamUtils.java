/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.intellij.openapi.diagnostic.Logger
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.HttpResponse
 *  org.apache.http.client.methods.CloseableHttpResponse
 */
package com.huawei.deveco.hos.login.util;

import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.http.HttpClient;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.intellij.openapi.diagnostic.Logger;
import java.io.Closeable;
import java.util.Collections;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.HttpResponse;
import org.apache.http.client.methods.CloseableHttpResponse;

public class TeamUtils {
    private static final Logger LOG = Logger.getInstance(TeamUtils.class);

    public static Map<String, String> getUserTeamList() {
        String url = CommonUtils.getAgcUpsRequestUrl();
        if (StringUtils.isEmpty((CharSequence)url)) {
            LOG.warn("url is empty");
            return Collections.emptyMap();
        }
        HashMap<String, String> header = new HashMap<String, String>();
        String userId = LoginAccount.getInstance().getUserId();
        String accessToken = HttpHeader.getInstance().getHeaders().get("accessToken");
        if (StringUtils.isEmpty((CharSequence)userId) || StringUtils.isEmpty((CharSequence)accessToken)) {
            LOG.warn("userId or accessToken is empty");
            return Collections.emptyMap();
        }
        header.put("uid", userId);
        header.put("oauth2Token", accessToken);
        Optional<CloseableHttpResponse> responseOptional = HttpClient.getInstance().doGet(url, header, new HashMap<String, String>(), HttpClient.getInstance().getRequestConfig(false, url));
        if (responseOptional.isEmpty()) {
            LOG.warn("responseOptional is empty");
            return Collections.emptyMap();
        }
        CloseableHttpResponse closeableHttpResponse = responseOptional.get();
        String response = HttpClient.getInstance().getString((HttpResponse)closeableHttpResponse);
        CommonUtils.closeStream((Closeable)closeableHttpResponse);
        JSONObject jsonObject = CommonUtils.parseJson(response);
        if (jsonObject == null) {
            LOG.warn("jsonObject is empty");
            return Collections.emptyMap();
        }
        JSONArray teams = jsonObject.getJSONArray("teams");
        if (teams == null || teams.isEmpty()) {
            LOG.warn("teams is empty");
            return Collections.emptyMap();
        }
        return TeamUtils.buildTeamMap(teams);
    }

    private static Map<String, String> buildTeamMap(JSONArray teamArray) {
        HashMap<String, String> result = new HashMap<String, String>();
        for (Object teamObj : teamArray) {
            if (!(teamObj instanceof JSONObject)) continue;
            JSONObject team = (JSONObject)teamObj;
            String name = team.getString("name");
            String id = team.getString("id");
            if (StringUtils.isEmpty((CharSequence)name) || StringUtils.isEmpty((CharSequence)id)) continue;
            result.put(id, name);
        }
        return result;
    }
}


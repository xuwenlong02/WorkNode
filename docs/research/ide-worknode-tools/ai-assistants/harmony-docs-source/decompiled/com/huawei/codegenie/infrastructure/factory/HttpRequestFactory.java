/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.deveco.login.TokenManager
 *  com.huawei.codegenie.common.util.EnvPropertiesKey
 *  com.huawei.codegenie.common.util.EnvUtils
 *  dev.langchain4j.http.client.HttpMethod
 *  dev.langchain4j.http.client.HttpRequest
 */
package com.huawei.codegenie.infrastructure.factory;

import com.huawei.codegenie.common.deveco.login.TokenManager;
import com.huawei.codegenie.common.util.EnvPropertiesKey;
import com.huawei.codegenie.common.util.EnvUtils;
import dev.langchain4j.http.client.HttpMethod;
import dev.langchain4j.http.client.HttpRequest;

public class HttpRequestFactory {
    public static HttpRequest buildGetModelsRequest(Integer localVersion, String pluginVersion) {
        return HttpRequest.builder().addHeader("Authorization", new String[]{TokenManager.getInstance().getAccessToken()}).url(EnvUtils.getProperty((EnvPropertiesKey)EnvPropertiesKey.GET_MODEL_CONFIG_URL) + "?localVersion=" + localVersion + "&pluginVersion=" + pluginVersion).method(HttpMethod.GET).build();
    }

    public static HttpRequest buildPostExitSessionQueueRequest(String chatId, String sessionId, String modelId) {
        return HttpRequest.builder().addHeader("Session-Id", new String[]{sessionId}).addHeader("Chat-Id", new String[]{chatId}).addHeader("Authorization", new String[]{TokenManager.getInstance().getAccessToken()}).url(EnvUtils.getProperty((EnvPropertiesKey)EnvPropertiesKey.DEVECO_CHAT_MAAS_EXIT_SESSION_QUEUE_URL) + "?modelId=" + modelId).method(HttpMethod.POST).build();
    }
}


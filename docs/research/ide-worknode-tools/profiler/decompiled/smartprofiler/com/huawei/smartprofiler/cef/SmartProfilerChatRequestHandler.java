/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.google.gson.Gson
 *  com.google.gson.JsonElement
 *  com.google.gson.JsonObject
 *  com.huawei.deveco.insight.ohos.common.NotificationError
 *  com.huawei.deveco.insight.ohos.utils.BalloonNotification
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.diagnostic.Logger
 *  org.cef.callback.CefCallback
 *  org.cef.handler.CefResourceHandlerAdapter
 *  org.cef.misc.IntRef
 *  org.cef.misc.StringRef
 *  org.cef.network.CefPostData
 *  org.cef.network.CefRequest
 *  org.cef.network.CefResponse
 */
package com.huawei.smartprofiler.cef;

import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.huawei.deveco.insight.ohos.common.NotificationError;
import com.huawei.deveco.insight.ohos.utils.BalloonNotification;
import com.huawei.smartprofiler.common.SmartProfilerException;
import com.huawei.smartprofiler.handler.CefWindowCallbackHandler;
import com.huawei.smartprofiler.handler.TokenHandler;
import com.huawei.smartprofiler.utils.CefUtil;
import com.huawei.smartprofiler.utils.PluginInfoUtils;
import com.huawei.smartprofiler.utils.ProfilerUtil;
import com.huawei.smartprofiler.utils.PropertiesUtil;
import com.huawei.smartprofiler.utils.StringUtil;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.diagnostic.Logger;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.WebSocket;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Objects;
import java.util.Timer;
import java.util.TimerTask;
import java.util.UUID;
import java.util.concurrent.BlockingDeque;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.LinkedBlockingDeque;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;
import org.cef.callback.CefCallback;
import org.cef.handler.CefResourceHandlerAdapter;
import org.cef.misc.IntRef;
import org.cef.misc.StringRef;
import org.cef.network.CefPostData;
import org.cef.network.CefRequest;
import org.cef.network.CefResponse;

public class SmartProfilerChatRequestHandler
extends CefResourceHandlerAdapter {
    private static final Logger logger = Logger.getInstance(SmartProfilerChatRequestHandler.class);
    private final String requestUrl;
    private final String proxyUrl;
    private boolean isFinished = false;
    private boolean readFinished = false;
    private boolean login = true;
    private boolean timeOut = false;
    private String combinedData = "";
    private Timer timer = null;
    private final BlockingDeque<byte[]> dataDeque = new LinkedBlockingDeque<byte[]>();
    private final AtomicReference<CefCallback> readCallback = new AtomicReference();
    private String token = "";
    private String sessionId = "";

    public SmartProfilerChatRequestHandler(String requestUrl) {
        this.requestUrl = requestUrl;
        this.proxyUrl = PropertiesUtil.getProperty("sp.chat.complete.url");
        this.sessionId = UUID.randomUUID().toString();
    }

    public boolean processRequest(CefRequest request, CefCallback callback) {
        String url = request.getURL();
        if (!this.requestUrl.equals(url)) {
            throw new IllegalStateException("Bad request");
        }
        if (this.proxyUrl == null) {
            return false;
        }
        CefPostData postData = request.getPostData();
        String sendMsg = "";
        if (postData != null && postData.getElementCount() > 0) {
            byte[] bytes = CefUtil.getPostDataBytes(postData);
            byte[] messages = this.addModelName(bytes);
            sendMsg = new String(messages, StandardCharsets.UTF_8);
        }
        try {
            String newToken = TokenHandler.getInstance().getToken();
            if (newToken.isEmpty()) {
                this.login = false;
                this.readFinished = true;
                String noAccessToken = "Authorization Failed. No Access Token";
                this.dataDeque.add(noAccessToken.getBytes(StandardCharsets.UTF_8));
                CefWindowCallbackHandler.setLoginStatus(false);
                CefWindowCallbackHandler.setIsAgreeDisclaim();
                callback.Continue();
            } else {
                this.token = newToken;
                this.readCallback.set(callback);
                WebSocket.Listener listener = this.getListener(sendMsg);
                this.buildWebSocket(listener);
            }
        }
        catch (IllegalStateException e) {
            logger.warn("Process Request Failed");
            this.isFinished = true;
            return false;
        }
        return !this.isFinished;
    }

    public void getResponseHeaders(CefResponse response, IntRef responseLength, StringRef redirectUrl) {
        if (!this.login) {
            BalloonNotification.show((String)NotificationError.AUTH_EXPIRED.getContent(), (NotificationType)NotificationType.WARNING);
            response.setStatus(407);
            return;
        }
        if (this.timeOut) {
            response.setStatus(408);
            return;
        }
        if (this.isFinished) {
            response.setStatus(404);
            return;
        }
        response.setMimeType("application/json");
        responseLength.set(-1);
        response.setStatus(200);
    }

    public boolean readResponse(byte[] dataOut, int bytesToRead, IntRef bytesRead, CefCallback callback) {
        if (this.isFinished) {
            return false;
        }
        if (this.dataDeque.isEmpty()) {
            if (this.readFinished) {
                return false;
            }
            this.readCallback.set(callback);
            bytesRead.set(0);
            return true;
        }
        try {
            byte[] data = this.dataDeque.takeFirst();
            if (data.length <= bytesToRead) {
                System.arraycopy(data, 0, dataOut, 0, data.length);
                bytesRead.set(data.length);
            } else {
                System.arraycopy(data, 0, dataOut, 0, bytesToRead);
                bytesRead.set(bytesToRead);
                this.dataDeque.putFirst(Arrays.copyOfRange(data, bytesToRead, data.length));
            }
            return true;
        }
        catch (InterruptedException e) {
            logger.error("Read Response Failed");
            this.isFinished = true;
            return false;
        }
    }

    private byte[] addModelName(byte[] bytes) {
        String jsonStr = new String(bytes, StandardCharsets.UTF_8);
        JsonObject jsonObject = (JsonObject)new Gson().fromJson(jsonStr, JsonObject.class);
        jsonObject.addProperty("model", PropertiesUtil.getProperty("sp.chat.complete.model"));
        jsonObject.addProperty("repetition_penalty", (Number)Float.valueOf(PropertiesUtil.getPropertyFloat("sp.chat.complete.repetition_penalty")));
        jsonObject.addProperty("temperature", (Number)Float.valueOf(PropertiesUtil.getPropertyFloat("sp.chat.complete.temperature")));
        jsonObject.addProperty("top_p", (Number)Float.valueOf(PropertiesUtil.getPropertyFloat("sp.chat.complete.top_p")));
        jsonObject.addProperty("top_k", (Number)PropertiesUtil.getPropertyInteger("sp.chat.complete.top_k"));
        return new Gson().toJson((JsonElement)jsonObject).getBytes();
    }

    private void buildWebSocket(WebSocket.Listener listener) {
        HttpClient.newHttpClient().newWebSocketBuilder().header("authorization", this.token).buildAsync(URI.create(this.proxyUrl), listener).orTimeout(5L, TimeUnit.SECONDS).exceptionally(ex -> {
            this.timeOut = true;
            this.isFinished = true;
            String message = "Connection error";
            this.dataDeque.add(message.getBytes(StandardCharsets.UTF_8));
            CefCallback callback = this.readCallback.getAndSet(null);
            if (callback != null) {
                callback.Continue();
            }
            this.traceError("Network Error");
            logger.warn("Connect Timeout: " + ex.getMessage());
            BalloonNotification.show((String)message, (NotificationType)NotificationType.ERROR);
            return null;
        });
    }

    private WebSocket.Listener getListener(final String finalSendMsg) {
        return new WebSocket.Listener(){
            private static final int MAX_RETRIES = 5;
            private static final long INITIAL_DELAY = 500L;
            private int retryCount = 0;
            private boolean hasText = false;

            @Override
            public void onOpen(WebSocket webSocket) {
                SmartProfilerChatRequestHandler.this.onSocketOpen(webSocket, finalSendMsg);
                logger.info("Connection Open");
                WebSocket.Listener.super.onOpen(webSocket);
            }

            @Override
            public CompletionStage<?> onText(WebSocket webSocket, CharSequence data, boolean last) {
                if (SmartProfilerChatRequestHandler.this.timer != null) {
                    SmartProfilerChatRequestHandler.this.timer.cancel();
                }
                SmartProfilerChatRequestHandler.this.timer = SmartProfilerChatRequestHandler.this.getTimer("Connection time out", NotificationType.ERROR, 30000L, webSocket);
                SmartProfilerChatRequestHandler.this.onSocketText(webSocket, data);
                this.hasText = true;
                return WebSocket.Listener.super.onText(webSocket, data, last);
            }

            @Override
            public CompletionStage<?> onClose(WebSocket webSocket, int statusCode, String reason) {
                if (SmartProfilerChatRequestHandler.this.timer != null) {
                    SmartProfilerChatRequestHandler.this.timer.cancel();
                }
                logger.warn("Connection Closed: " + reason);
                return WebSocket.Listener.super.onClose(webSocket, statusCode, reason);
            }

            @Override
            public void onError(WebSocket webSocket, Throwable error) {
                if (SmartProfilerChatRequestHandler.this.timer != null) {
                    SmartProfilerChatRequestHandler.this.timer.cancel();
                }
                webSocket.sendClose(1000, "Client connection error: " + error.getMessage());
                if (this.retryWithExponentialBackoff()) {
                    return;
                }
                String message = error.getMessage();
                BalloonNotification.show((String)message, (NotificationType)NotificationType.ERROR);
                SmartProfilerChatRequestHandler.this.isFinished = true;
                logger.warn(message);
                try {
                    SmartProfilerChatRequestHandler.this.dataDeque.putLast(message.getBytes(StandardCharsets.UTF_8));
                }
                catch (InterruptedException e) {
                    logger.error("Error On Sending Data");
                }
                CefCallback callback = SmartProfilerChatRequestHandler.this.readCallback.getAndSet(null);
                if (callback != null) {
                    callback.Continue();
                }
                WebSocket.Listener.super.onError(webSocket, error);
            }

            private boolean retryWithExponentialBackoff() {
                if (this.hasText) {
                    return false;
                }
                if (this.retryCount >= 5) {
                    logger.warn("Max retries reached. Giving up.");
                    return false;
                }
                final long delay = 500L * (1L << this.retryCount);
                Timer newTimer = new Timer();
                newTimer.schedule(new TimerTask(){

                    @Override
                    public void run() {
                        logger.warn("Retrying connection in " + delay + "ms");
                        this.retry();
                        ++retryCount;
                    }
                }, delay);
                return true;
            }

            private void retry() {
                SmartProfilerChatRequestHandler.this.buildWebSocket(this);
            }
        };
    }

    private void onSocketOpen(WebSocket webSocket, String finalSendMsg) {
        if (!finalSendMsg.isEmpty()) {
            JSONObject obj = new JSONObject().fluentPut("endpoint", (Object)new JSONObject().fluentPut("device", (Object)new JSONObject().fluentPut("ideType", PluginInfoUtils.getIdeInfo().first).fluentPut("ideVersion", (Object)PluginInfoUtils.getIdeFullVersion()).fluentPut("pluginName", (Object)PluginInfoUtils.getPluginName()).fluentPut("pluginVersion", (Object)PluginInfoUtils.getPluginVersion()))).fluentPut("data", (Object)JSONObject.parseObject((String)finalSendMsg)).fluentPut("session", (Object)new JSONObject().fluentPut("sessionId", (Object)this.sessionId));
            webSocket.sendText(JSONObject.toJSONString((Object)obj, (JSONWriter.Feature[])new JSONWriter.Feature[0]), true);
            if (this.timer != null) {
                this.timer.cancel();
            }
            this.timer = this.getTimer("Connection time out", NotificationType.ERROR, 30000L, webSocket);
        }
    }

    private void onSocketText(WebSocket webSocket, CharSequence data) {
        this.combinedData = this.combinedData + String.valueOf(data);
        if (!StringUtil.isStringVaildJson(this.combinedData) || this.isFinished) {
            return;
        }
        try {
            JSONObject jsonObj = JSONObject.parseObject((String)this.combinedData);
            this.combinedData = "";
            String code = jsonObj.getString("errorCode");
            if (!"200".equals(code)) {
                logger.warn("Websocket error, raw data: " + this.combinedData);
                throw new SmartProfilerException(this.getErrMsg(jsonObj));
            }
            JSONObject result = jsonObj.getJSONObject("result");
            JSONArray choices = result.getJSONArray("choices");
            if (Objects.isNull(choices) || choices.isEmpty()) {
                webSocket.sendClose(1000, "Closing");
                this.isFinished = true;
                this.dataDeque.putLast(String.valueOf(result).getBytes(StandardCharsets.UTF_8));
                CefCallback callback = this.readCallback.getAndSet(null);
                if (callback != null) {
                    callback.Continue();
                }
                logger.warn("Server Error: " + String.valueOf(result));
                throw new IllegalStateException(String.valueOf(result));
            }
            JSONObject choice = choices.getJSONObject(choices.size() - 1);
            this.checkRiskControl(choice);
            this.removeFunctionJSON(choice);
            this.readFinished = choice.containsKey("finish_reason");
            this.dataDeque.putLast(jsonObj.get("result").toString().getBytes(StandardCharsets.UTF_8));
            CefCallback callback = this.readCallback.getAndSet(null);
            if (callback != null) {
                callback.Continue();
            }
            if (this.readFinished) {
                webSocket.sendClose(1000, "Closing");
            }
        }
        catch (InterruptedException e) {
            logger.error("Receiving Message Error");
        }
    }

    private String getErrMsg(JSONObject jsonObject) {
        Integer code = jsonObject.getInteger("errorCode");
        if (code != null) {
            return "Connection error";
        }
        JSONObject codeCopilotResponse = jsonObject.getJSONObject("codeCopilotResponse");
        if (codeCopilotResponse == null) {
            return "Connection error";
        }
        Integer errorCode = codeCopilotResponse.getInteger("errorCode");
        if (errorCode == 5003) {
            return "Connection error";
        }
        String errorMsg = codeCopilotResponse.getString("errorMsg");
        return "Chat Error: " + errorCode + ": " + errorMsg;
    }

    private void checkRiskControl(JSONObject choice) {
        JSONObject delta = choice.getJSONObject("delta");
        if (Objects.isNull(delta)) {
            return;
        }
        String content = delta.getString("content");
        if (Objects.isNull(content)) {
            return;
        }
        if ("\u62b1\u6b49\uff0c\u8be5\u95ee\u9898\u5f53\u524d\u65e0\u6cd5\u4e3a\u60a8\u89e3\u7b54\u3002\u5982\u679c\u60a8\u60f3\u5206\u6790\u9e3f\u8499\u5e94\u7528\u6027\u80fd\u95ee\u9898\uff0c\u8bf7\u544a\u8bc9\u6211\u3002".equals(content)) {
            this.traceError("RiskControl");
        }
    }

    private void removeFunctionJSON(JSONObject choice) {
        JSONObject delta = choice.getJSONObject("delta");
        if (Objects.isNull(delta)) {
            return;
        }
        JSONArray toolCalls = delta.getJSONArray("tool_calls");
        if (Objects.isNull(toolCalls) || toolCalls.isEmpty()) {
            return;
        }
        String content = delta.getString("content");
        if (Objects.isNull(content)) {
            return;
        }
        delta.put((Object)"content", (Object)"");
    }

    private Timer getTimer(final String content, final NotificationType type, long delay, final WebSocket webSocket) {
        Timer newTimer = new Timer();
        TimerTask timerTask = new TimerTask(){

            @Override
            public void run() {
                SmartProfilerChatRequestHandler.this.timeOut = true;
                SmartProfilerChatRequestHandler.this.readFinished = true;
                String message = "Connection Time Out";
                logger.warn(message);
                SmartProfilerChatRequestHandler.this.dataDeque.add(message.getBytes(StandardCharsets.UTF_8));
                CefCallback callback = SmartProfilerChatRequestHandler.this.readCallback.getAndSet(null);
                if (callback != null) {
                    callback.Continue();
                }
                webSocket.sendClose(1000, "Closing");
                BalloonNotification.show((String)content, (NotificationType)type);
                SmartProfilerChatRequestHandler.this.traceError("Timeout");
            }
        };
        newTimer.schedule(timerTask, delay);
        return newTimer;
    }

    private void traceError(String content) {
        JSONObject traceInfo = new JSONObject().fluentPut("sessionId", (Object)this.sessionId).fluentPut("content", (Object)content);
        JSONObject params = new JSONObject().fluentPut("action", (Object)"SMARTPROFILER_ERROR").fluentPut("traceInfo", (Object)traceInfo);
        ProfilerUtil.dispatch("common.util", "util.trace", params);
    }
}


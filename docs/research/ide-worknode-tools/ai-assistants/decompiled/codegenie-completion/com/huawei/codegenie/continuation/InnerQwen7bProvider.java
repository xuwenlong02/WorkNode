/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONPath
 *  com.alibaba.fastjson2.annotation.JSONField
 *  com.google.gson.annotations.SerializedName
 *  com.huawei.codegenie.chat.harmony.model.request.RequestUtil
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.huawei.codegenie.common.util.EnvPropertiesKey
 *  com.huawei.codegenie.common.util.EnvUtils
 *  com.huawei.codegenie.common.util.JsonUtil
 *  com.huawei.codegenie.common.util.TsBotServiceUtil
 *  com.intellij.codeInsight.hint.HintManager
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.ReadAction
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.editor.Editor
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.util.TextRange
 *  groovy.json.StringEscapeUtils
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.continuation;

import com.alibaba.fastjson2.JSONPath;
import com.alibaba.fastjson2.annotation.JSONField;
import com.google.gson.annotations.SerializedName;
import com.huawei.codegenie.chat.harmony.model.request.RequestUtil;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.common.util.EnvPropertiesKey;
import com.huawei.codegenie.common.util.EnvUtils;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.common.util.TsBotServiceUtil;
import com.huawei.codegenie.continuation.ContinuationConfigManager;
import com.huawei.codegenie.continuation.ContinuationFutureUtil;
import com.huawei.codegenie.continuation.model.ContinuationConfig;
import com.huawei.codegenie.continuation.model.ContinuationFuture;
import com.huawei.codegenie.continuation.provider.CodeProvider;
import com.intellij.codeInsight.hint.HintManager;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.ReadAction;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.util.TextRange;
import groovy.json.StringEscapeUtils;
import java.lang.runtime.SwitchBootstraps;
import java.net.URI;
import java.net.UnknownHostException;
import java.net.http.HttpClient;
import java.net.http.WebSocket;
import java.util.Arrays;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class InnerQwen7bProvider
implements CodeProvider {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(InnerQwen7bProvider.class);
    public static final CodeProvider INSTANCE = new InnerQwen7bProvider();
    private static final List<String> TO_REMOVE = Arrays.asList("```javascript\n", "```js\n", "```typescript\n", "```ts\n", "```arkts\n", "```ets\n", "```javascript", "```js", "```typescript", "```ts", "```arkts", "```ets");
    private final HttpClient httpClient = HttpClient.newHttpClient();

    @Override
    public boolean provide(Project project, Editor editor, ContinuationFuture continuationFuture) {
        ContinuationConfig config = ContinuationConfigManager.getUserConfig();
        if (config == null || !config.isDefaultModel()) {
            return false;
        }
        PromptBuilder builder = (PromptBuilder)ReadAction.compute(() -> new PromptBuilder(editor));
        this.registerErrorHandler(project, continuationFuture);
        continuationFuture.setCodeProcessor((future, code, acceptedCode) -> {
            String codeStr = code.toString();
            codeStr = StringUtils.remove((String)codeStr, (String)"\r");
            for (String remove : TO_REMOVE) {
                codeStr = StringUtils.removeStartIgnoreCase((String)codeStr, (String)remove);
            }
            codeStr = StringUtils.removeEnd((String)codeStr, (String)"```\n");
            codeStr = StringUtils.removeEnd((String)codeStr, (String)"```");
            codeStr = codeStr.stripTrailing();
            this.checkCode(codeStr);
            return codeStr;
        });
        FlowEditorRequest request = new FlowEditorRequest();
        String uuid = UUID.randomUUID().toString();
        request.setTraceId(uuid);
        request.setPrompt((String)ReadAction.compute(builder::build));
        this.requestLlm(request, builder, continuationFuture);
        return true;
    }

    private <T> void requestLlm(@NotNull T request, PromptBuilder promptBuilder, final ContinuationFuture continuationFuture) {
        if (request == null) {
            InnerQwen7bProvider.$$$reportNull$$$0(0);
        }
        WebSocket.Builder builder = this.httpClient.newWebSocketBuilder();
        RequestUtil.getHeaders((boolean)false).forEach(builder::header);
        final AtomicReference disposable = new AtomicReference();
        ((CompletableFuture)builder.buildAsync(URI.create(EnvUtils.getProperty((EnvPropertiesKey)EnvPropertiesKey.HC_CODE_COMPLETE_QWEN_URL)), new WebSocket.Listener(){

            @Override
            public void onOpen(WebSocket webSocket) {
                log.info("WebSocket open");
                webSocket.request(1L);
            }

            @Override
            public CompletionStage<?> onText(WebSocket webSocket, CharSequence data, boolean last) {
                log.info("WebSocket text");
                Object eval = JSONPath.eval((String)data.toString(), (String)"$.result.choices[0].text");
                String message = eval instanceof String ? ((String)eval).trim() : "";
                continuationFuture.addChunk(message, last);
                if (last) {
                    InnerQwen7bProvider.this.dispose(disposable);
                } else {
                    webSocket.request(1L);
                }
                return null;
            }

            @Override
            public CompletionStage<?> onClose(WebSocket webSocket, int statusCode, String reason) {
                log.info("WebSocket close");
                return null;
            }

            @Override
            public void onError(WebSocket webSocket, Throwable error) {
                continuationFuture.setThrowable(error);
            }
        }).thenAccept(webSocket -> {
            disposable.set(this.newDisposable((WebSocket)webSocket));
            continuationFuture.addCompleteListener(future -> this.dispose(disposable));
            webSocket.sendText(JsonUtil.toJSONString((Object)request), true).whenComplete((socket, ex) -> Optional.ofNullable(ex).ifPresent(continuationFuture::setThrowable));
            continuationFuture.addCancelListener(future -> webSocket.abort());
        })).whenComplete((webSocket, ex) -> Optional.ofNullable(ex).ifPresent(continuationFuture::setThrowable));
    }

    private void checkCode(String code) {
        if (code.isBlank()) {
            throw new CodeProvider.ProviderException("", I18nBundle.message((String)"code.continuation.request.output.empty", (Object[])new Object[0]), true);
        }
    }

    private void registerErrorHandler(Project project, ContinuationFuture future) {
        future.addErrorListener(tmpFuture -> {
            String string;
            if (ContinuationFutureUtil.isAutoContinuation(future)) {
                return;
            }
            String defaultMessage = I18nBundle.message((String)"code.generation.request.fail", (Object[])new Object[0]);
            Throwable throwable = tmpFuture.getThrowable();
            AtomicBoolean showInfo = new AtomicBoolean(false);
            Throwable throwable2 = throwable;
            Objects.requireNonNull(throwable2);
            Throwable selector0$temp = throwable2;
            int index$1 = 0;
            block7: while (true) {
                switch (SwitchBootstraps.typeSwitch("typeSwitch", new Object[]{UnknownHostException.class, TimeoutException.class, CodeProvider.ProviderException.class, Throwable.class, Throwable.class}, (Object)selector0$temp, index$1)) {
                    case 0: {
                        UnknownHostException ignored = (UnknownHostException)selector0$temp;
                        string = I18nBundle.message((String)"request.fail.check.romain", (Object[])new Object[0]);
                        break block7;
                    }
                    case 1: {
                        TimeoutException ignored = (TimeoutException)selector0$temp;
                        string = I18nBundle.message((String)"code.continuation.request.timeout", (Object[])new Object[0]);
                        break block7;
                    }
                    case 2: {
                        CodeProvider.ProviderException ex = (CodeProvider.ProviderException)selector0$temp;
                        showInfo.set(ex.isInfo());
                        string = Optional.ofNullable(ex.getErrorMessage()).orElse(defaultMessage);
                        break block7;
                    }
                    case 3: {
                        Throwable ex = selector0$temp;
                        if (!TsBotServiceUtil.isLimitedStatusCode((Throwable)ex)) {
                            index$1 = 4;
                            continue block7;
                        }
                        string = I18nBundle.message((String)"request.limit", (Object[])new Object[0]);
                        break block7;
                    }
                    case 4: {
                        Throwable ex = selector0$temp;
                        if (!TsBotServiceUtil.isNotWhileList((Throwable)ex)) {
                            index$1 = 5;
                            continue block7;
                        }
                        string = I18nBundle.message((String)"request.fail.not.whitelist", (Object[])new Object[0]);
                        break block7;
                    }
                    default: {
                        string = defaultMessage;
                        break block7;
                    }
                }
                break;
            }
            String message = string;
            if (StringUtils.isEmpty((CharSequence)message)) {
                return;
            }
            ApplicationManager.getApplication().invokeLater(() -> {
                if (tmpFuture.isCancelled()) {
                    return;
                }
                if (showInfo.get()) {
                    HintManager.getInstance().showInformationHint(ContinuationFutureUtil.getEditor(tmpFuture), message);
                } else {
                    HintManager.getInstance().showErrorHint(ContinuationFutureUtil.getEditor(tmpFuture), message);
                }
            });
        });
    }

    private Disposable newDisposable(WebSocket webSocket) {
        return () -> {
            if (!webSocket.isOutputClosed()) {
                ((CompletableFuture)webSocket.sendClose(1000, "normal close").whenComplete((res, err) -> Optional.ofNullable(err).ifPresent(ex -> webSocket.abort()))).join();
            }
        };
    }

    private void dispose(AtomicReference<Disposable> disposableRef) {
        Disposable disposable = disposableRef.getAndSet(null);
        Optional.ofNullable(disposable).ifPresent(Disposer::dispose);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "request", "com/huawei/codegenie/continuation/InnerQwen7bProvider", "requestLlm"));
    }

    private static class PromptBuilder {
        private static final String FIM_TEMPLATE = "<|fim_prefix|>${prefix}<|fim_suffix|>${suffix}<|fim_middle|>\n";
        private final Document document;
        private final int offset;
        private final AtomicReference<Object> textBeforeCursor;
        private final AtomicReference<Object> textAfterCursor;

        private PromptBuilder(@NotNull Editor editor) {
            if (editor == null) {
                PromptBuilder.$$$reportNull$$$0(0);
            }
            this.textBeforeCursor = new AtomicReference();
            this.textAfterCursor = new AtomicReference();
            this.document = Objects.requireNonNull(editor.getDocument());
            this.offset = editor.getCaretModel().getOffset();
        }

        private String textBeforeCursor() {
            return this.document.getText(new TextRange(0, Math.max(this.offset, 0)));
        }

        private String textAfterCursor() {
            return this.document.getText(new TextRange(this.offset, Math.max(this.offset, this.document.getTextLength())));
        }

        public String build() {
            String replace = StringUtils.replace((String)FIM_TEMPLATE, (String)"${prefix}", (String)this.getTextBeforeCursor());
            String prompt = StringUtils.replace((String)replace, (String)"${suffix}", (String)this.getTextAfterCursor());
            return StringEscapeUtils.unescapeJava((String)prompt);
        }

        /*
         * WARNING - Removed try catching itself - possible behaviour change.
         */
        @Generated
        public String getTextBeforeCursor() {
            Object $value = this.textBeforeCursor.get();
            if ($value == null) {
                AtomicReference<Object> atomicReference = this.textBeforeCursor;
                synchronized (atomicReference) {
                    $value = this.textBeforeCursor.get();
                    if ($value == null) {
                        String actualValue = this.textBeforeCursor();
                        $value = actualValue == null ? this.textBeforeCursor : actualValue;
                        this.textBeforeCursor.set($value);
                    }
                }
            }
            return (String)($value == this.textBeforeCursor ? null : $value);
        }

        /*
         * WARNING - Removed try catching itself - possible behaviour change.
         */
        @Generated
        public String getTextAfterCursor() {
            Object $value = this.textAfterCursor.get();
            if ($value == null) {
                AtomicReference<Object> atomicReference = this.textAfterCursor;
                synchronized (atomicReference) {
                    $value = this.textAfterCursor.get();
                    if ($value == null) {
                        String actualValue = this.textAfterCursor();
                        $value = actualValue == null ? this.textAfterCursor : actualValue;
                        this.textAfterCursor.set($value);
                    }
                }
            }
            return (String)($value == this.textAfterCursor ? null : $value);
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "editor", "com/huawei/codegenie/continuation/InnerQwen7bProvider$PromptBuilder", "<init>"));
        }
    }

    private static class FlowEditorRequest {
        @SerializedName(value="prompt")
        private String prompt;
        @SerializedName(value="model_provider")
        @JSONField(name="model_provider")
        private String modelProvider = "HUAWEI_CLOUD";
        @SerializedName(value="model")
        private String model = "Qwen2.5-7B-SFT-2012-V1";
        @SerializedName(value="max_tokens")
        @JSONField(name="max_tokens")
        private Integer maxTokens = 100;
        @SerializedName(value="ignore_rule")
        private Boolean ignoreRule = true;
        @SerializedName(value="stream")
        private Boolean stream = false;
        @SerializedName(value="temperature")
        private Double temperature = 0.0;
        @SerializedName(value="stop")
        private List<String> stop;
        @SerializedName(value="top_p")
        private Double topP;
        @SerializedName(value="top_k")
        private Integer topK;
        @SerializedName(value="include_stop_str_in_output")
        private Boolean includeStopStrInOutput;
        @SerializedName(value="trace_id")
        private String traceId;

        @Generated
        public FlowEditorRequest() {
        }

        @Generated
        public String getPrompt() {
            return this.prompt;
        }

        @Generated
        public String getModelProvider() {
            return this.modelProvider;
        }

        @Generated
        public String getModel() {
            return this.model;
        }

        @Generated
        public Integer getMaxTokens() {
            return this.maxTokens;
        }

        @Generated
        public Boolean getIgnoreRule() {
            return this.ignoreRule;
        }

        @Generated
        public Boolean getStream() {
            return this.stream;
        }

        @Generated
        public Double getTemperature() {
            return this.temperature;
        }

        @Generated
        public List<String> getStop() {
            return this.stop;
        }

        @Generated
        public Double getTopP() {
            return this.topP;
        }

        @Generated
        public Integer getTopK() {
            return this.topK;
        }

        @Generated
        public Boolean getIncludeStopStrInOutput() {
            return this.includeStopStrInOutput;
        }

        @Generated
        public String getTraceId() {
            return this.traceId;
        }

        @Generated
        public void setPrompt(String prompt) {
            this.prompt = prompt;
        }

        @Generated
        public void setModelProvider(String modelProvider) {
            this.modelProvider = modelProvider;
        }

        @Generated
        public void setModel(String model) {
            this.model = model;
        }

        @Generated
        public void setMaxTokens(Integer maxTokens) {
            this.maxTokens = maxTokens;
        }

        @Generated
        public void setIgnoreRule(Boolean ignoreRule) {
            this.ignoreRule = ignoreRule;
        }

        @Generated
        public void setStream(Boolean stream) {
            this.stream = stream;
        }

        @Generated
        public void setTemperature(Double temperature) {
            this.temperature = temperature;
        }

        @Generated
        public void setStop(List<String> stop) {
            this.stop = stop;
        }

        @Generated
        public void setTopP(Double topP) {
            this.topP = topP;
        }

        @Generated
        public void setTopK(Integer topK) {
            this.topK = topK;
        }

        @Generated
        public void setIncludeStopStrInOutput(Boolean includeStopStrInOutput) {
            this.includeStopStrInOutput = includeStopStrInOutput;
        }

        @Generated
        public void setTraceId(String traceId) {
            this.traceId = traceId;
        }

        @Generated
        public boolean equals(Object o) {
            if (o == this) {
                return true;
            }
            if (!(o instanceof FlowEditorRequest)) {
                return false;
            }
            FlowEditorRequest other = (FlowEditorRequest)o;
            if (!other.canEqual(this)) {
                return false;
            }
            Integer this$maxTokens = this.getMaxTokens();
            Integer other$maxTokens = other.getMaxTokens();
            if (this$maxTokens == null ? other$maxTokens != null : !((Object)this$maxTokens).equals(other$maxTokens)) {
                return false;
            }
            Boolean this$ignoreRule = this.getIgnoreRule();
            Boolean other$ignoreRule = other.getIgnoreRule();
            if (this$ignoreRule == null ? other$ignoreRule != null : !((Object)this$ignoreRule).equals(other$ignoreRule)) {
                return false;
            }
            Boolean this$stream = this.getStream();
            Boolean other$stream = other.getStream();
            if (this$stream == null ? other$stream != null : !((Object)this$stream).equals(other$stream)) {
                return false;
            }
            Double this$temperature = this.getTemperature();
            Double other$temperature = other.getTemperature();
            if (this$temperature == null ? other$temperature != null : !((Object)this$temperature).equals(other$temperature)) {
                return false;
            }
            Double this$topP = this.getTopP();
            Double other$topP = other.getTopP();
            if (this$topP == null ? other$topP != null : !((Object)this$topP).equals(other$topP)) {
                return false;
            }
            Integer this$topK = this.getTopK();
            Integer other$topK = other.getTopK();
            if (this$topK == null ? other$topK != null : !((Object)this$topK).equals(other$topK)) {
                return false;
            }
            Boolean this$includeStopStrInOutput = this.getIncludeStopStrInOutput();
            Boolean other$includeStopStrInOutput = other.getIncludeStopStrInOutput();
            if (this$includeStopStrInOutput == null ? other$includeStopStrInOutput != null : !((Object)this$includeStopStrInOutput).equals(other$includeStopStrInOutput)) {
                return false;
            }
            String this$prompt = this.getPrompt();
            String other$prompt = other.getPrompt();
            if (this$prompt == null ? other$prompt != null : !this$prompt.equals(other$prompt)) {
                return false;
            }
            String this$modelProvider = this.getModelProvider();
            String other$modelProvider = other.getModelProvider();
            if (this$modelProvider == null ? other$modelProvider != null : !this$modelProvider.equals(other$modelProvider)) {
                return false;
            }
            String this$model = this.getModel();
            String other$model = other.getModel();
            if (this$model == null ? other$model != null : !this$model.equals(other$model)) {
                return false;
            }
            List<String> this$stop = this.getStop();
            List<String> other$stop = other.getStop();
            if (this$stop == null ? other$stop != null : !((Object)this$stop).equals(other$stop)) {
                return false;
            }
            String this$traceId = this.getTraceId();
            String other$traceId = other.getTraceId();
            return !(this$traceId == null ? other$traceId != null : !this$traceId.equals(other$traceId));
        }

        @Generated
        protected boolean canEqual(Object other) {
            return other instanceof FlowEditorRequest;
        }

        @Generated
        public int hashCode() {
            int PRIME = 59;
            int result = 1;
            Integer $maxTokens = this.getMaxTokens();
            result = result * 59 + ($maxTokens == null ? 43 : ((Object)$maxTokens).hashCode());
            Boolean $ignoreRule = this.getIgnoreRule();
            result = result * 59 + ($ignoreRule == null ? 43 : ((Object)$ignoreRule).hashCode());
            Boolean $stream = this.getStream();
            result = result * 59 + ($stream == null ? 43 : ((Object)$stream).hashCode());
            Double $temperature = this.getTemperature();
            result = result * 59 + ($temperature == null ? 43 : ((Object)$temperature).hashCode());
            Double $topP = this.getTopP();
            result = result * 59 + ($topP == null ? 43 : ((Object)$topP).hashCode());
            Integer $topK = this.getTopK();
            result = result * 59 + ($topK == null ? 43 : ((Object)$topK).hashCode());
            Boolean $includeStopStrInOutput = this.getIncludeStopStrInOutput();
            result = result * 59 + ($includeStopStrInOutput == null ? 43 : ((Object)$includeStopStrInOutput).hashCode());
            String $prompt = this.getPrompt();
            result = result * 59 + ($prompt == null ? 43 : $prompt.hashCode());
            String $modelProvider = this.getModelProvider();
            result = result * 59 + ($modelProvider == null ? 43 : $modelProvider.hashCode());
            String $model = this.getModel();
            result = result * 59 + ($model == null ? 43 : $model.hashCode());
            List<String> $stop = this.getStop();
            result = result * 59 + ($stop == null ? 43 : ((Object)$stop).hashCode());
            String $traceId = this.getTraceId();
            result = result * 59 + ($traceId == null ? 43 : $traceId.hashCode());
            return result;
        }

        @Generated
        public String toString() {
            return "InnerQwen7bProvider.FlowEditorRequest(prompt=" + this.getPrompt() + ", modelProvider=" + this.getModelProvider() + ", model=" + this.getModel() + ", maxTokens=" + this.getMaxTokens() + ", ignoreRule=" + this.getIgnoreRule() + ", stream=" + this.getStream() + ", temperature=" + this.getTemperature() + ", stop=" + String.valueOf(this.getStop()) + ", topP=" + this.getTopP() + ", topK=" + this.getTopK() + ", includeStopStrInOutput=" + this.getIncludeStopStrInOutput() + ", traceId=" + this.getTraceId() + ")";
        }
    }
}


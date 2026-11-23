/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  com.huawei.codegenie.common.exception.JcefResponseException
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.huawei.codegenie.common.jcefcallback.NotifyCallback
 *  com.huawei.codegenie.common.util.JsonUtil
 *  com.huawei.codegenie.common.util.PluginInfoUtils
 *  com.huawei.codegenie.common.util.ProjectUtils
 *  com.huawei.codegenie.common.util.VersionUtil
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.project.ProjectManager
 *  dev.langchain4j.exception.LangChain4jException
 *  dev.langchain4j.http.client.HttpClientBuilder
 *  dev.langchain4j.http.client.SuccessfulHttpResponse
 *  dev.langchain4j.http.client.jdk.JdkHttpClient
 *  dev.langchain4j.http.client.jdk.JdkHttpClientBuilder
 *  dev.langchain4j.model.anthropic.AnthropicStreamingChatModel
 *  dev.langchain4j.model.chat.StreamingChatModel
 *  dev.langchain4j.model.chat.response.ChatResponse
 *  dev.langchain4j.model.chat.response.StreamingChatResponseHandler
 *  dev.langchain4j.model.googleai.GoogleAiGeminiStreamingChatModel
 *  dev.langchain4j.model.googleai.GoogleAiGeminiStreamingChatModel$GoogleAiGeminiStreamingChatModelBuilder
 *  dev.langchain4j.model.ollama.OllamaStreamingChatModel
 *  dev.langchain4j.model.ollama.OllamaStreamingChatModel$OllamaStreamingChatModelBuilder
 *  dev.langchain4j.model.openai.OpenAiStreamingChatModel
 *  lombok.Generated
 *  org.apache.commons.collections.CollectionUtils
 *  org.apache.commons.lang3.StringUtils
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.llm;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.huawei.codegenie.common.exception.JcefResponseException;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.common.jcefcallback.NotifyCallback;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.common.util.PluginInfoUtils;
import com.huawei.codegenie.common.util.ProjectUtils;
import com.huawei.codegenie.common.util.VersionUtil;
import com.huawei.codegenie.infrastructure.agent.store.AgentConfigStore;
import com.huawei.codegenie.infrastructure.enums.InputModality;
import com.huawei.codegenie.infrastructure.enums.ModelProtocol;
import com.huawei.codegenie.infrastructure.enums.ModelProvider;
import com.huawei.codegenie.infrastructure.enums.TaskName;
import com.huawei.codegenie.infrastructure.enums.ThinkingMode;
import com.huawei.codegenie.infrastructure.enums.ToolCallMode;
import com.huawei.codegenie.infrastructure.factory.HttpRequestFactory;
import com.huawei.codegenie.infrastructure.llm.model.bo.InnerModelMetaConfig;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelMetaConfig;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelMetaParameter;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelProviderConfig;
import com.huawei.codegenie.infrastructure.llm.model.bo.ThirdModelMetaConfig;
import com.huawei.codegenie.infrastructure.llm.model.dto.FetchInnerModelsResponse;
import com.huawei.codegenie.infrastructure.llm.model.dto.FetchModelConfigResponse;
import com.huawei.codegenie.infrastructure.llm.model.dto.FetchModelPropertyRequest;
import com.huawei.codegenie.infrastructure.llm.model.dto.ModelCheckConnectionResponse;
import com.huawei.codegenie.infrastructure.llm.model.dto.ModelConfig;
import com.huawei.codegenie.infrastructure.llm.model.dto.ModelInfosResponse;
import com.huawei.codegenie.infrastructure.llm.model.dto.RecommendModelConfig;
import com.huawei.codegenie.infrastructure.llm.model.po.CloudModelConfigPo;
import com.huawei.codegenie.infrastructure.llm.model.po.CloudProviderConfigPo;
import com.huawei.codegenie.infrastructure.llm.model.po.EncryptedModelConfigPo;
import com.huawei.codegenie.infrastructure.llm.model.po.ModelVersionPo;
import com.huawei.codegenie.infrastructure.llm.model.vo.ModelProperty;
import com.huawei.codegenie.infrastructure.llm.store.ModelConfigStore;
import com.huawei.codegenie.infrastructure.utils.AssertUtil;
import com.huawei.codegenie.infrastructure.utils.EncryptUtil;
import com.huawei.codegenie.infrastructure.utils.ThreadUtil;
import com.huawei.codegenie.infrastructure.utils.proxy.ProxyConfiguratorFactory;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.project.ProjectManager;
import dev.langchain4j.exception.LangChain4jException;
import dev.langchain4j.http.client.HttpClientBuilder;
import dev.langchain4j.http.client.SuccessfulHttpResponse;
import dev.langchain4j.http.client.jdk.JdkHttpClient;
import dev.langchain4j.http.client.jdk.JdkHttpClientBuilder;
import dev.langchain4j.model.anthropic.AnthropicStreamingChatModel;
import dev.langchain4j.model.chat.StreamingChatModel;
import dev.langchain4j.model.chat.response.ChatResponse;
import dev.langchain4j.model.chat.response.StreamingChatResponseHandler;
import dev.langchain4j.model.googleai.GoogleAiGeminiStreamingChatModel;
import dev.langchain4j.model.ollama.OllamaStreamingChatModel;
import dev.langchain4j.model.openai.OpenAiStreamingChatModel;
import java.time.Duration;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.stream.Collectors;
import lombok.Generated;
import org.apache.commons.collections.CollectionUtils;
import org.apache.commons.lang3.StringUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class ModelConfigService {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ModelConfigService.class);
    private static final int CHECK_MODEL_CONNECTION_TIMEOUT = 10;
    private static volatile ModelConfigService modelConfigService = null;
    private static final long REFRESH_INTERVAL = 1L;
    private static final String MODEL_ID_REQUIRE_DEEP_THINKING = "deepseek-v4";
    private static ScheduledExecutorService scheduledExecutorService;

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static ModelConfigService getInstance() {
        if (modelConfigService != null) return modelConfigService;
        Class<ModelConfigService> clazz = ModelConfigService.class;
        synchronized (ModelConfigService.class) {
            if (modelConfigService != null) return modelConfigService;
            modelConfigService = new ModelConfigService();
            // ** MonitorExit[var0] (shouldn't be in output)
            return modelConfigService;
        }
    }

    public ModelInfosResponse getModelInfos() {
        List<EncryptedModelConfigPo> allModelEncryptedInfo = ModelConfigStore.getInstance().getAllModelInfo();
        ModelInfosResponse response = this.decryptModelConfigList(allModelEncryptedInfo);
        List<CloudProviderConfigPo> cloudProviderConfigPos = ModelConfigStore.getInstance().getAllCloudProviderConfigs();
        ArrayList<RecommendModelConfig> recommendModels = new ArrayList<RecommendModelConfig>();
        for (CloudProviderConfigPo cloudProviderConfigPo : cloudProviderConfigPos) {
            List recommendModelList = JsonUtil.parseArray((String)cloudProviderConfigPo.getRecommendModels(), String.class);
            if (recommendModelList.isEmpty()) continue;
            String recommendModel = (String)recommendModelList.getFirst();
            String provider = cloudProviderConfigPo.getProvider();
            if (ModelConfigStore.getInstance().checkRecommendModelExist(provider, recommendModel).booleanValue()) continue;
            recommendModels.add(RecommendModelConfig.builder().customName(recommendModel).model(recommendModel).provider(cloudProviderConfigPo.getProvider()).protocol(cloudProviderConfigPo.getProtocol()).address(cloudProviderConfigPo.getUrl()).build());
        }
        response.setRecommend(recommendModels);
        return response;
    }

    public void fetchInnerModels(Project project) {
        if (!ProjectUtils.isProjectChinaCountryCode()) {
            return;
        }
        ThreadUtil.executeFix(() -> this.processUpdatedModels(project));
        if (!VersionUtil.isInternal()) {
            this.startScheduledRefresh();
        }
    }

    private void startScheduledRefresh() {
        if (scheduledExecutorService == null || scheduledExecutorService.isShutdown()) {
            scheduledExecutorService = new ScheduledThreadPoolExecutor(1);
        }
        scheduledExecutorService.scheduleAtFixedRate(() -> {
            if (ProjectUtils.isProjectChinaCountryCode()) {
                Project[] projects;
                log.info("Starting scheduled refresh of models");
                for (Project project : projects = ProjectManager.getInstance().getOpenProjects()) {
                    this.processUpdatedModels(project);
                }
            }
        }, 1L, 1L, TimeUnit.HOURS);
        log.info("Scheduled refresh task started");
    }

    public void stopScheduledRefresh() {
        if (scheduledExecutorService != null && !scheduledExecutorService.isShutdown()) {
            scheduledExecutorService.shutdown();
            try {
                if (!scheduledExecutorService.awaitTermination(5L, TimeUnit.SECONDS)) {
                    scheduledExecutorService.shutdownNow();
                }
                log.info("Scheduled refresh task stopped");
            }
            catch (InterruptedException e) {
                scheduledExecutorService.shutdownNow();
                Thread.currentThread().interrupt();
                log.error("Error while stopping scheduled refresh task");
            }
        }
    }

    protected void processUpdatedModels(Project project) {
        try {
            if (VersionUtil.isInternal()) {
                HashSet<ModelConfig> modelConfigs = new HashSet<ModelConfig>();
                modelConfigs.add(ModelConfig.buildInnerModelConfig("glm-5", "inner@0"));
                modelConfigs.add(ModelConfig.buildInnerModelConfig("glm-4.7", "inner@1"));
                this.replaceInnerModelConfig(modelConfigs);
                NotifyCallback.getInstance((Project)project).sendMessage(JsonUtil.toJSONString((Object)FetchInnerModelsResponse.buildSuccessResponse()));
                return;
            }
            SuccessfulHttpResponse response = this.buildGetModelsResponse();
            FetchModelConfigResponse modelConfigResponses = (FetchModelConfigResponse)JsonUtil.parseObject((String)response.body(), FetchModelConfigResponse.class);
            AssertUtil.ensureEqual(200, modelConfigResponses.getCode(), "Fetch models failed", new Object[0]);
            ModelMetaConfig modelMetaConfig = modelConfigResponses.getModelMetaConfig();
            if (null == modelMetaConfig) {
                log.info("No models need to be updated");
                NotifyCallback.getInstance((Project)project).sendMessage(JsonUtil.toJSONString((Object)FetchInnerModelsResponse.buildSuccessResponse()));
                return;
            }
            Integer newVersion = modelMetaConfig.getVersion();
            log.info("Successfully fetched inner models, version: {}", (Object)newVersion);
            ModelConfigStore.getInstance().clearAllCloudConfigs();
            this.saveInnerModelConfig(modelMetaConfig.getInnerModelMetaConfigs());
            this.saveThirdPartyModelConfig(modelMetaConfig.getThirdModelMetaConfigs());
            ModelConfigStore.getInstance().insertOrUpdateModelVersion(ModelVersionPo.builder().version(newVersion).versionDescription(modelMetaConfig.getVersionDescription()).updateTime(System.currentTimeMillis()).build());
            NotifyCallback.getInstance((Project)project).sendMessage(JsonUtil.toJSONString((Object)FetchInnerModelsResponse.buildSuccessResponse()));
        }
        catch (AIRuntimeException e) {
            log.error("Error occurred while fetching models", (Throwable)e);
            NotifyCallback.getInstance((Project)project).sendMessage(JsonUtil.toJSONString((Object)FetchInnerModelsResponse.buildFailedResponse()));
        }
    }

    private void saveThirdPartyModelConfig(List<ThirdModelMetaConfig> thirdModelMetaConfigs) {
        for (ThirdModelMetaConfig config : thirdModelMetaConfigs) {
            CloudProviderConfigPo providerPo = CloudProviderConfigPo.builder().provider(config.getProvider()).providerCn(config.getProviderCn()).protocol(config.getProtocol()).url(config.getUrl()).recommendModels(JsonUtil.toJSONString(config.getRecommendModes())).build();
            ModelConfigStore.getInstance().insertCloudProviderConfig(providerPo);
            if (!CollectionUtils.isNotEmpty(config.getModelMetaParameters())) continue;
            for (ModelMetaParameter modelParam : config.getModelMetaParameters()) {
                CloudModelConfigPo modelPo = this.convertToCloudModelConfigPo(modelParam, providerPo.getId());
                ModelConfigStore.getInstance().insertCloudModelConfig(modelPo);
            }
        }
    }

    private void saveInnerModelConfig(List<InnerModelMetaConfig> innerModelMetaConfigs) {
        AssertUtil.ensureNotEmpty(innerModelMetaConfigs, "innerModelMetaConfigs is empty", new Object[0]);
        HashSet<ModelConfig> modelConfigSet = new HashSet<ModelConfig>();
        for (InnerModelMetaConfig config : innerModelMetaConfigs) {
            for (ModelMetaParameter modelMetaParameter : config.getModelMetaParameters()) {
                String provider = ModelProvider.INNER.getProvider() + "@" + modelMetaParameter.getId();
                CloudProviderConfigPo providerPo = CloudProviderConfigPo.builder().provider(provider).providerCn(provider).protocol(ModelProtocol.INNER.getValue()).url("inner_address").recommendModels(JsonUtil.toJSONString(List.of())).build();
                ModelConfigStore.getInstance().insertCloudProviderConfig(providerPo);
                ModelConfig modelConfig = ModelConfig.buildInnerModelConfig(modelMetaParameter.getModelId(), provider);
                modelConfigSet.add(modelConfig);
                CloudModelConfigPo modelPo = this.convertToCloudModelConfigPo(modelMetaParameter, providerPo.getId());
                ModelConfigStore.getInstance().insertCloudModelConfig(modelPo);
            }
            HashMap<TaskName, String> taskDefaultModelMap = config.getTaskDefaultModelMap();
            if (taskDefaultModelMap == null) continue;
            for (Map.Entry<TaskName, String> entry : taskDefaultModelMap.entrySet()) {
                ModelConfigStore.getInstance().insertOrUpdateTaskDefaultModel(entry.getKey().getType(), entry.getValue());
            }
        }
        this.replaceInnerModelConfig(modelConfigSet);
    }

    private void replaceInnerModelConfig(Set<ModelConfig> modelConfigSet) {
        List<EncryptedModelConfigPo> existingModels = ModelConfigStore.getInstance().getAllModelInfo();
        Map<String, EncryptedModelConfigPo> existingModelMap = existingModels.stream().collect(Collectors.toMap(EncryptedModelConfigPo::getProvider, po -> po, (existing, replacement) -> existing));
        for (ModelConfig modelConfig : modelConfigSet) {
            if (ModelConfigStore.getInstance().checkCustomNameExist(modelConfig.getCustomName())) continue;
            this.processModelConfig(modelConfig, existingModelMap);
        }
    }

    private void processModelConfig(ModelConfig modelConfig, Map<String, EncryptedModelConfigPo> existingModelMap) {
        String providerKey = modelConfig.getProvider();
        if (existingModelMap.containsKey(providerKey)) {
            this.updateExistingModel(modelConfig, existingModelMap.get(providerKey));
        } else {
            this.addNewModel(modelConfig);
        }
    }

    private void updateExistingModel(ModelConfig modelConfig, EncryptedModelConfigPo existingPo) {
        EncryptedModelConfigPo encryptedPo = this.encryptModelConfig(modelConfig);
        encryptedPo.setId(existingPo.getId());
        ModelConfigStore.getInstance().updateEncryptedModelConfig(encryptedPo);
        this.updateAgentModels(existingPo.getId(), modelConfig.getCustomName());
        log.info("Updated model config: {} to {}", (Object)existingPo.getCustomName(), (Object)modelConfig.getCustomName());
    }

    private void addNewModel(ModelConfig modelConfig) {
        EncryptedModelConfigPo encryptedPo = this.encryptModelConfig(modelConfig);
        ModelConfigStore.getInstance().addEncryptedModelConfig(encryptedPo);
        log.info("Added new model config: {}", (Object)modelConfig.getCustomName());
    }

    private void updateAgentModels(Integer modelId, String modelName) {
        List<Integer> agentIds = ModelConfigStore.getInstance().getAgentIdsByModelId(modelId);
        if (CollectionUtils.isNotEmpty(agentIds)) {
            log.info("Update agent modelName, agentIds: {}", agentIds);
            AgentConfigStore.getInstance().updateModelByAgentId(agentIds, modelName);
        }
    }

    private SuccessfulHttpResponse buildGetModelsResponse() {
        JdkHttpClient jdkHttpClient = ProxyConfiguratorFactory.buildConfig().generateBuilder().connectTimeout(Duration.ofMillis(5000L)).build();
        ModelVersionPo modelVersionPo = ModelConfigStore.getInstance().getModelVersion();
        Integer localVersion = null == modelVersionPo ? 0 : modelVersionPo.getVersion();
        SuccessfulHttpResponse response = jdkHttpClient.execute(HttpRequestFactory.buildGetModelsRequest(localVersion, PluginInfoUtils.getPluginVersion()));
        AssertUtil.ensureEqual(200, response.statusCode(), "Fetch inner model list failed", new Object[0]);
        return response;
    }

    public ModelParameter getDefaultParameter() {
        if (VersionUtil.isInternal()) {
            return ModelParameter.builder().apiKey("inner_api_key").baseUrl("inner_address").model("builtIn-glm-5").protocol(ModelProtocol.INNER.getValue()).provider(ModelProvider.INNER.getProvider()).build();
        }
        return ModelParameter.builder().apiKey("inner_api_key").baseUrl("inner_address").model("builtIn-deepseek-v3.2").protocol(ModelProtocol.INNER.getValue()).provider(ModelProvider.INNER.getProvider()).build();
    }

    public ModelParameter getModelParameter(String model) {
        ModelConfig modelConfig = this.getModelConfig(model);
        if (null == modelConfig) {
            log.warn("Model configuration for model {} does not exist", (Object)model);
            return null;
        }
        return ModelParameter.builder().apiKey(modelConfig.getApiKey()).baseUrl(modelConfig.getAddress()).model(modelConfig.getModel()).protocol(modelConfig.getProtocol()).provider(modelConfig.getProvider()).build();
    }

    public ModelConfig getModelConfig(String model) {
        return ModelConfigStore.getInstance().getAllModelInfo().stream().filter(po -> model.equals(po.getCustomName())).map(this::decryptModelConfig).findFirst().orElse(null);
    }

    public boolean addModel(ModelConfig config) {
        if (ModelConfigStore.getInstance().checkCustomNameExist(config.getCustomName())) {
            throw new JcefResponseException(I18nBundle.message((String)"model.custom.name.exist", (Object[])new Object[0]));
        }
        EncryptedModelConfigPo encryptedModelConfigPo = this.encryptModelConfig(config);
        return ModelConfigStore.getInstance().addEncryptedModelConfig(encryptedModelConfigPo);
    }

    public void updateModelConfig(ModelConfig config) {
        if (config.getId() == null) {
            throw new AIRuntimeException("param id is null.");
        }
        if (ModelConfigStore.getInstance().checkOtherModelCustomNameExist(config.getId(), config.getCustomName())) {
            throw new JcefResponseException(I18nBundle.message((String)"model.custom.name.exist", (Object[])new Object[0]));
        }
        EncryptedModelConfigPo encryptedModelConfigPo = this.encryptModelConfig(config);
        ModelConfigStore.getInstance().updateEncryptedModelConfig(encryptedModelConfigPo);
        List<Integer> agentIds = ModelConfigStore.getInstance().getAgentIdsByModelId(config.getId());
        if (CollectionUtils.isNotEmpty(agentIds)) {
            log.info("update agent modelName, agentIds: {}, modelName: {}", agentIds, (Object)config.getCustomName());
            AgentConfigStore.getInstance().updateModelByAgentId(agentIds, config.getCustomName());
        }
    }

    public boolean deleteModel(int primaryId) {
        return ModelConfigStore.getInstance().deleteModelConfig(primaryId);
    }

    public ModelCheckConnectionResponse checkModelConnection(ModelConfig modelConfig) {
        try {
            StreamingChatModel model = this.getStreamingChatModel(modelConfig);
            this.pingModel(model);
            return ModelCheckConnectionResponse.builder().canResponse(true).message(I18nBundle.message((String)"mcp.model.connect.success", (Object[])new Object[0])).build();
        }
        catch (LangChain4jException | IllegalArgumentException | InterruptedException | ExecutionException | TimeoutException e) {
            JSONObject errObj;
            JSONObject jsonObject;
            log.error("Connection is not usable, cause ", e);
            if (e instanceof TimeoutException) {
                return ModelCheckConnectionResponse.builder().canResponse(false).message(I18nBundle.message((String)"mcp.model.connect.Timeout", (Object[])new Object[0])).build();
            }
            try {
                jsonObject = (JSONObject)JsonUtil.parseObject((String)e.getCause().getMessage(), JSONObject.class);
            }
            catch (AIRuntimeException ex) {
                return ModelCheckConnectionResponse.builder().canResponse(false).message(I18nBundle.message((String)"mcp.model.connect.failed", (Object[])new Object[0])).build();
            }
            if (jsonObject != null && jsonObject.containsKey("error") && (errObj = jsonObject.getJSONObject("error")) != null && errObj.containsKey("message")) {
                String message = errObj.getString("message");
                return ModelCheckConnectionResponse.builder().canResponse(false).message(message).build();
            }
            return ModelCheckConnectionResponse.builder().canResponse(false).message(I18nBundle.message((String)"mcp.model.connect.failed", (Object[])new Object[0])).build();
        }
    }

    private StreamingChatModel getStreamingChatModel(ModelConfig modelConfig) {
        JdkHttpClientBuilder builder = ProxyConfiguratorFactory.buildConfig().generateBuilder();
        return switch (ModelProtocol.fromProtocol(modelConfig.getProtocol())) {
            case ModelProtocol.OPENAI -> OpenAiStreamingChatModel.builder().baseUrl(modelConfig.getAddress()).modelName(modelConfig.getModel()).apiKey(modelConfig.getApiKey()).returnThinking(Boolean.valueOf(false)).httpClientBuilder((HttpClientBuilder)builder).build();
            case ModelProtocol.GOOGLE_AI_GEMINI -> ((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)GoogleAiGeminiStreamingChatModel.builder().baseUrl(modelConfig.getAddress())).modelName(modelConfig.getModel())).apiKey(modelConfig.getApiKey())).returnThinking(Boolean.valueOf(false))).httpClientBuilder((HttpClientBuilder)builder)).build();
            case ModelProtocol.ANTHROPIC -> AnthropicStreamingChatModel.builder().baseUrl(modelConfig.getAddress()).modelName(modelConfig.getModel()).apiKey(modelConfig.getApiKey()).returnThinking(Boolean.valueOf(false)).httpClientBuilder((HttpClientBuilder)builder).build();
            case ModelProtocol.OLLAMA -> ((OllamaStreamingChatModel.OllamaStreamingChatModelBuilder)((OllamaStreamingChatModel.OllamaStreamingChatModelBuilder)OllamaStreamingChatModel.builder().baseUrl(modelConfig.getAddress())).modelName(modelConfig.getModel())).build();
            default -> throw new AIRuntimeException(String.format("Model protocol %s not supported", modelConfig.getProtocol()));
        };
    }

    private void pingModel(StreamingChatModel model) throws ExecutionException, InterruptedException, TimeoutException {
        final CompletableFuture healthFuture = new CompletableFuture();
        StreamingChatResponseHandler streamingChatResponseHandler = new StreamingChatResponseHandler(){
            private boolean receivedToken = false;

            public void onPartialResponse(String partialResponse) {
                if (!this.receivedToken) {
                    this.receivedToken = true;
                    healthFuture.complete(true);
                }
            }

            public void onCompleteResponse(ChatResponse completeResponse) {
                if (!healthFuture.isDone()) {
                    healthFuture.complete(false);
                }
            }

            public void onError(Throwable error) {
                log.error("Connection is not usable, cause ", error);
                healthFuture.completeExceptionally(error);
            }
        };
        model.chat("Respond with 'OK'.", streamingChatResponseHandler);
        healthFuture.get(10L, TimeUnit.SECONDS);
    }

    private EncryptedModelConfigPo encryptModelConfig(ModelConfig modelConfig) {
        return EncryptedModelConfigPo.builder().id(modelConfig.getId() == null ? -1 : modelConfig.getId()).customName(modelConfig.getCustomName()).address(modelConfig.getAddress()).protocol(modelConfig.getProtocol()).model(modelConfig.getModel()).provider(StringUtils.isEmpty((CharSequence)modelConfig.getProvider()) ? "direct_endpoint" : modelConfig.getProvider()).encryptedApiKey(EncryptUtil.encrypt(modelConfig.getApiKey())).build();
    }

    private ModelConfig decryptModelConfig(EncryptedModelConfigPo encryptedModelConfigPo) {
        return ModelConfig.builder().id(encryptedModelConfigPo.getId()).customName(encryptedModelConfigPo.getCustomName()).address(encryptedModelConfigPo.getAddress()).protocol(encryptedModelConfigPo.getProtocol()).model(encryptedModelConfigPo.getModel()).provider(encryptedModelConfigPo.getProvider()).apiKey(EncryptUtil.decrypt(encryptedModelConfigPo.getEncryptedApiKey())).build();
    }

    private ModelInfosResponse decryptModelConfigList(List<EncryptedModelConfigPo> encryptedModelConfigPoList) {
        ArrayList<ModelConfig> customModelList = new ArrayList<ModelConfig>();
        ArrayList<ModelConfig> innerModelList = new ArrayList<ModelConfig>();
        encryptedModelConfigPoList.forEach(encryptedModelConfigPo -> {
            ModelConfig modelConfig = ModelConfig.builder().id(encryptedModelConfigPo.getId()).customName(encryptedModelConfigPo.getCustomName()).address(encryptedModelConfigPo.getAddress()).protocol(encryptedModelConfigPo.getProtocol()).model(encryptedModelConfigPo.getModel()).provider(encryptedModelConfigPo.getProvider()).apiKey(EncryptUtil.decrypt(encryptedModelConfigPo.getEncryptedApiKey())).build();
            if (ModelProtocol.INNER.getValue().equals(modelConfig.getProtocol())) {
                innerModelList.add(modelConfig);
            } else {
                customModelList.add(modelConfig);
            }
        });
        return ModelInfosResponse.builder().builtIn(innerModelList).custom(customModelList).build();
    }

    public Map<String, List<ModelConfig>> getCustomModelConfigs(List<EncryptedModelConfigPo> encryptedModelConfigPoList) {
        List<ModelConfig> customModelList = this.decryptModelConfigList(encryptedModelConfigPoList).getCustom();
        List<ModelConfig> innerModelList = this.decryptModelConfigList(encryptedModelConfigPoList).getBuiltIn();
        HashMap<String, List<ModelConfig>> modelMap = new HashMap<String, List<ModelConfig>>();
        modelMap.put("custom", customModelList);
        modelMap.put("inner", innerModelList);
        return modelMap;
    }

    public ModelProperty getModelProperty(FetchModelPropertyRequest request) {
        if (null == request) {
            log.warn("Invalid request param, request is null");
            return new ModelProperty(ThinkingMode.OFF.getType(), false, false, -1);
        }
        CloudModelConfigPo cloudModelConfigPo = ModelConfigStore.getInstance().getCloudModelConfigByProviderId(request.getProvider(), request.getModel());
        if (null == cloudModelConfigPo) {
            log.error("cloudModelConfigPo is null");
            if (ModelProvider.DIRECT.getProvider().equalsIgnoreCase(request.getProvider()) && request.getModel() != null && request.getModel().toLowerCase().contains(MODEL_ID_REQUIRE_DEEP_THINKING)) {
                log.warn("{} model parameters are set to require the thinking process.", (Object)request.getModel());
                return new ModelProperty(ThinkingMode.ON.getType(), false, true, -1);
            }
            return new ModelProperty(ThinkingMode.OFF.getType(), false, false, -1);
        }
        ModelProperty.ModelPropertyBuilder builder = ModelProperty.builder();
        builder.thinkingMode(cloudModelConfigPo.getThinkingMode());
        HashSet inputModalitiesSet = new HashSet(JsonUtil.parseArray((String)cloudModelConfigPo.getInputModalities(), String.class));
        builder.supportMultimodal(inputModalitiesSet.contains(InputModality.IMAGE.toString()));
        builder.supportToolCall(ToolCallMode.supportToolCall(cloudModelConfigPo.getToolCallMode()));
        builder.messageWindow(cloudModelConfigPo.getContextWindow());
        return builder.build();
    }

    public List<ModelProviderConfig.ModelProvider> getAvailableProviders() {
        List<CloudProviderConfigPo> providerList = ModelConfigStore.getInstance().getAllCloudProviderConfigs();
        return this.convertToModelProviderList(providerList);
    }

    private CloudModelConfigPo convertToCloudModelConfigPo(ModelMetaParameter param, Integer providerId) {
        return CloudModelConfigPo.builder().providerId(providerId).modelId(param.getId()).modelIdName(param.getModelId()).thinkingMode(param.getThinkingMode().getType()).inputModalities(JsonUtil.toJSONString(param.getInputModalities())).temperature(param.getTemperature()).topP(param.getTopP()).topK(param.getTopK()).contextWindow(param.getContextWindow()).toolChoice(param.getToolChoice().getChoice()).toolCallMode(param.getToolCallMode().getMode()).build();
    }

    private List<ModelProviderConfig.ModelProvider> convertToModelProviderList(List<CloudProviderConfigPo> providerList) {
        if (CollectionUtils.isEmpty(providerList)) {
            return List.of();
        }
        return providerList.stream().filter(cloudProviderConfigPo -> !cloudProviderConfigPo.getProvider().startsWith("inner")).map(providerPo -> {
            List<ModelProviderConfig.ModelConfig> models = ModelConfigStore.getInstance().getCloudModelConfigsByProviderId(providerPo.getId()).stream().map(this::convertToModelConfig).toList();
            return ModelProviderConfig.ModelProvider.builder().zhName(providerPo.getProviderCn()).enName(providerPo.getProvider()).provider(providerPo.getProvider()).protocol(ModelProtocol.fromProtocol(providerPo.getProtocol())).baseUrl(providerPo.getUrl()).models(models).build();
        }).toList();
    }

    private ModelProviderConfig.ModelConfig convertToModelConfig(CloudModelConfigPo modelPo) {
        HashSet inputModalitiesSet = new HashSet(JsonUtil.parseArray((String)modelPo.getInputModalities(), String.class));
        ThinkingMode thinkingMode = ThinkingMode.from(modelPo.getThinkingMode());
        return ModelProviderConfig.ModelConfig.builder().id(String.valueOf(modelPo.getId())).remoteName(modelPo.getModelIdName()).thinkingMode(ThinkingMode.UNKNOWN.equals((Object)thinkingMode) ? ThinkingMode.OFF.getType() : thinkingMode.getType()).supportMultimodal(inputModalitiesSet.contains(InputModality.IMAGE.toString())).supportToolCall(ToolCallMode.supportToolCall(modelPo.getToolCallMode())).messageWindow(null == modelPo.getContextWindow() ? -1 : modelPo.getContextWindow()).build();
    }
}


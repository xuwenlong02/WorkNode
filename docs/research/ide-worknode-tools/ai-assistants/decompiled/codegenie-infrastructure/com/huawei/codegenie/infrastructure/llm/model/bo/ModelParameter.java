/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.annotation.JSONField
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.llm.model.bo;

import com.alibaba.fastjson2.annotation.JSONField;
import java.util.List;
import java.util.Map;
import lombok.Generated;

public class ModelParameter {
    @JSONField(name="model")
    private String model;
    @JSONField(name="frequency_penalty")
    private Double frequencyPenalty;
    @JSONField(name="api_key")
    private String apiKey;
    @JSONField(name="logit_bias")
    private Map<String, Integer> logitBias;
    @JSONField(name="max_completion_tokens")
    private Integer maxCompletionTokens;
    @JSONField(name="max_tokens")
    private Integer maxTokens;
    @JSONField(name="metadata")
    private Map<String, String> metadata;
    @JSONField(name="n")
    private Integer n;
    @JSONField(name="parallel_tool_calls")
    private Boolean parallelToolCalls;
    @JSONField(name="modalities")
    private List<String> modalities;
    @JSONField(name="previous_response_id")
    private String previousResponseId;
    @JSONField(name="presence_penalty")
    private Double presencePenalty;
    @JSONField(name="seed")
    private Integer seed;
    @JSONField(name="temperature")
    private Double temperature;
    @JSONField(name="top_p")
    private Double topP;
    @JSONField(name="top_k")
    private Integer topK;
    @JSONField(name="base_url")
    private String baseUrl;
    @JSONField(name="protocol")
    private String protocol;
    @JSONField(name="provider")
    private String provider;

    @Generated
    public static ModelParameterBuilder builder() {
        return new ModelParameterBuilder();
    }

    @Generated
    public String getModel() {
        return this.model;
    }

    @Generated
    public Double getFrequencyPenalty() {
        return this.frequencyPenalty;
    }

    @Generated
    public String getApiKey() {
        return this.apiKey;
    }

    @Generated
    public Map<String, Integer> getLogitBias() {
        return this.logitBias;
    }

    @Generated
    public Integer getMaxCompletionTokens() {
        return this.maxCompletionTokens;
    }

    @Generated
    public Integer getMaxTokens() {
        return this.maxTokens;
    }

    @Generated
    public Map<String, String> getMetadata() {
        return this.metadata;
    }

    @Generated
    public Integer getN() {
        return this.n;
    }

    @Generated
    public Boolean getParallelToolCalls() {
        return this.parallelToolCalls;
    }

    @Generated
    public List<String> getModalities() {
        return this.modalities;
    }

    @Generated
    public String getPreviousResponseId() {
        return this.previousResponseId;
    }

    @Generated
    public Double getPresencePenalty() {
        return this.presencePenalty;
    }

    @Generated
    public Integer getSeed() {
        return this.seed;
    }

    @Generated
    public Double getTemperature() {
        return this.temperature;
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
    public String getBaseUrl() {
        return this.baseUrl;
    }

    @Generated
    public String getProtocol() {
        return this.protocol;
    }

    @Generated
    public String getProvider() {
        return this.provider;
    }

    @Generated
    public void setModel(String model) {
        this.model = model;
    }

    @Generated
    public void setFrequencyPenalty(Double frequencyPenalty) {
        this.frequencyPenalty = frequencyPenalty;
    }

    @Generated
    public void setApiKey(String apiKey) {
        this.apiKey = apiKey;
    }

    @Generated
    public void setLogitBias(Map<String, Integer> logitBias) {
        this.logitBias = logitBias;
    }

    @Generated
    public void setMaxCompletionTokens(Integer maxCompletionTokens) {
        this.maxCompletionTokens = maxCompletionTokens;
    }

    @Generated
    public void setMaxTokens(Integer maxTokens) {
        this.maxTokens = maxTokens;
    }

    @Generated
    public void setMetadata(Map<String, String> metadata) {
        this.metadata = metadata;
    }

    @Generated
    public void setN(Integer n) {
        this.n = n;
    }

    @Generated
    public void setParallelToolCalls(Boolean parallelToolCalls) {
        this.parallelToolCalls = parallelToolCalls;
    }

    @Generated
    public void setModalities(List<String> modalities) {
        this.modalities = modalities;
    }

    @Generated
    public void setPreviousResponseId(String previousResponseId) {
        this.previousResponseId = previousResponseId;
    }

    @Generated
    public void setPresencePenalty(Double presencePenalty) {
        this.presencePenalty = presencePenalty;
    }

    @Generated
    public void setSeed(Integer seed) {
        this.seed = seed;
    }

    @Generated
    public void setTemperature(Double temperature) {
        this.temperature = temperature;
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
    public void setBaseUrl(String baseUrl) {
        this.baseUrl = baseUrl;
    }

    @Generated
    public void setProtocol(String protocol) {
        this.protocol = protocol;
    }

    @Generated
    public void setProvider(String provider) {
        this.provider = provider;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof ModelParameter)) {
            return false;
        }
        ModelParameter other = (ModelParameter)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Double this$frequencyPenalty = this.getFrequencyPenalty();
        Double other$frequencyPenalty = other.getFrequencyPenalty();
        if (this$frequencyPenalty == null ? other$frequencyPenalty != null : !((Object)this$frequencyPenalty).equals(other$frequencyPenalty)) {
            return false;
        }
        Integer this$maxCompletionTokens = this.getMaxCompletionTokens();
        Integer other$maxCompletionTokens = other.getMaxCompletionTokens();
        if (this$maxCompletionTokens == null ? other$maxCompletionTokens != null : !((Object)this$maxCompletionTokens).equals(other$maxCompletionTokens)) {
            return false;
        }
        Integer this$maxTokens = this.getMaxTokens();
        Integer other$maxTokens = other.getMaxTokens();
        if (this$maxTokens == null ? other$maxTokens != null : !((Object)this$maxTokens).equals(other$maxTokens)) {
            return false;
        }
        Integer this$n = this.getN();
        Integer other$n = other.getN();
        if (this$n == null ? other$n != null : !((Object)this$n).equals(other$n)) {
            return false;
        }
        Boolean this$parallelToolCalls = this.getParallelToolCalls();
        Boolean other$parallelToolCalls = other.getParallelToolCalls();
        if (this$parallelToolCalls == null ? other$parallelToolCalls != null : !((Object)this$parallelToolCalls).equals(other$parallelToolCalls)) {
            return false;
        }
        Double this$presencePenalty = this.getPresencePenalty();
        Double other$presencePenalty = other.getPresencePenalty();
        if (this$presencePenalty == null ? other$presencePenalty != null : !((Object)this$presencePenalty).equals(other$presencePenalty)) {
            return false;
        }
        Integer this$seed = this.getSeed();
        Integer other$seed = other.getSeed();
        if (this$seed == null ? other$seed != null : !((Object)this$seed).equals(other$seed)) {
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
        String this$model = this.getModel();
        String other$model = other.getModel();
        if (this$model == null ? other$model != null : !this$model.equals(other$model)) {
            return false;
        }
        String this$apiKey = this.getApiKey();
        String other$apiKey = other.getApiKey();
        if (this$apiKey == null ? other$apiKey != null : !this$apiKey.equals(other$apiKey)) {
            return false;
        }
        Map<String, Integer> this$logitBias = this.getLogitBias();
        Map<String, Integer> other$logitBias = other.getLogitBias();
        if (this$logitBias == null ? other$logitBias != null : !((Object)this$logitBias).equals(other$logitBias)) {
            return false;
        }
        Map<String, String> this$metadata = this.getMetadata();
        Map<String, String> other$metadata = other.getMetadata();
        if (this$metadata == null ? other$metadata != null : !((Object)this$metadata).equals(other$metadata)) {
            return false;
        }
        List<String> this$modalities = this.getModalities();
        List<String> other$modalities = other.getModalities();
        if (this$modalities == null ? other$modalities != null : !((Object)this$modalities).equals(other$modalities)) {
            return false;
        }
        String this$previousResponseId = this.getPreviousResponseId();
        String other$previousResponseId = other.getPreviousResponseId();
        if (this$previousResponseId == null ? other$previousResponseId != null : !this$previousResponseId.equals(other$previousResponseId)) {
            return false;
        }
        String this$baseUrl = this.getBaseUrl();
        String other$baseUrl = other.getBaseUrl();
        if (this$baseUrl == null ? other$baseUrl != null : !this$baseUrl.equals(other$baseUrl)) {
            return false;
        }
        String this$protocol = this.getProtocol();
        String other$protocol = other.getProtocol();
        if (this$protocol == null ? other$protocol != null : !this$protocol.equals(other$protocol)) {
            return false;
        }
        String this$provider = this.getProvider();
        String other$provider = other.getProvider();
        return !(this$provider == null ? other$provider != null : !this$provider.equals(other$provider));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof ModelParameter;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Double $frequencyPenalty = this.getFrequencyPenalty();
        result = result * 59 + ($frequencyPenalty == null ? 43 : ((Object)$frequencyPenalty).hashCode());
        Integer $maxCompletionTokens = this.getMaxCompletionTokens();
        result = result * 59 + ($maxCompletionTokens == null ? 43 : ((Object)$maxCompletionTokens).hashCode());
        Integer $maxTokens = this.getMaxTokens();
        result = result * 59 + ($maxTokens == null ? 43 : ((Object)$maxTokens).hashCode());
        Integer $n = this.getN();
        result = result * 59 + ($n == null ? 43 : ((Object)$n).hashCode());
        Boolean $parallelToolCalls = this.getParallelToolCalls();
        result = result * 59 + ($parallelToolCalls == null ? 43 : ((Object)$parallelToolCalls).hashCode());
        Double $presencePenalty = this.getPresencePenalty();
        result = result * 59 + ($presencePenalty == null ? 43 : ((Object)$presencePenalty).hashCode());
        Integer $seed = this.getSeed();
        result = result * 59 + ($seed == null ? 43 : ((Object)$seed).hashCode());
        Double $temperature = this.getTemperature();
        result = result * 59 + ($temperature == null ? 43 : ((Object)$temperature).hashCode());
        Double $topP = this.getTopP();
        result = result * 59 + ($topP == null ? 43 : ((Object)$topP).hashCode());
        Integer $topK = this.getTopK();
        result = result * 59 + ($topK == null ? 43 : ((Object)$topK).hashCode());
        String $model = this.getModel();
        result = result * 59 + ($model == null ? 43 : $model.hashCode());
        String $apiKey = this.getApiKey();
        result = result * 59 + ($apiKey == null ? 43 : $apiKey.hashCode());
        Map<String, Integer> $logitBias = this.getLogitBias();
        result = result * 59 + ($logitBias == null ? 43 : ((Object)$logitBias).hashCode());
        Map<String, String> $metadata = this.getMetadata();
        result = result * 59 + ($metadata == null ? 43 : ((Object)$metadata).hashCode());
        List<String> $modalities = this.getModalities();
        result = result * 59 + ($modalities == null ? 43 : ((Object)$modalities).hashCode());
        String $previousResponseId = this.getPreviousResponseId();
        result = result * 59 + ($previousResponseId == null ? 43 : $previousResponseId.hashCode());
        String $baseUrl = this.getBaseUrl();
        result = result * 59 + ($baseUrl == null ? 43 : $baseUrl.hashCode());
        String $protocol = this.getProtocol();
        result = result * 59 + ($protocol == null ? 43 : $protocol.hashCode());
        String $provider = this.getProvider();
        result = result * 59 + ($provider == null ? 43 : $provider.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "ModelParameter(model=" + this.getModel() + ", frequencyPenalty=" + this.getFrequencyPenalty() + ", apiKey=" + this.getApiKey() + ", logitBias=" + String.valueOf(this.getLogitBias()) + ", maxCompletionTokens=" + this.getMaxCompletionTokens() + ", maxTokens=" + this.getMaxTokens() + ", metadata=" + String.valueOf(this.getMetadata()) + ", n=" + this.getN() + ", parallelToolCalls=" + this.getParallelToolCalls() + ", modalities=" + String.valueOf(this.getModalities()) + ", previousResponseId=" + this.getPreviousResponseId() + ", presencePenalty=" + this.getPresencePenalty() + ", seed=" + this.getSeed() + ", temperature=" + this.getTemperature() + ", topP=" + this.getTopP() + ", topK=" + this.getTopK() + ", baseUrl=" + this.getBaseUrl() + ", protocol=" + this.getProtocol() + ", provider=" + this.getProvider() + ")";
    }

    @Generated
    public ModelParameter() {
    }

    @Generated
    public ModelParameter(String model, Double frequencyPenalty, String apiKey, Map<String, Integer> logitBias, Integer maxCompletionTokens, Integer maxTokens, Map<String, String> metadata, Integer n, Boolean parallelToolCalls, List<String> modalities, String previousResponseId, Double presencePenalty, Integer seed, Double temperature, Double topP, Integer topK, String baseUrl, String protocol, String provider) {
        this.model = model;
        this.frequencyPenalty = frequencyPenalty;
        this.apiKey = apiKey;
        this.logitBias = logitBias;
        this.maxCompletionTokens = maxCompletionTokens;
        this.maxTokens = maxTokens;
        this.metadata = metadata;
        this.n = n;
        this.parallelToolCalls = parallelToolCalls;
        this.modalities = modalities;
        this.previousResponseId = previousResponseId;
        this.presencePenalty = presencePenalty;
        this.seed = seed;
        this.temperature = temperature;
        this.topP = topP;
        this.topK = topK;
        this.baseUrl = baseUrl;
        this.protocol = protocol;
        this.provider = provider;
    }

    @Generated
    public static class ModelParameterBuilder {
        @Generated
        private String model;
        @Generated
        private Double frequencyPenalty;
        @Generated
        private String apiKey;
        @Generated
        private Map<String, Integer> logitBias;
        @Generated
        private Integer maxCompletionTokens;
        @Generated
        private Integer maxTokens;
        @Generated
        private Map<String, String> metadata;
        @Generated
        private Integer n;
        @Generated
        private Boolean parallelToolCalls;
        @Generated
        private List<String> modalities;
        @Generated
        private String previousResponseId;
        @Generated
        private Double presencePenalty;
        @Generated
        private Integer seed;
        @Generated
        private Double temperature;
        @Generated
        private Double topP;
        @Generated
        private Integer topK;
        @Generated
        private String baseUrl;
        @Generated
        private String protocol;
        @Generated
        private String provider;

        @Generated
        ModelParameterBuilder() {
        }

        @Generated
        public ModelParameterBuilder model(String model) {
            this.model = model;
            return this;
        }

        @Generated
        public ModelParameterBuilder frequencyPenalty(Double frequencyPenalty) {
            this.frequencyPenalty = frequencyPenalty;
            return this;
        }

        @Generated
        public ModelParameterBuilder apiKey(String apiKey) {
            this.apiKey = apiKey;
            return this;
        }

        @Generated
        public ModelParameterBuilder logitBias(Map<String, Integer> logitBias) {
            this.logitBias = logitBias;
            return this;
        }

        @Generated
        public ModelParameterBuilder maxCompletionTokens(Integer maxCompletionTokens) {
            this.maxCompletionTokens = maxCompletionTokens;
            return this;
        }

        @Generated
        public ModelParameterBuilder maxTokens(Integer maxTokens) {
            this.maxTokens = maxTokens;
            return this;
        }

        @Generated
        public ModelParameterBuilder metadata(Map<String, String> metadata) {
            this.metadata = metadata;
            return this;
        }

        @Generated
        public ModelParameterBuilder n(Integer n) {
            this.n = n;
            return this;
        }

        @Generated
        public ModelParameterBuilder parallelToolCalls(Boolean parallelToolCalls) {
            this.parallelToolCalls = parallelToolCalls;
            return this;
        }

        @Generated
        public ModelParameterBuilder modalities(List<String> modalities) {
            this.modalities = modalities;
            return this;
        }

        @Generated
        public ModelParameterBuilder previousResponseId(String previousResponseId) {
            this.previousResponseId = previousResponseId;
            return this;
        }

        @Generated
        public ModelParameterBuilder presencePenalty(Double presencePenalty) {
            this.presencePenalty = presencePenalty;
            return this;
        }

        @Generated
        public ModelParameterBuilder seed(Integer seed) {
            this.seed = seed;
            return this;
        }

        @Generated
        public ModelParameterBuilder temperature(Double temperature) {
            this.temperature = temperature;
            return this;
        }

        @Generated
        public ModelParameterBuilder topP(Double topP) {
            this.topP = topP;
            return this;
        }

        @Generated
        public ModelParameterBuilder topK(Integer topK) {
            this.topK = topK;
            return this;
        }

        @Generated
        public ModelParameterBuilder baseUrl(String baseUrl) {
            this.baseUrl = baseUrl;
            return this;
        }

        @Generated
        public ModelParameterBuilder protocol(String protocol) {
            this.protocol = protocol;
            return this;
        }

        @Generated
        public ModelParameterBuilder provider(String provider) {
            this.provider = provider;
            return this;
        }

        @Generated
        public ModelParameter build() {
            return new ModelParameter(this.model, this.frequencyPenalty, this.apiKey, this.logitBias, this.maxCompletionTokens, this.maxTokens, this.metadata, this.n, this.parallelToolCalls, this.modalities, this.previousResponseId, this.presencePenalty, this.seed, this.temperature, this.topP, this.topK, this.baseUrl, this.protocol, this.provider);
        }

        @Generated
        public String toString() {
            return "ModelParameter.ModelParameterBuilder(model=" + this.model + ", frequencyPenalty=" + this.frequencyPenalty + ", apiKey=" + this.apiKey + ", logitBias=" + String.valueOf(this.logitBias) + ", maxCompletionTokens=" + this.maxCompletionTokens + ", maxTokens=" + this.maxTokens + ", metadata=" + String.valueOf(this.metadata) + ", n=" + this.n + ", parallelToolCalls=" + this.parallelToolCalls + ", modalities=" + String.valueOf(this.modalities) + ", previousResponseId=" + this.previousResponseId + ", presencePenalty=" + this.presencePenalty + ", seed=" + this.seed + ", temperature=" + this.temperature + ", topP=" + this.topP + ", topK=" + this.topK + ", baseUrl=" + this.baseUrl + ", protocol=" + this.protocol + ", provider=" + this.provider + ")";
        }
    }
}


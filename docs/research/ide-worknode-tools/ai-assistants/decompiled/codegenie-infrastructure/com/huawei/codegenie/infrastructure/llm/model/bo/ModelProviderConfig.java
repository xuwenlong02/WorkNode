/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.annotation.JSONField
 *  lombok.Generated
 */
package com.huawei.codegenie.infrastructure.llm.model.bo;

import com.alibaba.fastjson2.annotation.JSONField;
import com.huawei.codegenie.infrastructure.enums.ModelProtocol;
import java.util.List;
import lombok.Generated;

public class ModelProviderConfig {
    private String version;
    private List<ModelProvider> providers;
    @JSONField(name="available_providers")
    private List<String> availableProviders;

    @Generated
    public static ModelProviderConfigBuilder builder() {
        return new ModelProviderConfigBuilder();
    }

    @Generated
    public String getVersion() {
        return this.version;
    }

    @Generated
    public List<ModelProvider> getProviders() {
        return this.providers;
    }

    @Generated
    public List<String> getAvailableProviders() {
        return this.availableProviders;
    }

    @Generated
    public void setVersion(String version) {
        this.version = version;
    }

    @Generated
    public void setProviders(List<ModelProvider> providers) {
        this.providers = providers;
    }

    @Generated
    public void setAvailableProviders(List<String> availableProviders) {
        this.availableProviders = availableProviders;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof ModelProviderConfig)) {
            return false;
        }
        ModelProviderConfig other = (ModelProviderConfig)o;
        if (!other.canEqual(this)) {
            return false;
        }
        String this$version = this.getVersion();
        String other$version = other.getVersion();
        if (this$version == null ? other$version != null : !this$version.equals(other$version)) {
            return false;
        }
        List<ModelProvider> this$providers = this.getProviders();
        List<ModelProvider> other$providers = other.getProviders();
        if (this$providers == null ? other$providers != null : !((Object)this$providers).equals(other$providers)) {
            return false;
        }
        List<String> this$availableProviders = this.getAvailableProviders();
        List<String> other$availableProviders = other.getAvailableProviders();
        return !(this$availableProviders == null ? other$availableProviders != null : !((Object)this$availableProviders).equals(other$availableProviders));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof ModelProviderConfig;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        String $version = this.getVersion();
        result = result * 59 + ($version == null ? 43 : $version.hashCode());
        List<ModelProvider> $providers = this.getProviders();
        result = result * 59 + ($providers == null ? 43 : ((Object)$providers).hashCode());
        List<String> $availableProviders = this.getAvailableProviders();
        result = result * 59 + ($availableProviders == null ? 43 : ((Object)$availableProviders).hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "ModelProviderConfig(version=" + this.getVersion() + ", providers=" + String.valueOf(this.getProviders()) + ", availableProviders=" + String.valueOf(this.getAvailableProviders()) + ")";
    }

    @Generated
    public ModelProviderConfig() {
    }

    @Generated
    public ModelProviderConfig(String version, List<ModelProvider> providers, List<String> availableProviders) {
        this.version = version;
        this.providers = providers;
        this.availableProviders = availableProviders;
    }

    @Generated
    public static class ModelProviderConfigBuilder {
        @Generated
        private String version;
        @Generated
        private List<ModelProvider> providers;
        @Generated
        private List<String> availableProviders;

        @Generated
        ModelProviderConfigBuilder() {
        }

        @Generated
        public ModelProviderConfigBuilder version(String version) {
            this.version = version;
            return this;
        }

        @Generated
        public ModelProviderConfigBuilder providers(List<ModelProvider> providers) {
            this.providers = providers;
            return this;
        }

        @Generated
        public ModelProviderConfigBuilder availableProviders(List<String> availableProviders) {
            this.availableProviders = availableProviders;
            return this;
        }

        @Generated
        public ModelProviderConfig build() {
            return new ModelProviderConfig(this.version, this.providers, this.availableProviders);
        }

        @Generated
        public String toString() {
            return "ModelProviderConfig.ModelProviderConfigBuilder(version=" + this.version + ", providers=" + String.valueOf(this.providers) + ", availableProviders=" + String.valueOf(this.availableProviders) + ")";
        }
    }

    public static class ModelConfig {
        private String id;
        @JSONField(name="remote_name")
        private String remoteName;
        @JSONField(name="thinking_mode")
        private String thinkingMode;
        @JSONField(name="support_multimodal")
        private boolean supportMultimodal;
        @JSONField(name="support_tool_call")
        private boolean supportToolCall;
        @JSONField(name="message_window")
        private Integer messageWindow;

        @Generated
        ModelConfig(String id, String remoteName, String thinkingMode, boolean supportMultimodal, boolean supportToolCall, Integer messageWindow) {
            this.id = id;
            this.remoteName = remoteName;
            this.thinkingMode = thinkingMode;
            this.supportMultimodal = supportMultimodal;
            this.supportToolCall = supportToolCall;
            this.messageWindow = messageWindow;
        }

        @Generated
        public static ModelConfigBuilder builder() {
            return new ModelConfigBuilder();
        }

        @Generated
        public String getId() {
            return this.id;
        }

        @Generated
        public String getRemoteName() {
            return this.remoteName;
        }

        @Generated
        public String getThinkingMode() {
            return this.thinkingMode;
        }

        @Generated
        public boolean isSupportMultimodal() {
            return this.supportMultimodal;
        }

        @Generated
        public boolean isSupportToolCall() {
            return this.supportToolCall;
        }

        @Generated
        public Integer getMessageWindow() {
            return this.messageWindow;
        }

        @Generated
        public void setId(String id) {
            this.id = id;
        }

        @Generated
        public void setRemoteName(String remoteName) {
            this.remoteName = remoteName;
        }

        @Generated
        public void setThinkingMode(String thinkingMode) {
            this.thinkingMode = thinkingMode;
        }

        @Generated
        public void setSupportMultimodal(boolean supportMultimodal) {
            this.supportMultimodal = supportMultimodal;
        }

        @Generated
        public void setSupportToolCall(boolean supportToolCall) {
            this.supportToolCall = supportToolCall;
        }

        @Generated
        public void setMessageWindow(Integer messageWindow) {
            this.messageWindow = messageWindow;
        }

        @Generated
        public boolean equals(Object o) {
            if (o == this) {
                return true;
            }
            if (!(o instanceof ModelConfig)) {
                return false;
            }
            ModelConfig other = (ModelConfig)o;
            if (!other.canEqual(this)) {
                return false;
            }
            if (this.isSupportMultimodal() != other.isSupportMultimodal()) {
                return false;
            }
            if (this.isSupportToolCall() != other.isSupportToolCall()) {
                return false;
            }
            Integer this$messageWindow = this.getMessageWindow();
            Integer other$messageWindow = other.getMessageWindow();
            if (this$messageWindow == null ? other$messageWindow != null : !((Object)this$messageWindow).equals(other$messageWindow)) {
                return false;
            }
            String this$id = this.getId();
            String other$id = other.getId();
            if (this$id == null ? other$id != null : !this$id.equals(other$id)) {
                return false;
            }
            String this$remoteName = this.getRemoteName();
            String other$remoteName = other.getRemoteName();
            if (this$remoteName == null ? other$remoteName != null : !this$remoteName.equals(other$remoteName)) {
                return false;
            }
            String this$thinkingMode = this.getThinkingMode();
            String other$thinkingMode = other.getThinkingMode();
            return !(this$thinkingMode == null ? other$thinkingMode != null : !this$thinkingMode.equals(other$thinkingMode));
        }

        @Generated
        protected boolean canEqual(Object other) {
            return other instanceof ModelConfig;
        }

        @Generated
        public int hashCode() {
            int PRIME = 59;
            int result = 1;
            result = result * 59 + (this.isSupportMultimodal() ? 79 : 97);
            result = result * 59 + (this.isSupportToolCall() ? 79 : 97);
            Integer $messageWindow = this.getMessageWindow();
            result = result * 59 + ($messageWindow == null ? 43 : ((Object)$messageWindow).hashCode());
            String $id = this.getId();
            result = result * 59 + ($id == null ? 43 : $id.hashCode());
            String $remoteName = this.getRemoteName();
            result = result * 59 + ($remoteName == null ? 43 : $remoteName.hashCode());
            String $thinkingMode = this.getThinkingMode();
            result = result * 59 + ($thinkingMode == null ? 43 : $thinkingMode.hashCode());
            return result;
        }

        @Generated
        public String toString() {
            return "ModelProviderConfig.ModelConfig(id=" + this.getId() + ", remoteName=" + this.getRemoteName() + ", thinkingMode=" + this.getThinkingMode() + ", supportMultimodal=" + this.isSupportMultimodal() + ", supportToolCall=" + this.isSupportToolCall() + ", messageWindow=" + this.getMessageWindow() + ")";
        }

        @Generated
        public static class ModelConfigBuilder {
            @Generated
            private String id;
            @Generated
            private String remoteName;
            @Generated
            private String thinkingMode;
            @Generated
            private boolean supportMultimodal;
            @Generated
            private boolean supportToolCall;
            @Generated
            private Integer messageWindow;

            @Generated
            ModelConfigBuilder() {
            }

            @Generated
            public ModelConfigBuilder id(String id) {
                this.id = id;
                return this;
            }

            @Generated
            public ModelConfigBuilder remoteName(String remoteName) {
                this.remoteName = remoteName;
                return this;
            }

            @Generated
            public ModelConfigBuilder thinkingMode(String thinkingMode) {
                this.thinkingMode = thinkingMode;
                return this;
            }

            @Generated
            public ModelConfigBuilder supportMultimodal(boolean supportMultimodal) {
                this.supportMultimodal = supportMultimodal;
                return this;
            }

            @Generated
            public ModelConfigBuilder supportToolCall(boolean supportToolCall) {
                this.supportToolCall = supportToolCall;
                return this;
            }

            @Generated
            public ModelConfigBuilder messageWindow(Integer messageWindow) {
                this.messageWindow = messageWindow;
                return this;
            }

            @Generated
            public ModelConfig build() {
                return new ModelConfig(this.id, this.remoteName, this.thinkingMode, this.supportMultimodal, this.supportToolCall, this.messageWindow);
            }

            @Generated
            public String toString() {
                return "ModelProviderConfig.ModelConfig.ModelConfigBuilder(id=" + this.id + ", remoteName=" + this.remoteName + ", thinkingMode=" + this.thinkingMode + ", supportMultimodal=" + this.supportMultimodal + ", supportToolCall=" + this.supportToolCall + ", messageWindow=" + this.messageWindow + ")";
            }
        }
    }

    public static class ModelProvider {
        @JSONField(name="zh_name")
        private String zhName;
        @JSONField(name="en_name")
        private String enName;
        private String provider;
        private ModelProtocol protocol;
        @JSONField(name="base_url")
        private String baseUrl;
        private List<ModelConfig> models;

        @Generated
        ModelProvider(String zhName, String enName, String provider, ModelProtocol protocol, String baseUrl, List<ModelConfig> models) {
            this.zhName = zhName;
            this.enName = enName;
            this.provider = provider;
            this.protocol = protocol;
            this.baseUrl = baseUrl;
            this.models = models;
        }

        @Generated
        public static ModelProviderBuilder builder() {
            return new ModelProviderBuilder();
        }

        @Generated
        public String getZhName() {
            return this.zhName;
        }

        @Generated
        public String getEnName() {
            return this.enName;
        }

        @Generated
        public String getProvider() {
            return this.provider;
        }

        @Generated
        public ModelProtocol getProtocol() {
            return this.protocol;
        }

        @Generated
        public String getBaseUrl() {
            return this.baseUrl;
        }

        @Generated
        public List<ModelConfig> getModels() {
            return this.models;
        }

        @Generated
        public void setZhName(String zhName) {
            this.zhName = zhName;
        }

        @Generated
        public void setEnName(String enName) {
            this.enName = enName;
        }

        @Generated
        public void setProvider(String provider) {
            this.provider = provider;
        }

        @Generated
        public void setProtocol(ModelProtocol protocol) {
            this.protocol = protocol;
        }

        @Generated
        public void setBaseUrl(String baseUrl) {
            this.baseUrl = baseUrl;
        }

        @Generated
        public void setModels(List<ModelConfig> models) {
            this.models = models;
        }

        @Generated
        public boolean equals(Object o) {
            if (o == this) {
                return true;
            }
            if (!(o instanceof ModelProvider)) {
                return false;
            }
            ModelProvider other = (ModelProvider)o;
            if (!other.canEqual(this)) {
                return false;
            }
            String this$zhName = this.getZhName();
            String other$zhName = other.getZhName();
            if (this$zhName == null ? other$zhName != null : !this$zhName.equals(other$zhName)) {
                return false;
            }
            String this$enName = this.getEnName();
            String other$enName = other.getEnName();
            if (this$enName == null ? other$enName != null : !this$enName.equals(other$enName)) {
                return false;
            }
            String this$provider = this.getProvider();
            String other$provider = other.getProvider();
            if (this$provider == null ? other$provider != null : !this$provider.equals(other$provider)) {
                return false;
            }
            ModelProtocol this$protocol = this.getProtocol();
            ModelProtocol other$protocol = other.getProtocol();
            if (this$protocol == null ? other$protocol != null : !((Object)((Object)this$protocol)).equals((Object)other$protocol)) {
                return false;
            }
            String this$baseUrl = this.getBaseUrl();
            String other$baseUrl = other.getBaseUrl();
            if (this$baseUrl == null ? other$baseUrl != null : !this$baseUrl.equals(other$baseUrl)) {
                return false;
            }
            List<ModelConfig> this$models = this.getModels();
            List<ModelConfig> other$models = other.getModels();
            return !(this$models == null ? other$models != null : !((Object)this$models).equals(other$models));
        }

        @Generated
        protected boolean canEqual(Object other) {
            return other instanceof ModelProvider;
        }

        @Generated
        public int hashCode() {
            int PRIME = 59;
            int result = 1;
            String $zhName = this.getZhName();
            result = result * 59 + ($zhName == null ? 43 : $zhName.hashCode());
            String $enName = this.getEnName();
            result = result * 59 + ($enName == null ? 43 : $enName.hashCode());
            String $provider = this.getProvider();
            result = result * 59 + ($provider == null ? 43 : $provider.hashCode());
            ModelProtocol $protocol = this.getProtocol();
            result = result * 59 + ($protocol == null ? 43 : ((Object)((Object)$protocol)).hashCode());
            String $baseUrl = this.getBaseUrl();
            result = result * 59 + ($baseUrl == null ? 43 : $baseUrl.hashCode());
            List<ModelConfig> $models = this.getModels();
            result = result * 59 + ($models == null ? 43 : ((Object)$models).hashCode());
            return result;
        }

        @Generated
        public String toString() {
            return "ModelProviderConfig.ModelProvider(zhName=" + this.getZhName() + ", enName=" + this.getEnName() + ", provider=" + this.getProvider() + ", protocol=" + String.valueOf((Object)this.getProtocol()) + ", baseUrl=" + this.getBaseUrl() + ", models=" + String.valueOf(this.getModels()) + ")";
        }

        @Generated
        public static class ModelProviderBuilder {
            @Generated
            private String zhName;
            @Generated
            private String enName;
            @Generated
            private String provider;
            @Generated
            private ModelProtocol protocol;
            @Generated
            private String baseUrl;
            @Generated
            private List<ModelConfig> models;

            @Generated
            ModelProviderBuilder() {
            }

            @Generated
            public ModelProviderBuilder zhName(String zhName) {
                this.zhName = zhName;
                return this;
            }

            @Generated
            public ModelProviderBuilder enName(String enName) {
                this.enName = enName;
                return this;
            }

            @Generated
            public ModelProviderBuilder provider(String provider) {
                this.provider = provider;
                return this;
            }

            @Generated
            public ModelProviderBuilder protocol(ModelProtocol protocol) {
                this.protocol = protocol;
                return this;
            }

            @Generated
            public ModelProviderBuilder baseUrl(String baseUrl) {
                this.baseUrl = baseUrl;
                return this;
            }

            @Generated
            public ModelProviderBuilder models(List<ModelConfig> models) {
                this.models = models;
                return this;
            }

            @Generated
            public ModelProvider build() {
                return new ModelProvider(this.zhName, this.enName, this.provider, this.protocol, this.baseUrl, this.models);
            }

            @Generated
            public String toString() {
                return "ModelProviderConfig.ModelProvider.ModelProviderBuilder(zhName=" + this.zhName + ", enName=" + this.enName + ", provider=" + this.provider + ", protocol=" + String.valueOf((Object)this.protocol) + ", baseUrl=" + this.baseUrl + ", models=" + String.valueOf(this.models) + ")";
            }
        }
    }
}


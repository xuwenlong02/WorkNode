/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.util.xmlb.annotations.Tag
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.codegenie.continuation.model;

import com.intellij.util.xmlb.annotations.Tag;
import java.util.Objects;
import java.util.Set;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;

@Tag(value="config")
public class ContinuationConfig {
    public static final String DEFAULT_MODEL_ID = "8c465911-f64e-4e73-b5d8-724d1a7a2814";
    private Boolean enableTriggerShortcutTips = false;
    private Boolean enable = false;
    private Boolean enableShortcutTips = false;
    private Boolean enableAutoContinuation = false;
    private Frequency frequency = Frequency.LOW;
    private Boolean enableContinuationAndCompletion = false;
    private String modelId = "8c465911-f64e-4e73-b5d8-724d1a7a2814";
    private PromptFormat promptFormat = null;
    private Boolean enableInlineChatTips = true;

    public boolean isDefaultModel() {
        return Objects.equals(this.modelId, DEFAULT_MODEL_ID);
    }

    @Generated
    public ContinuationConfig() {
    }

    @Generated
    public Boolean getEnableTriggerShortcutTips() {
        return this.enableTriggerShortcutTips;
    }

    @Generated
    public Boolean getEnable() {
        return this.enable;
    }

    @Generated
    public Boolean getEnableShortcutTips() {
        return this.enableShortcutTips;
    }

    @Generated
    public Boolean getEnableAutoContinuation() {
        return this.enableAutoContinuation;
    }

    @Generated
    public Frequency getFrequency() {
        return this.frequency;
    }

    @Generated
    public Boolean getEnableContinuationAndCompletion() {
        return this.enableContinuationAndCompletion;
    }

    @Generated
    public String getModelId() {
        return this.modelId;
    }

    @Generated
    public PromptFormat getPromptFormat() {
        return this.promptFormat;
    }

    @Generated
    public Boolean getEnableInlineChatTips() {
        return this.enableInlineChatTips;
    }

    @Generated
    public void setEnableTriggerShortcutTips(Boolean enableTriggerShortcutTips) {
        this.enableTriggerShortcutTips = enableTriggerShortcutTips;
    }

    @Generated
    public void setEnable(Boolean enable) {
        this.enable = enable;
    }

    @Generated
    public void setEnableShortcutTips(Boolean enableShortcutTips) {
        this.enableShortcutTips = enableShortcutTips;
    }

    @Generated
    public void setEnableAutoContinuation(Boolean enableAutoContinuation) {
        this.enableAutoContinuation = enableAutoContinuation;
    }

    @Generated
    public void setFrequency(Frequency frequency) {
        this.frequency = frequency;
    }

    @Generated
    public void setEnableContinuationAndCompletion(Boolean enableContinuationAndCompletion) {
        this.enableContinuationAndCompletion = enableContinuationAndCompletion;
    }

    @Generated
    public void setModelId(String modelId) {
        this.modelId = modelId;
    }

    @Generated
    public void setPromptFormat(PromptFormat promptFormat) {
        this.promptFormat = promptFormat;
    }

    @Generated
    public void setEnableInlineChatTips(Boolean enableInlineChatTips) {
        this.enableInlineChatTips = enableInlineChatTips;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof ContinuationConfig)) {
            return false;
        }
        ContinuationConfig other = (ContinuationConfig)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Boolean this$enableTriggerShortcutTips = this.getEnableTriggerShortcutTips();
        Boolean other$enableTriggerShortcutTips = other.getEnableTriggerShortcutTips();
        if (this$enableTriggerShortcutTips == null ? other$enableTriggerShortcutTips != null : !((Object)this$enableTriggerShortcutTips).equals(other$enableTriggerShortcutTips)) {
            return false;
        }
        Boolean this$enable = this.getEnable();
        Boolean other$enable = other.getEnable();
        if (this$enable == null ? other$enable != null : !((Object)this$enable).equals(other$enable)) {
            return false;
        }
        Boolean this$enableShortcutTips = this.getEnableShortcutTips();
        Boolean other$enableShortcutTips = other.getEnableShortcutTips();
        if (this$enableShortcutTips == null ? other$enableShortcutTips != null : !((Object)this$enableShortcutTips).equals(other$enableShortcutTips)) {
            return false;
        }
        Boolean this$enableAutoContinuation = this.getEnableAutoContinuation();
        Boolean other$enableAutoContinuation = other.getEnableAutoContinuation();
        if (this$enableAutoContinuation == null ? other$enableAutoContinuation != null : !((Object)this$enableAutoContinuation).equals(other$enableAutoContinuation)) {
            return false;
        }
        Boolean this$enableContinuationAndCompletion = this.getEnableContinuationAndCompletion();
        Boolean other$enableContinuationAndCompletion = other.getEnableContinuationAndCompletion();
        if (this$enableContinuationAndCompletion == null ? other$enableContinuationAndCompletion != null : !((Object)this$enableContinuationAndCompletion).equals(other$enableContinuationAndCompletion)) {
            return false;
        }
        Boolean this$enableInlineChatTips = this.getEnableInlineChatTips();
        Boolean other$enableInlineChatTips = other.getEnableInlineChatTips();
        if (this$enableInlineChatTips == null ? other$enableInlineChatTips != null : !((Object)this$enableInlineChatTips).equals(other$enableInlineChatTips)) {
            return false;
        }
        Frequency this$frequency = this.getFrequency();
        Frequency other$frequency = other.getFrequency();
        if (this$frequency == null ? other$frequency != null : !((Object)((Object)this$frequency)).equals((Object)other$frequency)) {
            return false;
        }
        String this$modelId = this.getModelId();
        String other$modelId = other.getModelId();
        if (this$modelId == null ? other$modelId != null : !this$modelId.equals(other$modelId)) {
            return false;
        }
        PromptFormat this$promptFormat = this.getPromptFormat();
        PromptFormat other$promptFormat = other.getPromptFormat();
        return !(this$promptFormat == null ? other$promptFormat != null : !((Object)((Object)this$promptFormat)).equals((Object)other$promptFormat));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof ContinuationConfig;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Boolean $enableTriggerShortcutTips = this.getEnableTriggerShortcutTips();
        result = result * 59 + ($enableTriggerShortcutTips == null ? 43 : ((Object)$enableTriggerShortcutTips).hashCode());
        Boolean $enable = this.getEnable();
        result = result * 59 + ($enable == null ? 43 : ((Object)$enable).hashCode());
        Boolean $enableShortcutTips = this.getEnableShortcutTips();
        result = result * 59 + ($enableShortcutTips == null ? 43 : ((Object)$enableShortcutTips).hashCode());
        Boolean $enableAutoContinuation = this.getEnableAutoContinuation();
        result = result * 59 + ($enableAutoContinuation == null ? 43 : ((Object)$enableAutoContinuation).hashCode());
        Boolean $enableContinuationAndCompletion = this.getEnableContinuationAndCompletion();
        result = result * 59 + ($enableContinuationAndCompletion == null ? 43 : ((Object)$enableContinuationAndCompletion).hashCode());
        Boolean $enableInlineChatTips = this.getEnableInlineChatTips();
        result = result * 59 + ($enableInlineChatTips == null ? 43 : ((Object)$enableInlineChatTips).hashCode());
        Frequency $frequency = this.getFrequency();
        result = result * 59 + ($frequency == null ? 43 : ((Object)((Object)$frequency)).hashCode());
        String $modelId = this.getModelId();
        result = result * 59 + ($modelId == null ? 43 : $modelId.hashCode());
        PromptFormat $promptFormat = this.getPromptFormat();
        result = result * 59 + ($promptFormat == null ? 43 : ((Object)((Object)$promptFormat)).hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "ContinuationConfig(enableTriggerShortcutTips=" + this.getEnableTriggerShortcutTips() + ", enable=" + this.getEnable() + ", enableShortcutTips=" + this.getEnableShortcutTips() + ", enableAutoContinuation=" + this.getEnableAutoContinuation() + ", frequency=" + String.valueOf((Object)this.getFrequency()) + ", enableContinuationAndCompletion=" + this.getEnableContinuationAndCompletion() + ", modelId=" + this.getModelId() + ", promptFormat=" + String.valueOf((Object)this.getPromptFormat()) + ", enableInlineChatTips=" + this.getEnableInlineChatTips() + ")";
    }

    public static enum Frequency {
        HIGH("code.continuation.frequency.high", 3000),
        LOW("code.continuation.frequency.low", 10000);

        private final String nameCode;
        private final int interval;

        private Frequency(String nameCode, int interval) {
            this.nameCode = nameCode;
            this.interval = interval;
        }

        @Generated
        public String getNameCode() {
            return this.nameCode;
        }

        @Generated
        public int getInterval() {
            return this.interval;
        }
    }

    public static enum PromptFormat {
        QWEN("<|fim_prefix|>{code_pre}<|fim_suffix|>{code_suf}<|fim_middle|>", Set.of("qwen"), Set.of("<|endoftext|>")),
        STAR_CODE("<fim_prefix>{code_pre}<fim_suffix>{code_suf}<fim_middle>", Set.of("starcoder"), Set.of("<|endoftext|>")),
        DEEPSEEK("<\uff5cfim\u2581begin\uff5c>{code_pre}<\uff5cfim\u2581hole\uff5c>{code_suf}<\uff5cfim\u2581end\uff5c>", Set.of("deepseek"), Set.of("<|eos_token|>")),
        SEED_CODER("<[fim-suffix]>{code_suf}<[fim-prefix]>{code_pre}<[fim-middle]>", Set.of("seed"), Set.of()),
        PRE_SUF_MID("<PRE> {code_pre} <SUF>{code_suf} <MID>", Set.of("codellama"), Set.of("<EOT>"));

        private final String display;
        private final Set<String> modelNames;
        private final Set<String> stopTokens;

        private PromptFormat(String display, Set<String> modelNames, Set<String> stopTokens) {
            this.display = display;
            this.modelNames = modelNames;
            this.stopTokens = stopTokens;
        }

        public String toPrompt(String prefix, String suffix) {
            return switch (this.ordinal()) {
                default -> throw new MatchException(null, null);
                case 3 -> String.format("<[fim-suffix]>%s<[fim-prefix]>%s<[fim-middle]>", suffix, prefix);
                case 0 -> String.format("<|fim_prefix|>%s<|fim_suffix|>%s<|fim_middle|>", prefix, suffix);
                case 2 -> String.format("<\uff5cfim\u2581begin\uff5c>%s<\uff5cfim\u2581hole\uff5c>%s<\uff5cfim\u2581end\uff5c>", prefix, suffix);
                case 4 -> String.format("<PRE> %s <SUF>%s <MID>", prefix, suffix);
                case 1 -> String.format("<fim_prefix>%s<fim_suffix>%s<fim_middle>", prefix, suffix);
            };
        }

        public String splitByStopToken(String returnCode) {
            for (String stopToken : this.getStopTokens()) {
                if (!returnCode.contains(stopToken)) continue;
                return returnCode.substring(0, returnCode.indexOf(stopToken));
            }
            return returnCode;
        }

        public String getExample() {
            return this.toPrompt("fib(a: number): number {  ", "  return fib(a - 1) + fib(a - 2)}");
        }

        public static PromptFormat findByModelName(String modelName) {
            for (PromptFormat value : PromptFormat.values()) {
                for (String name : value.modelNames) {
                    if (!StringUtils.containsIgnoreCase((CharSequence)modelName, (CharSequence)name)) continue;
                    return value;
                }
            }
            return null;
        }

        @Generated
        public String getDisplay() {
            return this.display;
        }

        @Generated
        public Set<String> getModelNames() {
            return this.modelNames;
        }

        @Generated
        public Set<String> getStopTokens() {
            return this.stopTokens;
        }
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.collections.SetsKt
 *  kotlin.jvm.internal.SourceDebugExtension
 */
package com.android.studio.ml.backends.local;

import com.android.studio.ml.backends.local.LocalModelFetcher;
import com.android.studio.ml.backends.local.ModelsApi;
import com.android.studio.ml.backends.local.lmstudio.LmStudioModel;
import com.android.studio.ml.backends.local.ollama.OllamaModelsImpl;
import com.android.studio.ml.backends.local.openai.OpenAIModel;
import com.android.studio.ml.modelproviders.data.ModelDetails;
import com.android.tools.idea.studiobot.MimeType;
import com.android.tools.idea.studiobot.ModelConfig;
import java.util.List;
import java.util.Set;
import kotlin.Metadata;
import kotlin.collections.SetsKt;
import kotlin.jvm.internal.SourceDebugExtension;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000 \n\u0000\n\u0002\u0010\b\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\u001a\u0014\u0010\u0002\u001a\u00020\u0003*\u00020\u00042\u0006\u0010\u0005\u001a\u00020\u0006H\u0002\u001a\u0014\u0010\u0007\u001a\u00020\u0004*\u00020\b2\u0006\u0010\t\u001a\u00020\u0001H\u0002\"\u000e\u0010\u0000\u001a\u00020\u0001X\u0086T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\n"}, d2={"DEFAULT_CONTEXT_LENGTH", "", "toModelConfig", "Lcom/android/tools/idea/studiobot/ModelConfig;", "Lcom/android/studio/ml/modelproviders/data/ModelDetails;", "groupName", "", "toModelDetails", "Lcom/android/studio/ml/backends/local/ModelsApi$ModelId;", "port", "aiplugin.backends.local"})
@SourceDebugExtension(value={"SMAP\nLocalChatModelProvider.kt\nKotlin\n*S Kotlin\n*F\n+ 1 LocalChatModelProvider.kt\ncom/android/studio/ml/backends/local/LocalChatModelProviderKt\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,214:1\n1#2:215\n*E\n"})
public final class LocalChatModelProviderKt {
    public static final int DEFAULT_CONTEXT_LENGTH = 4096;

    private static final ModelConfig toModelConfig(ModelDetails $this$toModelConfig, String groupName) {
        String string = $this$toModelConfig.getIdentifier();
        String string2 = $this$toModelConfig.getName();
        int n = $this$toModelConfig.getInputTokenLimit();
        int n2 = $this$toModelConfig.getOutputTokenLimit();
        List<String> list = $this$toModelConfig.getSupportedGenerationMethods();
        Object[] objectArray = new MimeType[]{MimeType.box-impl(MimeType.Companion.getJPEG-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getPNG-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getWEBP-i_3W7CY())};
        Set set = SetsKt.setOf((Object[])objectArray);
        return new ModelConfig(string, "Local", groupName, string2, null, set, n, n2, true, true, false, list, false, false, false, 29712, null);
    }

    private static final ModelDetails toModelDetails(ModelsApi.ModelId $this$toModelDetails, int port) {
        int n;
        ModelsApi.ModelId modelId = $this$toModelDetails;
        if (modelId instanceof OllamaModelsImpl.OllamaModelId) {
            n = ((OllamaModelsImpl.OllamaModelId)$this$toModelDetails).getContextLength();
        } else if (modelId instanceof LmStudioModel) {
            n = ((LmStudioModel)$this$toModelDetails).getContextLength();
        } else if (modelId instanceof OpenAIModel) {
            int it = ((OpenAIModel)$this$toModelDetails).getContextLength();
            boolean bl = false;
            n = it == 0 ? 4096 : it;
        } else {
            n = 4096;
        }
        int contextLength = n;
        return new ModelDetails($this$toModelDetails.getId(), LocalModelFetcher.Companion.combinePortWithModelId(port, $this$toModelDetails.getId()), true, null, contextLength, contextLength, null, null, 200, null);
    }

    public static final /* synthetic */ ModelConfig access$toModelConfig(ModelDetails $receiver, String groupName) {
        return LocalChatModelProviderKt.toModelConfig($receiver, groupName);
    }

    public static final /* synthetic */ ModelDetails access$toModelDetails(ModelsApi.ModelId $receiver, int port) {
        return LocalChatModelProviderKt.toModelDetails($receiver, port);
    }
}


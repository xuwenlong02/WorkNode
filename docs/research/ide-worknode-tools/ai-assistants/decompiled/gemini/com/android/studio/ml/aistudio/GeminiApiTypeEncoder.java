/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.google.common.reflect.TypeToken
 *  com.google.gson.annotations.SerializedName
 *  com.intellij.openapi.application.ActionsKt
 *  kotlin.Metadata
 *  kotlin.NoWhenBranchMatchedException
 *  kotlin.Pair
 *  kotlin.TuplesKt
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.MapsKt
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.ranges.RangesKt
 *  kotlin.text.Charsets
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.aistudio;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.aistudio.EmbeddingContent;
import com.android.studio.ml.aistudio.FunctionCall;
import com.android.studio.ml.aistudio.FunctionResponse;
import com.android.studio.ml.aistudio.GeminiApiTypesKt;
import com.android.studio.ml.aistudio.GeminiEmbeddingParams;
import com.android.studio.ml.aistudio.InlineData;
import com.android.studio.ml.aistudio.InlineDataInResponse;
import com.android.studio.ml.aistudio.Message;
import com.android.studio.ml.aistudio.Part;
import com.android.studio.ml.aistudio.SystemInstruction;
import com.android.studio.ml.prompting.PromptUtilsKt;
import com.android.studio.ml.prompting.PromptsKt;
import com.android.tools.idea.studiobot.EmbeddingRequest;
import com.android.tools.idea.studiobot.MimeType;
import com.android.tools.idea.studiobot.ModelConfig;
import com.android.tools.idea.studiobot.ThinkingLevel;
import com.android.tools.idea.studiobot.mimetype.MimeTypeUtilsKt;
import com.android.tools.idea.studiobot.prompts.Prompt;
import com.google.common.reflect.TypeToken;
import com.google.gson.annotations.SerializedName;
import com.google.studiobot.datamodel.data.Blob;
import com.google.studiobot.datamodel.models.ChatMessage;
import com.google.studiobot.datamodel.models.FunctionParameter;
import com.google.studiobot.datamodel.models.FunctionParameterType;
import com.google.studiobot.datamodel.models.GenerationConfig;
import com.google.studiobot.datamodel.models.InputSchema;
import com.google.studiobot.datamodel.models.ModelChatMessage;
import com.google.studiobot.datamodel.models.ModelRequest;
import com.google.studiobot.datamodel.models.ThinkingConfig;
import com.google.studiobot.datamodel.models.ToolCall;
import com.google.studiobot.datamodel.models.ToolFunction;
import com.google.studiobot.datamodel.models.ToolResponse;
import com.google.studiobot.datamodel.models.ToolResultChatMessage;
import com.google.studiobot.datamodel.models.UserChatMessage;
import com.intellij.openapi.application.ActionsKt;
import java.lang.reflect.Type;
import java.nio.charset.Charset;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Collection;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import kotlin.Metadata;
import kotlin.NoWhenBranchMatchedException;
import kotlin.Pair;
import kotlin.TuplesKt;
import kotlin.collections.CollectionsKt;
import kotlin.collections.MapsKt;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.ranges.RangesKt;
import kotlin.text.Charsets;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u00be\u0001\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010 \n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u000e\b\u00c7\u0002\u0018\u00002\u00020\u0001:\r@ABCDEFGHIJKLB\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0012\u0010\u0004\u001a\u0004\u0018\u00010\u00052\u0006\u0010\u0006\u001a\u00020\u0007H\u0002J\f\u0010\b\u001a\u00020\t*\u00020\u0005H\u0002J\u0018\u0010\n\u001a\b\u0012\u0004\u0012\u00020\u00050\u000b*\b\u0012\u0004\u0012\u00020\u00050\u000bH\u0002J \u0010\f\u001a\u0004\u0018\u00010\r2\u0006\u0010\u000e\u001a\u00020\u000f2\f\u0010\u0010\u001a\b\u0012\u0004\u0012\u00020\u000f0\u000bH\u0002J\f\u0010\u0011\u001a\u00020\t*\u00020\u0012H\u0002J\u0016\u0010\u0013\u001a\u0004\u0018\u00010\u0014*\u00020\u00152\u0006\u0010\u0016\u001a\u00020\u000fH\u0002J\u0018\u0010\u0017\u001a\u00020\u00142\u0006\u0010\u0018\u001a\u00020\u00192\u0006\u0010\u001a\u001a\u00020\tH\u0002J\u0010\u0010\u001b\u001a\u00020\u00142\u0006\u0010\u0018\u001a\u00020\u001cH\u0002J\f\u0010\u001d\u001a\u00020\u001e*\u00020\u001fH\u0002J\f\u0010\u001d\u001a\u00020\u001e*\u00020 H\u0002J\"\u0010!\u001a\u00020\u000f2\u0006\u0010\"\u001a\u00020#2\u0006\u0010$\u001a\u00020\u001f2\n\b\u0002\u0010%\u001a\u0004\u0018\u00010&J\u0016\u0010!\u001a\u00020\u000f2\u0006\u0010'\u001a\u00020(2\u0006\u0010)\u001a\u00020\u000fJ\f\u0010\u0013\u001a\u00020\u0014*\u00020*H\u0002J\u001c\u0010\u0013\u001a\u00020\u0014*\u00020+2\u0006\u0010)\u001a\u00020\u000f2\u0006\u0010\u001a\u001a\u00020\tH\u0002J\f\u0010\u0013\u001a\u00020\u0014*\u00020,H\u0002J\u0018\u0010-\u001a\u00020.2\u0006\u0010/\u001a\u0002002\u0006\u00101\u001a\u000202H\u0002J\u0016\u00103\u001a\u00020\u000f2\u0006\u0010/\u001a\u0002002\u0006\u00101\u001a\u000202J\u001c\u00104\u001a\u00020\u000f2\f\u00105\u001a\b\u0012\u0004\u0012\u0002000\u000b2\u0006\u00101\u001a\u000202J\f\u00106\u001a\u000207*\u000208H\u0002J\f\u00109\u001a\u00020:*\u00020;H\u0002J\f\u00109\u001a\u00020:*\u00020<H\u0002J\f\u00106\u001a\u000207*\u00020=H\u0002J\f\u00109\u001a\u00020:*\u00020>H\u0002J\f\u00109\u001a\u00020:*\u00020?H\u0002\u00a8\u0006M"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder;", "", "<init>", "()V", "chunkToPart", "Lcom/android/studio/ml/aistudio/Part;", "chunk", "Lcom/android/tools/idea/studiobot/prompts/Prompt$Chunk;", "isPureText", "", "joinTextParts", "", "toGeminiSystemInstruction", "Lcom/android/studio/ml/aistudio/SystemInstruction;", "systemInstruction", "", "rules", "isEmpty", "Lcom/android/tools/idea/studiobot/prompts/Prompt$TextChunk;", "toGeminiMessage", "Lcom/android/studio/ml/aistudio/Message;", "Lcom/android/tools/idea/studiobot/prompts/Prompt$Message;", "role", "makeGeminiFunctionCallMessage", "message", "Lcom/android/tools/idea/studiobot/prompts/Prompt$FunctionCallMessage;", "isGemini3", "makeGeminiFunctionResponseMessage", "Lcom/android/tools/idea/studiobot/prompts/Prompt$FunctionResponseMessage;", "toGeminiGenerationConfig", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiGenerationConfig;", "Lcom/android/tools/idea/studiobot/GenerationConfig;", "Lcom/google/studiobot/datamodel/models/GenerationConfig;", "toGeminiRequestJson", "prompt", "Lcom/android/tools/idea/studiobot/prompts/Prompt;", "config", "modelConfig", "Lcom/android/tools/idea/studiobot/ModelConfig;", "modelRequest", "Lcom/google/studiobot/datamodel/models/ModelRequest;", "modelId", "Lcom/google/studiobot/datamodel/models/UserChatMessage;", "Lcom/google/studiobot/datamodel/models/ModelChatMessage;", "Lcom/google/studiobot/datamodel/models/ToolResponse;", "toGeminiEmbeddingRequest", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiEmbeddingRequest;", "query", "Lcom/android/tools/idea/studiobot/EmbeddingRequest;", "params", "Lcom/android/studio/ml/aistudio/GeminiEmbeddingParams;", "toGeminiEmbeddingRequestJson", "toGeminiBatchEmbeddingRequestJson", "queries", "toFunctionDeclaration", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$FunctionDeclaration;", "Lcom/google/studiobot/datamodel/models/ToolFunction;", "toProperty", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$Property;", "Lcom/google/studiobot/datamodel/models/FunctionParameter;", "Lcom/google/studiobot/datamodel/models/FunctionParameterType;", "Lcom/android/tools/idea/studiobot/prompts/Prompt$Function;", "Lcom/android/tools/idea/studiobot/prompts/Prompt$FunctionParameter;", "Lcom/android/tools/idea/studiobot/prompts/Prompt$FunctionParameterType;", "GeminiRequest", "GeminiEmbeddingRequest", "GeminiEmbeddingRequests", "GeminiTool", "GoogleSearchTool", "GeminiFunctionTools", "FunctionDeclaration", "Parameters", "Property", "GeminiGenerationConfig", "GeminiThinkingConfig", "GeminiToolConfig", "FunctionCallingConfig", "aiplugin.core.aicore"})
@StabilityInferred(parameters=1)
@SourceDebugExtension(value={"SMAP\nGeminiApiTypes.kt\nKotlin\n*S Kotlin\n*F\n+ 1 GeminiApiTypes.kt\ncom/android/studio/ml/aistudio/GeminiApiTypeEncoder\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 3 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 4 Maps.kt\nkotlin/collections/MapsKt__MapsKt\n*L\n1#1,848:1\n1915#2,2:849\n1642#2,10:851\n1915#2:861\n1916#2:863\n1652#2:864\n1586#2:865\n1661#2,3:866\n1642#2,10:869\n1915#2:879\n1916#2:881\n1652#2:882\n812#2,12:883\n812#2,12:895\n1586#2:908\n1661#2,3:909\n1642#2,10:912\n1915#2:922\n1916#2:924\n1652#2:925\n1586#2:927\n1661#2,3:928\n1391#2:931\n1480#2,2:932\n1586#2:934\n1661#2,3:935\n1482#2,3:938\n1915#2,2:941\n1924#2,3:943\n1586#2:946\n1661#2,3:947\n1234#2,2:950\n1266#2,4:952\n777#2:956\n873#2,2:957\n1586#2:959\n1661#2,3:960\n1266#2,4:965\n1234#2,2:969\n1266#2,4:971\n777#2:975\n873#2,2:976\n1586#2:978\n1661#2,3:979\n1266#2,4:984\n1#3:862\n1#3:880\n1#3:907\n1#3:923\n1#3:926\n493#4:963\n442#4:964\n493#4:982\n442#4:983\n*S KotlinDebug\n*F\n+ 1 GeminiApiTypes.kt\ncom/android/studio/ml/aistudio/GeminiApiTypeEncoder\n*L\n225#1:849,2\n241#1:851,10\n241#1:861\n241#1:863\n241#1:864\n252#1:865\n252#1:866,3\n260#1:869,10\n260#1:879\n260#1:881\n260#1:882\n279#1:883,12\n286#1:895,12\n331#1:908\n331#1:909,3\n348#1:912,10\n348#1:922\n348#1:924\n348#1:925\n372#1:927\n372#1:928,3\n386#1:931\n386#1:932,2\n390#1:934\n390#1:935,3\n386#1:938,3\n406#1:941,2\n431#1:943,3\n491#1:946\n491#1:947,3\n505#1:950,2\n505#1:952,4\n506#1:956\n506#1:957,2\n506#1:959\n506#1:960,3\n525#1:965,4\n541#1:969,2\n541#1:971,4\n542#1:975\n542#1:976,2\n542#1:978\n542#1:979,3\n561#1:984,4\n241#1:862\n260#1:880\n348#1:923\n525#1:963\n525#1:964\n561#1:982\n561#1:983\n*E\n"})
public final class GeminiApiTypeEncoder {
    @NotNull
    public static final GeminiApiTypeEncoder INSTANCE = new GeminiApiTypeEncoder();
    public static final int $stable;

    private GeminiApiTypeEncoder() {
    }

    private final Part chunkToPart(Prompt.Chunk chunk) {
        Part part;
        Prompt.Chunk chunk2 = chunk;
        if (chunk2 instanceof Prompt.TextChunk) {
            part = new Part(((Prompt.TextChunk)chunk).getText(), null, null, null, null, null, ((Prompt.TextChunk)chunk).getThoughtSignature(), 62, null);
        } else if (chunk2 instanceof Prompt.CodeChunk) {
            part = new Part(((Prompt.CodeChunk)chunk).getText(), null, null, null, null, null, ((Prompt.CodeChunk)chunk).getThoughtSignature(), 62, null);
        } else if (chunk2 instanceof Prompt.BlobChunk) {
            byte[] base64Data = Base64.getEncoder().encode(((Prompt.BlobChunk)chunk).getData());
            Intrinsics.checkNotNull((Object)base64Data);
            part = new Part(null, new InlineData(new String(base64Data, Charsets.UTF_8), MimeType.toString-impl(((Prompt.BlobChunk)chunk).getMimeType-i_3W7CY())), null, null, null, null, null, 125, null);
        } else if (chunk2 instanceof Prompt.ThoughtChunk) {
            part = null;
        } else {
            throw new NoWhenBranchMatchedException();
        }
        return part;
    }

    private final boolean isPureText(Part $this$isPureText) {
        return $this$isPureText.getText() != null && $this$isPureText.getInlineData() == null && $this$isPureText.getInlineDataInResponse() == null && $this$isPureText.getFunctionCall() == null && $this$isPureText.getFunctionResponse() == null && $this$isPureText.getThought() == null && $this$isPureText.getThoughtSignature() == null;
    }

    private final List<Part> joinTextParts(List<Part> $this$joinTextParts) {
        if ($this$joinTextParts.size() <= 1) {
            return $this$joinTextParts;
        }
        List result2 = new ArrayList();
        StringBuilder currentText = null;
        for (Part part : $this$joinTextParts) {
            if (this.isPureText(part)) {
                if (currentText == null) {
                    String string = part.getText();
                    Intrinsics.checkNotNull((Object)string);
                    currentText = new StringBuilder(string);
                    continue;
                }
                Character lastChar = StringsKt.lastOrNull((CharSequence)currentText);
                String string = part.getText();
                Intrinsics.checkNotNull((Object)string);
                Character firstChar = StringsKt.firstOrNull((CharSequence)string);
                if (lastChar != null) {
                    char c = '\n';
                    if (lastChar.charValue() != c && firstChar != null) {
                        c = '\n';
                        if (firstChar.charValue() != c) {
                            currentText.append('\n');
                        }
                    }
                }
                String string2 = part.getText();
                Intrinsics.checkNotNull((Object)string2);
                currentText.append(string2);
                continue;
            }
            if (currentText != null) {
                result2.add(new Part(currentText.toString(), null, null, null, null, null, null, 126, null));
                currentText = null;
            }
            result2.add(part);
        }
        if (currentText != null) {
            result2.add(new Part(currentText.toString(), null, null, null, null, null, null, 126, null));
        }
        return result2;
    }

    private final SystemInstruction toGeminiSystemInstruction(String systemInstruction, List<String> rules) {
        StringBuilder stringBuilder;
        if (rules.isEmpty() && StringsKt.isBlank((CharSequence)systemInstruction)) {
            return null;
        }
        StringBuilder $this$toGeminiSystemInstruction_u24lambda_u240 = stringBuilder = new StringBuilder();
        boolean bl = false;
        if (!StringsKt.isBlank((CharSequence)systemInstruction)) {
            $this$toGeminiSystemInstruction_u24lambda_u240.append(systemInstruction);
            if (!StringsKt.endsWith$default((String)systemInstruction, (String)"\n", (boolean)false, (int)2, null)) {
                $this$toGeminiSystemInstruction_u24lambda_u240.append("\n");
            }
        }
        Iterable $this$forEach$iv = rules;
        boolean $i$f$forEach = false;
        for (Object element$iv : $this$forEach$iv) {
            String it = (String)element$iv;
            boolean bl2 = false;
            $this$toGeminiSystemInstruction_u24lambda_u240.append(it);
            if (StringsKt.endsWith$default((String)it, (String)"\n", (boolean)false, (int)2, null)) continue;
            $this$toGeminiSystemInstruction_u24lambda_u240.append("\n");
        }
        String joinedText = stringBuilder.toString();
        return new SystemInstruction(CollectionsKt.listOf((Object)new Part(((Object)StringsKt.trimEnd((CharSequence)joinedText)).toString(), null, null, null, null, null, null, 126, null)));
    }

    private final boolean isEmpty(Prompt.TextChunk $this$isEmpty) {
        CharSequence charSequence;
        return StringsKt.isBlank((CharSequence)$this$isEmpty.getText()) && $this$isEmpty.getFilesUsed().isEmpty() && ((charSequence = (CharSequence)$this$isEmpty.getThoughtSignature()) == null || StringsKt.isBlank((CharSequence)charSequence));
    }

    /*
     * WARNING - void declaration
     */
    private final Message toGeminiMessage(Prompt.Message $this$toGeminiMessage, String role) {
        void $this$mapNotNullTo$iv$iv;
        if ($this$toGeminiMessage instanceof Prompt.ContextMessage) {
            Collection it$iv$iv;
            void $this$mapNotNullTo$iv$iv2;
            Iterable $this$mapNotNull$iv = ((Prompt.ContextMessage)$this$toGeminiMessage).getChunks();
            boolean $i$f$mapNotNull = false;
            Iterable iterable = $this$mapNotNull$iv;
            Collection destination$iv$iv = new ArrayList();
            boolean $i$f$mapNotNullTo2 = false;
            List $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv2;
            boolean $i$f$forEach = false;
            Iterator iterator = $this$forEach$iv$iv$iv.iterator();
            while (iterator.hasNext()) {
                Object element$iv$iv$iv;
                Object element$iv$iv = element$iv$iv$iv = iterator.next();
                boolean bl = false;
                Prompt.Chunk it = (Prompt.Chunk)element$iv$iv;
                boolean bl2 = false;
                if (INSTANCE.chunkToPart(it) == null) continue;
                boolean bl3 = false;
                destination$iv$iv.add(it$iv$iv);
            }
            List chunkParts = (List)destination$iv$iv;
            if (chunkParts.isEmpty() && ((Prompt.ContextMessage)$this$toGeminiMessage).getFiles().isEmpty()) {
                return null;
            }
            List $this$toGeminiMessage_u24lambda_u241 = $i$f$mapNotNull = CollectionsKt.createListBuilder();
            boolean bl = false;
            $this$toGeminiMessage_u24lambda_u241.add(new Part("<ide_context>\n", null, null, null, null, null, null, 126, null));
            $this$toGeminiMessage_u24lambda_u241.addAll(chunkParts);
            if (!((Collection)((Prompt.ContextMessage)$this$toGeminiMessage).getFiles()).isEmpty()) {
                void $this$mapTo$iv$iv;
                void $this$map$iv;
                if (!((Collection)chunkParts).isEmpty()) {
                    $this$toGeminiMessage_u24lambda_u241.add(new Part("\n", null, null, null, null, null, null, 126, null));
                }
                $this$toGeminiMessage_u24lambda_u241.add(new Part("Use the following context from Android Studio if it is helpful to answer the query:\n", null, null, null, null, null, null, 126, null));
                Iterable $i$f$mapNotNullTo2 = ((Prompt.ContextMessage)$this$toGeminiMessage).getFiles();
                $this$forEach$iv$iv$iv = $this$toGeminiMessage_u24lambda_u241;
                boolean $i$f$map = false;
                iterator = $this$map$iv;
                Collection destination$iv$iv2 = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                boolean $i$f$mapTo = false;
                for (Object item$iv$iv : $this$mapTo$iv$iv) {
                    void it;
                    Prompt.ContextFile bl2 = (Prompt.ContextFile)item$iv$iv;
                    it$iv$iv = destination$iv$iv2;
                    boolean bl4 = false;
                    it$iv$iv.add((Part)ActionsKt.runReadAction(() -> GeminiApiTypeEncoder.toGeminiMessage$lambda$1$0$0((Prompt.ContextFile)it)));
                }
                $this$forEach$iv$iv$iv.addAll((List)destination$iv$iv2);
                $this$toGeminiMessage_u24lambda_u241.add(new Part("End of IDE context. Utilize these if needed to answer the user query that follows.\n\n", null, null, null, null, null, null, 126, null));
            }
            $this$toGeminiMessage_u24lambda_u241.add(new Part("</ide_context>\n", null, null, null, null, null, null, 126, null));
            List parts = CollectionsKt.build((List)$i$f$mapNotNull);
            return new Message(role, this.joinTextParts(parts));
        }
        Iterable $this$mapNotNull$iv = $this$toGeminiMessage.getChunks();
        boolean $i$f$mapNotNull = false;
        Iterable $this$toGeminiMessage_u24lambda_u241 = $this$mapNotNull$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$mapNotNullTo = false;
        void $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
        boolean $i$f$forEach = false;
        Iterator iterator = $this$forEach$iv$iv$iv.iterator();
        while (iterator.hasNext()) {
            Part it$iv$iv;
            Object element$iv$iv$iv;
            Object element$iv$iv = element$iv$iv$iv = iterator.next();
            boolean bl = false;
            Prompt.Chunk it = (Prompt.Chunk)element$iv$iv;
            boolean bl5 = false;
            if (INSTANCE.chunkToPart(it) == null) continue;
            boolean bl6 = false;
            destination$iv$iv.add(it$iv$iv);
        }
        List parts = (List)destination$iv$iv;
        return !((Collection)parts).isEmpty() ? new Message(role, this.joinTextParts(parts)) : null;
    }

    private final Message makeGeminiFunctionCallMessage(Prompt.FunctionCallMessage message, boolean isGemini3) {
        CharSequence charSequence;
        String thoughtSignature = isGemini3 && ((charSequence = (CharSequence)message.getThoughtSignature()) == null || StringsKt.isBlank((CharSequence)charSequence)) ? "context_engineering_is_the_way_to_go" : message.getThoughtSignature();
        return new Message("model", CollectionsKt.listOf((Object)new Part(null, null, null, new FunctionCall(message.getName(), message.getArgs()), null, null, thoughtSignature, 55, null)));
    }

    /*
     * WARNING - void declaration
     */
    private final Message makeGeminiFunctionResponseMessage(Prompt.FunctionResponseMessage message) {
        void $this$filterIsInstanceTo$iv$iv;
        void $this$filterIsInstanceTo$iv$iv2;
        Map responseContent = new LinkedHashMap();
        Iterable $this$filterIsInstance$iv = message.getChunks();
        boolean $i$f$filterIsInstance = false;
        Iterable iterable = $this$filterIsInstance$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$filterIsInstanceTo22 = false;
        for (Object element$iv$iv : $this$filterIsInstanceTo$iv$iv2) {
            if (!(element$iv$iv instanceof Prompt.TextChunk)) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        List textParts = (List)destination$iv$iv;
        if (!((Collection)textParts).isEmpty()) {
            responseContent.put("content", CollectionsKt.joinToString$default((Iterable)textParts, (CharSequence)"\n", null, null, (int)0, null, GeminiApiTypeEncoder::makeGeminiFunctionResponseMessage$lambda$0, (int)30, null));
        }
        List subParts = new ArrayList();
        Object $this$filterIsInstance$iv2 = message.getChunks();
        boolean $i$f$filterIsInstance2 = false;
        Iterable $i$f$filterIsInstanceTo22 = $this$filterIsInstance$iv2;
        Collection destination$iv$iv2 = new ArrayList();
        boolean $i$f$filterIsInstanceTo = false;
        for (Object element$iv$iv : $this$filterIsInstanceTo$iv$iv) {
            if (!(element$iv$iv instanceof Prompt.BlobChunk)) continue;
            destination$iv$iv2.add(element$iv$iv);
        }
        List imageChunks = (List)destination$iv$iv2;
        if (!((Collection)imageChunks).isEmpty()) {
            $this$filterIsInstance$iv2 = ((Iterable)imageChunks).iterator();
            int n = 0;
            while ($this$filterIsInstance$iv2.hasNext()) {
                int index = n++;
                Prompt.BlobChunk chunk = (Prompt.BlobChunk)$this$filterIsInstance$iv2.next();
                String string = MimeTypeUtilsKt.extension-qru2Y28(chunk.getMimeType-i_3W7CY());
                if (string == null) {
                    string = StringsKt.substringAfterLast$default((String)MimeType.toString-impl(chunk.getMimeType-i_3W7CY()), (String)"/", null, (int)2, null);
                }
                String extension = string;
                String fileName = "image_" + (index + 1) + "." + extension;
                responseContent.put("image_ref_" + (index + 1), MapsKt.mapOf((Pair)TuplesKt.to((Object)"$ref", (Object)fileName)));
                byte[] base64Data = Base64.getEncoder().encode(chunk.getData());
                Intrinsics.checkNotNull((Object)base64Data);
                String string2 = new String(base64Data, Charsets.UTF_8);
                String string3 = MimeType.toString-impl(chunk.getMimeType-i_3W7CY());
                subParts.add(new Part(null, null, new InlineDataInResponse(string2, string3, fileName), null, null, null, null, 123, null));
            }
        }
        List parts = CollectionsKt.listOf((Object)new Part(null, null, null, null, new FunctionResponse(message.getName(), responseContent, subParts), null, null, 111, null));
        return new Message("user", parts);
    }

    /*
     * WARNING - void declaration
     */
    private final GeminiGenerationConfig toGeminiGenerationConfig(com.android.tools.idea.studiobot.GenerationConfig $this$toGeminiGenerationConfig) {
        GeminiThinkingConfig geminiThinkingConfig;
        List<String> list = $this$toGeminiGenerationConfig.getStopSequences();
        Integer n = $this$toGeminiGenerationConfig.getCandidateCount();
        Integer n2 = $this$toGeminiGenerationConfig.getMaxOutputTokens();
        Float f = $this$toGeminiGenerationConfig.getTemperature();
        com.android.tools.idea.studiobot.ThinkingConfig thinkingConfig = $this$toGeminiGenerationConfig.getThinkingConfig();
        if (thinkingConfig != null) {
            void $this$toGeminiGenerationConfig_u24lambda_u240;
            com.android.tools.idea.studiobot.ThinkingConfig thinkingConfig2 = thinkingConfig;
            Float f2 = f;
            Integer n3 = n2;
            Integer n4 = n;
            List<String> list2 = list;
            boolean bl = false;
            ThinkingLevel thinkingLevel = $this$toGeminiGenerationConfig_u24lambda_u240.getThinkingLevel();
            GeminiThinkingConfig geminiThinkingConfig2 = new GeminiThinkingConfig($this$toGeminiGenerationConfig_u24lambda_u240.getIncludeThoughts(), $this$toGeminiGenerationConfig_u24lambda_u240.getThinkingBudget(), thinkingLevel != null ? thinkingLevel.getLevel() : null);
            list = list2;
            n = n4;
            n2 = n3;
            f = f2;
            geminiThinkingConfig = geminiThinkingConfig2;
        } else {
            geminiThinkingConfig = null;
        }
        GeminiThinkingConfig geminiThinkingConfig3 = geminiThinkingConfig;
        Float f3 = f;
        Integer n5 = n2;
        Integer n6 = n;
        List<String> list3 = list;
        return new GeminiGenerationConfig(list3, n6, n5, f3, geminiThinkingConfig3);
    }

    /*
     * WARNING - void declaration
     */
    private final GeminiGenerationConfig toGeminiGenerationConfig(GenerationConfig $this$toGeminiGenerationConfig) {
        GeminiThinkingConfig geminiThinkingConfig;
        List<String> list = $this$toGeminiGenerationConfig.getStopSequences();
        Integer n = $this$toGeminiGenerationConfig.getCandidateCount();
        Integer n2 = $this$toGeminiGenerationConfig.getMaxOutputTokens();
        Float f = $this$toGeminiGenerationConfig.getTemperature();
        ThinkingConfig thinkingConfig = $this$toGeminiGenerationConfig.getThinkingConfig();
        if (thinkingConfig != null) {
            void $this$toGeminiGenerationConfig_u24lambda_u241;
            ThinkingConfig thinkingConfig2 = thinkingConfig;
            Float f2 = f;
            Integer n3 = n2;
            Integer n4 = n;
            List<String> list2 = list;
            boolean bl = false;
            com.google.studiobot.datamodel.models.ThinkingLevel thinkingLevel = $this$toGeminiGenerationConfig_u24lambda_u241.getThinkingLevel();
            GeminiThinkingConfig geminiThinkingConfig2 = new GeminiThinkingConfig($this$toGeminiGenerationConfig_u24lambda_u241.getIncludeThoughts(), $this$toGeminiGenerationConfig_u24lambda_u241.getThinkingBudget(), thinkingLevel != null ? thinkingLevel.getLevel() : null);
            list = list2;
            n = n4;
            n2 = n3;
            f = f2;
            geminiThinkingConfig = geminiThinkingConfig2;
        } else {
            geminiThinkingConfig = null;
        }
        GeminiThinkingConfig geminiThinkingConfig3 = geminiThinkingConfig;
        Float f3 = f;
        Integer n5 = n2;
        Integer n6 = n;
        List<String> list3 = list;
        return new GeminiGenerationConfig(list3, n6, n5, f3, geminiThinkingConfig3);
    }

    /*
     * WARNING - void declaration
     */
    @NotNull
    public final String toGeminiRequestJson(@NotNull Prompt prompt2, @NotNull com.android.tools.idea.studiobot.GenerationConfig config, @Nullable ModelConfig modelConfig) {
        Iterable iterable;
        void $this$mapNotNullTo$iv$iv;
        void $this$mapNotNull$iv;
        Object id;
        Iterable $this$map$iv;
        Iterable iterable2;
        List list;
        Intrinsics.checkNotNullParameter((Object)prompt2, (String)"prompt");
        Intrinsics.checkNotNullParameter((Object)config, (String)"config");
        List $this$toGeminiRequestJson_u24lambda_u240 = list = CollectionsKt.createListBuilder();
        boolean bl = false;
        if (!((Collection)prompt2.getFunctions()).isEmpty()) {
            void $this$mapTo$iv$iv;
            iterable2 = prompt2.getFunctions();
            List list2 = $this$toGeminiRequestJson_u24lambda_u240;
            boolean $i$f$map = false;
            void var13_12 = $this$map$iv;
            Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
            boolean $i$f$mapTo = false;
            for (Object item$iv$iv : $this$mapTo$iv$iv) {
                void it;
                Prompt.Function function = (Prompt.Function)item$iv$iv;
                Collection collection = destination$iv$iv;
                boolean bl2 = false;
                collection.add(INSTANCE.toFunctionDeclaration((Prompt.Function)it));
            }
            List list3 = (List)destination$iv$iv;
            list2.add(new GeminiFunctionTools(list3));
        }
        if (Intrinsics.areEqual((Object)config.getEnableWebSearch(), (Object)true)) {
            $this$toGeminiRequestJson_u24lambda_u240.add(new GoogleSearchTool(new Object(){}));
        }
        List toolsList2 = CollectionsKt.build((List)list);
        Object object = modelConfig;
        if (object == null || (object = ((ModelConfig)object).getId()) == null) {
            object = "";
        }
        boolean isGemini3 = StringsKt.startsWith$default((String)(id = object), (String)"gemini-3", (boolean)false, (int)2, null) || StringsKt.startsWith$default((String)id, (String)"gemini-flash-latest", (boolean)false, (int)2, null) || StringsKt.startsWith$default((String)id, (String)"gemini-flash-lite-latest", (boolean)false, (int)2, null) || StringsKt.startsWith$default((String)id, (String)"gemini-pro-latest", (boolean)false, (int)2, null);
        $this$map$iv = prompt2.getMessages();
        SystemInstruction systemInstruction = this.toGeminiSystemInstruction(PromptsKt.systemText(prompt2.getMessages(), "\nThe assistant is embedded inside Android Studio, the IDE for developing\nAndroid applications.\n\nIt should give concise answers to very simple questions, but provide thorough responses\nto more complex and open ended questions. It adopts a tone used in the official\nAndroid developer documentation at developer.android.com.\n\nIt provides relevant code snippets where applicable. Unless otherwise requested by\nthe user, code snippets are offered in Kotlin and use the modern Jetpack libraries\nand patterns, following modern Android development practices.\n\nWhile the assistant is embedded inside the IDE, it cannot actually see the user's\ncode unless users explicitly share it with the assistant. The IDE provides settings\nthat allow the user to control whether source code is visible to the assistant.\nThe IDE also allows more fine grained privacy controls via the use of a .aiexclude\nfile.\n\nThere will be an <ide_context> tag appearing in the conversation at times. This\nis not coming from the user, but instead injected by the system as important\ncontextual information (such as file contents or IDE events) to help you answer\nthe user's request.\n"), PromptUtilsKt.ruleTexts(prompt2));
        boolean $i$f$mapNotNull = false;
        void var10_27 = $this$mapNotNull$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$mapNotNullTo = false;
        void $this$forEach$iv$iv$iv = $this$mapNotNullTo$iv$iv;
        boolean $i$f$forEach = false;
        Iterator iterator = $this$forEach$iv$iv$iv.iterator();
        while (iterator.hasNext()) {
            Message message;
            Object element$iv$iv$iv;
            Object element$iv$iv = element$iv$iv$iv = iterator.next();
            boolean bl3 = false;
            Prompt.Message it = (Prompt.Message)element$iv$iv;
            boolean bl4 = false;
            Prompt.Message message2 = it;
            if (message2 instanceof Prompt.SystemMessage) {
                message = null;
            } else if (message2 instanceof Prompt.RuleMessage) {
                message = null;
            } else if (message2 instanceof Prompt.MemoryMessage) {
                message = INSTANCE.toGeminiMessage(it, "user");
            } else if (message2 instanceof Prompt.ModelMessage) {
                message = INSTANCE.toGeminiMessage(it, "model");
            } else if (message2 instanceof Prompt.UserMessage) {
                message = INSTANCE.toGeminiMessage(it, "user");
            } else if (message2 instanceof Prompt.FunctionCallMessage) {
                message = INSTANCE.makeGeminiFunctionCallMessage((Prompt.FunctionCallMessage)it, isGemini3);
            } else if (message2 instanceof Prompt.FunctionResponseMessage) {
                message = INSTANCE.makeGeminiFunctionResponseMessage((Prompt.FunctionResponseMessage)it);
            } else if (message2 instanceof Prompt.ContextMessage) {
                message = INSTANCE.toGeminiMessage(it, "user");
            } else {
                throw new NoWhenBranchMatchedException();
            }
            if (message == null) continue;
            Message it$iv$iv = message;
            boolean bl5 = false;
            destination$iv$iv.add(it$iv$iv);
        }
        List list4 = (List)destination$iv$iv;
        SystemInstruction systemInstruction2 = systemInstruction;
        GeminiGenerationConfig geminiGenerationConfig = this.toGeminiGenerationConfig(config);
        iterable2 = toolsList2;
        if (iterable2.isEmpty()) {
            GeminiGenerationConfig geminiGenerationConfig2 = geminiGenerationConfig;
            List list5 = list4;
            systemInstruction = systemInstruction2;
            boolean bl6 = false;
            Object var27_33 = null;
            systemInstruction2 = systemInstruction;
            list4 = list5;
            geminiGenerationConfig = geminiGenerationConfig2;
            iterable = var27_33;
        } else {
            iterable = iterable2;
        }
        GeminiToolConfig geminiToolConfig = !((Collection)prompt2.getFunctions()).isEmpty() ? new GeminiToolConfig(new FunctionCallingConfig(prompt2.getFunctionCallingMode())) : null;
        List list6 = (List)iterable;
        GeminiGenerationConfig geminiGenerationConfig3 = geminiGenerationConfig;
        List list7 = list4;
        SystemInstruction systemInstruction3 = systemInstruction2;
        GeminiRequest req = new GeminiRequest(systemInstruction3, list7, geminiGenerationConfig3, list6, geminiToolConfig);
        String string = GeminiApiTypesKt.access$getGson$p().toJson((Object)req);
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"toJson(...)");
        return string;
    }

    public static /* synthetic */ String toGeminiRequestJson$default(GeminiApiTypeEncoder geminiApiTypeEncoder, Prompt prompt2, com.android.tools.idea.studiobot.GenerationConfig generationConfig, ModelConfig modelConfig, int n, Object object) {
        if ((n & 4) != 0) {
            modelConfig = null;
        }
        return geminiApiTypeEncoder.toGeminiRequestJson(prompt2, generationConfig, modelConfig);
    }

    /*
     * WARNING - void declaration
     */
    @NotNull
    public final String toGeminiRequestJson(@NotNull ModelRequest modelRequest, @NotNull String modelId) {
        Collection collection;
        void $this$flatMapTo$iv$iv;
        void $this$flatMap$iv;
        Iterable iterable;
        List list;
        Intrinsics.checkNotNullParameter((Object)modelRequest, (String)"modelRequest");
        Intrinsics.checkNotNullParameter((Object)modelId, (String)"modelId");
        List $this$toGeminiRequestJson_u24lambda_u243 = list = CollectionsKt.createListBuilder();
        boolean $i$a$-buildList-GeminiApiTypeEncoder$toGeminiRequestJson$toolsList$32 = false;
        if (!((Collection)modelRequest.getTools()).isEmpty()) {
            void $this$mapTo$iv$iv;
            void $this$map$iv;
            Iterable iterable2 = modelRequest.getTools();
            List list2 = $this$toGeminiRequestJson_u24lambda_u243;
            boolean $i$f$map = false;
            void var12_14 = $this$map$iv;
            Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
            boolean $i$f$mapTo = false;
            for (Object item$iv$iv : $this$mapTo$iv$iv) {
                void it;
                ToolFunction toolFunction = (ToolFunction)item$iv$iv;
                iterable = destination$iv$iv;
                boolean bl = false;
                iterable.add(INSTANCE.toFunctionDeclaration((ToolFunction)it));
            }
            List list3 = (List)destination$iv$iv;
            list2.add(new GeminiFunctionTools(list3));
        }
        if (Intrinsics.areEqual((Object)modelRequest.getGenerationConfig().getEnableWebSearch(), (Object)true)) {
            $this$toGeminiRequestJson_u24lambda_u243.add(new GoogleSearchTool(new Object(){}));
        }
        List toolsList2 = CollectionsKt.build((List)list);
        boolean isGemini3 = StringsKt.startsWith$default((String)modelId, (String)"gemini-3", (boolean)false, (int)2, null) || StringsKt.startsWith$default((String)modelId, (String)"gemini-flash-latest", (boolean)false, (int)2, null) || StringsKt.startsWith$default((String)modelId, (String)"gemini-flash-lite-latest", (boolean)false, (int)2, null) || StringsKt.startsWith$default((String)modelId, (String)"gemini-pro-latest", (boolean)false, (int)2, null);
        Iterable $i$a$-buildList-GeminiApiTypeEncoder$toGeminiRequestJson$toolsList$32 = modelRequest.getMessages();
        SystemInstruction systemInstruction = this.toGeminiSystemInstruction(modelRequest.getSystemPrompt(), CollectionsKt.emptyList());
        boolean $i$f$flatMap = false;
        void var8_27 = $this$flatMap$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$flatMapTo = false;
        for (Object element$iv$iv : $this$flatMapTo$iv$iv) {
            List list4;
            ChatMessage it = (ChatMessage)element$iv$iv;
            boolean bl = false;
            ChatMessage chatMessage = it;
            if (chatMessage instanceof UserChatMessage) {
                list4 = CollectionsKt.listOf((Object)INSTANCE.toGeminiMessage((UserChatMessage)it));
            } else if (chatMessage instanceof ModelChatMessage) {
                list4 = CollectionsKt.listOf((Object)INSTANCE.toGeminiMessage((ModelChatMessage)it, modelId, isGemini3));
            } else if (chatMessage instanceof ToolResultChatMessage) {
                void $this$mapTo$iv$iv;
                Iterable $this$map$iv = ((ToolResultChatMessage)it).getToolResponses();
                boolean $i$f$map = false;
                iterable = $this$map$iv;
                Collection destination$iv$iv2 = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
                boolean $i$f$mapTo = false;
                for (Object item$iv$iv : $this$mapTo$iv$iv) {
                    void toolsResponse;
                    ToolResponse toolResponse2 = (ToolResponse)item$iv$iv;
                    Collection collection2 = destination$iv$iv2;
                    boolean bl2 = false;
                    collection2.add(INSTANCE.toGeminiMessage((ToolResponse)toolsResponse));
                }
                list4 = (List)destination$iv$iv2;
            } else {
                throw new NoWhenBranchMatchedException();
            }
            Iterable list$iv$iv = list4;
            CollectionsKt.addAll((Collection)destination$iv$iv, (Iterable)list$iv$iv);
        }
        List list5 = (List)destination$iv$iv;
        SystemInstruction systemInstruction2 = systemInstruction;
        GeminiGenerationConfig geminiGenerationConfig = this.toGeminiGenerationConfig(modelRequest.getGenerationConfig());
        Collection collection3 = toolsList2;
        if (collection3.isEmpty()) {
            GeminiGenerationConfig geminiGenerationConfig2 = geminiGenerationConfig;
            List list6 = list5;
            systemInstruction = systemInstruction2;
            boolean bl = false;
            Object var29_37 = null;
            systemInstruction2 = systemInstruction;
            list5 = list6;
            geminiGenerationConfig = geminiGenerationConfig2;
            collection = var29_37;
        } else {
            collection = collection3;
        }
        GeminiToolConfig geminiToolConfig = !((Collection)modelRequest.getTools()).isEmpty() ? new GeminiToolConfig(new FunctionCallingConfig("AUTO")) : null;
        List list7 = (List)collection;
        GeminiGenerationConfig geminiGenerationConfig3 = geminiGenerationConfig;
        List list8 = list5;
        SystemInstruction systemInstruction3 = systemInstruction2;
        GeminiRequest req = new GeminiRequest(systemInstruction3, list8, geminiGenerationConfig3, list7, geminiToolConfig);
        String string = GeminiApiTypesKt.access$getGson$p().toJson((Object)req);
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"toJson(...)");
        return string;
    }

    private final Message toGeminiMessage(UserChatMessage $this$toGeminiMessage) {
        List parts = new ArrayList();
        if (!((Collection)$this$toGeminiMessage.getImages()).isEmpty()) {
            Iterable $this$forEach$iv = $this$toGeminiMessage.getImages();
            boolean $i$f$forEach = false;
            for (Object element$iv : $this$forEach$iv) {
                Blob blob = (Blob)element$iv;
                boolean bl = false;
                byte[] base64Data = Base64.getEncoder().encode(blob.getData());
                Intrinsics.checkNotNull((Object)base64Data);
                parts.add(new Part(null, new InlineData(new String(base64Data, Charsets.UTF_8), blob.getMimeType().toString()), null, null, null, null, null, 125, null));
            }
        }
        if (((CharSequence)$this$toGeminiMessage.getText()).length() > 0 || parts.isEmpty()) {
            parts.add(new Part($this$toGeminiMessage.getText(), null, null, null, null, null, null, 126, null));
        }
        return new Message("user", parts);
    }

    /*
     * WARNING - void declaration
     */
    private final Message toGeminiMessage(ModelChatMessage $this$toGeminiMessage, String modelId, boolean isGemini3) {
        boolean shouldIncludeThought;
        CharSequence charSequence;
        List parts = new ArrayList();
        boolean bl = $this$toGeminiMessage.getThought() != null && !((charSequence = (CharSequence)$this$toGeminiMessage.getThoughtSignature()) == null || StringsKt.isBlank((CharSequence)charSequence)) && Intrinsics.areEqual((Object)$this$toGeminiMessage.getModelName(), (Object)modelId) ? true : (shouldIncludeThought = false);
        if (shouldIncludeThought) {
            parts.add(new Part($this$toGeminiMessage.getThought(), null, null, null, null, true, $this$toGeminiMessage.getThoughtSignature(), 30, null));
        }
        if (((CharSequence)$this$toGeminiMessage.getText()).length() > 0 || $this$toGeminiMessage.getToolCalls().isEmpty() && !shouldIncludeThought) {
            parts.add(new Part($this$toGeminiMessage.getText(), null, null, null, null, null, null, 126, null));
        }
        if (!((Collection)$this$toGeminiMessage.getToolCalls()).isEmpty()) {
            Iterable $this$forEachIndexed$iv = $this$toGeminiMessage.getToolCalls();
            boolean $i$f$forEachIndexed = false;
            int index$iv = 0;
            for (Object item$iv : $this$forEachIndexed$iv) {
                void call;
                CharSequence charSequence2;
                int n;
                if ((n = index$iv++) < 0) {
                    CollectionsKt.throwIndexOverflow();
                }
                ToolCall toolCall = (ToolCall)item$iv;
                int index = n;
                boolean bl2 = false;
                String thoughtSig = index == 0 ? (isGemini3 && ((charSequence2 = (CharSequence)$this$toGeminiMessage.getThoughtSignature()) == null || StringsKt.isBlank((CharSequence)charSequence2) || !Intrinsics.areEqual((Object)$this$toGeminiMessage.getModelName(), (Object)modelId)) ? "context_engineering_is_the_way_to_go" : $this$toGeminiMessage.getThoughtSignature()) : null;
                Type argsMapType2 = new TypeToken<Map<String, ? extends Object>>(){}.getType();
                Map map2 = (Map)GeminiApiTypesKt.access$getGson$p().fromJson(call.getArgs(), argsMapType2);
                if (map2 == null) {
                    map2 = MapsKt.emptyMap();
                }
                Map argsMap2 = map2;
                parts.add(new Part(null, null, null, new FunctionCall(call.getName(), argsMap2), null, null, thoughtSig, 55, null));
            }
        }
        return new Message("model", parts);
    }

    private final Message toGeminiMessage(ToolResponse $this$toGeminiMessage) {
        String content2 = $this$toGeminiMessage.isError() ? MapsKt.mapOf((Pair)TuplesKt.to((Object)"error", (Object)$this$toGeminiMessage.getResponse())) : $this$toGeminiMessage.getResponse();
        Pair[] pairArray = new Pair[]{TuplesKt.to((Object)"content", (Object)content2)};
        Map responseContent = MapsKt.mutableMapOf((Pair[])pairArray);
        List partsList = new ArrayList();
        Iterator iterator = ((Iterable)$this$toGeminiMessage.getBlobs()).iterator();
        int n = 0;
        while (iterator.hasNext()) {
            int index = n++;
            Blob blob = (Blob)iterator.next();
            String extension = StringsKt.substringAfterLast$default((String)blob.getMimeType(), (String)"/", null, (int)2, null);
            String fileName = "image_" + (index + 1) + "." + extension;
            responseContent.put("image_ref_" + (index + 1), MapsKt.mapOf((Pair)TuplesKt.to((Object)"$ref", (Object)fileName)));
            byte[] byArray = Base64.getEncoder().encode(blob.getData());
            Intrinsics.checkNotNullExpressionValue((Object)byArray, (String)"encode(...)");
            Object object = byArray;
            Charset charset = Charsets.UTF_8;
            String base64Data = new String((byte[])object, charset);
            object = blob.getMimeType();
            partsList.add(new Part(null, null, new InlineDataInResponse(base64Data, (String)object, fileName), null, null, null, null, 123, null));
        }
        return new Message("user", CollectionsKt.listOf((Object)new Part(null, null, null, null, new FunctionResponse($this$toGeminiMessage.getName(), responseContent, partsList), null, null, 111, null)));
    }

    private final GeminiEmbeddingRequest toGeminiEmbeddingRequest(EmbeddingRequest query, GeminiEmbeddingParams params) {
        String string;
        String string2 = "models/" + params.getModel().getId();
        EmbeddingContent embeddingContent = new EmbeddingContent(CollectionsKt.listOf((Object)new Part(query.getText(), null, null, null, null, null, null, 126, null)));
        EmbeddingRequest embeddingRequest = query;
        if (embeddingRequest instanceof EmbeddingRequest.ForDocument) {
            string = "RETRIEVAL_DOCUMENT";
        } else if (embeddingRequest instanceof EmbeddingRequest.ForQuery) {
            string = "RETRIEVAL_QUERY";
        } else if (embeddingRequest instanceof EmbeddingRequest.ForCodeRetrievalQuery) {
            string = params.getModel().getSupportsCodeRetrievalQuery() ? "CODE_RETRIEVAL_QUERY" : "RETRIEVAL_QUERY";
        } else {
            throw new NoWhenBranchMatchedException();
        }
        EmbeddingRequest.ForDocument forDocument = query instanceof EmbeddingRequest.ForDocument ? (EmbeddingRequest.ForDocument)query : null;
        return new GeminiEmbeddingRequest(string2, embeddingContent, string, forDocument != null ? forDocument.getDocumentTitle() : null, null, 16, null);
    }

    @NotNull
    public final String toGeminiEmbeddingRequestJson(@NotNull EmbeddingRequest query, @NotNull GeminiEmbeddingParams params) {
        Intrinsics.checkNotNullParameter((Object)query, (String)"query");
        Intrinsics.checkNotNullParameter((Object)params, (String)"params");
        GeminiEmbeddingRequest request2 = this.toGeminiEmbeddingRequest(query, params);
        String string = GeminiApiTypesKt.access$getGson$p().toJson((Object)request2);
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"toJson(...)");
        return string;
    }

    /*
     * WARNING - void declaration
     */
    @NotNull
    public final String toGeminiBatchEmbeddingRequestJson(@NotNull List<? extends EmbeddingRequest> queries, @NotNull GeminiEmbeddingParams params) {
        void $this$mapTo$iv$iv;
        Intrinsics.checkNotNullParameter(queries, (String)"queries");
        Intrinsics.checkNotNullParameter((Object)params, (String)"params");
        Iterable $this$map$iv = queries;
        boolean $i$f$map = false;
        Iterable iterable = $this$map$iv;
        Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
        boolean $i$f$mapTo = false;
        for (Object item$iv$iv : $this$mapTo$iv$iv) {
            void query;
            EmbeddingRequest embeddingRequest = (EmbeddingRequest)item$iv$iv;
            Collection collection = destination$iv$iv;
            boolean bl = false;
            collection.add(INSTANCE.toGeminiEmbeddingRequest((EmbeddingRequest)query, params));
        }
        List list = (List)destination$iv$iv;
        GeminiEmbeddingRequests requests = new GeminiEmbeddingRequests(list);
        String string = GeminiApiTypesKt.access$getGson$p().toJson((Object)requests);
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"toJson(...)");
        return string;
    }

    /*
     * WARNING - void declaration
     */
    private final FunctionDeclaration toFunctionDeclaration(ToolFunction $this$toFunctionDeclaration) {
        FunctionDeclaration functionDeclaration;
        InputSchema schema = $this$toFunctionDeclaration.getInputSchema();
        if (schema instanceof InputSchema.Parameters) {
            void $this$mapTo$iv$iv;
            void $this$map$iv;
            FunctionParameter it;
            void $this$filterTo$iv$iv;
            Iterable $this$filter$iv;
            Object object;
            Map map2;
            void $this$associateByTo$iv$iv;
            Iterable $this$associateBy$iv;
            List<FunctionParameter> parameters = ((InputSchema.Parameters)schema).getParameters();
            Iterable iterable = parameters;
            String string = "object";
            String string2 = $this$toFunctionDeclaration.getDescription();
            String string3 = $this$toFunctionDeclaration.getName();
            boolean $i$f$associateBy = false;
            int capacity$iv22 = RangesKt.coerceAtLeast((int)MapsKt.mapCapacity((int)CollectionsKt.collectionSizeOrDefault((Iterable)$this$associateBy$iv, (int)10)), (int)16);
            void var7_12 = $this$associateBy$iv;
            Map destination$iv$iv = new LinkedHashMap(capacity$iv22);
            boolean $i$f$associateByTo = false;
            for (Object element$iv$iv : $this$associateByTo$iv$iv) {
                FunctionParameter functionParameter = (FunctionParameter)element$iv$iv;
                map2 = destination$iv$iv;
                boolean bl = false;
                FunctionParameter it2 = (FunctionParameter)element$iv$iv;
                object = it2.getName();
                boolean bl2 = false;
                Property property = INSTANCE.toProperty(it2);
                map2.put(object, property);
            }
            map2 = destination$iv$iv;
            $this$associateBy$iv = parameters;
            boolean $i$f$filter = false;
            void capacity$iv22 = $this$filter$iv;
            Collection destination$iv$iv2 = new ArrayList();
            boolean $i$f$filterTo = false;
            for (Object element$iv$iv : $this$filterTo$iv$iv) {
                it = (FunctionParameter)element$iv$iv;
                boolean bl = false;
                if (!it.getRequired()) continue;
                destination$iv$iv2.add(element$iv$iv);
            }
            object = (List)destination$iv$iv2;
            $this$filter$iv = (Iterable)object;
            boolean $i$f$map = false;
            $this$filterTo$iv$iv = $this$map$iv;
            destination$iv$iv2 = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
            boolean $i$f$mapTo = false;
            for (Object item$iv$iv : $this$mapTo$iv$iv) {
                it = (FunctionParameter)item$iv$iv;
                object = destination$iv$iv2;
                boolean bl = false;
                object.add(it.getName());
            }
            Object object2 = object = (List)destination$iv$iv2;
            Map map3 = map2;
            String string4 = string;
            DefaultConstructorMarker defaultConstructorMarker = null;
            int n = 8;
            Object var25_32 = null;
            Parameters parameters2 = new Parameters(string4, map3, (List<String>)object2);
            String string5 = string2;
            String string6 = string3;
            functionDeclaration = new FunctionDeclaration(string6, string5, parameters2, var25_32, n, defaultConstructorMarker);
        } else if (schema instanceof InputSchema.Json) {
            Type schemaType2 = new TypeToken<Map<String, ? extends Object>>(){}.getType();
            functionDeclaration = new FunctionDeclaration($this$toFunctionDeclaration.getName(), $this$toFunctionDeclaration.getDescription(), null, GeminiApiTypesKt.access$getGson$p().fromJson(((InputSchema.Json)schema).getJsonInputSchema(), schemaType2), 4, null);
        } else {
            throw new NoWhenBranchMatchedException();
        }
        return functionDeclaration;
    }

    private final Property toProperty(FunctionParameter $this$toProperty) {
        return Property.copy$default(this.toProperty($this$toProperty.getType()), null, $this$toProperty.getDescription(), null, null, null, null, 61, null);
    }

    /*
     * WARNING - void declaration
     */
    private final Property toProperty(FunctionParameterType $this$toProperty) {
        Map map2;
        Property property;
        String string = $this$toProperty instanceof FunctionParameterType.Enum ? ((FunctionParameterType.Enum)$this$toProperty).getEnumType().getName() : $this$toProperty.getName();
        List<String> list = $this$toProperty instanceof FunctionParameterType.Enum ? ((FunctionParameterType.Enum)$this$toProperty).getValues() : null;
        Property property2 = property = $this$toProperty instanceof FunctionParameterType.List ? this.toProperty(((FunctionParameterType.List)$this$toProperty).getElementType()) : null;
        if ($this$toProperty instanceof FunctionParameterType.Object) {
            void $this$associateByTo$iv$iv$iv;
            void $this$mapValuesTo$iv$iv;
            Map<String, FunctionParameterType> $this$mapValues$iv = ((FunctionParameterType.Object)$this$toProperty).getFields();
            boolean $i$f$mapValues = false;
            Map<String, FunctionParameterType> map3 = $this$mapValues$iv;
            Map destination$iv$iv = new LinkedHashMap(MapsKt.mapCapacity((int)$this$mapValues$iv.size()));
            boolean $i$f$mapValuesTo = false;
            Iterable iterable = $this$mapValuesTo$iv$iv.entrySet();
            Map destination$iv$iv$iv = destination$iv$iv;
            boolean $i$f$associateByTo = false;
            for (Object element$iv$iv$iv : $this$associateByTo$iv$iv$iv) {
                void it$iv$iv;
                Map.Entry entry = (Map.Entry)element$iv$iv$iv;
                Map map4 = destination$iv$iv$iv;
                boolean bl = false;
                Map.Entry entry2 = (Map.Entry)element$iv$iv$iv;
                Object k = it$iv$iv.getKey();
                Map map5 = map4;
                boolean bl2 = false;
                FunctionParameterType v = (FunctionParameterType)entry2.getValue();
                Property property3 = INSTANCE.toProperty(v);
                map5.put(k, property3);
            }
            map2 = destination$iv$iv$iv;
        } else {
            map2 = null;
        }
        Map map6 = map2;
        List<String> list2 = $this$toProperty instanceof FunctionParameterType.Object ? ((FunctionParameterType.Object)$this$toProperty).getRequiredFields() : null;
        return new Property(string, null, list, property, map6, list2);
    }

    /*
     * WARNING - void declaration
     */
    private final FunctionDeclaration toFunctionDeclaration(Prompt.Function $this$toFunctionDeclaration) {
        FunctionDeclaration functionDeclaration;
        Prompt.InputSchema schema = $this$toFunctionDeclaration.getInputSchema();
        if (schema instanceof Prompt.InputSchema.Parameters) {
            void $this$mapTo$iv$iv;
            void $this$map$iv;
            Prompt.FunctionParameter it;
            void $this$filterTo$iv$iv;
            Iterable $this$filter$iv;
            Object object;
            Map map2;
            void $this$associateByTo$iv$iv;
            Iterable $this$associateBy$iv;
            List<Prompt.FunctionParameter> parameters = ((Prompt.InputSchema.Parameters)schema).getParameters();
            Iterable iterable = parameters;
            String string = "object";
            String string2 = $this$toFunctionDeclaration.getDescription();
            String string3 = $this$toFunctionDeclaration.getName();
            boolean $i$f$associateBy = false;
            int capacity$iv22 = RangesKt.coerceAtLeast((int)MapsKt.mapCapacity((int)CollectionsKt.collectionSizeOrDefault((Iterable)$this$associateBy$iv, (int)10)), (int)16);
            void var7_12 = $this$associateBy$iv;
            Map destination$iv$iv = new LinkedHashMap(capacity$iv22);
            boolean $i$f$associateByTo = false;
            for (Object element$iv$iv : $this$associateByTo$iv$iv) {
                Prompt.FunctionParameter functionParameter = (Prompt.FunctionParameter)element$iv$iv;
                map2 = destination$iv$iv;
                boolean bl = false;
                Prompt.FunctionParameter it2 = (Prompt.FunctionParameter)element$iv$iv;
                object = it2.getName();
                boolean bl2 = false;
                Property property = INSTANCE.toProperty(it2);
                map2.put(object, property);
            }
            map2 = destination$iv$iv;
            $this$associateBy$iv = parameters;
            boolean $i$f$filter = false;
            void capacity$iv22 = $this$filter$iv;
            Collection destination$iv$iv2 = new ArrayList();
            boolean $i$f$filterTo = false;
            for (Object element$iv$iv : $this$filterTo$iv$iv) {
                it = (Prompt.FunctionParameter)element$iv$iv;
                boolean bl = false;
                if (!it.getRequired()) continue;
                destination$iv$iv2.add(element$iv$iv);
            }
            object = (List)destination$iv$iv2;
            $this$filter$iv = (Iterable)object;
            boolean $i$f$map = false;
            $this$filterTo$iv$iv = $this$map$iv;
            destination$iv$iv2 = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
            boolean $i$f$mapTo = false;
            for (Object item$iv$iv : $this$mapTo$iv$iv) {
                it = (Prompt.FunctionParameter)item$iv$iv;
                object = destination$iv$iv2;
                boolean bl = false;
                object.add(it.getName());
            }
            Object object2 = object = (List)destination$iv$iv2;
            Map map3 = map2;
            String string4 = string;
            DefaultConstructorMarker defaultConstructorMarker = null;
            int n = 8;
            Object var25_32 = null;
            Parameters parameters2 = new Parameters(string4, map3, (List<String>)object2);
            String string5 = string2;
            String string6 = string3;
            functionDeclaration = new FunctionDeclaration(string6, string5, parameters2, var25_32, n, defaultConstructorMarker);
        } else if (schema instanceof Prompt.InputSchema.Json) {
            Type schemaType2 = new TypeToken<Map<String, ? extends Object>>(){}.getType();
            functionDeclaration = new FunctionDeclaration($this$toFunctionDeclaration.getName(), $this$toFunctionDeclaration.getDescription(), null, GeminiApiTypesKt.access$getGson$p().fromJson(((Prompt.InputSchema.Json)schema).getJsonInputSchema(), schemaType2), 4, null);
        } else {
            throw new NoWhenBranchMatchedException();
        }
        return functionDeclaration;
    }

    private final Property toProperty(Prompt.FunctionParameter $this$toProperty) {
        return Property.copy$default(this.toProperty($this$toProperty.getType()), null, $this$toProperty.getDescription(), null, null, null, null, 61, null);
    }

    /*
     * WARNING - void declaration
     */
    private final Property toProperty(Prompt.FunctionParameterType $this$toProperty) {
        Map map2;
        Property property;
        String string = $this$toProperty instanceof Prompt.FunctionParameterType.Enum ? ((Prompt.FunctionParameterType.Enum)$this$toProperty).getEnumType().getName() : $this$toProperty.getName();
        List<String> list = $this$toProperty instanceof Prompt.FunctionParameterType.Enum ? ((Prompt.FunctionParameterType.Enum)$this$toProperty).getValues() : null;
        Property property2 = property = $this$toProperty instanceof Prompt.FunctionParameterType.List ? this.toProperty(((Prompt.FunctionParameterType.List)$this$toProperty).getElementType()) : null;
        if ($this$toProperty instanceof Prompt.FunctionParameterType.Object) {
            void $this$associateByTo$iv$iv$iv;
            void $this$mapValuesTo$iv$iv;
            Map<String, Prompt.FunctionParameterType> $this$mapValues$iv = ((Prompt.FunctionParameterType.Object)$this$toProperty).getFields();
            boolean $i$f$mapValues = false;
            Map<String, Prompt.FunctionParameterType> map3 = $this$mapValues$iv;
            Map destination$iv$iv = new LinkedHashMap(MapsKt.mapCapacity((int)$this$mapValues$iv.size()));
            boolean $i$f$mapValuesTo = false;
            Iterable iterable = $this$mapValuesTo$iv$iv.entrySet();
            Map destination$iv$iv$iv = destination$iv$iv;
            boolean $i$f$associateByTo = false;
            for (Object element$iv$iv$iv : $this$associateByTo$iv$iv$iv) {
                void it$iv$iv;
                Map.Entry entry = (Map.Entry)element$iv$iv$iv;
                Map map4 = destination$iv$iv$iv;
                boolean bl = false;
                Map.Entry entry2 = (Map.Entry)element$iv$iv$iv;
                Object k = it$iv$iv.getKey();
                Map map5 = map4;
                boolean bl2 = false;
                Prompt.FunctionParameterType v = (Prompt.FunctionParameterType)entry2.getValue();
                Property property3 = INSTANCE.toProperty(v);
                map5.put(k, property3);
            }
            map2 = destination$iv$iv$iv;
        } else {
            map2 = null;
        }
        Map map6 = map2;
        List<String> list2 = $this$toProperty instanceof Prompt.FunctionParameterType.Object ? ((Prompt.FunctionParameterType.Object)$this$toProperty).getRequiredFields() : null;
        return new Property(string, null, list, property, map6, list2);
    }

    private static final Part toGeminiMessage$lambda$1$0$0(Prompt.ContextFile $it) {
        return new Part("file: " + $it.getVirtualFile().getPath() + ". \n content: " + $it.getFileText(), null, null, null, null, null, null, 126, null);
    }

    private static final CharSequence makeGeminiFunctionResponseMessage$lambda$0(Prompt.TextChunk it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        return it.getText();
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000*\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0002\b\u0002\b\u0082\b\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005B\u0011\b\u0016\u0012\u0006\u0010\u0002\u001a\u00020\u0006\u00a2\u0006\u0004\b\u0004\u0010\u0007J\t\u0010\n\u001a\u00020\u0003H\u00c6\u0003J\u0013\u0010\u000b\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u0003H\u00c6\u0001J\u0014\u0010\f\u001a\u00020\r2\b\u0010\u000e\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u000f\u001a\u00020\u0010H\u00d6\u0081\u0004J\n\u0010\u0011\u001a\u00020\u0003H\u00d6\u0081\u0004R\u0016\u0010\u0002\u001a\u00020\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\b\u0010\t\u00a8\u0006\u0012"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$FunctionCallingConfig;", "", "mode", "", "<init>", "(Ljava/lang/String;)V", "Lcom/android/tools/idea/studiobot/prompts/Prompt$FunctionCallingMode;", "(Lcom/android/tools/idea/studiobot/prompts/Prompt$FunctionCallingMode;)V", "getMode", "()Ljava/lang/String;", "component1", "copy", "equals", "", "other", "hashCode", "", "toString", "aiplugin.core.aicore"})
    private static final class FunctionCallingConfig {
        @SerializedName(value="mode")
        @NotNull
        private final String mode;

        public FunctionCallingConfig(@NotNull String mode) {
            Intrinsics.checkNotNullParameter((Object)mode, (String)"mode");
            this.mode = mode;
        }

        @NotNull
        public final String getMode() {
            return this.mode;
        }

        public FunctionCallingConfig(@NotNull Prompt.FunctionCallingMode mode) {
            Intrinsics.checkNotNullParameter((Object)((Object)mode), (String)"mode");
            this(mode.name());
        }

        @NotNull
        public final String component1() {
            return this.mode;
        }

        @NotNull
        public final FunctionCallingConfig copy(@NotNull String mode) {
            Intrinsics.checkNotNullParameter((Object)mode, (String)"mode");
            return new FunctionCallingConfig(mode);
        }

        public static /* synthetic */ FunctionCallingConfig copy$default(FunctionCallingConfig functionCallingConfig, String string, int n, Object object) {
            if ((n & 1) != 0) {
                string = functionCallingConfig.mode;
            }
            return functionCallingConfig.copy(string);
        }

        @NotNull
        public String toString() {
            return "FunctionCallingConfig(mode=" + this.mode + ")";
        }

        public int hashCode() {
            return this.mode.hashCode();
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof FunctionCallingConfig)) {
                return false;
            }
            FunctionCallingConfig functionCallingConfig = (FunctionCallingConfig)other;
            return Intrinsics.areEqual((Object)this.mode, (Object)functionCallingConfig.mode);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000*\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0010\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0002\b\u0002\b\u0082\b\u0018\u00002\u00020\u0001B/\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0003\u0012\n\b\u0002\u0010\u0005\u001a\u0004\u0018\u00010\u0006\u0012\n\b\u0002\u0010\u0007\u001a\u0004\u0018\u00010\u0001\u00a2\u0006\u0004\b\b\u0010\tJ\t\u0010\u0011\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u0012\u001a\u00020\u0003H\u00c6\u0003J\u000b\u0010\u0013\u001a\u0004\u0018\u00010\u0006H\u00c6\u0003J\u000b\u0010\u0014\u001a\u0004\u0018\u00010\u0001H\u00c6\u0003J5\u0010\u0015\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\b\b\u0002\u0010\u0004\u001a\u00020\u00032\n\b\u0002\u0010\u0005\u001a\u0004\u0018\u00010\u00062\n\b\u0002\u0010\u0007\u001a\u0004\u0018\u00010\u0001H\u00c6\u0001J\u0014\u0010\u0016\u001a\u00020\u00172\b\u0010\u0018\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u0019\u001a\u00020\u001aH\u00d6\u0081\u0004J\n\u0010\u001b\u001a\u00020\u0003H\u00d6\u0081\u0004R\u0016\u0010\u0002\u001a\u00020\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\u000bR\u0016\u0010\u0004\u001a\u00020\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\f\u0010\u000bR\u0018\u0010\u0005\u001a\u0004\u0018\u00010\u00068\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\r\u0010\u000eR\u0018\u0010\u0007\u001a\u0004\u0018\u00010\u00018\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000f\u0010\u0010\u00a8\u0006\u001c"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$FunctionDeclaration;", "", "name", "", "description", "parameters", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$Parameters;", "parametersJsonSchema", "<init>", "(Ljava/lang/String;Ljava/lang/String;Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$Parameters;Ljava/lang/Object;)V", "getName", "()Ljava/lang/String;", "getDescription", "getParameters", "()Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$Parameters;", "getParametersJsonSchema", "()Ljava/lang/Object;", "component1", "component2", "component3", "component4", "copy", "equals", "", "other", "hashCode", "", "toString", "aiplugin.core.aicore"})
    private static final class FunctionDeclaration {
        @SerializedName(value="name")
        @NotNull
        private final String name;
        @SerializedName(value="description")
        @NotNull
        private final String description;
        @SerializedName(value="parameters")
        @Nullable
        private final Parameters parameters;
        @SerializedName(value="parametersJsonSchema")
        @Nullable
        private final Object parametersJsonSchema;

        public FunctionDeclaration(@NotNull String name, @NotNull String description, @Nullable Parameters parameters, @Nullable Object parametersJsonSchema) {
            Intrinsics.checkNotNullParameter((Object)name, (String)"name");
            Intrinsics.checkNotNullParameter((Object)description, (String)"description");
            this.name = name;
            this.description = description;
            this.parameters = parameters;
            this.parametersJsonSchema = parametersJsonSchema;
        }

        public /* synthetic */ FunctionDeclaration(String string, String string2, Parameters parameters, Object object, int n, DefaultConstructorMarker defaultConstructorMarker) {
            if ((n & 4) != 0) {
                parameters = null;
            }
            if ((n & 8) != 0) {
                object = null;
            }
            this(string, string2, parameters, object);
        }

        @NotNull
        public final String getName() {
            return this.name;
        }

        @NotNull
        public final String getDescription() {
            return this.description;
        }

        @Nullable
        public final Parameters getParameters() {
            return this.parameters;
        }

        @Nullable
        public final Object getParametersJsonSchema() {
            return this.parametersJsonSchema;
        }

        @NotNull
        public final String component1() {
            return this.name;
        }

        @NotNull
        public final String component2() {
            return this.description;
        }

        @Nullable
        public final Parameters component3() {
            return this.parameters;
        }

        @Nullable
        public final Object component4() {
            return this.parametersJsonSchema;
        }

        @NotNull
        public final FunctionDeclaration copy(@NotNull String name, @NotNull String description, @Nullable Parameters parameters, @Nullable Object parametersJsonSchema) {
            Intrinsics.checkNotNullParameter((Object)name, (String)"name");
            Intrinsics.checkNotNullParameter((Object)description, (String)"description");
            return new FunctionDeclaration(name, description, parameters, parametersJsonSchema);
        }

        public static /* synthetic */ FunctionDeclaration copy$default(FunctionDeclaration functionDeclaration, String string, String string2, Parameters parameters, Object object, int n, Object object2) {
            if ((n & 1) != 0) {
                string = functionDeclaration.name;
            }
            if ((n & 2) != 0) {
                string2 = functionDeclaration.description;
            }
            if ((n & 4) != 0) {
                parameters = functionDeclaration.parameters;
            }
            if ((n & 8) != 0) {
                object = functionDeclaration.parametersJsonSchema;
            }
            return functionDeclaration.copy(string, string2, parameters, object);
        }

        @NotNull
        public String toString() {
            return "FunctionDeclaration(name=" + this.name + ", description=" + this.description + ", parameters=" + this.parameters + ", parametersJsonSchema=" + this.parametersJsonSchema + ")";
        }

        public int hashCode() {
            int result2 = this.name.hashCode();
            result2 = result2 * 31 + this.description.hashCode();
            result2 = result2 * 31 + (this.parameters == null ? 0 : this.parameters.hashCode());
            result2 = result2 * 31 + (this.parametersJsonSchema == null ? 0 : this.parametersJsonSchema.hashCode());
            return result2;
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof FunctionDeclaration)) {
                return false;
            }
            FunctionDeclaration functionDeclaration = (FunctionDeclaration)other;
            if (!Intrinsics.areEqual((Object)this.name, (Object)functionDeclaration.name)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.description, (Object)functionDeclaration.description)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.parameters, (Object)functionDeclaration.parameters)) {
                return false;
            }
            return Intrinsics.areEqual((Object)this.parametersJsonSchema, (Object)functionDeclaration.parametersJsonSchema);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000(\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\b\n\u0002\b\u0013\n\u0002\u0010\u000b\n\u0002\b\u0004\b\u0082\b\u0018\u00002\u00020\u0001B;\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\n\b\u0002\u0010\u0006\u001a\u0004\u0018\u00010\u0003\u0012\n\b\u0002\u0010\u0007\u001a\u0004\u0018\u00010\u0003\u0012\n\b\u0002\u0010\b\u001a\u0004\u0018\u00010\t\u00a2\u0006\u0004\b\n\u0010\u000bJ\t\u0010\u0015\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\u0016\u001a\u00020\u0005H\u00c6\u0003J\u000b\u0010\u0017\u001a\u0004\u0018\u00010\u0003H\u00c6\u0003J\u000b\u0010\u0018\u001a\u0004\u0018\u00010\u0003H\u00c6\u0003J\u0010\u0010\u0019\u001a\u0004\u0018\u00010\tH\u00c6\u0003\u00a2\u0006\u0002\u0010\u0013JF\u0010\u001a\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\b\b\u0002\u0010\u0004\u001a\u00020\u00052\n\b\u0002\u0010\u0006\u001a\u0004\u0018\u00010\u00032\n\b\u0002\u0010\u0007\u001a\u0004\u0018\u00010\u00032\n\b\u0002\u0010\b\u001a\u0004\u0018\u00010\tH\u00c6\u0001\u00a2\u0006\u0002\u0010\u001bJ\u0014\u0010\u001c\u001a\u00020\u001d2\b\u0010\u001e\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u001f\u001a\u00020\tH\u00d6\u0081\u0004J\n\u0010 \u001a\u00020\u0003H\u00d6\u0081\u0004R\u0016\u0010\u0002\u001a\u00020\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\f\u0010\rR\u0016\u0010\u0004\u001a\u00020\u00058\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000e\u0010\u000fR\u0018\u0010\u0006\u001a\u0004\u0018\u00010\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0010\u0010\rR\u0018\u0010\u0007\u001a\u0004\u0018\u00010\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0011\u0010\rR\u001a\u0010\b\u001a\u0004\u0018\u00010\t8\u0006X\u0087\u0004\u00a2\u0006\n\n\u0002\u0010\u0014\u001a\u0004\b\u0012\u0010\u0013\u00a8\u0006!"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiEmbeddingRequest;", "", "model", "", "content", "Lcom/android/studio/ml/aistudio/EmbeddingContent;", "taskType", "title", "outputDimensionality", "", "<init>", "(Ljava/lang/String;Lcom/android/studio/ml/aistudio/EmbeddingContent;Ljava/lang/String;Ljava/lang/String;Ljava/lang/Integer;)V", "getModel", "()Ljava/lang/String;", "getContent", "()Lcom/android/studio/ml/aistudio/EmbeddingContent;", "getTaskType", "getTitle", "getOutputDimensionality", "()Ljava/lang/Integer;", "Ljava/lang/Integer;", "component1", "component2", "component3", "component4", "component5", "copy", "(Ljava/lang/String;Lcom/android/studio/ml/aistudio/EmbeddingContent;Ljava/lang/String;Ljava/lang/String;Ljava/lang/Integer;)Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiEmbeddingRequest;", "equals", "", "other", "hashCode", "toString", "aiplugin.core.aicore"})
    private static final class GeminiEmbeddingRequest {
        @SerializedName(value="model")
        @NotNull
        private final String model;
        @SerializedName(value="content")
        @NotNull
        private final EmbeddingContent content;
        @SerializedName(value="taskType")
        @Nullable
        private final String taskType;
        @SerializedName(value="title")
        @Nullable
        private final String title;
        @SerializedName(value="outputDimensionality")
        @Nullable
        private final Integer outputDimensionality;

        public GeminiEmbeddingRequest(@NotNull String model2, @NotNull EmbeddingContent content2, @Nullable String taskType, @Nullable String title, @Nullable Integer outputDimensionality) {
            Intrinsics.checkNotNullParameter((Object)model2, (String)"model");
            Intrinsics.checkNotNullParameter((Object)content2, (String)"content");
            this.model = model2;
            this.content = content2;
            this.taskType = taskType;
            this.title = title;
            this.outputDimensionality = outputDimensionality;
        }

        public /* synthetic */ GeminiEmbeddingRequest(String string, EmbeddingContent embeddingContent, String string2, String string3, Integer n, int n2, DefaultConstructorMarker defaultConstructorMarker) {
            if ((n2 & 4) != 0) {
                string2 = null;
            }
            if ((n2 & 8) != 0) {
                string3 = null;
            }
            if ((n2 & 0x10) != 0) {
                n = null;
            }
            this(string, embeddingContent, string2, string3, n);
        }

        @NotNull
        public final String getModel() {
            return this.model;
        }

        @NotNull
        public final EmbeddingContent getContent() {
            return this.content;
        }

        @Nullable
        public final String getTaskType() {
            return this.taskType;
        }

        @Nullable
        public final String getTitle() {
            return this.title;
        }

        @Nullable
        public final Integer getOutputDimensionality() {
            return this.outputDimensionality;
        }

        @NotNull
        public final String component1() {
            return this.model;
        }

        @NotNull
        public final EmbeddingContent component2() {
            return this.content;
        }

        @Nullable
        public final String component3() {
            return this.taskType;
        }

        @Nullable
        public final String component4() {
            return this.title;
        }

        @Nullable
        public final Integer component5() {
            return this.outputDimensionality;
        }

        @NotNull
        public final GeminiEmbeddingRequest copy(@NotNull String model2, @NotNull EmbeddingContent content2, @Nullable String taskType, @Nullable String title, @Nullable Integer outputDimensionality) {
            Intrinsics.checkNotNullParameter((Object)model2, (String)"model");
            Intrinsics.checkNotNullParameter((Object)content2, (String)"content");
            return new GeminiEmbeddingRequest(model2, content2, taskType, title, outputDimensionality);
        }

        public static /* synthetic */ GeminiEmbeddingRequest copy$default(GeminiEmbeddingRequest geminiEmbeddingRequest, String string, EmbeddingContent embeddingContent, String string2, String string3, Integer n, int n2, Object object) {
            if ((n2 & 1) != 0) {
                string = geminiEmbeddingRequest.model;
            }
            if ((n2 & 2) != 0) {
                embeddingContent = geminiEmbeddingRequest.content;
            }
            if ((n2 & 4) != 0) {
                string2 = geminiEmbeddingRequest.taskType;
            }
            if ((n2 & 8) != 0) {
                string3 = geminiEmbeddingRequest.title;
            }
            if ((n2 & 0x10) != 0) {
                n = geminiEmbeddingRequest.outputDimensionality;
            }
            return geminiEmbeddingRequest.copy(string, embeddingContent, string2, string3, n);
        }

        @NotNull
        public String toString() {
            return "GeminiEmbeddingRequest(model=" + this.model + ", content=" + this.content + ", taskType=" + this.taskType + ", title=" + this.title + ", outputDimensionality=" + this.outputDimensionality + ")";
        }

        public int hashCode() {
            int result2 = this.model.hashCode();
            result2 = result2 * 31 + this.content.hashCode();
            result2 = result2 * 31 + (this.taskType == null ? 0 : this.taskType.hashCode());
            result2 = result2 * 31 + (this.title == null ? 0 : this.title.hashCode());
            result2 = result2 * 31 + (this.outputDimensionality == null ? 0 : ((Object)this.outputDimensionality).hashCode());
            return result2;
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof GeminiEmbeddingRequest)) {
                return false;
            }
            GeminiEmbeddingRequest geminiEmbeddingRequest = (GeminiEmbeddingRequest)other;
            if (!Intrinsics.areEqual((Object)this.model, (Object)geminiEmbeddingRequest.model)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.content, (Object)geminiEmbeddingRequest.content)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.taskType, (Object)geminiEmbeddingRequest.taskType)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.title, (Object)geminiEmbeddingRequest.title)) {
                return false;
            }
            return Intrinsics.areEqual((Object)this.outputDimensionality, (Object)geminiEmbeddingRequest.outputDimensionality);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000*\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0002\b\u0007\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u000e\n\u0000\b\u0082\b\u0018\u00002\u00020\u0001B\u0015\u0012\f\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003\u00a2\u0006\u0004\b\u0005\u0010\u0006J\u000f\u0010\t\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003H\u00c6\u0003J\u0019\u0010\n\u001a\u00020\u00002\u000e\b\u0002\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003H\u00c6\u0001J\u0014\u0010\u000b\u001a\u00020\f2\b\u0010\r\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u000e\u001a\u00020\u000fH\u00d6\u0081\u0004J\n\u0010\u0010\u001a\u00020\u0011H\u00d6\u0081\u0004R\u001c\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0007\u0010\b\u00a8\u0006\u0012"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiEmbeddingRequests;", "", "requests", "", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiEmbeddingRequest;", "<init>", "(Ljava/util/List;)V", "getRequests", "()Ljava/util/List;", "component1", "copy", "equals", "", "other", "hashCode", "", "toString", "", "aiplugin.core.aicore"})
    private static final class GeminiEmbeddingRequests {
        @SerializedName(value="requests")
        @NotNull
        private final List<GeminiEmbeddingRequest> requests;

        public GeminiEmbeddingRequests(@NotNull List<GeminiEmbeddingRequest> requests) {
            Intrinsics.checkNotNullParameter(requests, (String)"requests");
            this.requests = requests;
        }

        @NotNull
        public final List<GeminiEmbeddingRequest> getRequests() {
            return this.requests;
        }

        @NotNull
        public final List<GeminiEmbeddingRequest> component1() {
            return this.requests;
        }

        @NotNull
        public final GeminiEmbeddingRequests copy(@NotNull List<GeminiEmbeddingRequest> requests) {
            Intrinsics.checkNotNullParameter(requests, (String)"requests");
            return new GeminiEmbeddingRequests(requests);
        }

        public static /* synthetic */ GeminiEmbeddingRequests copy$default(GeminiEmbeddingRequests geminiEmbeddingRequests, List list, int n, Object object) {
            if ((n & 1) != 0) {
                list = geminiEmbeddingRequests.requests;
            }
            return geminiEmbeddingRequests.copy(list);
        }

        @NotNull
        public String toString() {
            return "GeminiEmbeddingRequests(requests=" + this.requests + ")";
        }

        public int hashCode() {
            return ((Object)this.requests).hashCode();
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof GeminiEmbeddingRequests)) {
                return false;
            }
            GeminiEmbeddingRequests geminiEmbeddingRequests = (GeminiEmbeddingRequests)other;
            return Intrinsics.areEqual(this.requests, geminiEmbeddingRequests.requests);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000.\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0002\b\u0007\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u000e\n\u0000\b\u0082\b\u0018\u00002\u00020\u0001B\u0015\u0012\f\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003\u00a2\u0006\u0004\b\u0005\u0010\u0006J\u000f\u0010\t\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003H\u00c6\u0003J\u0019\u0010\n\u001a\u00020\u00002\u000e\b\u0002\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003H\u00c6\u0001J\u0014\u0010\u000b\u001a\u00020\f2\b\u0010\r\u001a\u0004\u0018\u00010\u000eH\u00d6\u0083\u0004J\n\u0010\u000f\u001a\u00020\u0010H\u00d6\u0081\u0004J\n\u0010\u0011\u001a\u00020\u0012H\u00d6\u0081\u0004R\u001c\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0007\u0010\b\u00a8\u0006\u0013"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiFunctionTools;", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiTool;", "functionDeclarations", "", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$FunctionDeclaration;", "<init>", "(Ljava/util/List;)V", "getFunctionDeclarations", "()Ljava/util/List;", "component1", "copy", "equals", "", "other", "", "hashCode", "", "toString", "", "aiplugin.core.aicore"})
    private static final class GeminiFunctionTools
    extends GeminiTool {
        @SerializedName(value="function_declarations")
        @NotNull
        private final List<FunctionDeclaration> functionDeclarations;

        public GeminiFunctionTools(@NotNull List<FunctionDeclaration> functionDeclarations) {
            Intrinsics.checkNotNullParameter(functionDeclarations, (String)"functionDeclarations");
            super(null);
            this.functionDeclarations = functionDeclarations;
        }

        @NotNull
        public final List<FunctionDeclaration> getFunctionDeclarations() {
            return this.functionDeclarations;
        }

        @NotNull
        public final List<FunctionDeclaration> component1() {
            return this.functionDeclarations;
        }

        @NotNull
        public final GeminiFunctionTools copy(@NotNull List<FunctionDeclaration> functionDeclarations) {
            Intrinsics.checkNotNullParameter(functionDeclarations, (String)"functionDeclarations");
            return new GeminiFunctionTools(functionDeclarations);
        }

        public static /* synthetic */ GeminiFunctionTools copy$default(GeminiFunctionTools geminiFunctionTools, List list, int n, Object object) {
            if ((n & 1) != 0) {
                list = geminiFunctionTools.functionDeclarations;
            }
            return geminiFunctionTools.copy(list);
        }

        @NotNull
        public String toString() {
            return "GeminiFunctionTools(functionDeclarations=" + this.functionDeclarations + ")";
        }

        public int hashCode() {
            return ((Object)this.functionDeclarations).hashCode();
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof GeminiFunctionTools)) {
                return false;
            }
            GeminiFunctionTools geminiFunctionTools = (GeminiFunctionTools)other;
            return Intrinsics.areEqual(this.functionDeclarations, geminiFunctionTools.functionDeclarations);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00002\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010 \n\u0002\u0010\u000e\n\u0000\n\u0002\u0010\b\n\u0002\b\u0002\n\u0002\u0010\u0007\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0015\n\u0002\u0010\u000b\n\u0002\b\u0004\b\u0082\b\u0018\u00002\u00020\u0001BG\u0012\u000e\b\u0002\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003\u0012\n\b\u0002\u0010\u0005\u001a\u0004\u0018\u00010\u0006\u0012\n\b\u0002\u0010\u0007\u001a\u0004\u0018\u00010\u0006\u0012\n\b\u0002\u0010\b\u001a\u0004\u0018\u00010\t\u0012\n\b\u0002\u0010\n\u001a\u0004\u0018\u00010\u000b\u00a2\u0006\u0004\b\f\u0010\rJ\u000f\u0010\u0019\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003H\u00c6\u0003J\u0010\u0010\u001a\u001a\u0004\u0018\u00010\u0006H\u00c6\u0003\u00a2\u0006\u0002\u0010\u0011J\u0010\u0010\u001b\u001a\u0004\u0018\u00010\u0006H\u00c6\u0003\u00a2\u0006\u0002\u0010\u0011J\u0010\u0010\u001c\u001a\u0004\u0018\u00010\tH\u00c6\u0003\u00a2\u0006\u0002\u0010\u0015J\u000b\u0010\u001d\u001a\u0004\u0018\u00010\u000bH\u00c6\u0003JN\u0010\u001e\u001a\u00020\u00002\u000e\b\u0002\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u00032\n\b\u0002\u0010\u0005\u001a\u0004\u0018\u00010\u00062\n\b\u0002\u0010\u0007\u001a\u0004\u0018\u00010\u00062\n\b\u0002\u0010\b\u001a\u0004\u0018\u00010\t2\n\b\u0002\u0010\n\u001a\u0004\u0018\u00010\u000bH\u00c6\u0001\u00a2\u0006\u0002\u0010\u001fJ\u0014\u0010 \u001a\u00020!2\b\u0010\"\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010#\u001a\u00020\u0006H\u00d6\u0081\u0004J\n\u0010$\u001a\u00020\u0004H\u00d6\u0081\u0004R\u001c\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000e\u0010\u000fR\u001a\u0010\u0005\u001a\u0004\u0018\u00010\u00068\u0006X\u0087\u0004\u00a2\u0006\n\n\u0002\u0010\u0012\u001a\u0004\b\u0010\u0010\u0011R\u001a\u0010\u0007\u001a\u0004\u0018\u00010\u00068\u0006X\u0087\u0004\u00a2\u0006\n\n\u0002\u0010\u0012\u001a\u0004\b\u0013\u0010\u0011R\u001a\u0010\b\u001a\u0004\u0018\u00010\t8\u0006X\u0087\u0004\u00a2\u0006\n\n\u0002\u0010\u0016\u001a\u0004\b\u0014\u0010\u0015R\u0018\u0010\n\u001a\u0004\u0018\u00010\u000b8\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0017\u0010\u0018\u00a8\u0006%"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiGenerationConfig;", "", "stopSequences", "", "", "candidateCount", "", "maxOutputTokens", "temperature", "", "thinkingConfig", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiThinkingConfig;", "<init>", "(Ljava/util/List;Ljava/lang/Integer;Ljava/lang/Integer;Ljava/lang/Float;Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiThinkingConfig;)V", "getStopSequences", "()Ljava/util/List;", "getCandidateCount", "()Ljava/lang/Integer;", "Ljava/lang/Integer;", "getMaxOutputTokens", "getTemperature", "()Ljava/lang/Float;", "Ljava/lang/Float;", "getThinkingConfig", "()Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiThinkingConfig;", "component1", "component2", "component3", "component4", "component5", "copy", "(Ljava/util/List;Ljava/lang/Integer;Ljava/lang/Integer;Ljava/lang/Float;Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiThinkingConfig;)Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiGenerationConfig;", "equals", "", "other", "hashCode", "toString", "aiplugin.core.aicore"})
    private static final class GeminiGenerationConfig {
        @SerializedName(value="stopSequences")
        @NotNull
        private final List<String> stopSequences;
        @SerializedName(value="candidateCount")
        @Nullable
        private final Integer candidateCount;
        @SerializedName(value="maxOutputTokens")
        @Nullable
        private final Integer maxOutputTokens;
        @SerializedName(value="temperature")
        @Nullable
        private final Float temperature;
        @SerializedName(value="thinkingConfig")
        @Nullable
        private final GeminiThinkingConfig thinkingConfig;

        public GeminiGenerationConfig(@NotNull List<String> stopSequences, @Nullable Integer candidateCount, @Nullable Integer maxOutputTokens, @Nullable Float temperature, @Nullable GeminiThinkingConfig thinkingConfig) {
            Intrinsics.checkNotNullParameter(stopSequences, (String)"stopSequences");
            this.stopSequences = stopSequences;
            this.candidateCount = candidateCount;
            this.maxOutputTokens = maxOutputTokens;
            this.temperature = temperature;
            this.thinkingConfig = thinkingConfig;
        }

        public /* synthetic */ GeminiGenerationConfig(List list, Integer n, Integer n2, Float f, GeminiThinkingConfig geminiThinkingConfig, int n3, DefaultConstructorMarker defaultConstructorMarker) {
            if ((n3 & 1) != 0) {
                list = CollectionsKt.emptyList();
            }
            if ((n3 & 2) != 0) {
                n = null;
            }
            if ((n3 & 4) != 0) {
                n2 = null;
            }
            if ((n3 & 8) != 0) {
                f = null;
            }
            if ((n3 & 0x10) != 0) {
                geminiThinkingConfig = null;
            }
            this(list, n, n2, f, geminiThinkingConfig);
        }

        @NotNull
        public final List<String> getStopSequences() {
            return this.stopSequences;
        }

        @Nullable
        public final Integer getCandidateCount() {
            return this.candidateCount;
        }

        @Nullable
        public final Integer getMaxOutputTokens() {
            return this.maxOutputTokens;
        }

        @Nullable
        public final Float getTemperature() {
            return this.temperature;
        }

        @Nullable
        public final GeminiThinkingConfig getThinkingConfig() {
            return this.thinkingConfig;
        }

        @NotNull
        public final List<String> component1() {
            return this.stopSequences;
        }

        @Nullable
        public final Integer component2() {
            return this.candidateCount;
        }

        @Nullable
        public final Integer component3() {
            return this.maxOutputTokens;
        }

        @Nullable
        public final Float component4() {
            return this.temperature;
        }

        @Nullable
        public final GeminiThinkingConfig component5() {
            return this.thinkingConfig;
        }

        @NotNull
        public final GeminiGenerationConfig copy(@NotNull List<String> stopSequences, @Nullable Integer candidateCount, @Nullable Integer maxOutputTokens, @Nullable Float temperature, @Nullable GeminiThinkingConfig thinkingConfig) {
            Intrinsics.checkNotNullParameter(stopSequences, (String)"stopSequences");
            return new GeminiGenerationConfig(stopSequences, candidateCount, maxOutputTokens, temperature, thinkingConfig);
        }

        public static /* synthetic */ GeminiGenerationConfig copy$default(GeminiGenerationConfig geminiGenerationConfig, List list, Integer n, Integer n2, Float f, GeminiThinkingConfig geminiThinkingConfig, int n3, Object object) {
            if ((n3 & 1) != 0) {
                list = geminiGenerationConfig.stopSequences;
            }
            if ((n3 & 2) != 0) {
                n = geminiGenerationConfig.candidateCount;
            }
            if ((n3 & 4) != 0) {
                n2 = geminiGenerationConfig.maxOutputTokens;
            }
            if ((n3 & 8) != 0) {
                f = geminiGenerationConfig.temperature;
            }
            if ((n3 & 0x10) != 0) {
                geminiThinkingConfig = geminiGenerationConfig.thinkingConfig;
            }
            return geminiGenerationConfig.copy(list, n, n2, f, geminiThinkingConfig);
        }

        @NotNull
        public String toString() {
            return "GeminiGenerationConfig(stopSequences=" + this.stopSequences + ", candidateCount=" + this.candidateCount + ", maxOutputTokens=" + this.maxOutputTokens + ", temperature=" + this.temperature + ", thinkingConfig=" + this.thinkingConfig + ")";
        }

        public int hashCode() {
            int result2 = ((Object)this.stopSequences).hashCode();
            result2 = result2 * 31 + (this.candidateCount == null ? 0 : ((Object)this.candidateCount).hashCode());
            result2 = result2 * 31 + (this.maxOutputTokens == null ? 0 : ((Object)this.maxOutputTokens).hashCode());
            result2 = result2 * 31 + (this.temperature == null ? 0 : ((Object)this.temperature).hashCode());
            result2 = result2 * 31 + (this.thinkingConfig == null ? 0 : this.thinkingConfig.hashCode());
            return result2;
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof GeminiGenerationConfig)) {
                return false;
            }
            GeminiGenerationConfig geminiGenerationConfig = (GeminiGenerationConfig)other;
            if (!Intrinsics.areEqual(this.stopSequences, geminiGenerationConfig.stopSequences)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.candidateCount, (Object)geminiGenerationConfig.candidateCount)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.maxOutputTokens, (Object)geminiGenerationConfig.maxOutputTokens)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.temperature, (Object)geminiGenerationConfig.temperature)) {
                return false;
            }
            return Intrinsics.areEqual((Object)this.thinkingConfig, (Object)geminiGenerationConfig.thinkingConfig);
        }

        public GeminiGenerationConfig() {
            this(null, null, null, null, null, 31, null);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000B\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0012\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u000e\n\u0000\b\u0082\b\u0018\u00002\u00020\u0001BK\u0012\n\b\u0002\u0010\u0002\u001a\u0004\u0018\u00010\u0003\u0012\f\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005\u0012\n\b\u0002\u0010\u0007\u001a\u0004\u0018\u00010\b\u0012\u0010\b\u0002\u0010\t\u001a\n\u0012\u0004\u0012\u00020\n\u0018\u00010\u0005\u0012\n\b\u0002\u0010\u000b\u001a\u0004\u0018\u00010\f\u00a2\u0006\u0004\b\r\u0010\u000eJ\u000b\u0010\u0018\u001a\u0004\u0018\u00010\u0003H\u00c6\u0003J\u000f\u0010\u0019\u001a\b\u0012\u0004\u0012\u00020\u00060\u0005H\u00c6\u0003J\u000b\u0010\u001a\u001a\u0004\u0018\u00010\bH\u00c6\u0003J\u0011\u0010\u001b\u001a\n\u0012\u0004\u0012\u00020\n\u0018\u00010\u0005H\u00c6\u0003J\u000b\u0010\u001c\u001a\u0004\u0018\u00010\fH\u00c6\u0003JO\u0010\u001d\u001a\u00020\u00002\n\b\u0002\u0010\u0002\u001a\u0004\u0018\u00010\u00032\u000e\b\u0002\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u00052\n\b\u0002\u0010\u0007\u001a\u0004\u0018\u00010\b2\u0010\b\u0002\u0010\t\u001a\n\u0012\u0004\u0012\u00020\n\u0018\u00010\u00052\n\b\u0002\u0010\u000b\u001a\u0004\u0018\u00010\fH\u00c6\u0001J\u0014\u0010\u001e\u001a\u00020\u001f2\b\u0010 \u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010!\u001a\u00020\"H\u00d6\u0081\u0004J\n\u0010#\u001a\u00020$H\u00d6\u0081\u0004R\u0018\u0010\u0002\u001a\u0004\u0018\u00010\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000f\u0010\u0010R\u001c\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u00058\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0011\u0010\u0012R\u0018\u0010\u0007\u001a\u0004\u0018\u00010\b8\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0013\u0010\u0014R\u001e\u0010\t\u001a\n\u0012\u0004\u0012\u00020\n\u0018\u00010\u00058\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0015\u0010\u0012R\u0018\u0010\u000b\u001a\u0004\u0018\u00010\f8\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0016\u0010\u0017\u00a8\u0006%"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiRequest;", "", "systemInstruction", "Lcom/android/studio/ml/aistudio/SystemInstruction;", "contents", "", "Lcom/android/studio/ml/aistudio/Message;", "generationConfig", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiGenerationConfig;", "tools", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiTool;", "toolConfig", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiToolConfig;", "<init>", "(Lcom/android/studio/ml/aistudio/SystemInstruction;Ljava/util/List;Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiGenerationConfig;Ljava/util/List;Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiToolConfig;)V", "getSystemInstruction", "()Lcom/android/studio/ml/aistudio/SystemInstruction;", "getContents", "()Ljava/util/List;", "getGenerationConfig", "()Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiGenerationConfig;", "getTools", "getToolConfig", "()Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiToolConfig;", "component1", "component2", "component3", "component4", "component5", "copy", "equals", "", "other", "hashCode", "", "toString", "", "aiplugin.core.aicore"})
    private static final class GeminiRequest {
        @SerializedName(value="system_instruction")
        @Nullable
        private final SystemInstruction systemInstruction;
        @SerializedName(value="contents")
        @NotNull
        private final List<Message> contents;
        @SerializedName(value="generationConfig")
        @Nullable
        private final GeminiGenerationConfig generationConfig;
        @SerializedName(value="tools")
        @Nullable
        private final List<GeminiTool> tools;
        @SerializedName(value="tool_config")
        @Nullable
        private final GeminiToolConfig toolConfig;

        public GeminiRequest(@Nullable SystemInstruction systemInstruction, @NotNull List<Message> contents, @Nullable GeminiGenerationConfig generationConfig, @Nullable List<? extends GeminiTool> tools2, @Nullable GeminiToolConfig toolConfig) {
            Intrinsics.checkNotNullParameter(contents, (String)"contents");
            this.systemInstruction = systemInstruction;
            this.contents = contents;
            this.generationConfig = generationConfig;
            this.tools = tools2;
            this.toolConfig = toolConfig;
        }

        public /* synthetic */ GeminiRequest(SystemInstruction systemInstruction, List list, GeminiGenerationConfig geminiGenerationConfig, List list2, GeminiToolConfig geminiToolConfig, int n, DefaultConstructorMarker defaultConstructorMarker) {
            if ((n & 1) != 0) {
                systemInstruction = null;
            }
            if ((n & 4) != 0) {
                geminiGenerationConfig = null;
            }
            if ((n & 8) != 0) {
                list2 = null;
            }
            if ((n & 0x10) != 0) {
                geminiToolConfig = null;
            }
            this(systemInstruction, list, geminiGenerationConfig, list2, geminiToolConfig);
        }

        @Nullable
        public final SystemInstruction getSystemInstruction() {
            return this.systemInstruction;
        }

        @NotNull
        public final List<Message> getContents() {
            return this.contents;
        }

        @Nullable
        public final GeminiGenerationConfig getGenerationConfig() {
            return this.generationConfig;
        }

        @Nullable
        public final List<GeminiTool> getTools() {
            return this.tools;
        }

        @Nullable
        public final GeminiToolConfig getToolConfig() {
            return this.toolConfig;
        }

        @Nullable
        public final SystemInstruction component1() {
            return this.systemInstruction;
        }

        @NotNull
        public final List<Message> component2() {
            return this.contents;
        }

        @Nullable
        public final GeminiGenerationConfig component3() {
            return this.generationConfig;
        }

        @Nullable
        public final List<GeminiTool> component4() {
            return this.tools;
        }

        @Nullable
        public final GeminiToolConfig component5() {
            return this.toolConfig;
        }

        @NotNull
        public final GeminiRequest copy(@Nullable SystemInstruction systemInstruction, @NotNull List<Message> contents, @Nullable GeminiGenerationConfig generationConfig, @Nullable List<? extends GeminiTool> tools2, @Nullable GeminiToolConfig toolConfig) {
            Intrinsics.checkNotNullParameter(contents, (String)"contents");
            return new GeminiRequest(systemInstruction, contents, generationConfig, tools2, toolConfig);
        }

        public static /* synthetic */ GeminiRequest copy$default(GeminiRequest geminiRequest, SystemInstruction systemInstruction, List list, GeminiGenerationConfig geminiGenerationConfig, List list2, GeminiToolConfig geminiToolConfig, int n, Object object) {
            if ((n & 1) != 0) {
                systemInstruction = geminiRequest.systemInstruction;
            }
            if ((n & 2) != 0) {
                list = geminiRequest.contents;
            }
            if ((n & 4) != 0) {
                geminiGenerationConfig = geminiRequest.generationConfig;
            }
            if ((n & 8) != 0) {
                list2 = geminiRequest.tools;
            }
            if ((n & 0x10) != 0) {
                geminiToolConfig = geminiRequest.toolConfig;
            }
            return geminiRequest.copy(systemInstruction, list, geminiGenerationConfig, list2, geminiToolConfig);
        }

        @NotNull
        public String toString() {
            return "GeminiRequest(systemInstruction=" + this.systemInstruction + ", contents=" + this.contents + ", generationConfig=" + this.generationConfig + ", tools=" + this.tools + ", toolConfig=" + this.toolConfig + ")";
        }

        public int hashCode() {
            int result2 = this.systemInstruction == null ? 0 : this.systemInstruction.hashCode();
            result2 = result2 * 31 + ((Object)this.contents).hashCode();
            result2 = result2 * 31 + (this.generationConfig == null ? 0 : this.generationConfig.hashCode());
            result2 = result2 * 31 + (this.tools == null ? 0 : ((Object)this.tools).hashCode());
            result2 = result2 * 31 + (this.toolConfig == null ? 0 : this.toolConfig.hashCode());
            return result2;
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof GeminiRequest)) {
                return false;
            }
            GeminiRequest geminiRequest = (GeminiRequest)other;
            if (!Intrinsics.areEqual((Object)this.systemInstruction, (Object)geminiRequest.systemInstruction)) {
                return false;
            }
            if (!Intrinsics.areEqual(this.contents, geminiRequest.contents)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.generationConfig, (Object)geminiRequest.generationConfig)) {
                return false;
            }
            if (!Intrinsics.areEqual(this.tools, geminiRequest.tools)) {
                return false;
            }
            return Intrinsics.areEqual((Object)this.toolConfig, (Object)geminiRequest.toolConfig);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001e\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0014\b\u0082\b\u0018\u00002\u00020\u0001B%\u0012\b\u0010\u0002\u001a\u0004\u0018\u00010\u0003\u0012\b\u0010\u0004\u001a\u0004\u0018\u00010\u0005\u0012\b\u0010\u0006\u001a\u0004\u0018\u00010\u0007\u00a2\u0006\u0004\b\b\u0010\tJ\u0010\u0010\u0012\u001a\u0004\u0018\u00010\u0003H\u00c6\u0003\u00a2\u0006\u0002\u0010\u000bJ\u0010\u0010\u0013\u001a\u0004\u0018\u00010\u0005H\u00c6\u0003\u00a2\u0006\u0002\u0010\u000eJ\u000b\u0010\u0014\u001a\u0004\u0018\u00010\u0007H\u00c6\u0003J2\u0010\u0015\u001a\u00020\u00002\n\b\u0002\u0010\u0002\u001a\u0004\u0018\u00010\u00032\n\b\u0002\u0010\u0004\u001a\u0004\u0018\u00010\u00052\n\b\u0002\u0010\u0006\u001a\u0004\u0018\u00010\u0007H\u00c6\u0001\u00a2\u0006\u0002\u0010\u0016J\u0014\u0010\u0017\u001a\u00020\u00032\b\u0010\u0018\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u0019\u001a\u00020\u0005H\u00d6\u0081\u0004J\n\u0010\u001a\u001a\u00020\u0007H\u00d6\u0081\u0004R\u001a\u0010\u0002\u001a\u0004\u0018\u00010\u00038\u0006X\u0087\u0004\u00a2\u0006\n\n\u0002\u0010\f\u001a\u0004\b\n\u0010\u000bR\u001a\u0010\u0004\u001a\u0004\u0018\u00010\u00058\u0006X\u0087\u0004\u00a2\u0006\n\n\u0002\u0010\u000f\u001a\u0004\b\r\u0010\u000eR\u0018\u0010\u0006\u001a\u0004\u0018\u00010\u00078\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0010\u0010\u0011\u00a8\u0006\u001b"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiThinkingConfig;", "", "includeThoughts", "", "thinkingBudget", "", "thinkingLevel", "", "<init>", "(Ljava/lang/Boolean;Ljava/lang/Integer;Ljava/lang/String;)V", "getIncludeThoughts", "()Ljava/lang/Boolean;", "Ljava/lang/Boolean;", "getThinkingBudget", "()Ljava/lang/Integer;", "Ljava/lang/Integer;", "getThinkingLevel", "()Ljava/lang/String;", "component1", "component2", "component3", "copy", "(Ljava/lang/Boolean;Ljava/lang/Integer;Ljava/lang/String;)Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiThinkingConfig;", "equals", "other", "hashCode", "toString", "aiplugin.core.aicore"})
    private static final class GeminiThinkingConfig {
        @SerializedName(value="includeThoughts")
        @Nullable
        private final Boolean includeThoughts;
        @SerializedName(value="thinkingBudget")
        @Nullable
        private final Integer thinkingBudget;
        @SerializedName(value="thinkingLevel")
        @Nullable
        private final String thinkingLevel;

        public GeminiThinkingConfig(@Nullable Boolean includeThoughts, @Nullable Integer thinkingBudget, @Nullable String thinkingLevel) {
            this.includeThoughts = includeThoughts;
            this.thinkingBudget = thinkingBudget;
            this.thinkingLevel = thinkingLevel;
        }

        @Nullable
        public final Boolean getIncludeThoughts() {
            return this.includeThoughts;
        }

        @Nullable
        public final Integer getThinkingBudget() {
            return this.thinkingBudget;
        }

        @Nullable
        public final String getThinkingLevel() {
            return this.thinkingLevel;
        }

        @Nullable
        public final Boolean component1() {
            return this.includeThoughts;
        }

        @Nullable
        public final Integer component2() {
            return this.thinkingBudget;
        }

        @Nullable
        public final String component3() {
            return this.thinkingLevel;
        }

        @NotNull
        public final GeminiThinkingConfig copy(@Nullable Boolean includeThoughts, @Nullable Integer thinkingBudget, @Nullable String thinkingLevel) {
            return new GeminiThinkingConfig(includeThoughts, thinkingBudget, thinkingLevel);
        }

        public static /* synthetic */ GeminiThinkingConfig copy$default(GeminiThinkingConfig geminiThinkingConfig, Boolean bl, Integer n, String string, int n2, Object object) {
            if ((n2 & 1) != 0) {
                bl = geminiThinkingConfig.includeThoughts;
            }
            if ((n2 & 2) != 0) {
                n = geminiThinkingConfig.thinkingBudget;
            }
            if ((n2 & 4) != 0) {
                string = geminiThinkingConfig.thinkingLevel;
            }
            return geminiThinkingConfig.copy(bl, n, string);
        }

        @NotNull
        public String toString() {
            return "GeminiThinkingConfig(includeThoughts=" + this.includeThoughts + ", thinkingBudget=" + this.thinkingBudget + ", thinkingLevel=" + this.thinkingLevel + ")";
        }

        public int hashCode() {
            int result2 = this.includeThoughts == null ? 0 : ((Object)this.includeThoughts).hashCode();
            result2 = result2 * 31 + (this.thinkingBudget == null ? 0 : ((Object)this.thinkingBudget).hashCode());
            result2 = result2 * 31 + (this.thinkingLevel == null ? 0 : this.thinkingLevel.hashCode());
            return result2;
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof GeminiThinkingConfig)) {
                return false;
            }
            GeminiThinkingConfig geminiThinkingConfig = (GeminiThinkingConfig)other;
            if (!Intrinsics.areEqual((Object)this.includeThoughts, (Object)geminiThinkingConfig.includeThoughts)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.thinkingBudget, (Object)geminiThinkingConfig.thinkingBudget)) {
                return false;
            }
            return Intrinsics.areEqual((Object)this.thinkingLevel, (Object)geminiThinkingConfig.thinkingLevel);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0016\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\b2\u0018\u00002\u00020\u0001B\t\b\u0004\u00a2\u0006\u0004\b\u0002\u0010\u0003\u0082\u0001\u0002\u0004\u0005\u00a8\u0006\u0006"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiTool;", "", "<init>", "()V", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiFunctionTools;", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GoogleSearchTool;", "aiplugin.core.aicore"})
    private static abstract sealed class GeminiTool
    permits GeminiFunctionTools, GoogleSearchTool {
        private GeminiTool() {
        }

        public /* synthetic */ GeminiTool(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0007\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u000e\n\u0000\b\u0082\b\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\t\u0010\b\u001a\u00020\u0003H\u00c6\u0003J\u0013\u0010\t\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u0003H\u00c6\u0001J\u0014\u0010\n\u001a\u00020\u000b2\b\u0010\f\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\r\u001a\u00020\u000eH\u00d6\u0081\u0004J\n\u0010\u000f\u001a\u00020\u0010H\u00d6\u0081\u0004R\u0016\u0010\u0002\u001a\u00020\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0006\u0010\u0007\u00a8\u0006\u0011"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiToolConfig;", "", "functionCallingConfig", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$FunctionCallingConfig;", "<init>", "(Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$FunctionCallingConfig;)V", "getFunctionCallingConfig", "()Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$FunctionCallingConfig;", "component1", "copy", "equals", "", "other", "hashCode", "", "toString", "", "aiplugin.core.aicore"})
    private static final class GeminiToolConfig {
        @SerializedName(value="function_calling_config")
        @NotNull
        private final FunctionCallingConfig functionCallingConfig;

        public GeminiToolConfig(@NotNull FunctionCallingConfig functionCallingConfig) {
            Intrinsics.checkNotNullParameter((Object)functionCallingConfig, (String)"functionCallingConfig");
            this.functionCallingConfig = functionCallingConfig;
        }

        @NotNull
        public final FunctionCallingConfig getFunctionCallingConfig() {
            return this.functionCallingConfig;
        }

        @NotNull
        public final FunctionCallingConfig component1() {
            return this.functionCallingConfig;
        }

        @NotNull
        public final GeminiToolConfig copy(@NotNull FunctionCallingConfig functionCallingConfig) {
            Intrinsics.checkNotNullParameter((Object)functionCallingConfig, (String)"functionCallingConfig");
            return new GeminiToolConfig(functionCallingConfig);
        }

        public static /* synthetic */ GeminiToolConfig copy$default(GeminiToolConfig geminiToolConfig, FunctionCallingConfig functionCallingConfig, int n, Object object) {
            if ((n & 1) != 0) {
                functionCallingConfig = geminiToolConfig.functionCallingConfig;
            }
            return geminiToolConfig.copy(functionCallingConfig);
        }

        @NotNull
        public String toString() {
            return "GeminiToolConfig(functionCallingConfig=" + this.functionCallingConfig + ")";
        }

        public int hashCode() {
            return this.functionCallingConfig.hashCode();
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof GeminiToolConfig)) {
                return false;
            }
            GeminiToolConfig geminiToolConfig = (GeminiToolConfig)other;
            return Intrinsics.areEqual((Object)this.functionCallingConfig, (Object)geminiToolConfig.functionCallingConfig);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0000\n\u0002\b\u0007\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u000e\n\u0000\b\u0082\b\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\t\u0010\b\u001a\u00020\u0003H\u00c6\u0003J\u0013\u0010\t\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u0003H\u00c6\u0001J\u0014\u0010\n\u001a\u00020\u000b2\b\u0010\f\u001a\u0004\u0018\u00010\u0003H\u00d6\u0083\u0004J\n\u0010\r\u001a\u00020\u000eH\u00d6\u0081\u0004J\n\u0010\u000f\u001a\u00020\u0010H\u00d6\u0081\u0004R\u0016\u0010\u0002\u001a\u00020\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0006\u0010\u0007\u00a8\u0006\u0011"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GoogleSearchTool;", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$GeminiTool;", "googleSearch", "", "<init>", "(Ljava/lang/Object;)V", "getGoogleSearch", "()Ljava/lang/Object;", "component1", "copy", "equals", "", "other", "hashCode", "", "toString", "", "aiplugin.core.aicore"})
    private static final class GoogleSearchTool
    extends GeminiTool {
        @SerializedName(value="google_search")
        @NotNull
        private final Object googleSearch;

        public GoogleSearchTool(@NotNull Object googleSearch) {
            Intrinsics.checkNotNullParameter((Object)googleSearch, (String)"googleSearch");
            super(null);
            this.googleSearch = googleSearch;
        }

        @NotNull
        public final Object getGoogleSearch() {
            return this.googleSearch;
        }

        @NotNull
        public final Object component1() {
            return this.googleSearch;
        }

        @NotNull
        public final GoogleSearchTool copy(@NotNull Object googleSearch) {
            Intrinsics.checkNotNullParameter((Object)googleSearch, (String)"googleSearch");
            return new GoogleSearchTool(googleSearch);
        }

        public static /* synthetic */ GoogleSearchTool copy$default(GoogleSearchTool googleSearchTool, Object object, int n, Object object2) {
            if ((n & 1) != 0) {
                object = googleSearchTool.googleSearch;
            }
            return googleSearchTool.copy(object);
        }

        @NotNull
        public String toString() {
            return "GoogleSearchTool(googleSearch=" + this.googleSearch + ")";
        }

        public int hashCode() {
            return this.googleSearch.hashCode();
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof GoogleSearchTool)) {
                return false;
            }
            GoogleSearchTool googleSearchTool = (GoogleSearchTool)other;
            return Intrinsics.areEqual((Object)this.googleSearch, (Object)googleSearchTool.googleSearch);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00002\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0010$\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010 \n\u0002\b\r\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0002\b\u0002\b\u0082\b\u0018\u00002\u00020\u0001B1\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0012\u0010\u0004\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00060\u0005\u0012\f\u0010\u0007\u001a\b\u0012\u0004\u0012\u00020\u00030\b\u00a2\u0006\u0004\b\t\u0010\nJ\t\u0010\u0011\u001a\u00020\u0003H\u00c6\u0003J\u0015\u0010\u0012\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00060\u0005H\u00c6\u0003J\u000f\u0010\u0013\u001a\b\u0012\u0004\u0012\u00020\u00030\bH\u00c6\u0003J9\u0010\u0014\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\u0014\b\u0002\u0010\u0004\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00060\u00052\u000e\b\u0002\u0010\u0007\u001a\b\u0012\u0004\u0012\u00020\u00030\bH\u00c6\u0001J\u0014\u0010\u0015\u001a\u00020\u00162\b\u0010\u0017\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u0018\u001a\u00020\u0019H\u00d6\u0081\u0004J\n\u0010\u001a\u001a\u00020\u0003H\u00d6\u0081\u0004R\u0016\u0010\u0002\u001a\u00020\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000b\u0010\fR\"\u0010\u0004\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00060\u00058\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\r\u0010\u000eR\u001c\u0010\u0007\u001a\b\u0012\u0004\u0012\u00020\u00030\b8\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000f\u0010\u0010\u00a8\u0006\u001b"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$Parameters;", "", "type", "", "properties", "", "Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$Property;", "required", "", "<init>", "(Ljava/lang/String;Ljava/util/Map;Ljava/util/List;)V", "getType", "()Ljava/lang/String;", "getProperties", "()Ljava/util/Map;", "getRequired", "()Ljava/util/List;", "component1", "component2", "component3", "copy", "equals", "", "other", "hashCode", "", "toString", "aiplugin.core.aicore"})
    private static final class Parameters {
        @SerializedName(value="type")
        @NotNull
        private final String type;
        @SerializedName(value="properties")
        @NotNull
        private final Map<String, Property> properties;
        @SerializedName(value="required")
        @NotNull
        private final List<String> required;

        public Parameters(@NotNull String type2, @NotNull Map<String, Property> properties, @NotNull List<String> required) {
            Intrinsics.checkNotNullParameter((Object)type2, (String)"type");
            Intrinsics.checkNotNullParameter(properties, (String)"properties");
            Intrinsics.checkNotNullParameter(required, (String)"required");
            this.type = type2;
            this.properties = properties;
            this.required = required;
        }

        @NotNull
        public final String getType() {
            return this.type;
        }

        @NotNull
        public final Map<String, Property> getProperties() {
            return this.properties;
        }

        @NotNull
        public final List<String> getRequired() {
            return this.required;
        }

        @NotNull
        public final String component1() {
            return this.type;
        }

        @NotNull
        public final Map<String, Property> component2() {
            return this.properties;
        }

        @NotNull
        public final List<String> component3() {
            return this.required;
        }

        @NotNull
        public final Parameters copy(@NotNull String type2, @NotNull Map<String, Property> properties, @NotNull List<String> required) {
            Intrinsics.checkNotNullParameter((Object)type2, (String)"type");
            Intrinsics.checkNotNullParameter(properties, (String)"properties");
            Intrinsics.checkNotNullParameter(required, (String)"required");
            return new Parameters(type2, properties, required);
        }

        public static /* synthetic */ Parameters copy$default(Parameters parameters, String string, Map map2, List list, int n, Object object) {
            if ((n & 1) != 0) {
                string = parameters.type;
            }
            if ((n & 2) != 0) {
                map2 = parameters.properties;
            }
            if ((n & 4) != 0) {
                list = parameters.required;
            }
            return parameters.copy(string, map2, list);
        }

        @NotNull
        public String toString() {
            return "Parameters(type=" + this.type + ", properties=" + this.properties + ", required=" + this.required + ")";
        }

        public int hashCode() {
            int result2 = this.type.hashCode();
            result2 = result2 * 31 + ((Object)this.properties).hashCode();
            result2 = result2 * 31 + ((Object)this.required).hashCode();
            return result2;
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof Parameters)) {
                return false;
            }
            Parameters parameters = (Parameters)other;
            if (!Intrinsics.areEqual((Object)this.type, (Object)parameters.type)) {
                return false;
            }
            if (!Intrinsics.areEqual(this.properties, parameters.properties)) {
                return false;
            }
            return Intrinsics.areEqual(this.required, parameters.required);
        }
    }

    /*
     * Illegal identifiers - consider using --renameillegalidents true
     */
    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00002\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0010 \n\u0002\b\u0002\n\u0002\u0010$\n\u0002\b\u0015\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0002\b\u0002\b\u0082\b\u0018\u00002\u00020\u0001BY\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\b\u0010\u0004\u001a\u0004\u0018\u00010\u0003\u0012\u000e\u0010\u0005\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u0006\u0012\b\u0010\u0007\u001a\u0004\u0018\u00010\u0000\u0012\u0014\u0010\b\u001a\u0010\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u0000\u0018\u00010\t\u0012\u000e\u0010\n\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u0006\u00a2\u0006\u0004\b\u000b\u0010\fJ\t\u0010\u0017\u001a\u00020\u0003H\u00c6\u0003J\u000b\u0010\u0018\u001a\u0004\u0018\u00010\u0003H\u00c6\u0003J\u0011\u0010\u0019\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u0006H\u00c6\u0003J\u000b\u0010\u001a\u001a\u0004\u0018\u00010\u0000H\u00c6\u0003J\u0017\u0010\u001b\u001a\u0010\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u0000\u0018\u00010\tH\u00c6\u0003J\u0011\u0010\u001c\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u0006H\u00c6\u0003Jg\u0010\u001d\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\n\b\u0002\u0010\u0004\u001a\u0004\u0018\u00010\u00032\u0010\b\u0002\u0010\u0005\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u00062\n\b\u0002\u0010\u0007\u001a\u0004\u0018\u00010\u00002\u0016\b\u0002\u0010\b\u001a\u0010\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u0000\u0018\u00010\t2\u0010\b\u0002\u0010\n\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u0006H\u00c6\u0001J\u0014\u0010\u001e\u001a\u00020\u001f2\b\u0010 \u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010!\u001a\u00020\"H\u00d6\u0081\u0004J\n\u0010#\u001a\u00020\u0003H\u00d6\u0081\u0004R\u0016\u0010\u0002\u001a\u00020\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\r\u0010\u000eR\u0018\u0010\u0004\u001a\u0004\u0018\u00010\u00038\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000f\u0010\u000eR\u001e\u0010\u0005\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u00068\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0010\u0010\u0011R\u0018\u0010\u0007\u001a\u0004\u0018\u00010\u00008\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0012\u0010\u0013R$\u0010\b\u001a\u0010\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u0000\u0018\u00010\t8\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0014\u0010\u0015R\u001e\u0010\n\u001a\n\u0012\u0004\u0012\u00020\u0003\u0018\u00010\u00068\u0006X\u0087\u0004\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0016\u0010\u0011\u00a8\u0006$"}, d2={"Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$Property;", "", "type", "", "description", "enum", "", "items", "properties", "", "required", "<init>", "(Ljava/lang/String;Ljava/lang/String;Ljava/util/List;Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$Property;Ljava/util/Map;Ljava/util/List;)V", "getType", "()Ljava/lang/String;", "getDescription", "getEnum", "()Ljava/util/List;", "getItems", "()Lcom/android/studio/ml/aistudio/GeminiApiTypeEncoder$Property;", "getProperties", "()Ljava/util/Map;", "getRequired", "component1", "component2", "component3", "component4", "component5", "component6", "copy", "equals", "", "other", "hashCode", "", "toString", "aiplugin.core.aicore"})
    private static final class Property {
        @SerializedName(value="type")
        @NotNull
        private final String type;
        @SerializedName(value="description")
        @Nullable
        private final String description;
        @SerializedName(value="enum")
        @Nullable
        private final List<String> enum;
        @SerializedName(value="items")
        @Nullable
        private final Property items;
        @SerializedName(value="properties")
        @Nullable
        private final Map<String, Property> properties;
        @SerializedName(value="required")
        @Nullable
        private final List<String> required;

        public Property(@NotNull String type2, @Nullable String description, @Nullable List<String> list, @Nullable Property items2, @Nullable Map<String, Property> properties, @Nullable List<String> required) {
            Intrinsics.checkNotNullParameter((Object)type2, (String)"type");
            this.type = type2;
            this.description = description;
            this.enum = list;
            this.items = items2;
            this.properties = properties;
            this.required = required;
        }

        @NotNull
        public final String getType() {
            return this.type;
        }

        @Nullable
        public final String getDescription() {
            return this.description;
        }

        @Nullable
        public final List<String> getEnum() {
            return this.enum;
        }

        @Nullable
        public final Property getItems() {
            return this.items;
        }

        @Nullable
        public final Map<String, Property> getProperties() {
            return this.properties;
        }

        @Nullable
        public final List<String> getRequired() {
            return this.required;
        }

        @NotNull
        public final String component1() {
            return this.type;
        }

        @Nullable
        public final String component2() {
            return this.description;
        }

        @Nullable
        public final List<String> component3() {
            return this.enum;
        }

        @Nullable
        public final Property component4() {
            return this.items;
        }

        @Nullable
        public final Map<String, Property> component5() {
            return this.properties;
        }

        @Nullable
        public final List<String> component6() {
            return this.required;
        }

        @NotNull
        public final Property copy(@NotNull String type2, @Nullable String description, @Nullable List<String> list, @Nullable Property items2, @Nullable Map<String, Property> properties, @Nullable List<String> required) {
            Intrinsics.checkNotNullParameter((Object)type2, (String)"type");
            return new Property(type2, description, list, items2, properties, required);
        }

        public static /* synthetic */ Property copy$default(Property property, String string, String string2, List list, Property property2, Map map2, List list2, int n, Object object) {
            if ((n & 1) != 0) {
                string = property.type;
            }
            if ((n & 2) != 0) {
                string2 = property.description;
            }
            if ((n & 4) != 0) {
                list = property.enum;
            }
            if ((n & 8) != 0) {
                property2 = property.items;
            }
            if ((n & 0x10) != 0) {
                map2 = property.properties;
            }
            if ((n & 0x20) != 0) {
                list2 = property.required;
            }
            return property.copy(string, string2, list, property2, map2, list2);
        }

        @NotNull
        public String toString() {
            return "Property(type=" + this.type + ", description=" + this.description + ", enum=" + this.enum + ", items=" + this.items + ", properties=" + this.properties + ", required=" + this.required + ")";
        }

        public int hashCode() {
            int result2 = this.type.hashCode();
            result2 = result2 * 31 + (this.description == null ? 0 : this.description.hashCode());
            result2 = result2 * 31 + (this.enum == null ? 0 : ((Object)this.enum).hashCode());
            result2 = result2 * 31 + (this.items == null ? 0 : this.items.hashCode());
            result2 = result2 * 31 + (this.properties == null ? 0 : ((Object)this.properties).hashCode());
            result2 = result2 * 31 + (this.required == null ? 0 : ((Object)this.required).hashCode());
            return result2;
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof Property)) {
                return false;
            }
            Property property = (Property)other;
            if (!Intrinsics.areEqual((Object)this.type, (Object)property.type)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.description, (Object)property.description)) {
                return false;
            }
            if (!Intrinsics.areEqual(this.enum, property.enum)) {
                return false;
            }
            if (!Intrinsics.areEqual((Object)this.items, (Object)property.items)) {
                return false;
            }
            if (!Intrinsics.areEqual(this.properties, property.properties)) {
                return false;
            }
            return Intrinsics.areEqual(this.required, property.required);
        }
    }
}


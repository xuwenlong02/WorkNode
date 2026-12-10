/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.codegenie.common.deveco.login.TokenManager
 *  com.huawei.codegenie.common.util.EnvPropertiesKey
 *  com.huawei.codegenie.common.util.EnvUtils
 *  com.huawei.codegenie.common.util.JsonUtil
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.Service$Level
 *  com.intellij.openapi.project.Project
 *  dev.langchain4j.data.embedding.Embedding
 *  dev.langchain4j.http.client.HttpMethod
 *  dev.langchain4j.http.client.HttpRequest
 *  dev.langchain4j.http.client.SuccessfulHttpResponse
 *  dev.langchain4j.http.client.jdk.JdkHttpClient
 *  dev.langchain4j.store.embedding.CosineSimilarity
 *  lombok.Generated
 *  org.apache.commons.collections.CollectionUtils
 *  org.apache.commons.lang3.StringUtils
 *  org.intellij.markdown.IElementType
 *  org.intellij.markdown.MarkdownElementTypes
 *  org.intellij.markdown.MarkdownParsingException
 *  org.intellij.markdown.ast.ASTNode
 *  org.intellij.markdown.flavours.MarkdownFlavourDescriptor
 *  org.intellij.markdown.flavours.gfm.GFMFlavourDescriptor
 *  org.intellij.markdown.flavours.gfm.GFMTokenTypes
 *  org.intellij.markdown.parser.MarkdownParser
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.service;

import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.codegenie.common.deveco.login.TokenManager;
import com.huawei.codegenie.common.util.EnvPropertiesKey;
import com.huawei.codegenie.common.util.EnvUtils;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.infrastructure.llm.model.dto.BigSearchResponse;
import com.huawei.codegenie.infrastructure.memorysystem.model.EmbeddingModel;
import com.huawei.codegenie.infrastructure.memorysystem.model.impl.LocalEmbeddingModel;
import com.huawei.codegenie.infrastructure.utils.AssertUtil;
import com.huawei.codegenie.infrastructure.utils.proxy.ProxyConfiguratorFactory;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.project.Project;
import dev.langchain4j.data.embedding.Embedding;
import dev.langchain4j.http.client.HttpMethod;
import dev.langchain4j.http.client.HttpRequest;
import dev.langchain4j.http.client.SuccessfulHttpResponse;
import dev.langchain4j.http.client.jdk.JdkHttpClient;
import dev.langchain4j.store.embedding.CosineSimilarity;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.TreeMap;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentMap;
import java.util.concurrent.atomic.AtomicInteger;
import lombok.Generated;
import org.apache.commons.collections.CollectionUtils;
import org.apache.commons.lang3.StringUtils;
import org.intellij.markdown.IElementType;
import org.intellij.markdown.MarkdownElementTypes;
import org.intellij.markdown.MarkdownParsingException;
import org.intellij.markdown.ast.ASTNode;
import org.intellij.markdown.flavours.MarkdownFlavourDescriptor;
import org.intellij.markdown.flavours.gfm.GFMFlavourDescriptor;
import org.intellij.markdown.flavours.gfm.GFMTokenTypes;
import org.intellij.markdown.parser.MarkdownParser;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Service(value={Service.Level.PROJECT})
public final class XiaoYiRagToolService {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(XiaoYiRagToolService.class);
    private static final double COSINE_SIMILARITY_THRESHOLD = 0.65;
    private static final int MAX_RANKING_LIST_SIZE = 20;
    private static final int MIN_CELL_NODE_TEXT_LENGTH = 5;
    private final EmbeddingModel embeddingModel;
    private final ConcurrentMap<String, List<BigSearchResponse.LlmRanking>> ragRetrievedContentCache = new ConcurrentHashMap<String, List<BigSearchResponse.LlmRanking>>();

    private XiaoYiRagToolService() {
        this.embeddingModel = new LocalEmbeddingModel();
    }

    public static XiaoYiRagToolService getInstance(@NotNull Project project) {
        if (project == null) {
            XiaoYiRagToolService.$$$reportNull$$$0(0);
        }
        return (XiaoYiRagToolService)project.getService(XiaoYiRagToolService.class);
    }

    public void removeBigSearchRecord(@NotNull String chatId) {
        if (chatId == null) {
            XiaoYiRagToolService.$$$reportNull$$$0(1);
        }
        this.ragRetrievedContentCache.remove(chatId);
    }

    public BigSearchResponse getBigSearchResponse(@NotNull String chatId, @NotNull String question) {
        if (chatId == null) {
            XiaoYiRagToolService.$$$reportNull$$$0(2);
        }
        if (question == null) {
            XiaoYiRagToolService.$$$reportNull$$$0(3);
        }
        JdkHttpClient jdkHttpClient = ProxyConfiguratorFactory.buildConfig().generateBuilder().connectTimeout(Duration.ofSeconds(5L)).build();
        HttpRequest request = XiaoYiRagToolService.buildRequest(chatId, question);
        SuccessfulHttpResponse httpResponse = jdkHttpClient.execute(request);
        AssertUtil.ensureEqual(200, httpResponse.statusCode(), "request from BigSearch failed", new Object[0]);
        String response = httpResponse.body();
        BigSearchResponse bigSearchResponse = (BigSearchResponse)JsonUtil.parseObject((String)response, BigSearchResponse.class);
        if (this.validateBigSearchResponse(bigSearchResponse)) {
            this.ragRetrievedContentCache.computeIfAbsent(chatId, k -> new ArrayList()).addAll(bigSearchResponse.getBody().getRankingList());
        }
        return bigSearchResponse;
    }

    private static HttpRequest buildRequest(String chatId, String question) {
        return HttpRequest.builder().addHeader("Authorization", new String[]{TokenManager.getInstance().getAccessToken()}).addHeader("Chat-Id", new String[]{chatId}).url(EnvUtils.getProperty((EnvPropertiesKey)EnvPropertiesKey.XIAOYI_BIGSEARCH_URL)).method(HttpMethod.POST).body(JSONObject.of((String)"question", (Object)question).toJSONString(new JSONWriter.Feature[0])).build();
    }

    private boolean validateBigSearchResponse(BigSearchResponse response) {
        BigSearchResponse.BigSearchRespBody body = response.getBody();
        if (response.getCode() != 200 || body == null) {
            return false;
        }
        if (StringUtils.isEmpty((CharSequence)body.getCode())) {
            log.warn("response body is empty");
            return false;
        }
        if (CollectionUtils.isEmpty(body.getRankingList())) {
            log.warn("ranking list is empty");
            return false;
        }
        return true;
    }

    private List<Float> embed(String text) {
        return this.embeddingModel.getEmbedVector(text);
    }

    private Embedding embedding(String text) {
        return Embedding.from(this.embed(text));
    }

    public Optional<String> decorateReferenceLinks(@NotNull String chatId, @NotNull String content) {
        List rankingList;
        if (chatId == null) {
            XiaoYiRagToolService.$$$reportNull$$$0(4);
        }
        if (content == null) {
            XiaoYiRagToolService.$$$reportNull$$$0(5);
        }
        if (CollectionUtils.isEmpty((Collection)(rankingList = (List)this.ragRetrievedContentCache.get(chatId)))) {
            return Optional.empty();
        }
        List<ASTNode> nodes = XiaoYiRagToolService.parseMarkdownNodes(content);
        if (CollectionUtils.isEmpty(nodes)) {
            return Optional.empty();
        }
        HashMap<Integer, Embedding> rankingEmbeddingMap = this.embeddingRankingList(rankingList);
        TreeMap referenceIndexMap = new TreeMap();
        TreeMap<Integer, String> referencesToInsert = new TreeMap<Integer, String>();
        ArrayList<SggLink> sggLinkList = new ArrayList<SggLink>();
        AtomicInteger cursor = new AtomicInteger(1);
        for (ASTNode node : nodes) {
            Map<Integer, Double> referenceDistanceMap = this.calculateNodeSimilarityWithRankingList(content, node, rankingEmbeddingMap);
            if (referenceDistanceMap.isEmpty()) continue;
            StringBuilder referenceIndexToInsertSb = new StringBuilder();
            referenceDistanceMap.entrySet().stream().sorted(Map.Entry.comparingByValue().reversed()).limit(2L).toList().forEach(entry -> {
                int i = (Integer)entry.getKey();
                Integer sequenceIndex = referenceIndexMap.putIfAbsent(i, cursor.get());
                if (sequenceIndex == null) {
                    sequenceIndex = cursor.getAndIncrement();
                    SggLink sggLink = SggLink.builder().index(sequenceIndex).name(((BigSearchResponse.LlmRanking)rankingList.get(i)).getTitle()).href(((BigSearchResponse.LlmRanking)rankingList.get(i)).getUrl()).build();
                    sggLinkList.add(sggLink);
                }
                referenceIndexToInsertSb.append(String.format(Locale.ROOT, "<rsup>%d</rsup>", sequenceIndex));
            });
            if (referenceIndexToInsertSb.isEmpty()) continue;
            referencesToInsert.put(node.getEndOffset(), referenceIndexToInsertSb.toString());
        }
        return this.insertReferenceLinks(content, referencesToInsert, sggLinkList);
    }

    private Optional<String> insertReferenceLinks(@NotNull String content, TreeMap<Integer, String> referencesToInsert, List<SggLink> sggLinkList) {
        if (content == null) {
            XiaoYiRagToolService.$$$reportNull$$$0(6);
        }
        if (referencesToInsert.isEmpty() || StringUtils.isEmpty((CharSequence)content)) {
            return Optional.empty();
        }
        StringBuilder sb = new StringBuilder(content);
        int length = content.length();
        for (Map.Entry entry : referencesToInsert.descendingMap().entrySet()) {
            int offset = (Integer)entry.getKey();
            String strToInsert = (String)entry.getValue();
            if (offset >= 0 && offset <= length) {
                sb.insert(offset, strToInsert);
                continue;
            }
            log.warn("offset in invalid");
        }
        if (CollectionUtils.isNotEmpty(sggLinkList)) {
            sb.append("\n[sggLinks]").append(JSONObject.toJSONString(sggLinkList, (JSONWriter.Feature[])new JSONWriter.Feature[0])).append("[/sggLinks]");
            return Optional.of(sb.toString());
        }
        return Optional.empty();
    }

    private static List<ASTNode> parseMarkdownNodes(@NotNull String content) {
        if (content == null) {
            XiaoYiRagToolService.$$$reportNull$$$0(7);
        }
        try {
            ArrayList<ASTNode> nodes = new ArrayList<ASTNode>();
            GFMFlavourDescriptor markdownFlavourDescriptor = new GFMFlavourDescriptor();
            MarkdownParser markdownParser = new MarkdownParser((MarkdownFlavourDescriptor)markdownFlavourDescriptor);
            ASTNode parsedTree = markdownParser.buildMarkdownTreeFromString(content);
            XiaoYiRagToolService.traverseNode(parsedTree, nodes);
            return nodes;
        }
        catch (MarkdownParsingException e) {
            log.warn("parse content as markdown failed.");
            return List.of();
        }
    }

    private static void traverseNode(ASTNode node, List<ASTNode> wantedNodes) {
        if (node == null) {
            return;
        }
        IElementType elementType = node.getType();
        if (MarkdownElementTypes.PARAGRAPH.equals(elementType) || GFMTokenTypes.CELL.equals(elementType)) {
            wantedNodes.add(node);
            return;
        }
        for (ASTNode child : node.getChildren()) {
            XiaoYiRagToolService.traverseNode(child, wantedNodes);
        }
    }

    private HashMap<Integer, Embedding> embeddingRankingList(List<BigSearchResponse.LlmRanking> rankingList) {
        HashMap<Integer, Embedding> rankingEmbeddingMap = new HashMap<Integer, Embedding>();
        for (int i = 0; i < rankingList.size(); ++i) {
            String content = rankingList.get(i).getContent();
            if (StringUtils.isBlank((CharSequence)content)) continue;
            Embedding rankingEmbedding = this.embedding(content);
            if (rankingEmbedding.dimension() > 0) {
                rankingEmbeddingMap.put(i, rankingEmbedding);
            }
            if (rankingEmbeddingMap.size() >= 20) break;
        }
        return rankingEmbeddingMap;
    }

    private Map<Integer, Double> calculateNodeSimilarityWithRankingList(@NotNull String content, ASTNode node, HashMap<Integer, Embedding> rankingEmbeddingMap) {
        if (content == null) {
            XiaoYiRagToolService.$$$reportNull$$$0(8);
        }
        HashMap<Integer, Double> referenceDistanceMap = new HashMap<Integer, Double>();
        String nodeText = content.substring(node.getStartOffset(), node.getEndOffset());
        if (node.getType() == GFMTokenTypes.CELL && (StringUtils.isEmpty((CharSequence)nodeText) || nodeText.length() < 5)) {
            log.warn("skip short text in cell: {}", (Object)nodeText);
            return referenceDistanceMap;
        }
        Embedding contentEmbedding = this.embedding(nodeText);
        for (int i = 0; i < rankingEmbeddingMap.size(); ++i) {
            double cosineSimilarity;
            double d = cosineSimilarity = rankingEmbeddingMap.get(i).dimension() != contentEmbedding.dimension() ? 0.0 : CosineSimilarity.between((Embedding)rankingEmbeddingMap.get(i), (Embedding)contentEmbedding);
            if (!(cosineSimilarity > 0.65)) continue;
            referenceDistanceMap.put(i, cosineSimilarity);
        }
        return referenceDistanceMap;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "project";
                break;
            }
            case 1: 
            case 2: 
            case 4: {
                objectArray2 = objectArray3;
                objectArray3[0] = "chatId";
                break;
            }
            case 3: {
                objectArray2 = objectArray3;
                objectArray3[0] = "question";
                break;
            }
            case 5: 
            case 6: 
            case 7: 
            case 8: {
                objectArray2 = objectArray3;
                objectArray3[0] = "content";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/infrastructure/service/XiaoYiRagToolService";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "getInstance";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "removeBigSearchRecord";
                break;
            }
            case 2: 
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "getBigSearchResponse";
                break;
            }
            case 4: 
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "decorateReferenceLinks";
                break;
            }
            case 6: {
                objectArray = objectArray2;
                objectArray2[2] = "insertReferenceLinks";
                break;
            }
            case 7: {
                objectArray = objectArray2;
                objectArray2[2] = "parseMarkdownNodes";
                break;
            }
            case 8: {
                objectArray = objectArray2;
                objectArray2[2] = "calculateNodeSimilarityWithRankingList";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }

    private static class SggLink {
        private int index;
        private String name;
        private String href;

        @Generated
        SggLink(int index, String name, String href) {
            this.index = index;
            this.name = name;
            this.href = href;
        }

        @Generated
        public static SggLinkBuilder builder() {
            return new SggLinkBuilder();
        }

        @Generated
        public int getIndex() {
            return this.index;
        }

        @Generated
        public String getName() {
            return this.name;
        }

        @Generated
        public String getHref() {
            return this.href;
        }

        @Generated
        public void setIndex(int index) {
            this.index = index;
        }

        @Generated
        public void setName(String name) {
            this.name = name;
        }

        @Generated
        public void setHref(String href) {
            this.href = href;
        }

        @Generated
        public boolean equals(Object o) {
            if (o == this) {
                return true;
            }
            if (!(o instanceof SggLink)) {
                return false;
            }
            SggLink other = (SggLink)o;
            if (!other.canEqual(this)) {
                return false;
            }
            if (this.getIndex() != other.getIndex()) {
                return false;
            }
            String this$name = this.getName();
            String other$name = other.getName();
            if (this$name == null ? other$name != null : !this$name.equals(other$name)) {
                return false;
            }
            String this$href = this.getHref();
            String other$href = other.getHref();
            return !(this$href == null ? other$href != null : !this$href.equals(other$href));
        }

        @Generated
        protected boolean canEqual(Object other) {
            return other instanceof SggLink;
        }

        @Generated
        public int hashCode() {
            int PRIME = 59;
            int result = 1;
            result = result * 59 + this.getIndex();
            String $name = this.getName();
            result = result * 59 + ($name == null ? 43 : $name.hashCode());
            String $href = this.getHref();
            result = result * 59 + ($href == null ? 43 : $href.hashCode());
            return result;
        }

        @Generated
        public String toString() {
            return "XiaoYiRagToolService.SggLink(index=" + this.getIndex() + ", name=" + this.getName() + ", href=" + this.getHref() + ")";
        }

        @Generated
        public static class SggLinkBuilder {
            @Generated
            private int index;
            @Generated
            private String name;
            @Generated
            private String href;

            @Generated
            SggLinkBuilder() {
            }

            @Generated
            public SggLinkBuilder index(int index) {
                this.index = index;
                return this;
            }

            @Generated
            public SggLinkBuilder name(String name) {
                this.name = name;
                return this;
            }

            @Generated
            public SggLinkBuilder href(String href) {
                this.href = href;
                return this;
            }

            @Generated
            public SggLink build() {
                return new SggLink(this.index, this.name, this.href);
            }

            @Generated
            public String toString() {
                return "XiaoYiRagToolService.SggLink.SggLinkBuilder(index=" + this.index + ", name=" + this.name + ", href=" + this.href + ")";
            }
        }
    }
}


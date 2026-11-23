/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.segmenter.core.DocumentSegmenter
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.rag.service;

import com.huawei.deveco.rag.common.RAGError;
import com.huawei.deveco.rag.common.RAGException;
import com.huawei.deveco.rag.common.enums.ONNXPerformanceMode;
import com.huawei.deveco.rag.framework.SingletonContainer;
import com.huawei.deveco.rag.framework.annotations.Singleton;
import com.huawei.deveco.rag.model.po.DocumentRecord;
import com.huawei.deveco.rag.model.repository.ONNXConfigurator;
import com.huawei.deveco.rag.model.vectorization.FileVectorization;
import com.huawei.deveco.rag.model.vectorization.Vector;
import com.huawei.deveco.rag.store.VectorStore;
import com.huawei.deveco.rag.store.impl.LocalDocumentStore;
import com.huawei.deveco.rag.ui.persistence.RagConfigConfigurator;
import com.huawei.deveco.rag.utils.FileUtil;
import com.huawei.deveco.rag.utils.HashUtil;
import com.huawei.deveco.rag.utils.ONNXConfiguratorFactory;
import com.huawei.deveco.rag.vectorization.Vectorization;
import com.huawei.deveco.rag.vectorization.impl.VESOVectorization;
import com.huawei.deveco.segmenter.core.DocumentSegmenter;
import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Singleton
public class RAGService {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(RAGService.class);
    private static final float VECTOR_SIMILARITY_THRESHOLD = 0.5f;
    private static final int LOCAL_STORE_BATCH = 50;

    private RAGService() {
    }

    public void saveExternalDocument(String knowledgeRepo, String messageId, List<File> fileList) {
        long startTime = System.currentTimeMillis();
        try (Vectorization<Vector> vectorization = this.initializeVectorizationModel();){
            DocumentSegmenter documentSegmenter = new DocumentSegmenter();
            int segmentCount = 0;
            for (File file : fileList) {
                List segmentList = documentSegmenter.segment(file.getCanonicalPath());
                segmentCount += segmentList.size();
                this.embeddingAndBatchStore(vectorization, messageId, new FileVectorization(knowledgeRepo, file, segmentList));
            }
            log.info("Total segment count: {}, messageID: {}, cost time: {}", new Object[]{segmentCount, messageId, System.currentTimeMillis() - startTime});
        }
        catch (RAGException e) {
            log.warn("Failed to saveExternalDocument, RAGException occurred, cause: {}", (Object)e.getMessage());
        }
        catch (IOException e) {
            log.warn("Failed to saveExternalDocument, IOException occurred, cause: {}", (Object)e.getMessage());
        }
    }

    private Vectorization<Vector> initializeVectorizationModel() {
        int onnxConfigureMode = RagConfigConfigurator.getInstance().getState().getOnnxConfigMode();
        ONNXConfigurator configurator = ONNXConfiguratorFactory.createConfigurator(ONNXPerformanceMode.fromValue(onnxConfigureMode));
        Vectorization vectorization = SingletonContainer.getInstance(VESOVectorization.class, new Object[0]);
        vectorization.loadModel(configurator);
        return vectorization;
    }

    private void embeddingAndBatchStore(Vectorization<?> embedding, String messageId, FileVectorization fileVectorization) {
        ArrayList<DocumentRecord> localStoreDocList = new ArrayList<DocumentRecord>(500);
        List<String> segmentList = fileVectorization.getSegmentList();
        String knowledgeRepo = fileVectorization.getKnowledgeRepo();
        File file = fileVectorization.getFile();
        for (String segment : segmentList) {
            DocumentRecord documentRecord = DocumentRecord.builder().knowledgeRepo(knowledgeRepo).chunkUid(HashUtil.sha256(segment)).chunkText(segment).chunkEmbedding(((Vector)embedding.embedding(segment)).getVector()).fileName(file.getName()).filePath(FileUtil.getCanonicalPath(file)).chunkMetadata(segment.substring(0, Math.min(10, segment.length()))).build();
            localStoreDocList.add(documentRecord);
            if (localStoreDocList.size() % 50 == 0 && Thread.currentThread().isInterrupted()) {
                throw new RAGException(RAGError.WEBSOCKET_ERROR, "Local store interrupt");
            }
            if (localStoreDocList.size() < 500) continue;
            SingletonContainer.getInstance(LocalDocumentStore.class, new Object[0]).store(messageId, (List<DocumentRecord>)localStoreDocList);
            localStoreDocList.clear();
        }
        if (!localStoreDocList.isEmpty()) {
            SingletonContainer.getInstance(LocalDocumentStore.class, new Object[0]).store(messageId, (List<DocumentRecord>)localStoreDocList);
            localStoreDocList.clear();
        }
    }

    public List<String> queryMostSimilarContent(String content, int topK, List<String> knowledgeBaseList, Float upperBound) {
        List<String> list;
        block8: {
            Vectorization<Vector> vectorization = this.initializeVectorizationModel();
            try {
                Vector queryVector = vectorization.embedding(content);
                List<DocumentRecord> similarVectors = SingletonContainer.getInstance(LocalDocumentStore.class, new Object[0]).search(queryVector, topK, knowledgeBaseList, upperBound);
                list = similarVectors.stream().map(DocumentRecord::getChunkText).collect(Collectors.toList());
                if (vectorization == null) break block8;
            }
            catch (Throwable throwable) {
                try {
                    if (vectorization != null) {
                        try {
                            vectorization.close();
                        }
                        catch (Throwable throwable2) {
                            throwable.addSuppressed(throwable2);
                        }
                    }
                    throw throwable;
                }
                catch (RAGException e) {
                    log.warn("Failed to queryMostSimilarContent, RAGException occurred, cause: {}", (Object)e.getMessage());
                    return List.of();
                }
            }
            vectorization.close();
        }
        return list;
    }

    public List<String> queryMostSimilarContent(String content, int topK, List<String> knowledgeBaseList) {
        return this.queryMostSimilarContent(content, topK, knowledgeBaseList, Float.valueOf(0.5f));
    }

    public void deleteVectors(String messageId, List<String> repoList, List<String> fileNameList) {
        try {
            VectorStore localVectorStore = SingletonContainer.getInstance(LocalDocumentStore.class, new Object[0]);
            localVectorStore.delete(messageId, repoList, fileNameList);
        }
        catch (RAGException e) {
            log.warn("Failed to delete vectors, RAGException occurred, cause: {}", (Object)e.getMessage());
        }
    }

    public void updateKnowledgeBaseName(String originalName, String newName) {
        try {
            VectorStore localVectorStore = SingletonContainer.getInstance(LocalDocumentStore.class, new Object[0]);
            localVectorStore.updateRepoName(originalName, newName);
        }
        catch (RAGException e) {
            log.warn("Failed to update knowledge base name, RAGException occurred, cause: {}", (Object)e.getMessage());
        }
    }
}


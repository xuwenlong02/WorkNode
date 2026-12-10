/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.util.PluginInfoUtils
 *  com.huawei.codegenie.infrastructure.utils.PathUtil
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.bitfun.qaagent.search;

import com.huawei.bitfun.qaagent.loader.NativeLibraryLoader;
import com.huawei.bitfun.qaagent.loader.ResourceFileLoader;
import com.huawei.bitfun.qaagent.search.canceltoken.CancelToken;
import com.huawei.bitfun.qaagent.search.indexprogress.IndexProgressReporter;
import com.huawei.bitfun.qaagent.search.options.EmbeddingOptions;
import com.huawei.bitfun.qaagent.search.options.SemanticSearchOptions;
import com.huawei.bitfun.qaagent.search.options.StorageOptions;
import com.huawei.bitfun.qaagent.util.SafeGson;
import com.huawei.codegenie.common.util.PluginInfoUtils;
import com.huawei.codegenie.infrastructure.utils.PathUtil;
import java.io.IOException;
import java.net.URISyntaxException;
import java.nio.file.Path;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class SemanticSearchManager {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(SemanticSearchManager.class);
    private long semanticSearchManagerHandle;

    public SemanticSearchManager(String projectPath, Path cacheDir, Path embeddingPath) {
        NativeLibraryLoader.load();
        String tokenizerJsonPath = SemanticSearchManager.findTokenizerJsonPath();
        log.info("Tokenizer JSON Path: {}", (Object)tokenizerJsonPath);
        String onnxrumtimePath = "";
        try {
            onnxrumtimePath = NativeLibraryLoader.getLibPath("onnxruntime");
        }
        catch (IOException | URISyntaxException e) {
            log.info("Failed to load native library {}", (Throwable)e);
        }
        StorageOptions storageOptions = this.constructStorageOptions(cacheDir);
        EmbeddingOptions embeddingOptions = this.constructEmbeddingOptions(embeddingPath);
        int numThreads = 4;
        SemanticSearchOptions semanticSearchOptions = new SemanticSearchOptions(storageOptions, onnxrumtimePath, embeddingOptions, numThreads);
        String semanticSearchOptionsJson = SafeGson.getInstance().toJson(semanticSearchOptions);
        this.semanticSearchManagerHandle = this.nativeCreateSemanticSearchManager(semanticSearchOptionsJson, projectPath);
        if (this.semanticSearchManagerHandle == 0L) {
            log.info("Failed to create SemanticSearchManager");
            throw new IllegalStateException("Failed to create SemanticSearchManager");
        }
    }

    public SemanticSearchManager(String projectPath) {
        this(projectPath, Path.of(PathUtil.getDefaultCachePath(), new String[0]), PluginInfoUtils.getPluginPath().resolve("embedding_model/VESO-model/VESO-25M"));
    }

    public long handle() {
        return this.semanticSearchManagerHandle;
    }

    public void index(IndexProgressReporter reporter, CancelToken cancelToken) {
        this.nativeIndex(this.semanticSearchManagerHandle, reporter, cancelToken);
    }

    public void delete() {
        this.nativeDelete(this.semanticSearchManagerHandle);
    }

    public long indexFinishedTime() {
        return this.nativeIndexFinishedTime(this.semanticSearchManagerHandle);
    }

    public static String findTokenizerJsonPath() {
        try {
            return ResourceFileLoader.getResourceFile("tokenizers/tokenizer.json", "tokenizer_", ".json");
        }
        catch (IOException | URISyntaxException e) {
            log.info("Cannot find tokenizer.json file: {}", (Object)e.getMessage());
            return null;
        }
    }

    private StorageOptions constructStorageOptions(Path cacheDir) {
        log.info("cache dir {}", (Object)cacheDir);
        Path indexDbPath = cacheDir.resolve("semantic_search/db/index.db");
        Path lanceDbPath = cacheDir.resolve("semantic_search/db/lancedb");
        return new StorageOptions(indexDbPath.toString(), lanceDbPath.toString());
    }

    private EmbeddingOptions constructEmbeddingOptions(Path embeddingPath) {
        log.info("embedding path {}", (Object)embeddingPath);
        Path modelPath = embeddingPath.resolve("model_fp16.onnx");
        Path tokenizerPath = embeddingPath.resolve("tokenizer.json");
        return new EmbeddingOptions(modelPath.toString(), tokenizerPath.toString(), "veso", 768, 32, 4);
    }

    private native long nativeCreateSemanticSearchManager(String var1, String var2);

    private native void nativeIndex(long var1, IndexProgressReporter var3, CancelToken var4);

    private native void nativeDelete(long var1);

    private native long nativeIndexFinishedTime(long var1);
}


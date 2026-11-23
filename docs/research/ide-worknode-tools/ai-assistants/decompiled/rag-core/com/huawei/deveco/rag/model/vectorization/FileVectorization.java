/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 */
package com.huawei.deveco.rag.model.vectorization;

import java.io.File;
import java.util.List;
import lombok.Generated;

public class FileVectorization {
    private String knowledgeRepo;
    private File file;
    private List<String> segmentList;

    @Generated
    public String getKnowledgeRepo() {
        return this.knowledgeRepo;
    }

    @Generated
    public File getFile() {
        return this.file;
    }

    @Generated
    public List<String> getSegmentList() {
        return this.segmentList;
    }

    @Generated
    public FileVectorization(String knowledgeRepo, File file, List<String> segmentList) {
        this.knowledgeRepo = knowledgeRepo;
        this.file = file;
        this.segmentList = segmentList;
    }
}


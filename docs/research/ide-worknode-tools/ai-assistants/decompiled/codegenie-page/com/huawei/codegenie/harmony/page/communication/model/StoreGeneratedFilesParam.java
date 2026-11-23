/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 */
package com.huawei.codegenie.harmony.page.communication.model;

import com.huawei.codegenie.harmony.page.communication.model.AtomicService;
import com.huawei.codegenie.harmony.page.communication.model.PageResource;
import com.intellij.openapi.project.Project;
import java.nio.file.Path;
import java.util.ArrayList;
import lombok.Generated;

public class StoreGeneratedFilesParam {
    private ArrayList<AtomicService> response;
    private String requestId;
    private ArrayList<PageResource> pageResources;
    private Path previewProjectPath;
    private Project project;
    private boolean isFirstTimeReview;

    @Generated
    StoreGeneratedFilesParam(ArrayList<AtomicService> response, String requestId, ArrayList<PageResource> pageResources, Path previewProjectPath, Project project, boolean isFirstTimeReview) {
        this.response = response;
        this.requestId = requestId;
        this.pageResources = pageResources;
        this.previewProjectPath = previewProjectPath;
        this.project = project;
        this.isFirstTimeReview = isFirstTimeReview;
    }

    @Generated
    public static StoreGeneratedFilesParamBuilder builder() {
        return new StoreGeneratedFilesParamBuilder();
    }

    @Generated
    public ArrayList<AtomicService> getResponse() {
        return this.response;
    }

    @Generated
    public String getRequestId() {
        return this.requestId;
    }

    @Generated
    public ArrayList<PageResource> getPageResources() {
        return this.pageResources;
    }

    @Generated
    public Path getPreviewProjectPath() {
        return this.previewProjectPath;
    }

    @Generated
    public Project getProject() {
        return this.project;
    }

    @Generated
    public boolean isFirstTimeReview() {
        return this.isFirstTimeReview;
    }

    @Generated
    public void setResponse(ArrayList<AtomicService> response) {
        this.response = response;
    }

    @Generated
    public void setRequestId(String requestId) {
        this.requestId = requestId;
    }

    @Generated
    public void setPageResources(ArrayList<PageResource> pageResources) {
        this.pageResources = pageResources;
    }

    @Generated
    public void setPreviewProjectPath(Path previewProjectPath) {
        this.previewProjectPath = previewProjectPath;
    }

    @Generated
    public void setProject(Project project) {
        this.project = project;
    }

    @Generated
    public void setFirstTimeReview(boolean isFirstTimeReview) {
        this.isFirstTimeReview = isFirstTimeReview;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof StoreGeneratedFilesParam)) {
            return false;
        }
        StoreGeneratedFilesParam other = (StoreGeneratedFilesParam)o;
        if (!other.canEqual(this)) {
            return false;
        }
        if (this.isFirstTimeReview() != other.isFirstTimeReview()) {
            return false;
        }
        ArrayList<AtomicService> this$response = this.getResponse();
        ArrayList<AtomicService> other$response = other.getResponse();
        if (this$response == null ? other$response != null : !((Object)this$response).equals(other$response)) {
            return false;
        }
        String this$requestId = this.getRequestId();
        String other$requestId = other.getRequestId();
        if (this$requestId == null ? other$requestId != null : !this$requestId.equals(other$requestId)) {
            return false;
        }
        ArrayList<PageResource> this$pageResources = this.getPageResources();
        ArrayList<PageResource> other$pageResources = other.getPageResources();
        if (this$pageResources == null ? other$pageResources != null : !((Object)this$pageResources).equals(other$pageResources)) {
            return false;
        }
        Path this$previewProjectPath = this.getPreviewProjectPath();
        Path other$previewProjectPath = other.getPreviewProjectPath();
        if (this$previewProjectPath == null ? other$previewProjectPath != null : !((Object)this$previewProjectPath).equals(other$previewProjectPath)) {
            return false;
        }
        Project this$project = this.getProject();
        Project other$project = other.getProject();
        return !(this$project == null ? other$project != null : !this$project.equals(other$project));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof StoreGeneratedFilesParam;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        result = result * 59 + (this.isFirstTimeReview() ? 79 : 97);
        ArrayList<AtomicService> $response = this.getResponse();
        result = result * 59 + ($response == null ? 43 : ((Object)$response).hashCode());
        String $requestId = this.getRequestId();
        result = result * 59 + ($requestId == null ? 43 : $requestId.hashCode());
        ArrayList<PageResource> $pageResources = this.getPageResources();
        result = result * 59 + ($pageResources == null ? 43 : ((Object)$pageResources).hashCode());
        Path $previewProjectPath = this.getPreviewProjectPath();
        result = result * 59 + ($previewProjectPath == null ? 43 : ((Object)$previewProjectPath).hashCode());
        Project $project = this.getProject();
        result = result * 59 + ($project == null ? 43 : $project.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "StoreGeneratedFilesParam(response=" + String.valueOf(this.getResponse()) + ", requestId=" + this.getRequestId() + ", pageResources=" + String.valueOf(this.getPageResources()) + ", previewProjectPath=" + String.valueOf(this.getPreviewProjectPath()) + ", project=" + String.valueOf(this.getProject()) + ", isFirstTimeReview=" + this.isFirstTimeReview() + ")";
    }

    @Generated
    public static class StoreGeneratedFilesParamBuilder {
        @Generated
        private ArrayList<AtomicService> response;
        @Generated
        private String requestId;
        @Generated
        private ArrayList<PageResource> pageResources;
        @Generated
        private Path previewProjectPath;
        @Generated
        private Project project;
        @Generated
        private boolean isFirstTimeReview;

        @Generated
        StoreGeneratedFilesParamBuilder() {
        }

        @Generated
        public StoreGeneratedFilesParamBuilder response(ArrayList<AtomicService> response) {
            this.response = response;
            return this;
        }

        @Generated
        public StoreGeneratedFilesParamBuilder requestId(String requestId) {
            this.requestId = requestId;
            return this;
        }

        @Generated
        public StoreGeneratedFilesParamBuilder pageResources(ArrayList<PageResource> pageResources) {
            this.pageResources = pageResources;
            return this;
        }

        @Generated
        public StoreGeneratedFilesParamBuilder previewProjectPath(Path previewProjectPath) {
            this.previewProjectPath = previewProjectPath;
            return this;
        }

        @Generated
        public StoreGeneratedFilesParamBuilder project(Project project) {
            this.project = project;
            return this;
        }

        @Generated
        public StoreGeneratedFilesParamBuilder isFirstTimeReview(boolean isFirstTimeReview) {
            this.isFirstTimeReview = isFirstTimeReview;
            return this;
        }

        @Generated
        public StoreGeneratedFilesParam build() {
            return new StoreGeneratedFilesParam(this.response, this.requestId, this.pageResources, this.previewProjectPath, this.project, this.isFirstTimeReview);
        }

        @Generated
        public String toString() {
            return "StoreGeneratedFilesParam.StoreGeneratedFilesParamBuilder(response=" + String.valueOf(this.response) + ", requestId=" + this.requestId + ", pageResources=" + String.valueOf(this.pageResources) + ", previewProjectPath=" + String.valueOf(this.previewProjectPath) + ", project=" + String.valueOf(this.project) + ", isFirstTimeReview=" + this.isFirstTimeReview + ")";
        }
    }
}


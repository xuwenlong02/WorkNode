/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.Service$Level
 *  com.intellij.openapi.project.Project
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.smartprofiler.controller;

import com.huawei.smartprofiler.annotations.Controller;
import com.huawei.smartprofiler.annotations.RequestMapping;
import com.huawei.smartprofiler.common.RestResponse;
import com.huawei.smartprofiler.model.PathToGCRootInputModel;
import com.huawei.smartprofiler.model.SnapshotObjectModel;
import com.huawei.smartprofiler.service.SnapshotService;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.project.Project;
import org.jetbrains.annotations.NotNull;

@Controller
@Service(value={Service.Level.PROJECT})
@RequestMapping(value="/smartprofiler/snapshot")
public final class SnapshotController {
    private final SnapshotService snapshotService;

    public SnapshotController(@NotNull Project project) {
        if (project == null) {
            SnapshotController.$$$reportNull$$$0(0);
        }
        this.snapshotService = (SnapshotService)project.getService(SnapshotService.class);
    }

    @RequestMapping(value="/snapshot/query")
    public RestResponse<?> querySnapshot(String sessionId, Integer tid, Integer pid, Long startRecordTime) {
        return RestResponse.success(this.snapshotService.querySnapshot(sessionId, tid, pid, startRecordTime), "query ark all heap snapshot success.");
    }

    @RequestMapping(value="/statistics-detail/query")
    public RestResponse<?> queryStatisticsDetail(String sessionId, Long startTime, Long endTime) {
        return RestResponse.success(this.snapshotService.queryStatisticsDetail(sessionId, startTime, endTime), "query single snapshot statistics detail success.");
    }

    @RequestMapping(value="/statistics-object/query")
    public RestResponse<?> queryStatisticsObjectDetail(String sessionId, SnapshotObjectModel objectModel) {
        return RestResponse.success(this.snapshotService.queryStatisticsObjectDetail(sessionId, objectModel), "query single snapshot statistics object success.");
    }

    @RequestMapping(value="/statistics-object/children/query")
    public RestResponse<?> queryStatisticsObjectChildrenDetail(String sessionId, SnapshotObjectModel objectModel) {
        return RestResponse.success(this.snapshotService.queryStatisticsObjectChildrenDetail(sessionId, objectModel), "query single snapshot statistics object children success.");
    }

    @RequestMapping(value="/path-to-gc-root/query")
    public RestResponse<?> queryPathToGCRoot(PathToGCRootInputModel input) {
        return RestResponse.success(this.snapshotService.queryPathToGCRoot(input), "query path to gc root success.");
    }

    @RequestMapping(value="/path-to-gc-root/queryJumpPathNode")
    public RestResponse<?> queryJumpPathNode(String sessionId, SnapshotObjectModel objectModel) {
        return RestResponse.success(this.snapshotService.queryJumpPathNode(sessionId, objectModel, objectModel.nodeId(), objectModel.nodeIndex()), "query lexicalEnv pathNode success.");
    }

    @RequestMapping(value="/path-to-gc-root/queryIsHoldByGlobalInOOM")
    public RestResponse<?> queryIsHoldByGlobalInOOM(String sessionId, SnapshotObjectModel objectModel) {
        return RestResponse.success(this.snapshotService.queryIsHoldByGlobalInOOM(sessionId, objectModel), "query isHoldByGlobalInOOM success.");
    }

    @RequestMapping(value="/comparison-detail/queryNativeMemory")
    public RestResponse<?> queryNativeMemory(String sessionId, Long startTime, Long endTime, String deviceKey, Long startRecordTime) {
        return RestResponse.success(this.snapshotService.queryNativeMemory(sessionId, startTime, endTime, deviceKey, startRecordTime), "query native heap usage success.");
    }

    @RequestMapping(value="/statistics-object/querySnapshotNodeInfo")
    public RestResponse<?> querySnapshotNodeInfo(String sessionId, SnapshotObjectModel objectModel) {
        return RestResponse.success(this.snapshotService.querySnapshotNodeInfo(sessionId, objectModel, objectModel.pathNode(), objectModel.nodeId(), objectModel.nodeIndex()), "query single snapshot statistics object success.");
    }

    @RequestMapping(value="/comparison-detail/query")
    public RestResponse<?> queryComparisonDetail(String sessionId, String baseRawId, String curRawId) {
        return RestResponse.success(this.snapshotService.queryComparisonDetail(sessionId, baseRawId, curRawId), "query snapshot comparison detail success.");
    }

    @RequestMapping(value="/comparison-object/query")
    public RestResponse<?> queryComparisonObjectDetail(String sessionId, SnapshotObjectModel objectModel) {
        return RestResponse.success(this.snapshotService.queryComparisonObjectDetail(sessionId, objectModel), "query snapshot comparison object success.");
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "project", "com/huawei/smartprofiler/controller/SnapshotController", "<init>"));
    }
}


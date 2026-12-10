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
import com.huawei.smartprofiler.model.FrameModel;
import com.huawei.smartprofiler.service.FrameService;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.project.Project;
import org.jetbrains.annotations.NotNull;

@Controller
@Service(value={Service.Level.PROJECT})
@RequestMapping(value="/smartprofiler/frame")
public final class FrameController {
    private final FrameService frameService;

    public FrameController(@NotNull Project project) {
        if (project == null) {
            FrameController.$$$reportNull$$$0(0);
        }
        this.frameService = (FrameService)project.getService(FrameService.class);
    }

    @RequestMapping(value="/jank/query")
    public RestResponse<?> queryJankFrames(String sessionId, FrameModel frameModel, Integer limit) {
        return this.frameService.queryJankFrames(sessionId, frameModel, limit);
    }

    @RequestMapping(value="/jank-detail/query")
    public RestResponse<?> queryJankFrameDetail(String sessionId, String processId, String startTime, String endTime) {
        return RestResponse.success(this.frameService.queryJankFrameDetail(sessionId, processId, startTime, endTime), "query frame statistics success");
    }

    @RequestMapping(value="/ui-component/query")
    public RestResponse<?> queryArkUIComponent(String sessionId, String processId, String startTime, String endTime) {
        return RestResponse.success(this.frameService.queryArkUIComponent(sessionId, processId, startTime, endTime), "toggle get query arkUI component detail list success.");
    }

    @RequestMapping(value="/ui-component/lane/query")
    public RestResponse<?> queryArkUIComponentLaneData(String sessionId, String processId, String startTime, String endTime) {
        return RestResponse.success(this.frameService.queryArkUIComponentLaneData(sessionId, processId, startTime, endTime), "toggle get query arkUI lane data success.");
    }

    @RequestMapping(value="/thread-trace/states")
    public RestResponse<?> queryThreadTraceStates(String sessionId, String processId, String startTime, String endTime) {
        return RestResponse.success(this.frameService.queryThreadTraceStates(sessionId, processId, startTime, endTime), "query thread state statistics success");
    }

    @RequestMapping(value="/state-variable/current-value/query")
    public RestResponse<?> queryStateVariableCurrentValue(String sessionId, String processId, String startTime, String endTime) {
        return RestResponse.success(this.frameService.queryStateVariableCurrentValue(sessionId, processId, startTime, endTime), "Successfully query state variable current value.");
    }

    @RequestMapping(value="/ark-web/metadata/query")
    public RestResponse<?> queryArkWebMetadata(String sessionId, Integer pid, Long endTime) {
        return RestResponse.success(this.frameService.queryArkWebMetadata(sessionId, pid, endTime), "query ark web metadata successfully.");
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "project", "com/huawei/smartprofiler/controller/FrameController", "<init>"));
    }
}


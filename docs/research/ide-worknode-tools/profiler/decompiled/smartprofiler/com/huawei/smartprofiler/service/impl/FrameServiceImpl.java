/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.insight.ohos.model.dto.response.arkui.ArkUiComponentDetailList
 *  com.huawei.deveco.insight.ohos.model.dto.response.arkui.ArkUiComponentLane
 *  com.huawei.deveco.insight.ohos.model.dto.response.arkui.ArkUiStateVariablesCurrentDetail
 *  com.huawei.deveco.insight.ohos.model.dto.response.arkweb.ArkWebMetadata
 *  com.huawei.deveco.insight.ohos.model.dto.response.frame.FrameDetailData
 *  com.huawei.deveco.insight.ohos.model.dto.response.frame.FrameStatistics
 *  com.huawei.deveco.insight.ohos.model.dto.response.process.ProcessThreadStateStatistics
 *  com.huawei.deveco.insight.ohos.model.vo.arkui.ArkUiComponentDetailListVo
 *  com.huawei.deveco.insight.ohos.model.vo.arkui.ArkUiComponentLaneVo
 *  com.huawei.deveco.insight.ohos.model.vo.arkui.ArkUiStateVariablesCurrentVo
 *  com.huawei.deveco.insight.ohos.model.vo.frame.FrameAppStatisticsVo
 *  com.huawei.deveco.insight.ohos.model.vo.frame.FrameRenderServiceStatisticsVo
 *  com.huawei.deveco.insight.ohos.model.vo.frame.FrameSliceDetailVo
 *  com.huawei.deveco.insight.ohos.model.vo.thread.ThreadStateStatisticsVo
 *  com.intellij.openapi.project.Project
 *  org.apache.commons.collections.CollectionUtils
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.smartprofiler.service.impl;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.insight.ohos.model.dto.response.arkui.ArkUiComponentDetailList;
import com.huawei.deveco.insight.ohos.model.dto.response.arkui.ArkUiComponentLane;
import com.huawei.deveco.insight.ohos.model.dto.response.arkui.ArkUiStateVariablesCurrentDetail;
import com.huawei.deveco.insight.ohos.model.dto.response.arkweb.ArkWebMetadata;
import com.huawei.deveco.insight.ohos.model.dto.response.frame.FrameDetailData;
import com.huawei.deveco.insight.ohos.model.dto.response.frame.FrameStatistics;
import com.huawei.deveco.insight.ohos.model.dto.response.process.ProcessThreadStateStatistics;
import com.huawei.deveco.insight.ohos.model.vo.arkui.ArkUiComponentDetailListVo;
import com.huawei.deveco.insight.ohos.model.vo.arkui.ArkUiComponentLaneVo;
import com.huawei.deveco.insight.ohos.model.vo.arkui.ArkUiStateVariablesCurrentVo;
import com.huawei.deveco.insight.ohos.model.vo.frame.FrameAppStatisticsVo;
import com.huawei.deveco.insight.ohos.model.vo.frame.FrameRenderServiceStatisticsVo;
import com.huawei.deveco.insight.ohos.model.vo.frame.FrameSliceDetailVo;
import com.huawei.deveco.insight.ohos.model.vo.thread.ThreadStateStatisticsVo;
import com.huawei.smartprofiler.common.RestResponse;
import com.huawei.smartprofiler.common.SmartProfilerException;
import com.huawei.smartprofiler.model.FrameModel;
import com.huawei.smartprofiler.model.JankFrameResModel;
import com.huawei.smartprofiler.model.SessionModel;
import com.huawei.smartprofiler.service.BaseService;
import com.huawei.smartprofiler.service.FrameService;
import com.huawei.smartprofiler.utils.ProfilerUtil;
import com.intellij.openapi.project.Project;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Optional;
import org.apache.commons.collections.CollectionUtils;
import org.jetbrains.annotations.NotNull;

public final class FrameServiceImpl
implements FrameService {
    private final BaseService baseService;

    public FrameServiceImpl(@NotNull Project project) {
        if (project == null) {
            FrameServiceImpl.$$$reportNull$$$0(0);
        }
        this.baseService = (BaseService)project.getService(BaseService.class);
    }

    @Override
    public RestResponse<?> queryJankFrames(String sessionId, FrameModel frameModel, Integer limit) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("processId", (Object)Optional.ofNullable(frameModel.processId()).orElse(sessionModel.processId())).fluentPut("startTime", (Object)Optional.ofNullable(frameModel.startTime()).orElse(sessionModel.startTime())).fluentPut("endTime", (Object)Optional.ofNullable(frameModel.endTime()).orElse(sessionModel.endTime())).fluentPut("isRenderService", (Object)frameModel.isRenderService()).fluentPut("isArkWeb", (Object)frameModel.isArkWeb());
        FrameStatistics statistics = ProfilerUtil.dispatch("trace.frame", "frame.queryFrameStatisticsData", params, FrameStatistics.class);
        if (frameModel.isRenderService()) {
            List<FrameRenderServiceStatisticsVo> res = statistics.getFrameRenderServiceStatisticsList().stream().filter(it -> it.getJankFlag() == 1).sorted((lhs, rhs) -> (int)(rhs.getDuration() - lhs.getDuration())).limit(limit.intValue()).toList();
            return RestResponse.success(res, "query frame statistics success");
        }
        List<JankFrameResModel> res = this.filterKeyFrames(statistics.getFrameAppStatisticsList()).stream().sorted(Comparator.comparingLong(JankFrameResModel::duration).reversed()).limit(limit.intValue()).toList();
        return RestResponse.success(res, "query frame statistics success");
    }

    @Override
    public FrameSliceDetailVo queryJankFrameDetail(String sessionId, String processId, String startTime, String endTime) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("processId", (Object)sessionModel.processId()).fluentPut("startTime", (Object)startTime).fluentPut("endTime", (Object)sessionModel.endTime());
        FrameDetailData detailData = ProfilerUtil.dispatch("trace.frame", "frame.queryFrameDetailData", params, FrameDetailData.class);
        if (detailData.getFrameDetailData() == null) {
            throw new SmartProfilerException("query jank frame detail is empty.");
        }
        return detailData.getFrameDetailData();
    }

    @Override
    public List<ArkUiComponentDetailListVo> queryArkUIComponent(String sessionId, String processId, String startTime, String endTime) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("processId", (Object)sessionModel.processId()).fluentPut("startTime", (Object)startTime).fluentPut("endTime", (Object)endTime).fluentPut("startRecordTime", (Object)sessionModel.startRecordTime());
        ArkUiComponentDetailList arkUiComponentDetailList = ProfilerUtil.dispatch("trace.arkUi", "arkUi.queryComponentDetailList", params, ArkUiComponentDetailList.class);
        List componentDetailList = arkUiComponentDetailList.getArkUiComponentDetailList();
        if (componentDetailList.isEmpty()) {
            throw new SmartProfilerException("component detail list is empty.");
        }
        return componentDetailList.stream().sorted(Comparator.comparingLong(ArkUiComponentDetailListVo::getTotalDuration).reversed()).limit(50L).toList();
    }

    @Override
    public List<ArkUiComponentLaneVo> queryArkUIComponentLaneData(String sessionId, String processId, String startTime, String endTime) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("processId", (Object)sessionModel.processId()).fluentPut("startTime", (Object)startTime).fluentPut("endTime", (Object)endTime).fluentPut("startRecordTime", (Object)0);
        ArkUiComponentLane arkUiComponentLane = ProfilerUtil.dispatch("trace.arkUi", "arkUi.queryComponentLane", params, ArkUiComponentLane.class);
        if (CollectionUtils.isEmpty((Collection)arkUiComponentLane.getArkUiComponentLane())) {
            throw new SmartProfilerException("component lane list is empty.");
        }
        return arkUiComponentLane.getArkUiComponentLane();
    }

    @Override
    public List<ThreadStateStatisticsVo> queryThreadTraceStates(String sessionId, String processId, String startTime, String endTime) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("pid", (Object)sessionModel.processId()).fluentPut("tid", (Object)sessionModel.processId()).fluentPut("startTime", (Object)startTime).fluentPut("endTime", (Object)endTime);
        ProcessThreadStateStatistics threadStateStatistics = ProfilerUtil.dispatch("trace.cpu", "cpu.queryThreadStateStatistics", params, ProcessThreadStateStatistics.class);
        List threadStateStatisticsList = threadStateStatistics.getThreadStateStatistics();
        if (threadStateStatisticsList.isEmpty()) {
            throw new SmartProfilerException("thread state statistics data is empty.");
        }
        return threadStateStatisticsList;
    }

    @Override
    public List<ArkUiStateVariablesCurrentVo> queryStateVariableCurrentValue(String sessionId, String processId, String startTime, String endTime) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("processId", (Object)sessionModel.processId()).fluentPut("deviceKey", (Object)sessionModel.deviceKey()).fluentPut("startTime", (Object)startTime).fluentPut("endTime", (Object)endTime).fluentPut("startRecordTime", (Object)sessionModel.startRecordTime());
        ArkUiStateVariablesCurrentDetail stateVariableCurrentDetail = ProfilerUtil.dispatch("arkUi.state", "detail.queryStateVariablesCurrent", params, ArkUiStateVariablesCurrentDetail.class);
        if (CollectionUtils.isEmpty((Collection)stateVariableCurrentDetail.stateVariablesCurrent())) {
            throw new SmartProfilerException("Failed to query state variable current value, causes list is empty.");
        }
        return stateVariableCurrentDetail.stateVariablesCurrent();
    }

    @Override
    public ArkWebMetadata queryArkWebMetadata(String sessionId, Integer pid, Long endTime) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("pid", (Object)Optional.ofNullable(pid).orElse(sessionModel.getIntProcessId())).fluentPut("endTime", (Object)Optional.ofNullable(endTime).orElse(sessionModel.endTime()));
        ArkWebMetadata arkWebMetadata = ProfilerUtil.dispatch("trace.arkWeb", "arkWeb.queryArkWebInsightMetadata", params, ArkWebMetadata.class);
        return arkWebMetadata;
    }

    private List<JankFrameResModel> filterKeyFrames(List<FrameAppStatisticsVo> frameAppStatisticsList) {
        List<JankFrameResModel> result = FrameServiceImpl.getJankFrameResModels(frameAppStatisticsList);
        HashMap<Integer, JankFrameResModel> map = new HashMap<Integer, JankFrameResModel>();
        for (JankFrameResModel it : result) {
            if (map.containsKey(it.frameNo())) {
                JankFrameResModel lastModel = (JankFrameResModel)map.get(it.frameNo());
                map.put(it.frameNo(), new JankFrameResModel(it.frameNo(), lastModel.duration() + it.duration(), Math.min(lastModel.startTime(), it.startTime()), Math.max(lastModel.endTime(), it.endTime()), Math.min(lastModel.preEndTime(), it.preEndTime()), Math.min(lastModel.depth(), it.depth()), lastModel.selfDuration()));
                continue;
            }
            map.put(it.frameNo(), it);
        }
        return map.values().stream().toList();
    }

    @NotNull
    private static List<JankFrameResModel> getJankFrameResModels(List<FrameAppStatisticsVo> frameAppStatisticsList) {
        ArrayList<JankFrameResModel> result = new ArrayList<JankFrameResModel>();
        Long preEndTime = 0L;
        for (FrameAppStatisticsVo frame : frameAppStatisticsList) {
            Long currentEndTime = frame.getStartTime() + frame.getAppDur();
            if (frame.getJankFlag() == 1) {
                result.add(new JankFrameResModel(frame.getFrameNo(), frame.getAppDur(), frame.getStartTime(), currentEndTime, preEndTime, frame.getDepth(), frame.getAppDur()));
            }
            preEndTime = currentEndTime;
        }
        ArrayList<JankFrameResModel> arrayList = result;
        if (arrayList == null) {
            FrameServiceImpl.$$$reportNull$$$0(1);
        }
        return arrayList;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 1 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "project";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/smartprofiler/service/impl/FrameServiceImpl";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/smartprofiler/service/impl/FrameServiceImpl";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[1] = "getJankFrameResModels";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "<init>";
                break;
            }
            case 1: {
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 1 -> new IllegalStateException(string);
        };
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotConstructorNode
 *  com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotDetailNode
 *  com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotDiffNode
 *  com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotInstanceNode
 *  com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotRetainerNode
 *  com.huawei.deveco.insight.ohos.ability.arkmemory.entity.HeapSnapshot
 *  com.huawei.deveco.insight.ohos.ability.arkmemory.instancefilters.MemoryObject
 *  com.huawei.deveco.insight.ohos.ability.deepcode.entity.DeepCodeInfo
 *  com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkHeapSnapshotDetail
 *  com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkHeapSnapshotGcRootPath
 *  com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkHeapSnapshotsLane
 *  com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkSnapshotComparisonDetail
 *  com.huawei.deveco.insight.ohos.model.dto.response.memory.DfxMemorySmapsInfoDetail
 *  com.huawei.deveco.insight.ohos.model.vo.memory.DfxMemoryUsageDetailVo
 *  com.intellij.openapi.project.Project
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.smartprofiler.service.impl;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotConstructorNode;
import com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotDetailNode;
import com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotDiffNode;
import com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotInstanceNode;
import com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotRetainerNode;
import com.huawei.deveco.insight.ohos.ability.arkmemory.entity.HeapSnapshot;
import com.huawei.deveco.insight.ohos.ability.arkmemory.instancefilters.MemoryObject;
import com.huawei.deveco.insight.ohos.ability.deepcode.entity.DeepCodeInfo;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkHeapSnapshotDetail;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkHeapSnapshotGcRootPath;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkHeapSnapshotsLane;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkSnapshotComparisonDetail;
import com.huawei.deveco.insight.ohos.model.dto.response.memory.DfxMemorySmapsInfoDetail;
import com.huawei.deveco.insight.ohos.model.vo.memory.DfxMemoryUsageDetailVo;
import com.huawei.smartprofiler.model.ComparisonClassDetailModel;
import com.huawei.smartprofiler.model.PathToGCRootInputModel;
import com.huawei.smartprofiler.model.PathToGCRootOutputModel;
import com.huawei.smartprofiler.model.SessionModel;
import com.huawei.smartprofiler.model.SnapshotClassDetailModel;
import com.huawei.smartprofiler.model.SnapshotObjectDetailModel;
import com.huawei.smartprofiler.model.SnapshotObjectModel;
import com.huawei.smartprofiler.service.BaseService;
import com.huawei.smartprofiler.service.SnapshotService;
import com.huawei.smartprofiler.utils.ProfilerUtil;
import com.huawei.smartprofiler.utils.RegUtil;
import com.intellij.openapi.project.Project;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.stream.Collectors;
import org.jetbrains.annotations.NotNull;

public final class SnapshotServiceImpl
implements SnapshotService {
    private final BaseService baseService;

    public SnapshotServiceImpl(@NotNull Project project) {
        if (project == null) {
            SnapshotServiceImpl.$$$reportNull$$$0(0);
        }
        this.baseService = (BaseService)project.getService(BaseService.class);
    }

    @Override
    public List<HeapSnapshot> querySnapshot(String sessionId, Integer tid, Integer pid, Long startRecordTime) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("pid", (Object)Optional.ofNullable(pid).orElse(sessionModel.getIntProcessId())).fluentPut("tid", (Object)Optional.ofNullable(tid).orElse(sessionModel.getIntProcessId())).fluentPut("startRecordTime", (Object)Optional.ofNullable(startRecordTime).orElse(sessionModel.startRecordTime())).fluentPut("startTime", (Object)sessionModel.startTime()).fluentPut("endTime", (Object)sessionModel.endTime());
        ArkHeapSnapshotsLane lane = ProfilerUtil.dispatch("ark.heapSnapshot", "ark.queryAllHeapSnapshot", params, ArkHeapSnapshotsLane.class);
        return lane.getHeapSnapshotList();
    }

    @Override
    public ArkHeapSnapshotDetail queryStatisticsDetail(String sessionId, Long startTime, Long endTime) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("pid", (Object)sessionModel.getIntProcessId()).fluentPut("tid", (Object)sessionModel.getIntProcessId()).fluentPut("startRecordTime", (Object)sessionModel.startRecordTime()).fluentPut("startTime", (Object)Optional.ofNullable(startTime).orElse(sessionModel.startTime())).fluentPut("endTime", (Object)Optional.ofNullable(endTime).orElse(sessionModel.endTime()));
        ArkHeapSnapshotDetail detail = ProfilerUtil.dispatch("ark.heapSnapshot", "ark.querySnapshotDetailById", params, ArkHeapSnapshotDetail.class);
        ArrayList<SnapshotClassDetailModel> children = new ArrayList<SnapshotClassDetailModel>();
        for (JsHeapSnapshotConstructorNode it : detail.getHeapSnapshotDetail()) {
            if ("(string)".equals(it.getClassName()) || "(closure)".equals(it.getName())) {
                children.add(new SnapshotClassDetailModel(it, "", ""));
                continue;
            }
            Optional<DeepCodeInfo> info = RegUtil.parseArkTSNodeClassName(it.getClassName());
            if (info.isEmpty()) continue;
            SnapshotClassDetailModel detailModel = new SnapshotClassDetailModel(it, info.get().getFunction(), info.get().getSourceFile());
            if (info.get().getBelongModule() != null) {
                detailModel.setCanJump(true);
            }
            children.add(detailModel);
        }
        return new ArkHeapSnapshotDetail(detail.getRawId(), children);
    }

    @Override
    public List<Integer> queryJumpPathNode(String sessionId, SnapshotObjectModel objectModel, Integer nodeId, Integer nodeIndex) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("tid", (Object)Optional.ofNullable(objectModel.tid()).orElse(sessionModel.getIntProcessId())).fluentPut("rawId", (Object)objectModel.rawId()).fluentPut("type", (Object)objectModel.type()).fluentPut("nodeId", (Object)nodeId).fluentPut("nodeIndex", (Object)nodeIndex).fluentPut("length", (Object)objectModel.length());
        JsHeapSnapshotConstructorNode node = ProfilerUtil.dispatch("ark.heapSnapshot", "ark.jumpToInstanceNode", params, JsHeapSnapshotConstructorNode.class);
        List pathNode = node.getPathNode();
        return pathNode.stream().distinct().collect(Collectors.toList());
    }

    @Override
    public Boolean queryIsHoldByGlobalInOOM(String sessionId, SnapshotObjectModel objectModel) {
        List<Integer> pathNode = this.queryJumpPathNode(sessionId, objectModel, objectModel.nodeId(), objectModel.nodeIndex());
        pathNode.add(objectModel.nodeId());
        JsHeapSnapshotInstanceNode rootNode = this.querySnapshotNodeInfo(sessionId, objectModel, pathNode, objectModel.nodeId(), objectModel.nodeIndex());
        List<Integer> jumpNode = new ArrayList<Integer>();
        JsHeapSnapshotRetainerNode lexicalNode = new JsHeapSnapshotRetainerNode();
        for (JsHeapSnapshotRetainerNode retainerNode : rootNode.getRetainerNodes()) {
            if (retainerNode.getDistance() != 1) continue;
            if (retainerNode.getClassName().equals("sendable_env") || retainerNode.getClassName().equals("lexical_env")) {
                jumpNode = this.queryJumpPathNode(sessionId, objectModel, retainerNode.getId(), retainerNode.getNodeIndex());
                jumpNode.add(retainerNode.getId());
                lexicalNode = retainerNode;
                break;
            }
            lexicalNode = this.getLexicalNode(sessionId, objectModel, retainerNode, jumpNode);
            if (jumpNode.isEmpty()) continue;
            break;
        }
        if (jumpNode.isEmpty()) {
            return false;
        }
        JsHeapSnapshotInstanceNode node = this.querySnapshotNodeInfo(sessionId, objectModel, jumpNode, lexicalNode.getId(), lexicalNode.getNodeIndex());
        boolean isRootGlobal = false;
        boolean isLexicalEnvZeroUndefined = false;
        List<String> childName = node.getChildren().stream().map(JsHeapSnapshotInstanceNode::getName).toList();
        if (!childName.contains("0")) {
            isLexicalEnvZeroUndefined = true;
        }
        for (JsHeapSnapshotDetailNode child : node.getChildren()) {
            if (!child.getName().equals("1") || !child.getClassName().equals("global_env")) continue;
            isLexicalEnvZeroUndefined = true;
            break;
        }
        for (JsHeapSnapshotRetainerNode retainerNode : node.getRetainerNodes()) {
            if (retainerNode.getDistance() != 1 || !retainerNode.getName().equals("LexicalEnv")) continue;
            isRootGlobal = true;
            break;
        }
        return isRootGlobal && isLexicalEnvZeroUndefined;
    }

    @Override
    public List<DfxMemoryUsageDetailVo> queryNativeMemory(String sessionId, Long startTime, Long endTime, String deviceKey, Long startRecordTime) {
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("startTime", (Object)startTime).fluentPut("endTime", (Object)endTime).fluentPut("deviceKey", (Object)deviceKey).fluentPut("startRecordTime", (Object)startRecordTime).fluentPut("category", (Object)"Native Heap");
        DfxMemorySmapsInfoDetail result = ProfilerUtil.dispatch("dfx.memory", "detail.querySmapsInfo", JSON.parseObject((String)JSON.toJSONString((Object)params)), DfxMemorySmapsInfoDetail.class);
        return result.dfxSmapsInfoDetail();
    }

    @Override
    public JsHeapSnapshotInstanceNode querySnapshotNodeInfo(String sessionId, SnapshotObjectModel objectModel, List<Integer> pathNode, Integer nodeId, Integer nodeIndex) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("tid", (Object)Optional.ofNullable(objectModel.tid()).orElse(sessionModel.getIntProcessId())).fluentPut("rawId", (Object)objectModel.rawId()).fluentPut("type", (Object)objectModel.type()).fluentPut("pathNode", pathNode).fluentPut("nodeId", (Object)nodeId).fluentPut("nodeIndex", (Object)nodeIndex).fluentPut("start", (Object)0).fluentPut("length", (Object)100);
        return ProfilerUtil.dispatch("ark.heapSnapshot", "ark.expandSnapshotRetainer", params, JsHeapSnapshotInstanceNode.class);
    }

    @Override
    public JsHeapSnapshotConstructorNode queryStatisticsObjectDetail(String sessionId, SnapshotObjectModel objectModel) {
        JSONObject params = this.generateQueryStatisticsDetailParam(sessionId, objectModel);
        JsHeapSnapshotConstructorNode node = ProfilerUtil.dispatch("ark.heapSnapshot", "ark.expandSnapshotDetail", params, JsHeapSnapshotConstructorNode.class);
        this.formatSnapshotChildrenNode(node);
        return node;
    }

    @Override
    public MemoryObject queryStatisticsObjectChildrenDetail(String sessionId, SnapshotObjectModel objectModel) {
        JSONObject params = this.generateQueryStatisticsDetailParam(sessionId, objectModel);
        return ProfilerUtil.dispatch("ark.heapSnapshot", "ark.expandSnapshotDetail", params, MemoryObject.class);
    }

    @Override
    public ArkSnapshotComparisonDetail queryComparisonDetail(String sessionId, String baseRawId, String curRawId) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("baseRawId", (Object)baseRawId).fluentPut("curRawId", (Object)curRawId).fluentPut("pid", (Object)sessionModel.processId());
        ArkSnapshotComparisonDetail detail = ProfilerUtil.dispatch("ark.heapSnapshot", "ark.querySnapshotComparison", params, ArkSnapshotComparisonDetail.class);
        ArrayList<ComparisonClassDetailModel> children = new ArrayList<ComparisonClassDetailModel>();
        for (JsHeapSnapshotDiffNode it : detail.getSnapshotComparisonDetail()) {
            if ("(string)".equals(it.getName()) || "(closure)".equals(it.getName())) {
                children.add(new ComparisonClassDetailModel(it, "", ""));
                continue;
            }
            Optional<DeepCodeInfo> info = RegUtil.parseArkTSNodeClassName(it.getClassName());
            if (info.isEmpty()) continue;
            ComparisonClassDetailModel detailModel = new ComparisonClassDetailModel(it, info.get().getFunction(), info.get().getSourceFile());
            if (info.get().getBelongModule() != null) {
                detailModel.setCanJump(true);
            }
            children.add(detailModel);
        }
        return new ArkSnapshotComparisonDetail(children);
    }

    @Override
    public JsHeapSnapshotDiffNode queryComparisonObjectDetail(String sessionId, SnapshotObjectModel objectModel) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("tid", (Object)Optional.ofNullable(objectModel.tid()).orElse(sessionModel.getIntProcessId())).fluentPut("rawId", (Object)objectModel.rawId()).fluentPut("type", (Object)objectModel.type()).fluentPut("pathNode", objectModel.pathNode()).fluentPut("nodeId", (Object)objectModel.nodeId()).fluentPut("nodeIndex", (Object)objectModel.nodeIndex()).fluentPut("start", (Object)objectModel.start()).fluentPut("length", (Object)objectModel.length());
        JsHeapSnapshotDiffNode node = ProfilerUtil.dispatch("ark.heapSnapshot", "ark.expandComparisonDetail", params, JsHeapSnapshotDiffNode.class);
        this.formatSnapshotChildrenNode((JsHeapSnapshotConstructorNode)node);
        return node;
    }

    @Override
    public List<PathToGCRootOutputModel> queryPathToGCRoot(PathToGCRootInputModel input) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(input.sessionId());
        JSONObject params = new JSONObject().fluentPut("sessionId", (Object)input.sessionId()).fluentPut("tid", (Object)sessionModel.getIntProcessId()).fluentPut("rawId", (Object)input.rawId()).fluentPut("type", (Object)input.type()).fluentPut("nodeId", (Object)input.nodeId()).fluentPut("nodeIndex", (Object)input.nodeIndex()).fluentPut("pathNum", (Object)1).fluentPut("countDelta", (Object)input.countDelta());
        ArkHeapSnapshotGcRootPath response = ProfilerUtil.dispatch("ark.heapSnapshot", "ark.expandGcRootPath", params, ArkHeapSnapshotGcRootPath.class);
        List root = response.gcRootPath();
        if (root.isEmpty()) {
            return new ArrayList<PathToGCRootOutputModel>();
        }
        ArrayList<PathToGCRootOutputModel> nodes = new ArrayList<PathToGCRootOutputModel>();
        JsHeapSnapshotInstanceNode rootNode = (JsHeapSnapshotInstanceNode)root.get(0);
        Optional<DeepCodeInfo> rootInfo = RegUtil.parseArkTSNodeClassName(rootNode.getClassName());
        nodes.add(new PathToGCRootOutputModel(rootNode.getName(), rootNode.getId(), rootNode.getClassName(), rootNode.getRetainedSize(), rootNode.getDistance(), rootNode.getNodeIndex(), rootNode.getPathNode(), rootNode.getChildrenCount(), rootInfo.isPresent() && rootInfo.get().getBelongModule() != null));
        List retainerNodes = rootNode.getRetainerNodes();
        while (!retainerNodes.isEmpty()) {
            JsHeapSnapshotRetainerNode temp = (JsHeapSnapshotRetainerNode)retainerNodes.get(0);
            Optional<DeepCodeInfo> info = RegUtil.parseArkTSNodeClassName(temp.getClassName());
            nodes.add(new PathToGCRootOutputModel(temp.getName(), temp.getId(), temp.getClassName(), temp.getRetainedSize(), temp.getDistance(), temp.getNodeIndex(), temp.getPathNode(), temp.getChildrenCount(), info.isPresent() && info.get().getBelongModule() != null));
            retainerNodes = temp.getChildren();
        }
        return nodes;
    }

    private JSONObject generateQueryStatisticsDetailParam(String sessionId, SnapshotObjectModel objectModel) {
        SessionModel sessionModel = this.baseService.getSessionBySessionId(sessionId);
        ArrayList<Integer> pathIndex = new ArrayList<Integer>();
        if (objectModel.nodeIndex() != null) {
            pathIndex.add(objectModel.nodeIndex());
        }
        return new JSONObject().fluentPut("sessionId", (Object)sessionId).fluentPut("tid", (Object)Optional.ofNullable(objectModel.tid()).orElse(sessionModel.getIntProcessId())).fluentPut("rawId", (Object)objectModel.rawId()).fluentPut("type", (Object)objectModel.type()).fluentPut("pathNode", objectModel.pathNode()).fluentPut("nodeId", (Object)objectModel.nodeId()).fluentPut("nodeIndex", (Object)objectModel.nodeIndex()).fluentPut("start", (Object)objectModel.start()).fluentPut("length", (Object)objectModel.length()).fluentPut("pathIndex", pathIndex);
    }

    private JsHeapSnapshotRetainerNode getLexicalNode(String sessionId, SnapshotObjectModel objectModel, JsHeapSnapshotRetainerNode retainerNode, List<Integer> jumpNode) {
        List<Integer> jumpMiddleNode = this.queryJumpPathNode(sessionId, objectModel, retainerNode.getId(), retainerNode.getNodeIndex());
        jumpMiddleNode.add(retainerNode.getId());
        JsHeapSnapshotInstanceNode middleNode = this.querySnapshotNodeInfo(sessionId, objectModel, jumpMiddleNode, retainerNode.getId(), retainerNode.getNodeIndex());
        for (JsHeapSnapshotRetainerNode retainerMiddleNode : middleNode.getRetainerNodes()) {
            if (!retainerMiddleNode.getClassName().equals("sendable_env") && !retainerMiddleNode.getClassName().equals("lexical_env")) continue;
            jumpNode.clear();
            jumpNode.addAll(this.queryJumpPathNode(sessionId, objectModel, retainerMiddleNode.getId(), retainerMiddleNode.getNodeIndex()));
            jumpNode.add(retainerMiddleNode.getId());
            return retainerMiddleNode;
        }
        return new JsHeapSnapshotRetainerNode();
    }

    private void formatSnapshotChildrenNode(JsHeapSnapshotConstructorNode node) {
        ArrayList<SnapshotObjectDetailModel> children = new ArrayList<SnapshotObjectDetailModel>();
        for (JsHeapSnapshotInstanceNode it : node.getChildren()) {
            Optional<DeepCodeInfo> info = RegUtil.parseArkTSNodeClassName(it.getClassName());
            if (info.isEmpty()) {
                children.add(new SnapshotObjectDetailModel(it, "", ""));
                continue;
            }
            SnapshotObjectDetailModel detailModel = new SnapshotObjectDetailModel(it, info.get().getFunction(), info.get().getSourceFile());
            if (info.get().getBelongModule() != null) {
                detailModel.setCanJump(true);
            }
            children.add(detailModel);
        }
        node.setChildren(children);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "project", "com/huawei/smartprofiler/service/impl/SnapshotServiceImpl", "<init>"));
    }
}


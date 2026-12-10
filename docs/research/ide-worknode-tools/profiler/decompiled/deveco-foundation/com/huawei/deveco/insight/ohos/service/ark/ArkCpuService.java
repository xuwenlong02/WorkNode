/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.panda.websocket.protocol.types.profiler.Profile
 *  lombok.Generated
 *  org.apache.commons.collections.CollectionUtils
 *  org.apache.commons.io.FileUtils
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.commons.lang3.tuple.Pair
 */
package com.huawei.deveco.insight.ohos.service.ark;

import com.huawei.deveco.insight.ohos.ability.arkcpu.entity.CaptureNode;
import com.huawei.deveco.insight.ohos.ability.arkcpu.entity.CpuStates;
import com.huawei.deveco.insight.ohos.ability.arkcpu.entity.CpuTreeNode;
import com.huawei.deveco.insight.ohos.ability.arkcpu.entity.Range;
import com.huawei.deveco.insight.ohos.ability.arkcpu.entity.TopDownNode;
import com.huawei.deveco.insight.ohos.ability.arkcpu.model.CaptureNodeModel;
import com.huawei.deveco.insight.ohos.ability.arkcpu.parser.JSTraceParser;
import com.huawei.deveco.insight.ohos.ability.deepcode.decoder.NapiSymManager;
import com.huawei.deveco.insight.ohos.ability.stacksew.CallStackSewing;
import com.huawei.deveco.insight.ohos.cache.CacheManager;
import com.huawei.deveco.insight.ohos.cache.OfflineSymbolsCache;
import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.common.enums.CallStackFrameCategory;
import com.huawei.deveco.insight.ohos.common.enums.UnitKey;
import com.huawei.deveco.insight.ohos.dao.ArkVmProfilerDao;
import com.huawei.deveco.insight.ohos.manager.SessionTraceFileManager;
import com.huawei.deveco.insight.ohos.model.bo.SelectInterval;
import com.huawei.deveco.insight.ohos.model.bo.TimeRange;
import com.huawei.deveco.insight.ohos.model.dto.request.search.commonsearch.GlobalSearchArkTsByIndexDto;
import com.huawei.deveco.insight.ohos.model.dto.request.search.commonsearch.GlobalSearchArkTsByKeywordDto;
import com.huawei.deveco.insight.ohos.model.dto.request.search.subsearch.GlobalSearchArkTsSubLaneByIndexDto;
import com.huawei.deveco.insight.ohos.model.dto.request.search.subsearch.GlobalSearchArkTsSubLaneByKeywordDto;
import com.huawei.deveco.insight.ohos.model.vo.HiPerfNode;
import com.huawei.deveco.insight.ohos.service.file.JsTraceFileService;
import com.huawei.deveco.insight.ohos.utils.AssertUtil;
import com.huawei.deveco.insight.ohos.utils.DocumentUtils;
import com.huawei.deveco.insight.ohos.utils.FilePathUtil;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.ValidateUtil;
import com.huawei.deveco.panda.websocket.protocol.types.profiler.Profile;
import java.io.File;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedList;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import lombok.Generated;
import org.apache.commons.collections.CollectionUtils;
import org.apache.commons.io.FileUtils;
import org.apache.commons.lang3.StringUtils;
import org.apache.commons.lang3.tuple.Pair;

public class ArkCpuService {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(ArkCpuService.class);
    private static final Object LOCK = new Object();
    private static final String REGEX_ALL_BRACKETS = "\\(.*?\\)";
    private static final String CPU_PROFILER_SUFFIX_NAME = ".cpuprofile";
    private final Map<Integer, CaptureNode> captureTreeMap = new ConcurrentHashMap<Integer, CaptureNode>();
    private final Map<Integer, Set<Long>> targetAddrsMap = new ConcurrentHashMap<Integer, Set<Long>>();
    private final Map<Integer, List<CaptureNode>> targetNapiNodesMap = new HashMap<Integer, List<CaptureNode>>();
    private Pair<Pair<String, String>, List<SelectInterval>> searchIntervalPair;
    private HashMap<String, List<CaptureNode>> noSymbolsNode;

    public boolean processArkCpuProfile(String sessionId, int tid, Profile profile, long offset) {
        long traceId = System.currentTimeMillis();
        File traceFile = DocumentUtils.syncSaveFile(profile, String.format(Locale.ENGLISH, "CPU-%d-%d", traceId, tid), CPU_PROFILER_SUFFIX_NAME, true);
        if (!traceFile.exists()) {
            LOGGER.warn("Failed to save cpu profile.");
            return false;
        }
        String filePath = DocumentUtils.getFileCanonicalPath(traceFile);
        JsTraceFileService.getInstance().saveTraceFile(sessionId, UnitKey.CPU_PROFILE.getType(), filePath, traceId);
        SessionTraceFileManager.saveSessionTraceFileList(sessionId, filePath);
        return this.parseArkCpuProfileFile(sessionId, tid, traceFile, offset, true);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public boolean parseArkCpuProfileFile(String sessionId, int tid, File traceFile, long timeOffset, boolean shouldInsertDb) {
        Object object = LOCK;
        synchronized (object) {
            try {
                JSTraceParser jsTraceParser = new JSTraceParser();
                this.captureTreeMap.put(tid, jsTraceParser.parse(traceFile));
                this.captureTreeMap.get(tid).getChildren().sort(Comparator.comparingLong(CaptureNode::getStartTime));
                return this.handleArkCpuState(sessionId, tid, timeOffset, shouldInsertDb);
            }
            catch (ProfilerException e) {
                LOGGER.warn("Failed to parse ark cpu profile, cause parse error. {}.", e.getMessage());
                return false;
            }
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public boolean readAndParseCpuProfile(String sessionId, int tid, String filePath, long diffTime) {
        Object object = LOCK;
        synchronized (object) {
            File file = FileUtils.getFile((String[])new String[]{filePath});
            if (!file.exists()) {
                return false;
            }
            return this.parseArkCpuProfileFile(sessionId, tid, file, diffTime, false);
        }
    }

    private void filter(TopDownNode topDownNode, Range range, TopDownNode root) {
        topDownNode.update(range);
        Iterator iter = topDownNode.getChildren().iterator();
        while (iter.hasNext()) {
            TopDownNode top = (TopDownNode)iter.next();
            this.filter(top, range, root);
            if (top.getTotalCostPercent() != 0.0) continue;
            iter.remove();
        }
        double epsilon = 1.0E-6;
        double globalTotal = root.getGlobalTotal();
        if (Math.abs(globalTotal) < epsilon) {
            topDownNode.setTotalCostPercent(0.0);
            topDownNode.setChildrenCostPercent(0.0);
            topDownNode.setSelfCostPercent(0.0);
        } else {
            topDownNode.setTotalCostPercent(topDownNode.getGlobalTotal() / globalTotal);
            topDownNode.setChildrenCostPercent(topDownNode.getGlobalChildrenTotal() / globalTotal);
            topDownNode.setSelfCostPercent(topDownNode.getSelf() / globalTotal);
        }
        topDownNode.getChildren().sort(Comparator.comparingDouble(CpuTreeNode::getTotalCostPercent).reversed());
        if (CallStackFrameCategory.NAPI.name().toLowerCase(Locale.ENGLISH).equals(topDownNode.getCategory())) {
            topDownNode.setName(topDownNode.getName().replaceAll(REGEX_ALL_BRACKETS, ""));
        }
        if (topDownNode.getChildren().isEmpty()) {
            topDownNode.clearChildren();
        }
        topDownNode.clearNodes();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public List<TopDownNode> queryMergeDataByTime(List<Integer> tids, long startTimeUs, long endTimeUs) {
        Object object = LOCK;
        synchronized (object) {
            ArrayList<TopDownNode> topDownNodeList = new ArrayList<TopDownNode>();
            Range range = new Range(startTimeUs, endTimeUs);
            for (Integer tid : tids) {
                if (!this.captureTreeMap.containsKey(tid)) continue;
                TopDownNode topDownNode = new TopDownNode(this.captureTreeMap.get(tid));
                this.filter(topDownNode, range, topDownNode);
                topDownNode.setName(String.format(Locale.ENGLISH, "ArkVM [%s]", tid));
                topDownNodeList.add(topDownNode);
            }
            return topDownNodeList;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public List<HiPerfNode> queryIcicleCallStackByTime(List<Integer> tids, long startRecordTime) {
        Object object = LOCK;
        synchronized (object) {
            ArrayList<HiPerfNode> captureNodeList = new ArrayList<HiPerfNode>();
            for (Integer tid : tids) {
                if (!this.captureTreeMap.containsKey(tid)) continue;
                CaptureNode captureNode = this.captureTreeMap.get(tid);
                captureNode.getData().setName(String.format(Locale.ENGLISH, "ArkVM [%s]", tid));
                captureNodeList.add(this.getHiPerfNode(captureNode, startRecordTime, 0));
            }
            return captureNodeList;
        }
    }

    private HiPerfNode getHiPerfNode(CaptureNode captureNode, long startRecordTime, int depth) {
        HiPerfNode node = new HiPerfNode();
        long nodeStartTime = captureNode.getStartTime();
        node.setStartBootTime((Math.max(nodeStartTime, startRecordTime) - startRecordTime) * 1000L);
        node.setEndBootTime((captureNode.getEndTime() - startRecordTime) * 1000L);
        node.setTotalTime(captureNode.getEndTime() * 1000L - Math.max(nodeStartTime, startRecordTime) * 1000L);
        node.setFunctionName(captureNode.getData().getName());
        node.setThreadName(captureNode.getData().getName());
        node.setDepth(depth);
        node.setSource(captureNode.getSource() == null ? "" : captureNode.getSource());
        node.setUrl(captureNode.getData().getUrl());
        node.setCategory(captureNode.getFrameCategory().name().toLowerCase(Locale.ENGLISH));
        if (CallStackFrameCategory.NAPI.name().toLowerCase(Locale.ENGLISH).equals(node.getCategory())) {
            node.setFunctionName(node.getFunctionName().replaceAll(REGEX_ALL_BRACKETS, ""));
            node.setThreadName(node.getFunctionName().replaceAll(REGEX_ALL_BRACKETS, ""));
        }
        ArrayList<HiPerfNode> children = new ArrayList<HiPerfNode>();
        for (CaptureNode child : captureNode.getChildren()) {
            children.add(this.getHiPerfNode(child, startRecordTime, depth + 1));
        }
        node.setChildren(children);
        return node;
    }

    public boolean handleArkCpuState(String sessionId, int tid, long timeOffset, boolean shouldInsertDb) {
        if (!this.captureTreeMap.containsKey(tid)) {
            LOGGER.warn("The captureTree is not exist. Tid: {}.", tid);
            return false;
        }
        this.deleteErrorData(this.captureTreeMap.get(tid).getChildren());
        this.targetNapiNodesMap.put(tid, new ArrayList());
        this.targetAddrsMap.put(tid, new HashSet());
        ArrayList<CpuStates> cpuStates = new ArrayList<CpuStates>();
        this.recursiveProcessCaptureTree(tid, this.captureTreeMap.get(tid), cpuStates);
        if (shouldInsertDb) {
            return ArkVmProfilerDao.getInstance().insertArkCpuStates(sessionId, tid, cpuStates, timeOffset);
        }
        return true;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public int queryCaptureNodeCount(GlobalSearchArkTsByKeywordDto searchArkTsDto) {
        Object object = LOCK;
        synchronized (object) {
            int count = 0;
            if (this.captureTreeMap.isEmpty()) {
                return count;
            }
            TimeRange timeRange = new TimeRange(searchArkTsDto.getStartTime(), searchArkTsDto.getEndTime());
            for (Map.Entry<Integer, CaptureNode> nodeEntry : this.captureTreeMap.entrySet()) {
                String tid = nodeEntry.getKey().toString();
                this.tryUpdateSearchIntervalList(nodeEntry.getValue(), tid, timeRange, searchArkTsDto);
                if (CollectionUtils.isEmpty((Collection)((Collection)this.searchIntervalPair.getRight()))) continue;
                count += ((List)this.searchIntervalPair.getRight()).size();
            }
            return count;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public int querySubLaneCaptureNodeCount(GlobalSearchArkTsSubLaneByKeywordDto searchArkTsDto) {
        Object object = LOCK;
        synchronized (object) {
            int threadId = searchArkTsDto.getTid();
            if (!this.captureTreeMap.containsKey(searchArkTsDto.getTid())) {
                return 0;
            }
            TimeRange timeRange = new TimeRange(searchArkTsDto.getStartTime(), searchArkTsDto.getEndTime());
            GlobalSearchArkTsByKeywordDto searchDto = GlobalSearchArkTsByKeywordDto.from(searchArkTsDto);
            this.tryUpdateSearchIntervalList(this.captureTreeMap.get(threadId), Integer.toString(threadId), timeRange, searchDto);
            if (CollectionUtils.isEmpty((Collection)((Collection)this.searchIntervalPair.getRight()))) {
                return 0;
            }
            return ((List)this.searchIntervalPair.getRight()).size();
        }
    }

    private void tryUpdateSearchIntervalList(CaptureNode captureNode, String tid, TimeRange timeRange, GlobalSearchArkTsByKeywordDto globalSearchArkTsByKeywordDto) {
        List<SelectInterval> targetIntervalList = this.bfsCaptureNode(captureNode, tid, timeRange, globalSearchArkTsByKeywordDto);
        targetIntervalList.sort(Comparator.comparingLong(SelectInterval::getStartTime));
        this.searchIntervalPair = Pair.of((Object)Pair.of((Object)globalSearchArkTsByKeywordDto.getSessionId(), (Object)globalSearchArkTsByKeywordDto.getKeyword()), targetIntervalList);
    }

    private List<SelectInterval> bfsCaptureNode(CaptureNode root, String tid, TimeRange timeRange, GlobalSearchArkTsByKeywordDto globalSearchArkTsByKeywordDto) {
        ArrayList<SelectInterval> targetIntervalList = new ArrayList<SelectInterval>();
        int depth = 0;
        long startTime = timeRange.getStartTime();
        long endTime = timeRange.getEndTime();
        LinkedList<CaptureNode> queue = new LinkedList<CaptureNode>();
        queue.offer(root);
        while (!queue.isEmpty()) {
            ++depth;
            for (int size = queue.size(); size > 0; --size) {
                CaptureNode node = (CaptureNode)queue.poll();
                AssertUtil.notNull((Object)node, "node must not be null when bfsCaptureNode");
                if (this.isMatchKeyWord(tid, node, globalSearchArkTsByKeywordDto)) {
                    this.addValidInterval(node, startTime, endTime, depth, targetIntervalList);
                }
                for (CaptureNode child : node.getChildren()) {
                    queue.offer(child);
                }
            }
        }
        return targetIntervalList;
    }

    private boolean isMatchKeyWord(String tid, CaptureNode node, GlobalSearchArkTsByKeywordDto searchArkTsDto) {
        boolean isMatchTid = searchArkTsDto.getKeyword().equals(tid);
        boolean isMatchFunctionName = searchArkTsDto.getIsIgnoreCase() != false ? this.isFunctionNameMatchWithNoCase(node, searchArkTsDto.getKeyword()) : this.isFunctionNameMatchWithCase(node, searchArkTsDto.getKeyword());
        return isMatchTid || isMatchFunctionName;
    }

    private boolean isFunctionNameMatchWithCase(CaptureNode node, String searchFunctionName) {
        if (node.getFrameCategory().name().toLowerCase(Locale.ENGLISH).equals(CallStackFrameCategory.NAPI.name().toLowerCase(Locale.ENGLISH))) {
            return node.getData().getName().replaceAll(REGEX_ALL_BRACKETS, "").contains(searchFunctionName);
        }
        return node.getData().getName().contains(searchFunctionName);
    }

    private boolean isFunctionNameMatchWithNoCase(CaptureNode node, String searchFunctionName) {
        if (node.getFrameCategory().name().toLowerCase(Locale.ENGLISH).equals(CallStackFrameCategory.NAPI.name().toLowerCase(Locale.ENGLISH))) {
            String sourceFunctionName = node.getData().getName().replaceAll(REGEX_ALL_BRACKETS, "").toLowerCase(Locale.ENGLISH);
            return sourceFunctionName.contains(searchFunctionName.toLowerCase(Locale.ENGLISH));
        }
        return node.getData().getName().toLowerCase(Locale.ENGLISH).contains(searchFunctionName.toLowerCase(Locale.ENGLISH));
    }

    private void addValidInterval(CaptureNode node, long startTime, long endTime, int depth, List<SelectInterval> targetIntervalList) {
        if (this.isInSearchTimeInterval(startTime, endTime, node.getStartTime(), node.getEndTime())) {
            long finalStartTime = Math.max(node.getStartTime(), startTime);
            long finalEndTime = Math.min(node.getEndTime(), endTime);
            targetIntervalList.add(SelectInterval.builder().startTime(finalStartTime).endTime(finalEndTime).expandKey(node.getData().getName()).depth(depth).build());
        }
    }

    private boolean isInSearchTimeInterval(long startTime, long endTime, long nodeStartTime, long nodeEndTime) {
        return nodeStartTime != nodeEndTime && nodeEndTime > startTime && nodeStartTime < endTime;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public Optional<SelectInterval> queryCaptureNodeResult(GlobalSearchArkTsByIndexDto searchArkTsDto) {
        Object object = LOCK;
        synchronized (object) {
            int index = searchArkTsDto.getIndex();
            TimeRange timeRange = new TimeRange(searchArkTsDto.getStartTime(), searchArkTsDto.getEndTime());
            for (Map.Entry<Integer, CaptureNode> nodeEntry : this.captureTreeMap.entrySet()) {
                String tid = nodeEntry.getKey().toString();
                this.tryUpdateSearchIntervalList(nodeEntry.getValue(), tid, timeRange, searchArkTsDto);
                if (this.searchIntervalPair.getRight() != null && index < ((List)this.searchIntervalPair.getRight()).size()) {
                    SelectInterval selectInterval = (SelectInterval)((List)this.searchIntervalPair.getRight()).get(index);
                    selectInterval.setThreadId(nodeEntry.getKey());
                    return Optional.of(selectInterval);
                }
                index -= ((List)this.searchIntervalPair.getRight()).size();
            }
            return Optional.empty();
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public Optional<SelectInterval> querySubLaneCaptureNodeResult(GlobalSearchArkTsSubLaneByIndexDto searchArkTsDto) {
        ValidateUtil.validate(searchArkTsDto);
        Object object = LOCK;
        synchronized (object) {
            int index = searchArkTsDto.getIndex();
            int threadId = searchArkTsDto.getTid();
            TimeRange timeRange = new TimeRange(searchArkTsDto.getStartTime(), searchArkTsDto.getEndTime());
            GlobalSearchArkTsByKeywordDto searchDto = GlobalSearchArkTsByIndexDto.from(searchArkTsDto);
            this.tryUpdateSearchIntervalList(this.captureTreeMap.get(threadId), Integer.toString(threadId), timeRange, searchDto);
            if (this.searchIntervalPair.getRight() != null && index >= ((List)this.searchIntervalPair.getRight()).size()) {
                return Optional.empty();
            }
            SelectInterval selectInterval = (SelectInterval)((List)this.searchIntervalPair.getRight()).get(index);
            selectInterval.setThreadId(threadId);
            return Optional.of(selectInterval);
        }
    }

    private void recursiveProcessCaptureTree(int tid, CaptureNode father, List<CpuStates> cpuStates) {
        int childrenLength;
        String functionName = father.getData().getName();
        if (functionName.contains("(NAPI)") && functionName.matches(".*\\d+.*")) {
            this.targetNapiNodesMap.get(tid).add(father);
            long address = CallStackSewing.getJsNapiAddr(functionName);
            if (address >= 0L) {
                this.targetAddrsMap.get(tid).add(address);
            }
        }
        if ((childrenLength = father.getChildren().size()) == 0) {
            this.addLeafNode(father, cpuStates);
            return;
        }
        if (father.getStartTime() < father.getChildren().get(0).getStartTime()) {
            this.addFatherNode(father, cpuStates, father.getStartTime(), father.getChildren().get(0).getStartTime());
        }
        for (int i = 0; i < childrenLength; ++i) {
            CaptureNode captureNode = father.getChildren().get(i);
            this.recursiveProcessCaptureTree(tid, captureNode, cpuStates);
            long endTime = captureNode.getEndTime();
            if (i < childrenLength - 1 && endTime < father.getChildren().get(i + 1).getStartTime()) {
                this.addFatherNode(father, cpuStates, endTime, father.getChildren().get(i + 1).getStartTime());
            }
            if (i != childrenLength - 1 || endTime >= father.getEndTime()) continue;
            this.addFatherNode(father, cpuStates, endTime, father.getEndTime());
        }
    }

    private void addLeafNode(CaptureNode captureNode, List<CpuStates> cpuStates) {
        CpuStates cpuState = CpuStates.builder().name(captureNode.getData().getName()).timestamp(captureNode.getStartTime()).endTime(captureNode.getEndTime()).duration(captureNode.getEndTime() - captureNode.getStartTime()).type(captureNode.getFrameCategory().name().toLowerCase(Locale.ENGLISH)).build();
        if (cpuState.getTimestamp() != 0L && cpuState.getEndTime() != 0L && cpuState.getDuration() != 0L) {
            cpuStates.add(cpuState);
        }
    }

    private void addFatherNode(CaptureNode captureNode, List<CpuStates> cpuStates, long startTime, long endTime) {
        CpuStates cpuState = CpuStates.builder().name(captureNode.getData().getName()).timestamp(startTime).endTime(endTime).duration(endTime - startTime).type(captureNode.getFrameCategory().name().toLowerCase(Locale.ENGLISH)).build();
        if (cpuState.getTimestamp() != 0L && cpuState.getEndTime() != 0L && cpuState.getDuration() != 0L) {
            cpuStates.add(cpuState);
        }
    }

    private void deleteErrorData(List<CaptureNode> captureNodes) {
        Iterator<CaptureNode> iter = captureNodes.iterator();
        while (iter.hasNext()) {
            CaptureNode captureNode = iter.next();
            if (captureNode.getStartTime() == 0L || captureNode.getEndTime() == 0L) {
                iter.remove();
                continue;
            }
            this.deleteErrorData(captureNode.getChildren());
        }
    }

    public void deleteSession(String sessionId) {
        this.captureTreeMap.remove(Integer.valueOf(sessionId));
        this.targetAddrsMap.remove(Integer.valueOf(sessionId));
        this.targetNapiNodesMap.remove(Integer.valueOf(sessionId));
    }

    public void releaseAllMemoryResources() {
        this.captureTreeMap.clear();
        this.targetAddrsMap.clear();
        this.targetNapiNodesMap.clear();
    }

    public Set<Long> getTargetAddrsMap(int tid) {
        return this.targetAddrsMap.get(tid);
    }

    public List<CaptureNode> getTargetJsNodesMap(int tid) {
        return this.targetNapiNodesMap.get(tid);
    }

    public boolean importOfflineSymbols(String symbolSoPath, Set<String> soNameList, String sessionId) {
        if (this.noSymbolsNode == null) {
            this.noSymbolsNode = new HashMap();
            for (Map.Entry<Integer, CaptureNode> entry : this.captureTreeMap.entrySet()) {
                this.getNoSymbolNodes(entry.getValue(), this.noSymbolsNode);
            }
        }
        boolean isSuccess = true;
        HashMap<String, String> importSoList = NapiSymManager.getInstance().findSoName(symbolSoPath, this.noSymbolsNode);
        for (Map.Entry<String, List<CaptureNode>> entry : this.noSymbolsNode.entrySet()) {
            String soName = entry.getKey();
            List<CaptureNode> nodes = entry.getValue();
            if (!importSoList.containsKey(soName)) {
                LOGGER.warn("Import symbols fail. so not exists. so: {}", soName);
                continue;
            }
            File soPath = new File(importSoList.get(soName));
            if (!soPath.exists()) {
                LOGGER.warn("Import symbols fail. so not exists. so: {}", soName);
                continue;
            }
            List<String> noSymbolsAddrList = nodes.stream().map(node -> Long.toHexString(node.getSourceAddr())).toList();
            Map<String, String> symbols = NapiSymManager.getInstance().parseSymbolsList(soPath.getPath(), noSymbolsAddrList);
            if (symbols.isEmpty()) {
                LOGGER.warn("Failed to get symbols. so: {}, addr count: {}", soPath.getPath(), noSymbolsAddrList.size());
                isSuccess = false;
                continue;
            }
            for (CaptureNode node2 : this.noSymbolsNode.get(soName)) {
                String functionName = symbols.getOrDefault(Long.toHexString(node2.getSourceAddr()), null);
                if (StringUtils.isEmpty((CharSequence)functionName)) continue;
                CaptureNodeModel nodeData = node2.getData();
                CacheManager.getInstance(OfflineSymbolsCache.class).getCacheOrDefault(sessionId, new OfflineSymbolsCache()).addData(soName, nodeData.getName(), functionName);
                nodeData.setName(functionName);
            }
            soNameList.add(soName);
        }
        return isSuccess;
    }

    private void getNoSymbolNodes(CaptureNode root, HashMap<String, List<CaptureNode>> noSymbolsNode) {
        if (root.getData().getName().startsWith("0x")) {
            FilePathUtil.getValidFileName(root.getSource()).ifPresent(soName -> noSymbolsNode.computeIfAbsent((String)soName, key -> new ArrayList()).add(root));
        }
        root.getChildren().forEach(childrenTree -> this.getNoSymbolNodes((CaptureNode)childrenTree, noSymbolsNode));
    }

    @Generated
    public ArkCpuService() {
    }
}


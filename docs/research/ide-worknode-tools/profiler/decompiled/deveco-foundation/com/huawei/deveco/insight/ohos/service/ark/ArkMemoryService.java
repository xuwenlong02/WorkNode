/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.intellij.notification.NotificationType
 *  lombok.Generated
 *  org.apache.commons.collections.CollectionUtils
 *  org.roaringbitmap.RoaringBitmap
 */
package com.huawei.deveco.insight.ohos.service.ark;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.insight.ohos.LangProps;
import com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotConstructorNode;
import com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotDetailNode;
import com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotInstanceNode;
import com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotMergedNode;
import com.huawei.deveco.insight.ohos.ability.arkmemory.JsHeapSnapshotRootNode;
import com.huawei.deveco.insight.ohos.ability.arkmemory.MergedNodeAndConstructorName;
import com.huawei.deveco.insight.ohos.ability.arkmemory.clusteringrule.ClusterManager;
import com.huawei.deveco.insight.ohos.ability.arkmemory.clusteringrule.ClusterNodeRef;
import com.huawei.deveco.insight.ohos.ability.arkmemory.clusteringrule.ClusteringRule;
import com.huawei.deveco.insight.ohos.ability.arkmemory.clusteringrule.ClusteringRuleType;
import com.huawei.deveco.insight.ohos.ability.arkmemory.clusteringrule.JsHeapSnapshotClusterNode;
import com.huawei.deveco.insight.ohos.ability.arkmemory.entity.AssignStack;
import com.huawei.deveco.insight.ohos.ability.arkmemory.entity.HeapSnapshot;
import com.huawei.deveco.insight.ohos.ability.arkmemory.entity.RawHeapSnapshot;
import com.huawei.deveco.insight.ohos.ability.arkmemory.entity.TraceTree;
import com.huawei.deveco.insight.ohos.ability.arkmemory.instancefilters.MemoryObject;
import com.huawei.deveco.insight.ohos.ability.arkmemory.parser.ParseTools;
import com.huawei.deveco.insight.ohos.ability.distance.DistanceNode;
import com.huawei.deveco.insight.ohos.common.NotificationError;
import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.common.constant.NativeAllocationConstant;
import com.huawei.deveco.insight.ohos.common.enums.UnitKey;
import com.huawei.deveco.insight.ohos.dao.ArkVmProfilerDao;
import com.huawei.deveco.insight.ohos.dao.NativeHookDao;
import com.huawei.deveco.insight.ohos.model.bo.allocation.NativeAllocationCallTree;
import com.huawei.deveco.insight.ohos.model.bo.allocation.NativeFrameEntity;
import com.huawei.deveco.insight.ohos.model.bo.allocation.NativeHookEventEntity;
import com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkAssignStackRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkHeapNodeExpandClusterRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkHeapNodeExpandRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkMergedReferenceRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkSnapshotParseRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.common.CommonQueryRequest;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkClusterChildrenResponse;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkDeObfuscationFileDetail;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkHeapLeakParseResult;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.ArkHeapSnapshotDetail;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.ClusteringRuleSelect;
import com.huawei.deveco.insight.ohos.model.dto.response.ark.NativeAddrList;
import com.huawei.deveco.insight.ohos.model.po.allocation.NativeHookEvent;
import com.huawei.deveco.insight.ohos.model.po.allocation.NativeHookStatisticsEventPO;
import com.huawei.deveco.insight.ohos.service.allocation.NativeHookEventService;
import com.huawei.deveco.insight.ohos.service.ark.ArkHeapLeakFileManager;
import com.huawei.deveco.insight.ohos.service.ark.MemoryServiceBase;
import com.huawei.deveco.insight.ohos.service.ark.MergedNodeDataManager;
import com.huawei.deveco.insight.ohos.service.arkui.ComponentMemoryService;
import com.huawei.deveco.insight.ohos.utils.BalloonNotification;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.singleton.SingletonContainer;
import com.huawei.deveco.insight.ohos.utils.trace.TraceUtils;
import com.intellij.notification.NotificationType;
import java.io.File;
import java.math.BigInteger;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import java.util.stream.Collectors;
import lombok.Generated;
import org.apache.commons.collections.CollectionUtils;
import org.roaringbitmap.RoaringBitmap;

public class ArkMemoryService
extends MemoryServiceBase {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(ArkMemoryService.class);
    private static final String HEAP_TIMELINE_SUFFIX_NAME = ".heaptimeline";
    private static final List<String> CLUSTERING_STRING_CLASS_NAME = List.of("(string)");
    private static final List<String> CLUSTERING_HANDLE_CLASS_NAMES = List.of("LocalHandleRoot", "GlobalHandleRoot");
    private static final Object MERGED_LOCK = new Object();
    private final HashMap<Integer, HashMap<Integer, TraceTree>> traceTreeMap = new HashMap();
    private final HashMap<Integer, HashMap<Integer, Integer>> nodesMap = new HashMap();
    private final HashMap<String, List<String>> clusterRulesMap = new HashMap();
    private String sourceMapPath;
    private String nameCachePath;
    private List<ClusteringRule> clusteringRules;

    private boolean isSameClusteringRules(List<ClusteringRule> currentRules, List<ClusteringRule> newRules) {
        if (currentRules == newRules) {
            return true;
        }
        if (currentRules == null || newRules == null) {
            return false;
        }
        if (currentRules.size() != newRules.size()) {
            return false;
        }
        for (int i = 0; i < currentRules.size(); ++i) {
            if (currentRules.get(i).getType() == newRules.get(i).getType()) continue;
            return false;
        }
        return true;
    }

    public void setClusterRules(String rawId, String className, List<String> stringRules) {
        this.clusteringRules = ClusterManager.transformClusteringRuleByStrings(stringRules);
        if (rawId != null && className != null) {
            this.clusterRulesMap.put(rawId + "_" + className, stringRules);
        }
    }

    public List<ClusteringRule> getClusterRules() {
        return this.clusteringRules != null ? this.clusteringRules : new ArrayList<ClusteringRule>();
    }

    public List<ClusteringRule> getClusterRulesByClassName(String rawId, String className) {
        List<ClusteringRuleSelect> selects = this.getClusterRuleSelects(rawId, className);
        List<String> selectedRules = selects.stream().filter(ClusteringRuleSelect::isSelected).map(ClusteringRuleSelect::getClusteringRule).filter(rule -> !rule.equals("default")).toList();
        if (selectedRules.isEmpty()) {
            return new ArrayList<ClusteringRule>();
        }
        ArrayList<String> subRules = new ArrayList<String>();
        for (String rule2 : selectedRules) {
            subRules.addAll(List.of(rule2.split(",")));
        }
        return ClusterManager.transformClusteringRuleByStrings(subRules);
    }

    public List<ClusteringRuleSelect> getClusterRuleSelects(String rawId, String className) {
        String key = rawId + "_" + className;
        List<String> savedRules = this.clusterRulesMap.get(key);
        List<String> defaultRules = this.getDefaultClusterRules(className);
        ArrayList<ClusteringRuleSelect> result = new ArrayList<ClusteringRuleSelect>();
        String matchedRule = null;
        if (savedRules != null) {
            String savedJoined = String.join((CharSequence)",", savedRules);
            for (String rule : defaultRules) {
                if (rule.equals("default") || !rule.equals(savedJoined)) continue;
                matchedRule = rule;
                break;
            }
        }
        for (String rule : defaultRules) {
            boolean selected = rule.equals("default") ? matchedRule == null : rule.equals(matchedRule);
            result.add(new ClusteringRuleSelect(rule, selected));
        }
        return result;
    }

    private List<String> getDefaultClusterRules(String className) {
        if (className != null && CLUSTERING_STRING_CLASS_NAME.contains(className)) {
            return List.of("default", "GC_ROOT_PATH");
        }
        if (className != null) {
            if (CLUSTERING_HANDLE_CLASS_NAMES.stream().anyMatch(className::contains)) {
                return List.of("default", "CLASS_NAME", "NATIVE_LIST", "CLASS_NAME,NATIVE_LIST");
            }
        }
        return List.of("default", "GC_ROOT_PATH", "PROPERTY", "PROPERTY,GC_ROOT_PATH");
    }

    public static boolean compareHexStrings(String h1, String h2) {
        if (h1 == null || h1.isEmpty() || h2 == null || h2.isEmpty()) {
            LOGGER.warn("compared string is invalid.");
            return false;
        }
        String s1 = ArkMemoryService.normalize(h1);
        String s2 = ArkMemoryService.normalize(h2);
        BigInteger val1 = new BigInteger(s1, 16);
        BigInteger val2 = new BigInteger(s2, 16);
        return val1.equals(val2);
    }

    private static String normalize(String hex) {
        if (hex.startsWith("0x") || hex.startsWith("0X")) {
            return hex.substring(2);
        }
        return hex;
    }

    public static String formatAddress(String hex) {
        String upperHex = hex.toUpperCase(Locale.ROOT);
        StringBuilder sb = new StringBuilder(18);
        sb.append("0x");
        for (int i = 0; i < 16 - upperHex.length(); ++i) {
            sb.append('0');
        }
        sb.append(upperHex);
        return sb.toString();
    }

    @Override
    protected String getDataTypeBySuffix(String suffixName) {
        return HEAP_TIMELINE_SUFFIX_NAME.equals(suffixName) ? UnitKey.HEAP_TIMELINE.getType() : UnitKey.HEAP_SNAPSHOT.getType();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public boolean parseArkHeapTimeline(String sessionId, int tid, RawHeapSnapshot heapSnapshot, boolean isImport) {
        Object object = LOCK;
        synchronized (object) {
            this.heapTimelineRootMap.put(tid, new JsHeapSnapshotRootNode("ArkHeapTimeline", heapSnapshot));
            this.initParams(tid);
            this.processSamples(tid);
            this.initTraceTreeMap(heapSnapshot, tid);
            if (!isImport) {
                long currentTraceId = System.currentTimeMillis();
                this.savaTraceFile(currentTraceId, heapSnapshot, HEAP_TIMELINE_SUFFIX_NAME, sessionId, tid);
            }
        }
        return true;
    }

    private void initTraceTreeMap(RawHeapSnapshot heapSnapshot, int tid) {
        List<Object> traceTree = heapSnapshot.getTraceTree();
        if (traceTree != null && !traceTree.isEmpty()) {
            this.traceTreeMap.put(tid, new HashMap());
            this.handleTraceTree(tid, this.convertToObjList(traceTree.get(0)), -1);
            this.handleNodeIdToTraceNodeId(tid, Arrays.stream(heapSnapshot.getNodes()).boxed().collect(Collectors.toList()));
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public synchronized MemoryObject expandSnapshotDetail(ArkHeapNodeExpandRequest request) {
        Object object = LOCK;
        synchronized (object) {
            return switch (request.getPathNode().size()) {
                case 1 -> this.expandConstructor(request);
                case 2 -> this.expandInstance(request, true);
                case 3 -> this.expandDetail(request, true);
                default -> this.expandDetailAndMore(this.expandInstance(request, false), request.getPathNode().size(), request);
            };
        }
    }

    private JsHeapSnapshotConstructorNode findConstructorNode(String rawId, int constructorNodeId) {
        List<JsHeapSnapshotConstructorNode> nodes = ((JsHeapSnapshotRootNode)this.heapSnapshotRootMap.get(rawId)).getConstructorNodes();
        if (nodes == null) {
            nodes = Collections.emptyList();
        }
        return nodes.stream().filter(node -> node.getId() == constructorNodeId).findFirst().orElse(null);
    }

    private List<JsHeapSnapshotClusterNode> deepCopyClusterNodes(List<JsHeapSnapshotClusterNode> clusterList, ClusterPaginationContext ctx, List<? extends JsHeapSnapshotInstanceNode> parentChildren) {
        int endPosition = Math.min(ctx.startPosition() + 100, clusterList.size());
        List<JsHeapSnapshotClusterNode> subList = clusterList.subList(ctx.startPosition(), endPosition);
        ArrayList<JsHeapSnapshotClusterNode> result = new ArrayList<JsHeapSnapshotClusterNode>();
        for (int i = 0; i < subList.size(); ++i) {
            JsHeapSnapshotClusterNode original = subList.get(i);
            if (original.getId() == null) {
                original.setId(ctx.baseId() * 100000 + (ctx.startPosition() + i));
            }
            result.add(this.buildClusterNodeCopy(original, parentChildren, ctx));
        }
        return result;
    }

    private JsHeapSnapshotClusterNode buildClusterNodeCopy(JsHeapSnapshotClusterNode original, List<? extends JsHeapSnapshotInstanceNode> parentChildren, ClusterPaginationContext ctx) {
        return JsHeapSnapshotClusterNode.builder().id(original.getId()).name(original.getName()).extraInfo(original.getExtraInfo()).clusteringKey(original.getClusteringKey()).distance(original.getDistance()).instances(this.resolveInstanceRefs(original, parentChildren)).details(this.resolveDetailRefs(original, parentChildren)).count(original.getCount()).totalShallowSize(original.getTotalShallowSize()).totalRetainedSize(original.getTotalRetainedSize()).nativeSize(original.getNativeSize()).retainedNativeSize(original.getRetainedNativeSize()).level(original.getLevel()).totalInstanceCountPercent(ParseTools.calculatePercentage(original.getCount(), ctx.childrenCount())).retainedNativeSizePercent(ParseTools.calculatePercentage(original.getRetainedNativeSize(), ctx.retainedSize())).nativeSizePercent(ParseTools.calculatePercentage(original.getNativeSize(), ctx.nativeSize())).totalShallowSizePercent(ParseTools.calculatePercentage(original.getTotalShallowSize(), ctx.shallowSize())).totalRetainedSizePercent(ParseTools.calculatePercentage(original.getTotalRetainedSize(), ctx.retainedSize())).build();
    }

    private List<JsHeapSnapshotInstanceNode> resolveInstanceRefs(JsHeapSnapshotClusterNode cluster, List<? extends JsHeapSnapshotInstanceNode> parentChildren) {
        List<ClusterNodeRef> refs = cluster.getInstanceRefs();
        if (refs == null || refs.isEmpty()) {
            return new ArrayList<JsHeapSnapshotInstanceNode>();
        }
        int limit = Math.min(100, refs.size());
        ArrayList<JsHeapSnapshotInstanceNode> instances = new ArrayList<JsHeapSnapshotInstanceNode>(limit);
        for (int j = 0; j < limit; ++j) {
            instances.add(parentChildren.get(refs.get(j).getIndex()));
        }
        return instances;
    }

    private List<JsHeapSnapshotDetailNode> resolveDetailRefs(JsHeapSnapshotClusterNode cluster, List<? extends JsHeapSnapshotInstanceNode> parentChildren) {
        List<ClusterNodeRef> refs = cluster.getDetailRefs();
        if (refs == null || refs.isEmpty()) {
            return new ArrayList<JsHeapSnapshotDetailNode>();
        }
        int limit = Math.min(100, refs.size());
        ArrayList<JsHeapSnapshotDetailNode> details = new ArrayList<JsHeapSnapshotDetailNode>(limit);
        for (int j = 0; j < limit; ++j) {
            int index = refs.get(j).getIndex();
            JsHeapSnapshotInstanceNode jsHeapSnapshotInstanceNode = parentChildren.get(index);
            if (!(jsHeapSnapshotInstanceNode instanceof JsHeapSnapshotDetailNode)) continue;
            JsHeapSnapshotDetailNode detailNode = (JsHeapSnapshotDetailNode)jsHeapSnapshotInstanceNode;
            details.add(detailNode);
        }
        return details;
    }

    private ArkClusterChildrenResponse paginateClusterChildren(JsHeapSnapshotClusterNode cluster, int childStart, int childLength, List<? extends JsHeapSnapshotInstanceNode> parentChildren) {
        if (cluster.isInstanceCluster()) {
            List<ClusterNodeRef> refs = cluster.getInstanceRefs();
            int totalChildCount = refs.size();
            int childEnd = Math.min(childStart + childLength, totalChildCount);
            ArrayList<JsHeapSnapshotInstanceNode> resolvedInstances = new ArrayList<JsHeapSnapshotInstanceNode>();
            for (int i = childStart; i < childEnd; ++i) {
                int index = refs.get(i).getIndex();
                resolvedInstances.add(parentChildren.get(index));
            }
            return new ArkClusterChildrenResponse(resolvedInstances, null, totalChildCount, childStart, childEnd - 1);
        }
        List<ClusterNodeRef> refs = cluster.getDetailRefs();
        int totalChildCount = refs.size();
        int childEnd = Math.min(childStart + childLength, totalChildCount);
        ArrayList<JsHeapSnapshotDetailNode> resolvedDetails = new ArrayList<JsHeapSnapshotDetailNode>();
        for (int i = childStart; i < childEnd; ++i) {
            int index = refs.get(i).getIndex();
            if (!(parentChildren.get(index) instanceof JsHeapSnapshotDetailNode)) continue;
            resolvedDetails.add((JsHeapSnapshotDetailNode)parentChildren.get(index));
        }
        return new ArkClusterChildrenResponse(null, resolvedDetails, totalChildCount, childStart, childEnd - 1);
    }

    private static ArkClusterChildrenResponse emptyClusterResponse() {
        return new ArkClusterChildrenResponse(Collections.emptyList(), Collections.emptyList(), 0, 0, 0);
    }

    private String getEventType(String eventType, long size) {
        String format = NativeAllocationConstant.ALLOC_SIZE_FORMAT_MAP.get(eventType);
        if (format == null) {
            LOGGER.warn("Unknown event type while convertNativeMemory: {}", eventType);
            return "";
        }
        return String.format(format, size);
    }

    public void queryAllAddrListByInstanceNode(ArkHeapNodeExpandClusterRequest request, JsHeapSnapshotInstanceNode instanceNode) {
        try {
            long startTime = System.currentTimeMillis();
            if (instanceNode == null) {
                LOGGER.warn("Failed to get instanceNode from request");
                return;
            }
            List<JsHeapSnapshotDetailNode> children = instanceNode.getChildren();
            if (CollectionUtils.isEmpty(children)) {
                LOGGER.warn("InstanceNode has no children, nodeId: {}", instanceNode.getId());
                return;
            }
            JsHeapSnapshotRootNode rootNode = (JsHeapSnapshotRootNode)this.heapSnapshotRootMap.get(request.getRawId());
            if (rootNode == null) {
                return;
            }
            Map<String, Integer> objectIdMap = rootNode.getRaw().getObjectIdMap();
            if (objectIdMap == null) {
                return;
            }
            Set<Integer> childNodeIds = children.stream().map(JsHeapSnapshotInstanceNode::getId).collect(Collectors.toSet());
            Map<Integer, Set<String>> nodeIdToAddrSet = this.buildNodeIdToAddrIndex(childNodeIds, objectIdMap);
            HashSet<String> allAddrSet = new HashSet<String>();
            nodeIdToAddrSet.values().forEach(allAddrSet::addAll);
            NativeEventResult eventResult = this.batchQueryNativeEvents(allAddrSet, request.getSessionId());
            this.attachNativeDataToChildren(children, nodeIdToAddrSet, eventResult.addressToLatestEvent, eventResult.stackFrameMap);
            long endTime = System.currentTimeMillis();
            LOGGER.info("queryAllAddrListByInstanceNode cost time: " + (endTime - startTime) + " ms");
        }
        catch (ProfilerException profilerException) {
            LOGGER.error("queryAllAddrListByInstanceNode error:", profilerException.getErrorMessage());
        }
        catch (Exception e) {
            e.printStackTrace();
            LOGGER.error("queryAllAddrListByInstanceNode error:", e.getMessage());
        }
    }

    private Map<Integer, Set<String>> buildNodeIdToAddrIndex(Set<Integer> childNodeIds, Map<String, Integer> objectIdMap) {
        HashMap<Integer, Set<String>> nodeIdToAddrSet = new HashMap<Integer, Set<String>>();
        for (Map.Entry<String, Integer> entry : objectIdMap.entrySet()) {
            Integer nodeId = entry.getValue();
            if (nodeId == null || !childNodeIds.contains(nodeId)) continue;
            nodeIdToAddrSet.computeIfAbsent(nodeId, k -> new HashSet()).add(entry.getKey());
        }
        return nodeIdToAddrSet;
    }

    private NativeEventResult batchQueryNativeEvents(Set<String> allAddrSet, String sessionId) {
        if (allAddrSet.isEmpty()) {
            return new NativeEventResult(Collections.emptyMap(), Collections.emptyMap());
        }
        NativeHookEventService nativeHookEventService = SingletonContainer.getInstance(NativeHookEventService.class, new Object[0]);
        List<NativeHookEvent> allEvents = nativeHookEventService.queryLatestAllocationEventInfosByAddress(allAddrSet, sessionId, 0L, Long.MAX_VALUE, 2);
        if (!CollectionUtils.isEmpty(allEvents)) {
            Map<Long, NativeHookEvent> addressToLatestEvent = allEvents.stream().collect(Collectors.toMap(NativeHookEvent::getAddress, e -> e, (e1, e2) -> e1.getTimestamp() >= e2.getTimestamp() ? e1 : e2));
            List eventEntityList = allEvents.stream().map(NativeHookEventEntity::new).collect(Collectors.toList());
            Map<Integer, List<NativeFrameEntity>> stackFrameMap = nativeHookEventService.buildCallstackFrameMap(sessionId, eventEntityList);
            return new NativeEventResult(addressToLatestEvent, stackFrameMap);
        }
        return this.batchQueryStatisticsNativeEvents(allAddrSet, sessionId, List.of(NativeAllocationConstant.MemoryType.ARK_GLOBAL_HANDLE.name(), NativeAllocationConstant.MemoryType.ARK_LOCAL_HANDLE.name()));
    }

    private NativeEventResult batchQueryStatisticsNativeEvents(Set<String> allAddrSet, String sessionId, List<String> memTypes) {
        List<NativeHookStatisticsEventPO> statEvents = NativeHookDao.getInstance().queryLatestNativeHookStatisticsEvent(sessionId, 0L, Long.MAX_VALUE, memTypes);
        if (CollectionUtils.isEmpty(statEvents)) {
            return new NativeEventResult(Collections.emptyMap(), Collections.emptyMap());
        }
        Set<Long> targetAddresses = this.convertToLongAddresses(allAddrSet);
        Map<Long, NativeHookEvent> addressToLatestEvent = this.buildAddressToEventMap(statEvents, targetAddresses);
        if (addressToLatestEvent.isEmpty()) {
            return new NativeEventResult(Collections.emptyMap(), Collections.emptyMap());
        }
        NativeHookEventService nativeHookEventService = SingletonContainer.getInstance(NativeHookEventService.class, new Object[0]);
        HashMap<Integer, NativeHookEventEntity> uniqueStackEntities = new HashMap<Integer, NativeHookEventEntity>();
        for (NativeHookEvent event : addressToLatestEvent.values()) {
            uniqueStackEntities.computeIfAbsent(event.getCallStackId(), id -> new NativeHookEventEntity(event));
        }
        ArrayList eventEntityList = new ArrayList(uniqueStackEntities.values());
        Map<Integer, List<NativeFrameEntity>> stackFrameMap = nativeHookEventService.buildCallstackFrameMap(sessionId, eventEntityList);
        return new NativeEventResult(addressToLatestEvent, stackFrameMap);
    }

    private Set<Long> convertToLongAddresses(Set<String> addrSet) {
        return addrSet.stream().map(this::safeDecodeAddress).filter(Objects::nonNull).collect(Collectors.toSet());
    }

    private Map<Long, NativeHookEvent> buildAddressToEventMap(List<NativeHookStatisticsEventPO> statEvents, Set<Long> targetAddresses) {
        HashMap<Long, NativeHookEvent> addressToLatestEvent = new HashMap<Long, NativeHookEvent>();
        for (NativeHookStatisticsEventPO statEvent : statEvents) {
            this.collectStatEventAddresses(statEvent, targetAddresses, addressToLatestEvent);
        }
        return addressToLatestEvent;
    }

    private void collectStatEventAddresses(NativeHookStatisticsEventPO statEvent, Set<Long> targetAddresses, Map<Long, NativeHookEvent> addressToLatestEvent) {
        List<String> handleAddrs = statEvent.getHandleAddr();
        if (handleAddrs == null || handleAddrs.isEmpty()) {
            return;
        }
        for (String addrStr : handleAddrs) {
            Long addrValue = this.safeDecodeAddress(addrStr);
            if (addrValue == null || !targetAddresses.contains(addrValue)) continue;
            NativeHookEvent event = new NativeHookEvent();
            event.setAddress(addrValue);
            event.setCallStackId(statEvent.getCallStackId());
            event.setEventType(statEvent.getMemType());
            event.setSize(statEvent.getApplySizePer());
            event.setTimestamp(statEvent.getTimestamp());
            addressToLatestEvent.put(addrValue, event);
        }
    }

    private Long safeDecodeAddress(String addrStr) {
        try {
            return Long.decode(addrStr);
        }
        catch (NumberFormatException e) {
            LOGGER.warn("Invalid handle address format: {}", addrStr);
            return null;
        }
    }

    private void attachNativeDataToChildren(List<JsHeapSnapshotDetailNode> children, Map<Integer, Set<String>> nodeIdToAddrSet, Map<Long, NativeHookEvent> addressToLatestEvent, Map<Integer, List<NativeFrameEntity>> stackFrameMap) {
        for (JsHeapSnapshotDetailNode detailNode : children) {
            Set<String> addrSet = nodeIdToAddrSet.get(detailNode.getId());
            if (addrSet == null || addrSet.isEmpty()) continue;
            detailNode.setAddrList(new NativeAddrList(true, addrSet));
            List<NativeAllocationCallTree> callTreeList = this.buildCallTreeListForAddrSet(addrSet, addressToLatestEvent, stackFrameMap);
            if (callTreeList.isEmpty()) continue;
            detailNode.setNativeCallTree(callTreeList);
        }
    }

    private List<NativeAllocationCallTree> buildCallTreeListForAddrSet(Set<String> addrSet, Map<Long, NativeHookEvent> addressToLatestEvent, Map<Integer, List<NativeFrameEntity>> stackFrameMap) {
        NativeHookEventService nativeHookEventService = SingletonContainer.getInstance(NativeHookEventService.class, new Object[0]);
        HashMap<Integer, List<NativeFrameEntity>> cachedFrameInfoByStack = new HashMap<Integer, List<NativeFrameEntity>>();
        ArrayList<NativeAllocationCallTree> callTreeList = new ArrayList<NativeAllocationCallTree>();
        for (String addr : addrSet) {
            List<NativeFrameEntity> frameInfoList;
            NativeHookEvent event = addressToLatestEvent.get(this.safeDecodeAddress(addr));
            if (event == null || (frameInfoList = this.buildSortedFrameInfo(event.getCallStackId(), stackFrameMap, cachedFrameInfoByStack)) == null) continue;
            String eventTypeAndSize = this.getEventType(event.getEventType(), event.getSize());
            callTreeList.add(nativeHookEventService.buildCallTreeFromFrameInfo(new ArrayList<NativeFrameEntity>(frameInfoList), 1, event.getSize(), eventTypeAndSize, event.getAddress()));
        }
        callTreeList.sort(Comparator.comparingLong(NativeAllocationCallTree::getSize).reversed());
        return callTreeList;
    }

    private List<NativeFrameEntity> buildSortedFrameInfo(int callStackId, Map<Integer, List<NativeFrameEntity>> stackFrameMap, Map<Integer, List<NativeFrameEntity>> cachedFrameInfoByStack) {
        return cachedFrameInfoByStack.computeIfAbsent(callStackId, id -> {
            List frames = (List)stackFrameMap.get(id);
            if (frames != null) {
                frames.sort(Comparator.comparingInt(NativeFrameEntity::getFrameSn).reversed());
            }
            return frames;
        });
    }

    public synchronized MemoryObject expandSnapshotClusterDetail(ArkHeapNodeExpandClusterRequest request) {
        boolean constructorRulesChanged;
        int constructorNodeId = request.getPathNode().get(0);
        JsHeapSnapshotConstructorNode constructorNode = this.findConstructorNode(request.getRawId(), constructorNodeId);
        List<ClusteringRule> constructorNewRules = this.getClusterRulesByClassName(request.getRawId(), constructorNode.getClassName());
        boolean bl = constructorRulesChanged = !this.isSameClusteringRules(constructorNode.getClusteringRules(), constructorNewRules);
        if (constructorRulesChanged) {
            constructorNode.setClusteringRules(constructorNewRules);
        }
        if (constructorNode.getChildren().isEmpty()) {
            this.calculateConstructorNode(constructorNode, -1);
        }
        if (request.getPathNode().size() == 1) {
            if (constructorRulesChanged) {
                constructorNode.calculateClusterNodeList();
            }
            return this.expandConstructorClusterDetail(request, constructorNode);
        }
        return this.expandInstanceClusterDetail(request, constructorNode);
    }

    private MemoryObject expandConstructorClusterDetail(ArkHeapNodeExpandClusterRequest request, JsHeapSnapshotConstructorNode constructorNode) {
        int startPosition = request.getStart();
        int endPosition = Math.min(request.getStart() + request.getLength(), constructorNode.getClusterNodeList().size());
        int totalSize = constructorNode.getJsHeapSnapshot().getTotalSize();
        ClusterPaginationContext ctx = new ClusterPaginationContext(constructorNode.getId(), startPosition, constructorNode.getChildrenCount(), constructorNode.getRetainedSize(), constructorNode.getNativeSize(), constructorNode.getShallowSize());
        List<JsHeapSnapshotClusterNode> responseClusterList = this.deepCopyClusterNodes(constructorNode.getClusterNodeList(), ctx, constructorNode.getChildren());
        return ((JsHeapSnapshotConstructorNode.JsHeapSnapshotConstructorNodeBuilder)((JsHeapSnapshotConstructorNode.JsHeapSnapshotConstructorNodeBuilder)((JsHeapSnapshotConstructorNode.JsHeapSnapshotConstructorNodeBuilder)((JsHeapSnapshotConstructorNode.JsHeapSnapshotConstructorNodeBuilder)((JsHeapSnapshotConstructorNode.JsHeapSnapshotConstructorNodeBuilder)((JsHeapSnapshotConstructorNode.JsHeapSnapshotConstructorNodeBuilder)((JsHeapSnapshotConstructorNode.JsHeapSnapshotConstructorNodeBuilder)((JsHeapSnapshotConstructorNode.JsHeapSnapshotConstructorNodeBuilder)((JsHeapSnapshotConstructorNode.JsHeapSnapshotConstructorNodeBuilder)((JsHeapSnapshotConstructorNode.JsHeapSnapshotConstructorNodeBuilder)((JsHeapSnapshotConstructorNode.JsHeapSnapshotConstructorNodeBuilder)((JsHeapSnapshotConstructorNode.JsHeapSnapshotConstructorNodeBuilder)JsHeapSnapshotConstructorNode.builder().id(constructorNode.getId())).name(constructorNode.getName())).distance(constructorNode.getDistance())).shallowSize(constructorNode.getShallowSize())).retainedSize(constructorNode.getRetainedSize())).shallowSizePercent(ParseTools.calculatePercentage(constructorNode.getShallowSize(), totalSize))).retainedSizePercent(ParseTools.calculatePercentage(constructorNode.getRetainedSize(), totalSize))).pathNode(constructorNode.getPathNode())).childrenCount(constructorNode.getClusterNodeList().size())).startPosition(startPosition)).endPosition(endPosition - 1)).clusterNodeList(responseClusterList)).build();
    }

    private MemoryObject expandInstanceClusterDetail(ArkHeapNodeExpandClusterRequest request, JsHeapSnapshotConstructorNode constructorNode) {
        boolean instanceRulesChanged;
        JsHeapSnapshotInstanceNode instanceNode = this.findInstanceNode(constructorNode, request.getPathIndex().get(0));
        if (instanceNode == null) {
            return constructorNode;
        }
        int totalSize = instanceNode.getJsHeapSnapshot().getTotalSize();
        if (instanceNode.getChildren().isEmpty()) {
            instanceNode.calculateChildren(totalSize);
            instanceNode.calculateRetainers(totalSize);
        }
        List<ClusteringRule> instanceNewRules = this.getClusterRulesByClassName(request.getRawId(), instanceNode.getClassName());
        boolean bl = instanceRulesChanged = !this.isSameClusteringRules(instanceNode.getClusteringRules(), instanceNewRules);
        if (instanceRulesChanged) {
            if (instanceNewRules.stream().anyMatch(rule -> rule.getType() == ClusteringRuleType.NATIVE_LIST)) {
                this.queryAllAddrListByInstanceNode(request, instanceNode);
            }
            instanceNode.setClusteringRules(instanceNewRules);
            instanceNode.calculateClusterNodeList();
        }
        int startPosition = request.getStart();
        int endPosition = Math.min(request.getStart() + request.getLength(), instanceNode.getClusterNodeList().size());
        int startPositionRef = request.getStart() > instanceNode.getRetainerCount() ? instanceNode.getStartPositionRef() : request.getStart().intValue();
        int endPositionRef = Math.min(request.getStart() + request.getLength(), instanceNode.getRetainerCount());
        ParseTools.resetPercent(instanceNode.getChildren(), false);
        ClusterPaginationContext ctx = new ClusterPaginationContext(instanceNode.getId(), startPosition, instanceNode.getChildrenCount(), instanceNode.getRetainedSize(), instanceNode.getNativeSize(), instanceNode.getShallowSize());
        List<JsHeapSnapshotClusterNode> responseClusterList = this.deepCopyClusterNodes(instanceNode.getClusterNodeList(), ctx, instanceNode.getChildren());
        InstancePageRange pageRange = new InstancePageRange(startPosition, endPosition, startPositionRef, endPositionRef);
        return this.buildInstanceClusterResponse(instanceNode, totalSize, pageRange, responseClusterList);
    }

    private JsHeapSnapshotInstanceNode findInstanceNode(JsHeapSnapshotConstructorNode constructorNode, int nodeIndex) {
        return constructorNode.getChildren().stream().filter(node -> nodeIndex == node.getNodeIndex()).findFirst().orElse(null);
    }

    private MemoryObject buildInstanceClusterResponse(JsHeapSnapshotInstanceNode instanceNode, int totalSize, InstancePageRange pageRange, List<JsHeapSnapshotClusterNode> responseClusterList) {
        return ((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)((JsHeapSnapshotInstanceNode.JsHeapSnapshotInstanceNodeBuilder)JsHeapSnapshotInstanceNode.builder().id(instanceNode.getId())).name(instanceNode.getName())).distance(instanceNode.getDistance())).shallowSize(instanceNode.getShallowSize())).retainedSize(instanceNode.getRetainedSize())).shallowSizePercent(ParseTools.calculatePercentage(instanceNode.getShallowSize(), totalSize))).retainedSizePercent(ParseTools.calculatePercentage(instanceNode.getRetainedSize(), totalSize))).pathNode(instanceNode.getPathNode())).pathIndex(instanceNode.getPathIndex())).childrenCount(instanceNode.getClusterNodeList().size())).startPosition(pageRange.startPosition())).endPosition(pageRange.endPosition() > 0 ? pageRange.endPosition() - 1 : pageRange.endPosition())).clusterNodeList(responseClusterList)).retainerCount(instanceNode.getRetainerCount())).startPositionRef(pageRange.startPositionRef())).endPositionRef(pageRange.endPositionRef() > 0 ? pageRange.endPositionRef() - 1 : pageRange.endPositionRef())).retainerNodes(instanceNode.getRetainerNodes().subList(pageRange.startPositionRef(), pageRange.endPositionRef()))).build();
    }

    public synchronized ArkClusterChildrenResponse expandClusterChildrenById(ArkHeapNodeExpandClusterRequest request) {
        JsHeapSnapshotClusterNode targetCluster;
        List<JsHeapSnapshotInstanceNode> parentChildren;
        int constructorNodeId = request.getPathNode().get(0);
        JsHeapSnapshotConstructorNode constructorNode = this.findConstructorNode(request.getRawId(), constructorNodeId);
        if (constructorNode == null) {
            return ArkMemoryService.emptyClusterResponse();
        }
        if (request.getPathNode().size() == 1) {
            parentChildren = constructorNode.getChildren();
            targetCluster = constructorNode.getClusterNodeList().stream().filter(node -> request.getChildId().equals(node.getId())).findFirst().orElse(null);
        } else if (request.getPathNode().size() == 2) {
            JsHeapSnapshotInstanceNode instanceNode = constructorNode.getChildren().stream().filter(node -> request.getPathIndex().get(0).equals(node.getNodeIndex())).findFirst().orElse(null);
            if (instanceNode == null) {
                return ArkMemoryService.emptyClusterResponse();
            }
            parentChildren = instanceNode.getChildren();
            targetCluster = instanceNode.getClusterNodeList().stream().filter(node -> request.getChildId().equals(node.getId())).findFirst().orElse(null);
        } else {
            return ArkMemoryService.emptyClusterResponse();
        }
        if (targetCluster == null) {
            return ArkMemoryService.emptyClusterResponse();
        }
        int childStart = request.getChildStart() != null ? request.getChildStart() : 0;
        int childLength = request.getChildLength() != null ? request.getChildLength() : 100;
        return this.paginateClusterChildren(targetCluster, childStart, childLength, parentChildren);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public synchronized MemoryObject expandComparisonDetail(ArkHeapNodeExpandRequest request) {
        Object object = LOCK;
        synchronized (object) {
            return switch (request.getPathNode().size()) {
                case 1 -> this.expandDiffNode(request);
                case 2 -> this.expandInstance(request, true);
                case 3 -> this.expandDetail(request, true);
                default -> this.expandDetailAndMore(this.expandInstance(request, false), request.getPathNode().size(), request);
            };
        }
    }

    public boolean parseArkHeapSnapshot(String sessionId, int tid, RawHeapSnapshot rawHeapSnapshot, boolean isFilterNumber) {
        if (rawHeapSnapshot == null) {
            LOGGER.warn("Failed to parse ark heap snapshot, cause snapshot is null.");
            return false;
        }
        long startTime = rawHeapSnapshot.getStartTime();
        CompletableFuture.runAsync(() -> this.savaTraceFile(startTime, rawHeapSnapshot, ".heapsnapshot", sessionId, tid), EXECUTOR).exceptionally(e -> {
            LOGGER.warn("Failed to save trace file asynchronously, error is {}.", e.getMessage());
            return null;
        });
        this.saveHeapSnapshotCacheData(rawHeapSnapshot, System.currentTimeMillis(), null, "", isFilterNumber);
        return true;
    }

    @Override
    public List<HeapSnapshot> getAllSnapshot(CommonQueryRequest request) {
        long startRecordTime = request.getStartRecordTime();
        long startTime = TimeUnit.NANOSECONDS.toMillis(request.getStartTime()) + startRecordTime;
        long endTime = TimeUnit.NANOSECONDS.toMillis(request.getEndTime()) + startRecordTime;
        if (this.isQueryCacheSnapshot()) {
            return this.snapshotList.stream().filter(object -> object.getRawId() + TimeUnit.NANOSECONDS.toMillis(object.getDuration()) >= startTime && object.getRawId() <= endTime).peek(item -> item.setTimestamp(TimeUnit.MILLISECONDS.toNanos(item.getRawId() - startRecordTime))).collect(Collectors.toList());
        }
        return ArkVmProfilerDao.getInstance().selectArkHeapDumps(request.getSessionId(), request.getStartTime(), request.getEndTime());
    }

    public boolean handleAllSnapshot(String sessionId, long startRecordTime) {
        this.isInsertHeapSnapshot = true;
        if (CollectionUtils.isNotEmpty((Collection)this.snapshotList)) {
            ArrayList<HeapSnapshot> snapshotData = new ArrayList<HeapSnapshot>();
            for (HeapSnapshot data : this.snapshotList) {
                boolean isFilterNumber = data.getIsFilterNumber() != null && data.getIsFilterNumber() != false;
                long timestamp = TimeUnit.MILLISECONDS.toNanos(data.getRawId() - startRecordTime);
                LOGGER.info("[ArkTS-Snapshot] handleAllSnapshot snapshotData add, rawId={}ms, start_time={}ns, duration={}ns", data.getRawId(), timestamp, data.getDuration());
                snapshotData.add(new HeapSnapshot(data.getId(), data.getRawId(), timestamp, data.getDuration(), data.getFileSize(), data.getFileName(), data.getHash(), isFilterNumber, "heapsnapshot"));
            }
            LOGGER.info("[ArkTS-Snapshot] Inserting {} snapshots to DB for sessionId={}", snapshotData.size(), sessionId);
            return ArkVmProfilerDao.getInstance().insertJsHeapDumps(sessionId, snapshotData);
        }
        LOGGER.info("[ArkTS-Snapshot] snapshotList is empty, nothing to insert for sessionId={}", sessionId);
        return true;
    }

    @Override
    public ArkHeapSnapshotDetail querySnapshotDetail(CommonQueryRequest request) {
        List<HeapSnapshot> heapSnapshotList = this.getAllSnapshot(request);
        if (CollectionUtils.isEmpty(heapSnapshotList)) {
            LOGGER.warn("The snapshot list is null or empty!");
            return new ArkHeapSnapshotDetail(-1L, Collections.emptyList());
        }
        Long rawId = heapSnapshotList.get(0).getRawId();
        String rawIdStr = String.valueOf(rawId);
        if (!this.heapSnapshotRootMap.containsKey(rawIdStr)) {
            this.recoverLruData(request.getSessionId(), rawIdStr);
            this.recoverLeak(rawIdStr);
        }
        if (this.heapSnapshotRootMap.get(rawIdStr) == null) {
            return new ArkHeapSnapshotDetail(-1L, Collections.emptyList());
        }
        List<JsHeapSnapshotConstructorNode> constructors = ((JsHeapSnapshotRootNode)this.heapSnapshotRootMap.get(rawIdStr)).getConstructorNodes();
        if (request.getFilterNodeId() != null && !request.getFilterNodeId().isEmpty()) {
            constructors = ComponentMemoryService.filterJsHeapSnapshotConstructorNodeByNodeId(constructors, request.getFilterNodeId());
        }
        List<JsHeapSnapshotConstructorNode> resultConstructors = constructors.stream().map(JsHeapSnapshotConstructorNode::copyWithoutChildren).collect(Collectors.toList());
        return new ArkHeapSnapshotDetail(rawId, resultConstructors);
    }

    public Map<String, Integer> queryObjectIdMap(CommonQueryRequest request) {
        List<HeapSnapshot> heapSnapshotList = this.getAllSnapshot(request);
        if (CollectionUtils.isEmpty(heapSnapshotList)) {
            LOGGER.warn("The snapshot list is null or empty!");
            return Collections.emptyMap();
        }
        Long rawId = heapSnapshotList.getFirst().getRawId();
        String rawIdStr = String.valueOf(rawId);
        if (!this.heapSnapshotRootMap.containsKey(rawIdStr)) {
            this.recoverLruData(request.getSessionId(), rawIdStr);
        }
        if (this.heapSnapshotRootMap.get(rawIdStr) == null) {
            return Collections.emptyMap();
        }
        return ((JsHeapSnapshotRootNode)this.heapSnapshotRootMap.get(rawIdStr)).getRaw().getObjectIdMap();
    }

    @Override
    public NativeAddrList queryAddrListByObjectId(ArkHeapNodeExpandRequest request) {
        String rawIdStr = request.getRawId();
        if (!this.heapSnapshotRootMap.containsKey(rawIdStr)) {
            this.recoverLruData(request.getSessionId(), rawIdStr);
        }
        NativeAddrList result = new NativeAddrList(true, new HashSet<String>());
        if (this.heapSnapshotRootMap.get(rawIdStr) != null) {
            RawHeapSnapshot raw = ((JsHeapSnapshotRootNode)this.heapSnapshotRootMap.get(rawIdStr)).getRaw();
            Map<String, Integer> map = raw.getObjectIdMap();
            if (map == null) {
                return result;
            }
            HashSet<String> addrList = new HashSet<String>();
            for (Map.Entry<String, Integer> entry : map.entrySet()) {
                if (entry.getValue() == null || !entry.getValue().equals(request.getNodeId())) continue;
                addrList.add(entry.getKey());
            }
            result.setAddrSet(addrList);
        }
        result.setMapNull(false);
        return result;
    }

    public List<AssignStack> getAssignStackById(ArkAssignStackRequest request) {
        List<Integer> pathNode = request.getPathNode();
        if (pathNode == null || pathNode.isEmpty()) {
            return Collections.emptyList();
        }
        int nodeId = pathNode.get(pathNode.size() - 1);
        if (!this.nodesMap.containsKey(request.getTid()) || !this.nodesMap.get(request.getTid()).containsKey(nodeId)) {
            return Collections.emptyList();
        }
        int traceNodeId = this.nodesMap.get(request.getTid()).get(nodeId);
        ArrayList<AssignStack> list = new ArrayList<AssignStack>();
        this.handleAssignStack(nodeId, traceNodeId, list, request.getTid());
        return list;
    }

    private void handleAssignStack(int nodeId, int traceNodeId, List<AssignStack> list, int tid) {
        if (!this.traceTreeMap.containsKey(tid) || !this.traceTreeMap.get(tid).containsKey(traceNodeId)) {
            return;
        }
        TraceTree traceTree = this.traceTreeMap.get(tid).get(traceNodeId);
        AssignStack assignStack = new AssignStack();
        assignStack.setNodeId(nodeId);
        assignStack.setTraceNodeId(traceTree.getTraceTreeId());
        assignStack.setFunctionInfoIndex(traceTree.getFunctionInfoIndex());
        assignStack.setName(this.getStrings(this.getTraceFunctionInfo(traceTree.getFunctionInfoIndex(), this.traceFunctionInfoNameOffset, tid), tid));
        assignStack.setScriptName(this.getStrings(this.getTraceFunctionInfo(traceTree.getFunctionInfoIndex(), this.traceFunctionInfoScriptNameOffset, tid), tid));
        assignStack.setLine(this.getTraceFunctionInfo(traceTree.getFunctionInfoIndex(), this.traceFunctionInfoLineOffset, tid));
        assignStack.setColumn(this.getTraceFunctionInfo(traceTree.getFunctionInfoIndex(), this.traceFunctionInfoColumnOffset, tid));
        list.add(assignStack);
        if (traceTree.getParentId() != -1) {
            this.handleAssignStack(nodeId, traceTree.getParentId(), list, tid);
        }
    }

    private void handleNodeIdToTraceNodeId(int tid, List<Integer> nodes) {
        for (int i = 0; i < nodes.size(); i += this.nodeFiledCount) {
            this.nodesMap.computeIfAbsent(tid, key -> new HashMap());
            this.nodesMap.get(tid).put(nodes.get(i + this.nodeIdOffset), nodes.get(i + this.traceIdOffset));
        }
    }

    private void handleTraceTree(int tid, List<Object> prop, Integer parentId) {
        for (int index = 0; index < prop.size(); index += this.traceNodeFieldCount) {
            int traceTreeId = 0;
            if (prop.get(index) instanceof String) {
                try {
                    traceTreeId = Integer.parseInt((String)prop.get(index));
                }
                catch (NumberFormatException e) {
                    LOGGER.warn("TraceTreeId parseInt Failed: {}.");
                }
            }
            int functionInfoIndex = 0;
            if (prop.get(index + 1) instanceof String) {
                try {
                    functionInfoIndex = Integer.parseInt((String)prop.get(index + 1));
                }
                catch (NumberFormatException e) {
                    LOGGER.warn("FunctionInfoIndex parseInt Failed: {}.");
                }
            }
            TraceTree traceTree = new TraceTree(traceTreeId, functionInfoIndex, parentId);
            this.traceTreeMap.get(tid).put(traceTreeId, traceTree);
            this.handleTraceTree(tid, this.convertToObjList(prop.get(index + this.traceTreeChildOffset)), traceTreeId);
        }
    }

    public long getStartTime() {
        return this.parseFileTimeRange.getStart();
    }

    public ArkHeapLeakParseResult parseHeapLeakFiles(List<String> filePathList) {
        if (this.leakFileManager == null) {
            this.leakFileManager = new ArkHeapLeakFileManager();
        }
        ArkHeapLeakParseResult parseResult = this.leakFileManager.parseHeapLeakFiles(filePathList, this.snapshotList, (Map<String, JsHeapSnapshotRootNode>)this.heapSnapshotRootMap);
        this.notifyLeakFileImportResult(parseResult);
        return parseResult;
    }

    private void notifyLeakFileImportResult(ArkHeapLeakParseResult parseResult) {
        String fileNameList;
        String title = LangProps.message("dlg.import.result.title");
        if (CollectionUtils.isNotEmpty(parseResult.getSuccessFileList())) {
            fileNameList = this.getFileNameListString(parseResult.getSuccessFileList());
            BalloonNotification.show(title, String.format("Success files: %s", fileNameList), NotificationType.INFORMATION);
        }
        if (CollectionUtils.isNotEmpty(parseResult.getErrorFormatFileList())) {
            fileNameList = this.getFileNameListString(parseResult.getErrorFormatFileList());
            BalloonNotification.show(title, NotificationError.IMPORT_FILER_FORMAT_ERROR.getContent(fileNameList), NotificationType.ERROR);
        }
        if (CollectionUtils.isNotEmpty(parseResult.getUnmatchedFileList())) {
            fileNameList = this.getFileNameListString(parseResult.getUnmatchedFileList());
            BalloonNotification.show(title, NotificationError.IMPORT_FILER_UNMATCHED_ERROR.getContent(fileNameList), NotificationType.ERROR);
        }
        if (CollectionUtils.isNotEmpty(parseResult.getRepeatedFileList())) {
            fileNameList = this.getFileNameListString(parseResult.getRepeatedFileList());
            BalloonNotification.show(title, LangProps.message("dlg.import.result.content.file.error.repeated", fileNameList), NotificationType.INFORMATION);
        }
    }

    private String getFileNameListString(List<String> filePathList) {
        List<String> fileNameList = filePathList.stream().map(filePath -> new File((String)filePath).getName()).distinct().toList();
        return fileNameList.toString();
    }

    public void savaDeObfuscationFilePath(String sourceMapPath, String nameCachePath) {
        this.nameCachePath = nameCachePath;
        this.sourceMapPath = sourceMapPath;
    }

    public ArkDeObfuscationFileDetail queryDeObfuscationFilePath() {
        return ArkDeObfuscationFileDetail.builder().nameCachePath(this.nameCachePath).sourceMapPath(this.sourceMapPath).build();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public List<JsHeapSnapshotMergedNode> mergedIncomingReference(ArkMergedReferenceRequest request) {
        Object object = MERGED_LOCK;
        synchronized (object) {
            long startTime = System.currentTimeMillis();
            MergedNodeDataManager.getInstance().reset();
            MergedNodeDataManager mergedNodeDataManager = MergedNodeDataManager.getInstance();
            List<JsHeapSnapshotInstanceNode> targetNodes = this.findNodeIndexOfConstructor(request);
            if (CollectionUtils.isEmpty(targetNodes)) {
                LOGGER.warn("Failed to mergedIncomingReference,cause: targetNodes is empty.");
                return Collections.emptyList();
            }
            for (int i = 0; i < targetNodes.size(); ++i) {
                String selectedConstructorKey = this.getNodeReferenceRepositoryKey(0, targetNodes.get(i).getNodeIndex());
                mergedNodeDataManager.add(selectedConstructorKey, i);
            }
            mergedNodeDataManager.getTotalSelectedCount().set(targetNodes.size());
            List<JsHeapSnapshotMergedNode> nextLevelNode = this.getNextLevelNode(targetNodes, 0, mergedNodeDataManager);
            long endTime = System.currentTimeMillis();
            TraceUtils.trace("MERGED_INCOMING_REF", new JSONObject().fluentPut("INSTANCE_COUNT", (Object)targetNodes.size()).fluentPut("MERGED_REF_COUNT", (Object)nextLevelNode.size()).fluentPut("TIME_COST", (Object)String.format(Locale.ROOT, "%.3f", (double)(endTime - startTime) * 1.0 / 1000.0)).fluentPut("REF_COUNT", (Object)mergedNodeDataManager.getTotalSelectRefCount()));
            return nextLevelNode;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public List<JsHeapSnapshotMergedNode> expandMergedNode(ArkMergedReferenceRequest request) {
        Object object = MERGED_LOCK;
        synchronized (object) {
            MergedNodeDataManager mergedNodeDataManager = MergedNodeDataManager.getInstance();
            List<JsHeapSnapshotInstanceNode> instanceByNodeIndexList = this.findInstanceByNodeIndexList(request, mergedNodeDataManager.getRawDataIndexList(request.getMergedNodeId()));
            return this.getNextLevelNode(instanceByNodeIndexList, request.getMergedNodeId(), mergedNodeDataManager);
        }
    }

    @Override
    public void parseRawHeapFile(ArkSnapshotParseRequest request) {
        List<String> filePathList = request.getFilePathList();
        ArrayList<String> rawheapFiles = new ArrayList<String>();
        ArrayList<String> jsleaklistFiles = new ArrayList<String>();
        filePathList.forEach(fileName -> {
            if (fileName.endsWith(".rawheap")) {
                rawheapFiles.add((String)fileName);
                int lastIndexOfSuffix = fileName.lastIndexOf(".rawheap");
                String jsleaklistFile = fileName.substring(0, lastIndexOfSuffix) + ".jsleaklist";
                if (Files.exists(Path.of(jsleaklistFile, new String[0]), new LinkOption[0])) {
                    jsleaklistFiles.add(jsleaklistFile);
                }
            } else {
                LOGGER.warn("parseRawHeapFile {} not matching suffix", fileName);
            }
        });
        request.setFilePathList(rawheapFiles);
        super.parseRawHeapFile(request);
        this.parseHeapLeakFiles(jsleaklistFiles);
    }

    private List<JsHeapSnapshotMergedNode> getNextLevelNode(List<? extends DistanceNode> startNodes, int startMergedNodeId, MergedNodeDataManager mergedNodeDataManager) {
        if (CollectionUtils.isEmpty(startNodes)) {
            LOGGER.warn("Failed to getNextLevelNode, cause: start Node is empty.");
            return Collections.emptyList();
        }
        HashMap<Integer, Set<Integer>> groupedRetainerIdxs = new HashMap<Integer, Set<Integer>>();
        HashMap<Integer, RoaringBitmap> groupedBitset = new HashMap<Integer, RoaringBitmap>();
        HashMap<Integer, MergedNodeAndConstructorName> construtorInfoMap = new HashMap<Integer, MergedNodeAndConstructorName>();
        int refCount = 0;
        for (DistanceNode distanceNode : startNodes) {
            if (distanceNode == null || distanceNode.visitedEnd()) continue;
            distanceNode.calculateNodeChildren();
            String startNodeKey = this.getNodeReferenceRepositoryKey(startMergedNodeId, distanceNode.getNodeIndex());
            for (DistanceNode distanceNode2 : distanceNode.getNodeChildren()) {
                if (distanceNode2 == null || !distanceNode.canDfs(distanceNode2)) continue;
                ++refCount;
                int constructorId = distanceNode2.getConstructorId();
                construtorInfoMap.computeIfAbsent(constructorId, k -> new MergedNodeAndConstructorName(mergedNodeDataManager.generateId(), this.formatConstructorName(child.getClassName(), child.getType())));
                String childNodeKey = this.getNodeReferenceRepositoryKey(((MergedNodeAndConstructorName)construtorInfoMap.get(constructorId)).mergedNodeId(), distanceNode2.getNodeIndex());
                groupedRetainerIdxs.computeIfAbsent(constructorId, k -> new HashSet()).add(distanceNode2.getNodeIndex());
                mergedNodeDataManager.mergeBitSetIntoPreIdx(childNodeKey, startNodeKey);
                mergedNodeDataManager.mergeBitSetIntoTargetBitset(groupedBitset.computeIfAbsent(constructorId, k -> new RoaringBitmap()), childNodeKey);
            }
        }
        mergedNodeDataManager.getTotalSelectRefCount().set(refCount);
        return this.mergeNodeInfo(groupedRetainerIdxs, groupedBitset, construtorInfoMap, mergedNodeDataManager);
    }

    private List<JsHeapSnapshotMergedNode> mergeNodeInfo(Map<Integer, Set<Integer>> groupedRetainerIdxs, Map<Integer, RoaringBitmap> groupedBitset, Map<Integer, MergedNodeAndConstructorName> construtorInfoMap, MergedNodeDataManager mergedNodeDataManager) {
        if (groupedRetainerIdxs == null || groupedBitset == null || construtorInfoMap == null || mergedNodeDataManager == null) {
            return Collections.emptyList();
        }
        ArrayList<JsHeapSnapshotMergedNode> result = new ArrayList<JsHeapSnapshotMergedNode>();
        for (Map.Entry<Integer, Set<Integer>> entry : groupedRetainerIdxs.entrySet()) {
            Integer constructorId = entry.getKey();
            Set<Integer> instances = entry.getValue();
            int newMergedNodeId = construtorInfoMap.get(constructorId).mergedNodeId();
            JsHeapSnapshotMergedNode mNode = JsHeapSnapshotMergedNode.builder().constructorName(construtorInfoMap.get(constructorId).constructorName()).mergedNodeId(construtorInfoMap.get(constructorId).mergedNodeId()).instanceCount(instances.size()).referencedACount(groupedBitset.get(constructorId).getCardinality()).totalSelectedInstanceCount(mergedNodeDataManager.getTotalSelectedCount().get()).children(new ArrayList<JsHeapSnapshotMergedNode>()).build();
            mergedNodeDataManager.addRawDataIndexList(newMergedNodeId, new ArrayList<Integer>(instances));
            result.add(mNode);
        }
        result.sort(Comparator.comparingInt(JsHeapSnapshotMergedNode::getReferencedACount).reversed());
        return result;
    }

    private String getNodeReferenceRepositoryKey(int mergedNodeId, int nodeIdx) {
        return String.format(Locale.ROOT, "%d:%d", mergedNodeId, nodeIdx);
    }

    private String formatConstructorName(String name, String type) {
        return switch (type) {
            case "hidden" -> "(system)";
            case "object", "native" -> name;
            case "code" -> "(compiled code)";
            default -> "(" + type + ")";
        };
    }

    @Generated
    public ArkMemoryService() {
    }

    private record ClusterPaginationContext(int baseId, int startPosition, int childrenCount, int retainedSize, long nativeSize, int shallowSize) {
    }

    private record NativeEventResult(Map<Long, NativeHookEvent> addressToLatestEvent, Map<Integer, List<NativeFrameEntity>> stackFrameMap) {
    }

    private record InstancePageRange(int startPosition, int endPosition, int startPositionRef, int endPositionRef) {
    }
}


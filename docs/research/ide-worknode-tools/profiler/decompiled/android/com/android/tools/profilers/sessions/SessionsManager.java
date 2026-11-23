/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.tools.adtui.model.AspectModel
 *  com.android.tools.adtui.model.Range
 *  com.android.tools.adtui.model.updater.Updatable
 *  com.android.tools.idea.protobuf.GeneratedMessageV3
 *  com.android.tools.idea.transport.EventStreamServer
 *  com.android.tools.idea.transport.TransportService
 *  com.android.tools.profiler.proto.Commands$BeginSession
 *  com.android.tools.profiler.proto.Commands$BeginSession$Builder
 *  com.android.tools.profiler.proto.Commands$BeginSession$JvmtiConfig
 *  com.android.tools.profiler.proto.Commands$Command
 *  com.android.tools.profiler.proto.Commands$Command$CommandType
 *  com.android.tools.profiler.proto.Commands$EndSession
 *  com.android.tools.profiler.proto.Common$Device
 *  com.android.tools.profiler.proto.Common$Device$State
 *  com.android.tools.profiler.proto.Common$Event
 *  com.android.tools.profiler.proto.Common$Event$Kind
 *  com.android.tools.profiler.proto.Common$Process
 *  com.android.tools.profiler.proto.Common$Process$ExposureLevel
 *  com.android.tools.profiler.proto.Common$Process$State
 *  com.android.tools.profiler.proto.Common$ProfilerTaskType
 *  com.android.tools.profiler.proto.Common$Session
 *  com.android.tools.profiler.proto.Common$SessionData
 *  com.android.tools.profiler.proto.Common$SessionData$SessionStarted
 *  com.android.tools.profiler.proto.Common$SessionData$SessionStarted$SessionType
 *  com.android.tools.profiler.proto.Common$SessionMetaData
 *  com.android.tools.profiler.proto.Common$SessionMetaData$SessionType
 *  com.android.tools.profiler.proto.Common$Stream
 *  com.android.tools.profiler.proto.Common$Stream$Type
 *  com.android.tools.profiler.proto.Transport$BytesRequest
 *  com.android.tools.profiler.proto.Transport$DeleteEventsRequest
 *  com.android.tools.profiler.proto.Transport$DeleteEventsResponse
 *  com.android.tools.profiler.proto.Transport$EventGroup
 *  com.android.tools.profiler.proto.Transport$GetEventGroupsRequest
 *  com.android.tools.profiler.proto.Transport$GetEventGroupsResponse
 *  com.android.tools.profiler.proto.Transport$SetTaskDbRequest
 *  com.android.tools.profiler.proto.Transport$UnsetTaskDbRequest
 *  com.google.common.collect.Lists
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.util.containers.ContainerUtil
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.jetbrains.annotations.VisibleForTesting
 */
package com.android.tools.profilers.sessions;

import com.android.tools.adtui.model.AspectModel;
import com.android.tools.adtui.model.Range;
import com.android.tools.adtui.model.updater.Updatable;
import com.android.tools.idea.protobuf.GeneratedMessageV3;
import com.android.tools.idea.transport.EventStreamServer;
import com.android.tools.idea.transport.TransportService;
import com.android.tools.profiler.proto.Commands;
import com.android.tools.profiler.proto.Common;
import com.android.tools.profiler.proto.Transport;
import com.android.tools.profilers.LiveViewSessionArtifact;
import com.android.tools.profilers.LogUtils;
import com.android.tools.profilers.StudioProfilers;
import com.android.tools.profilers.cpu.CpuCaptureSessionArtifact;
import com.android.tools.profilers.cpu.ProfilerInEditorUtils;
import com.android.tools.profilers.leakcanary.LeakCanarySessionArtifact;
import com.android.tools.profilers.memory.AllocationSessionArtifact;
import com.android.tools.profilers.memory.HeapProfdSessionArtifact;
import com.android.tools.profilers.memory.HprofSessionArtifact;
import com.android.tools.profilers.sessions.SessionArtifact;
import com.android.tools.profilers.sessions.SessionAspect;
import com.android.tools.profilers.sessions.SessionItem;
import com.android.tools.profilers.tasks.ProfilerTaskType;
import com.android.tools.profilers.tasks.TaskTypeMappingUtils;
import com.google.common.collect.Lists;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.util.containers.ContainerUtil;
import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.BlockingDeque;
import java.util.concurrent.TimeUnit;
import java.util.function.Consumer;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.jetbrains.annotations.VisibleForTesting;

public class SessionsManager
extends AspectModel<SessionAspect> {
    private static final SessionArtifactComparator ARTIFACT_COMPARATOR = new SessionArtifactComparator();
    @NotNull
    private final StudioProfilers myProfilers;
    @VisibleForTesting
    @NotNull
    public Map<Long, SessionItem> mySessionItems;
    @VisibleForTesting
    @NotNull
    public Map<Long, Common.SessionMetaData> mySessionMetaDatas;
    @NotNull
    private List<SessionArtifact> mySessionArtifacts;
    @NotNull
    private Common.Session mySelectedSession;
    private GeneratedMessageV3 mySelectedArtifactProto;
    @NotNull
    private Common.Session myProfilingSession;
    private ProfilerTaskType myCurrentTaskType = ProfilerTaskType.UNSPECIFIED;
    private final Map<Long, Range> mySessionViewRangeMap;
    private final Map<String, Consumer<File>> myImportHandlers = new HashMap<String, Consumer<File>>();
    @NotNull
    private final List<ArtifactFetcher> myArtifactsFetchers;
    @NotNull
    private final Map<Long, EventStreamServer> myStreamIdToStreamServerMap = new HashMap<Long, EventStreamServer>();

    private static Logger getLogger() {
        return Logger.getInstance(SessionsManager.class);
    }

    public SessionsManager(@NotNull StudioProfilers profilers) {
        this.myProfilers = profilers;
        this.mySelectedSession = this.myProfilingSession = Common.Session.getDefaultInstance();
        this.mySessionItems = new HashMap<Long, SessionItem>();
        this.mySessionMetaDatas = new HashMap<Long, Common.SessionMetaData>();
        this.mySessionMetaDatas.put(Common.Session.getDefaultInstance().getSessionId(), Common.SessionMetaData.getDefaultInstance());
        this.mySessionArtifacts = new ArrayList<SessionArtifact>();
        this.mySessionViewRangeMap = new HashMap<Long, Range>();
        this.myArtifactsFetchers = new ArrayList<ArtifactFetcher>();
        this.myArtifactsFetchers.add((studioProfilers, session, sessionMetaData) -> {
            if (sessionMetaData.getTaskType() == Common.ProfilerTaskType.LEAKCANARY) {
                return Collections.emptyList();
            }
            return HprofSessionArtifact.getSessionArtifacts(studioProfilers, session, sessionMetaData);
        });
        this.myArtifactsFetchers.add(CpuCaptureSessionArtifact::getSessionArtifacts);
        this.myArtifactsFetchers.add(HeapProfdSessionArtifact::getSessionArtifacts);
        this.myArtifactsFetchers.add(AllocationSessionArtifact::getSessionArtifacts);
        this.myArtifactsFetchers.add(LeakCanarySessionArtifact::getSessionArtifacts);
        this.myArtifactsFetchers.add(LiveViewSessionArtifact::getSessionArtifacts);
    }

    @NotNull
    public StudioProfilers getStudioProfilers() {
        return this.myProfilers;
    }

    @NotNull
    public Common.Session getSelectedSession() {
        return this.mySelectedSession;
    }

    @NotNull
    public Common.Session getProfilingSession() {
        return this.myProfilingSession;
    }

    public Map<Long, SessionItem> getSessionIdToSessionItems() {
        return this.mySessionItems;
    }

    @VisibleForTesting
    public GeneratedMessageV3 getSelectedArtifactProto() {
        return this.mySelectedArtifactProto;
    }

    @NotNull
    public Common.SessionMetaData getSelectedSessionMetaData() {
        return this.mySessionMetaDatas.get(this.mySelectedSession.getSessionId());
    }

    @Nullable
    public Common.SessionMetaData getSessionMetaData(long sessionId) {
        return this.mySessionMetaDatas.getOrDefault(sessionId, null);
    }

    public ProfilerTaskType getCurrentTaskType() {
        return this.myCurrentTaskType;
    }

    public boolean isCurrentTaskStartup() {
        return this.getSelectedSessionMetaData().getIsStartupTask();
    }

    @NotNull
    public List<SessionArtifact> getSessionArtifacts() {
        return this.mySessionArtifacts;
    }

    public boolean isSessionAlive() {
        return SessionsManager.isSessionAlive(this.mySelectedSession);
    }

    public static boolean isSessionAlive(@NotNull Common.Session session) {
        return session.getEndTimestamp() == Long.MAX_VALUE;
    }

    public static boolean isSessionImported(Common.Session session) {
        return session.getPid() == 0;
    }

    @NotNull
    public Range getSessionPreferredViewRange(@NotNull Common.Session session) {
        double viewRangeMin = TimeUnit.NANOSECONDS.toMicros(session.getStartTimestamp());
        double viewRangeMax = TimeUnit.NANOSECONDS.toMicros(session.getEndTimestamp());
        if (this.mySessionViewRangeMap.containsKey(session.getSessionId())) {
            Range cachedRange = this.mySessionViewRangeMap.get(session.getSessionId());
            viewRangeMin = Math.max(viewRangeMin, cachedRange.getMin());
            viewRangeMax = Math.min(viewRangeMax, cachedRange.getMax());
        }
        return new Range(viewRangeMin, viewRangeMax);
    }

    public void update() {
        Transport.GetEventGroupsRequest request = Transport.GetEventGroupsRequest.newBuilder().setKind(Common.Event.Kind.SESSION).build();
        Transport.GetEventGroupsResponse response = this.myProfilers.getClient().getTransportClient().getEventGroups(request);
        this.updateSessionItemsByGroup(response.getGroupsList());
    }

    private void updateSessionItemsByGroup(List<Transport.EventGroup> groups) {
        ArrayList<SessionArtifact> sessionArtifacts = new ArrayList<SessionArtifact>();
        List previousArtifactProtos = ContainerUtil.map(this.mySessionArtifacts, artifact2 -> artifact2.getArtifactProto());
        ArrayList sortedGroups = Lists.newArrayList(groups);
        Collections.sort(sortedGroups, Comparator.comparing(Transport.EventGroup::getEventsCount, Comparator.reverseOrder()).thenComparingLong(g -> g.getEventsCount() > 0 ? g.getEvents(0).getSession().getSessionStarted().getStartTimestampEpochMs() : 0L));
        sortedGroups.forEach(group2 -> {
            boolean shouldSetSession;
            SessionItem sessionItem = this.mySessionItems.get(group2.getGroupId());
            boolean newSessionFound = false;
            boolean sessionNewlyEnded = false;
            Common.Event startEvent = group2.getEvents(0);
            if (startEvent.getSession().getSessionStarted().getType() != Common.SessionData.SessionStarted.SessionType.FULL && group2.getEventsCount() < 2) {
                return;
            }
            if (sessionItem == null) {
                sessionItem = this.processSessionStarted(startEvent);
                newSessionFound = true;
                LogUtils.log(((Object)((Object)this)).getClass(), "Session started (" + sessionItem.getName() + "), support level =" + String.valueOf((Object)this.myProfilers.getSupportLevelForSession(sessionItem.getSession())));
            }
            if (group2.getEventsCount() == 2 && sessionItem.isOngoing()) {
                Common.Session session = sessionItem.getSession().toBuilder().setEndTimestamp(group2.getEvents(1).getTimestamp()).build();
                sessionItem.setSession(session);
                sessionNewlyEnded = true;
                LogUtils.log(((Object)((Object)this)).getClass(), "Session stopped (" + sessionItem.getName() + "), support level =" + String.valueOf((Object)this.myProfilers.getSupportLevelForSession(sessionItem.getSession())));
            }
            if (shouldSetSession = this.shouldAutoSelectSession(newSessionFound, sessionNewlyEnded, sessionItem.getSession())) {
                this.setSessionInternal(sessionItem.getSession());
                if (sessionItem.isOngoing()) {
                    this.setProfilingSession(sessionItem.getSession());
                }
                this.setSessionInternal(sessionItem.getSession());
            }
            if (!newSessionFound && sessionNewlyEnded) {
                this.changed(SessionAspect.ONGOING_SESSION_NEWLY_ENDED);
            }
            SessionItem item = sessionItem;
            sessionArtifacts.add(item);
            ArrayList artifacts = new ArrayList();
            this.myArtifactsFetchers.forEach(fetcher -> artifacts.addAll(fetcher.fetch(this.myProfilers, item.getSession(), item.getSessionMetaData())));
            item.setChildArtifacts(artifacts);
            if (item.getSessionMetaData().getType() == Common.SessionMetaData.SessionType.FULL) {
                sessionArtifacts.addAll(artifacts);
            }
            Collections.sort(sessionArtifacts, ARTIFACT_COMPARATOR);
        });
        List newArtifactProtos = ContainerUtil.map(sessionArtifacts, artifact2 -> artifact2.getArtifactProto());
        if (!previousArtifactProtos.equals(newArtifactProtos)) {
            this.mySessionArtifacts.forEach(artifact2 -> this.myProfilers.getUpdater().unregister((Updatable)artifact2));
            this.mySessionArtifacts = sessionArtifacts;
            this.changed(SessionAspect.SESSIONS);
            this.mySessionArtifacts.forEach(artifact2 -> this.myProfilers.getUpdater().register((Updatable)artifact2));
            this.registerImplicitlySelectedArtifactProto(this.mySessionArtifacts, previousArtifactProtos);
        }
    }

    private boolean shouldAutoSelectSession(boolean newSessionFound, boolean sessionNewlyEnded, Common.Session session) {
        boolean shouldSetSession = newSessionFound || sessionNewlyEnded;
        boolean isTaskBasedUXEnabled = this.myProfilers.getIdeServices().getFeatureConfig().isTaskBasedUxEnabled();
        if (isTaskBasedUXEnabled) {
            shouldSetSession = !SessionsManager.isSessionImported(session) && this.myCurrentTaskType != ProfilerTaskType.UNSPECIFIED && (newSessionFound && !sessionNewlyEnded || !newSessionFound && sessionNewlyEnded);
        }
        return shouldSetSession;
    }

    private void registerImplicitlySelectedArtifactProto(List<SessionArtifact> sessionArtifacts, List<GeneratedMessageV3> previousArtifactProtos) {
        SessionArtifact[] newlyAddedArtifacts = (SessionArtifact[])sessionArtifacts.stream().filter(i -> !previousArtifactProtos.contains(i.getArtifactProto())).toArray(SessionArtifact[]::new);
        if (newlyAddedArtifacts.length >= 1) {
            boolean onlyOneArtifactIsNew;
            SessionArtifact artifact2 = newlyAddedArtifacts[0];
            boolean bl = onlyOneArtifactIsNew = newlyAddedArtifacts.length == 1;
            if (onlyOneArtifactIsNew && artifact2.isTopLevelArtifact() && artifact2.isOngoing() || onlyOneArtifactIsNew && !artifact2.isTopLevelArtifact() && !artifact2.isOngoing() && !artifact2.isInitiatedByApi() || artifact2.isTopLevelArtifact() && !artifact2.isOngoing() && ((SessionItem)artifact2).getChildArtifacts().stream().noneMatch(x -> x.getArtifactProto().equals((Object)this.getSelectedArtifactProto()))) {
                this.registerSelectedArtifactProto((GeneratedMessageV3)artifact2.getArtifactProto());
            }
        }
    }

    private SessionItem processSessionStarted(Common.Event event) {
        Common.SessionData.SessionStarted sessionData = event.getSession().getSessionStarted();
        Common.Session session = Common.Session.newBuilder().setSessionId(sessionData.getSessionId()).setPid(sessionData.getPid()).setStartTimestamp(event.getTimestamp()).setEndTimestamp(Long.MAX_VALUE).setStreamId(sessionData.getStreamId()).build();
        Common.SessionMetaData metadata = Common.SessionMetaData.newBuilder().setSessionId(session.getSessionId()).setType(Common.SessionMetaData.SessionType.forNumber((int)sessionData.getType().getNumber())).setStartTimestampEpochMs(sessionData.getStartTimestampEpochMs()).setProcessAbi(sessionData.getProcessAbi()).setJvmtiEnabled(sessionData.getJvmtiEnabled()).setSessionName(sessionData.getSessionName()).setTaskType(sessionData.getTaskType()).setIsStartupTask(sessionData.getIsStartupTask()).setExposureLevel(sessionData.getExposureLevel()).build();
        SessionItem sessionItem = new SessionItem(this.myProfilers, session, metadata);
        this.mySessionItems.put(session.getSessionId(), sessionItem);
        this.mySessionMetaDatas.put(session.getSessionId(), metadata);
        this.myCurrentTaskType = TaskTypeMappingUtils.convertTaskType(sessionData.getTaskType());
        return sessionItem;
    }

    public boolean setSessionById(long sessionId) {
        if (!this.mySessionItems.containsKey(sessionId)) {
            return false;
        }
        this.setSession(this.mySessionItems.get(sessionId).getSession());
        return true;
    }

    public void setSession(@NotNull Common.Session session) {
        this.myProfilers.setAutoProfilingEnabled(false);
        this.setSessionInternal(session);
    }

    private void setSessionInternal(@NotNull Common.Session session) {
        boolean openInEditor;
        SessionItem sessionItem = this.mySessionItems.get(session.getSessionId());
        boolean bl = openInEditor = sessionItem != null && ProfilerInEditorUtils.isEditorEnabled(this.myProfilers.getIdeServices().getFeatureConfig(), sessionItem.getTaskType());
        if (this.mySelectedSession.equals((Object)session) && !openInEditor) {
            return;
        }
        assert (Common.Session.getDefaultInstance().equals((Object)session) || this.mySessionItems.containsKey(session.getSessionId()) && this.mySessionItems.get(session.getSessionId()).getSession().equals((Object)session));
        if (!Common.Session.getDefaultInstance().equals((Object)this.mySelectedSession)) {
            this.mySessionViewRangeMap.put(this.mySelectedSession.getSessionId(), new Range(this.myProfilers.getTimeline().getViewRange()));
        }
        this.mySelectedSession = session;
        this.changed(SessionAspect.SELECTED_SESSION);
    }

    private void setProfilingSession(@NotNull Common.Session session) {
        if (session.equals((Object)this.myProfilingSession)) {
            return;
        }
        this.myProfilingSession = session;
        this.changed(SessionAspect.PROFILING_SESSION);
    }

    public void resetSessionSelection() {
        this.setSession(Common.Session.getDefaultInstance());
    }

    public void setCurrentTaskType(ProfilerTaskType taskType) {
        this.myCurrentTaskType = taskType;
    }

    public void registerSelectedArtifactProto(GeneratedMessageV3 selectedArtifactProto) {
        this.mySelectedArtifactProto = selectedArtifactProto;
    }

    public void resetSelectedArtifactProto() {
        this.registerSelectedArtifactProto(null);
    }

    public void beginSession(long streamId, @NotNull Common.Device device, @NotNull Common.Process process) {
        this.beginSession(streamId, device, process, Common.ProfilerTaskType.UNSPECIFIED_TASK, false);
    }

    public void beginSession(long streamId, @NotNull Common.Device device, @NotNull Common.Process process, @NotNull Common.ProfilerTaskType taskType, boolean isStartupTask) {
        Commands.BeginSession.Builder requestBuilder = Commands.BeginSession.newBuilder().setSessionName(StudioProfilers.buildSessionName(device, process)).setRequestTimeEpochMs(System.currentTimeMillis()).setProcessAbi(process.getAbiCpuArch()).setTaskType(taskType).setIsStartupTask(isStartupTask).setExposureLevel(process.getExposureLevel());
        this.doBeginSession(streamId, device, process, requestBuilder);
    }

    private void doBeginSession(long streamId, @NotNull Common.Device device, @NotNull Common.Process process, @NotNull Commands.BeginSession.Builder beginSession) {
        assert (Common.Session.getDefaultInstance().equals((Object)this.myProfilingSession));
        assert (device.getState() == Common.Device.State.ONLINE);
        assert (process.getState() == Common.Process.State.ALIVE);
        assert (streamId != 0L);
        if (device.getFeatureLevel() >= 26 && process.getExposureLevel() == Common.Process.ExposureLevel.DEBUGGABLE) {
            beginSession.setJvmtiConfig(Commands.BeginSession.JvmtiConfig.newBuilder().setAttachAgent(true).setAgentLibFileName(String.format("libjvmtiagent_%s.so", process.getAbiCpuArch())).setAgentConfigPath("/data/local/tmp/perfd/agent.config").setPackageName(process.getPackageName()).build());
        }
        Commands.Command command = Commands.Command.newBuilder().setStreamId(streamId).setPid(process.getPid()).setBeginSession(beginSession).setType(Commands.Command.CommandType.BEGIN_SESSION).build();
        this.myProfilers.getClient().executeAsync(command, this.myProfilers.getIdeServices().getPoolExecutor());
    }

    public void endCurrentSession() {
        if (Common.Session.getDefaultInstance().equals((Object)this.myProfilingSession)) {
            return;
        }
        Common.Session profilingSession = this.myProfilingSession;
        this.setProfilingSession(Common.Session.getDefaultInstance());
        this.endSession(profilingSession);
    }

    public void endSelectedSession() {
        this.endSession(this.mySelectedSession);
    }

    private void endSession(Common.Session session) {
        Commands.Command command = Commands.Command.newBuilder().setStreamId(session.getStreamId()).setPid(session.getPid()).setEndSession(Commands.EndSession.newBuilder().setSessionId(session.getSessionId())).setType(Commands.Command.CommandType.END_SESSION).build();
        this.myProfilers.getClient().executeAsync(command, this.myProfilers.getIdeServices().getPoolExecutor());
    }

    public void deleteSession(@NotNull Common.Session session) {
        assert (this.mySessionItems.containsKey(session.getSessionId()) && this.mySessionItems.get(session.getSessionId()).getSession().equals((Object)session));
        boolean sessionIsSelectedSession = this.mySelectedSession.equals((Object)session);
        if (this.myProfilingSession.equals((Object)session)) {
            this.myProfilers.setProcess(null, null);
        }
        if (sessionIsSelectedSession && !this.myProfilers.getIdeServices().getFeatureConfig().isTaskBasedUxEnabled()) {
            this.setSessionInternal(Common.Session.getDefaultInstance());
        }
        Transport.DeleteEventsRequest deleteRequest = Transport.DeleteEventsRequest.newBuilder().setStreamId(session.getStreamId()).setPid(session.getPid()).setGroupId(session.getSessionId()).setKind(Common.Event.Kind.SESSION).setFromTimestamp(session.getStartTimestamp()).setToTimestamp(session.getEndTimestamp()).build();
        Transport.DeleteEventsResponse response = this.myProfilers.getClient().getTransportClient().deleteEvents(deleteRequest);
        this.mySessionItems.remove(session.getSessionId());
        this.updateSessionItems(Collections.emptyList());
    }

    @Nullable
    public EventStreamServer getEventStreamServer(long streamId) {
        return this.myStreamIdToStreamServerMap.get(streamId);
    }

    public void createImportedSession(@NotNull String sessionName, @NotNull Common.SessionData.SessionStarted.SessionType sessionType, long startTimestampNs, long endTimestampNs, long startTimestampEpochMs, Map<String, String> filePathCacheMap, Common.Event ... events) {
        long streamId = this.createImportedSessionStream(startTimestampEpochMs);
        if (streamId == 0L) {
            return;
        }
        EventStreamServer streamServer = this.getEventStreamServer(streamId);
        if (streamServer == null) {
            SessionsManager.getLogger().error("Failed to retrieve EventStreamServer for streamId: " + streamId);
            return;
        }
        this.populateImportedSession(startTimestampNs, endTimestampNs, startTimestampEpochMs, streamId, streamServer, sessionName, sessionType, filePathCacheMap, false, Common.Process.ExposureLevel.UNKNOWN, events);
    }

    public long createImportedSessionStream(long startTimestampEpochMs) {
        EventStreamServer streamServer = new EventStreamServer(Long.toString(startTimestampEpochMs));
        try {
            streamServer.start();
        }
        catch (IOException exception) {
            SessionsManager.getLogger().error("Failed to create an event server for imported session.", (Throwable)exception);
            return 0L;
        }
        Common.Stream stream = TransportService.getInstance().registerStreamServer(Common.Stream.Type.FILE, streamServer);
        this.myStreamIdToStreamServerMap.put(stream.getStreamId(), streamServer);
        return stream.getStreamId();
    }

    public void populateImportedSession(long startTimestampNs, long endTimestampNs, long startTimestampEpochMs, long streamId, @NotNull EventStreamServer streamServer, @NotNull String sessionName, @NotNull Common.SessionData.SessionStarted.SessionType sessionType, @NotNull Map<String, String> filePathCacheMap, boolean jmvtiEnabled, Common.Process.ExposureLevel exposureLevel, Common.Event ... events) {
        streamServer.getFilePathCache().putAll(filePathCacheMap);
        BlockingDeque deque = streamServer.getEventDeque();
        for (Common.Event event : events) {
            deque.offer(event);
        }
        deque.offer(Common.Event.newBuilder().setKind(Common.Event.Kind.SESSION).setGroupId(startTimestampNs).setTimestamp(startTimestampNs).setSession(Common.SessionData.newBuilder().setSessionStarted(Common.SessionData.SessionStarted.newBuilder().setStreamId(streamId).setSessionId(startTimestampNs).setType(sessionType).setStartTimestampEpochMs(startTimestampEpochMs).setSessionName(sessionName).setJvmtiEnabled(jmvtiEnabled).setExposureLevel(exposureLevel))).build());
        deque.offer(Common.Event.newBuilder().setKind(Common.Event.Kind.SESSION).setGroupId(startTimestampNs).setTimestamp(endTimestampNs).setIsEnded(true).build());
    }

    public void registerImportHandler(@NotNull String extension, @NotNull Consumer<File> handler2) {
        this.myImportHandlers.put(extension, handler2);
    }

    public boolean importSessionFromFile(@NotNull File file) {
        int indexOfDot = file.getName().lastIndexOf(46);
        if (indexOfDot == -1) {
            return false;
        }
        String extension = StringUtil.toLowerCase((String)file.getName().substring(indexOfDot + 1));
        if (this.myImportHandlers.get(extension) == null) {
            return false;
        }
        try {
            this.myImportHandlers.get(extension).accept(file);
        }
        catch (IllegalStateException exception) {
            SessionsManager.getLogger().info("There was an error handling the imported file.");
            return false;
        }
        return true;
    }

    private void updateSessionItems(@NotNull List<Common.Session> sessions) {
        List previousProtos = ContainerUtil.map(this.mySessionArtifacts, artifact2 -> artifact2.getArtifactProto());
        sessions.forEach(session -> {
            SessionItem sessionItem = this.mySessionItems.get(session.getSessionId());
            if (sessionItem != null) {
                sessionItem.setSession((Common.Session)session);
            }
        });
        ArrayList<SessionArtifact> sessionArtifacts = new ArrayList<SessionArtifact>();
        for (SessionItem item : this.mySessionItems.values()) {
            sessionArtifacts.add(item);
            ArrayList artifacts = new ArrayList();
            this.myArtifactsFetchers.forEach(fetcher -> artifacts.addAll(fetcher.fetch(this.myProfilers, item.getSession(), item.getSessionMetaData())));
            item.setChildArtifacts(artifacts);
            if (item.getSessionMetaData().getType() != Common.SessionMetaData.SessionType.FULL) continue;
            sessionArtifacts.addAll(artifacts);
        }
        Collections.sort(sessionArtifacts, ARTIFACT_COMPARATOR);
        List newProtos = ContainerUtil.map(sessionArtifacts, artifact2 -> artifact2.getArtifactProto());
        if (!previousProtos.equals(newProtos)) {
            this.mySessionArtifacts.forEach(artifact2 -> this.myProfilers.getUpdater().unregister((Updatable)artifact2));
            this.mySessionArtifacts = sessionArtifacts;
            this.changed(SessionAspect.SESSIONS);
            this.mySessionArtifacts.forEach(artifact2 -> this.myProfilers.getUpdater().register((Updatable)artifact2));
        }
    }

    public boolean selectArtifactProto(GeneratedMessageV3 artifactProto) {
        if (artifactProto.equals((Object)this.getSelectedArtifactProto())) {
            return false;
        }
        this.registerSelectedArtifactProto(artifactProto);
        return true;
    }

    public void setTaskDb(@NotNull Common.Session session) {
        Transport.BytesRequest request = Transport.BytesRequest.newBuilder().setStreamId(session.getStreamId()).setId(Long.toString(session.getStartTimestamp())).build();
        String filePath = this.myProfilers.getClient().getTransportClient().getFile(request).getFilePath();
        if (!filePath.isEmpty() && new File(filePath).exists()) {
            this.myProfilers.getClient().getTransportClient().setTaskDb(Transport.SetTaskDbRequest.newBuilder().setSessionId(session.getSessionId()).setDbPath(filePath).build());
        }
    }

    public void unsetTaskDb(@NotNull Common.Session session) {
        this.myProfilers.getClient().getTransportClient().unsetTaskDb(Transport.UnsetTaskDbRequest.newBuilder().setSessionId(session.getSessionId()).build());
    }

    private static interface ArtifactFetcher {
        public List<SessionArtifact<?>> fetch(@NotNull StudioProfilers var1, @NotNull Common.Session var2, @NotNull Common.SessionMetaData var3);
    }

    private static class SessionArtifactComparator
    implements Comparator<SessionArtifact> {
        private SessionArtifactComparator() {
        }

        @Override
        public int compare(SessionArtifact artifact1, SessionArtifact artifact2) {
            int result = Long.compare(artifact2.getSessionMetaData().getStartTimestampEpochMs(), artifact1.getSessionMetaData().getStartTimestampEpochMs());
            if (result != 0) {
                return result;
            }
            if (artifact1 instanceof SessionItem) {
                return -1;
            }
            if (artifact2 instanceof SessionItem) {
                return 1;
            }
            return Long.compare(artifact2.getTimestampNs(), artifact1.getTimestampNs());
        }
    }

    public static enum SessionCreationSource {
        MANUAL;

    }
}


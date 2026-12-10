/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.ace.debug.connectserver.PandaDapServerManager
 *  com.huawei.deveco.ace.debug.utils.AceDebuggerHelper
 *  com.huawei.deveco.hdclib.ohos.devices.DebugClient
 *  com.huawei.deveco.hdclib.ohos.devices.DebugClientData
 *  com.huawei.deveco.insight.ohos.ability.connect.TcpConnector
 *  com.huawei.deveco.insight.ohos.ability.connect.connectserver.ConnectServerWrapper
 *  com.huawei.deveco.insight.ohos.ability.connect.devtools.DevToolsServiceWrapper
 *  com.huawei.deveco.insight.ohos.ability.connect.devtools.DevToolsServiceWrapperManager
 *  com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice
 *  com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager
 *  com.huawei.deveco.insight.ohos.common.ProjectContext
 *  com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkConnectRequest
 *  com.huawei.deveco.insight.ohos.service.ark.ArkRecordManager
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 *  com.huawei.deveco.insight.ohos.utils.StringUtil
 *  com.huawei.deveco.ohos.debugcommon.exception.SocketConnectException
 *  com.huawei.deveco.ohos.debugcommon.socket.ConnectServerMessageListener
 *  com.huawei.deveco.ohos.debugcommon.socket.ConnectServerSession
 *  com.huawei.deveco.ohos.debugcommon.socket.ConnectServerSessionManager
 *  com.huawei.deveco.panda.PandaDAPServer
 *  com.huawei.deveco.panda.message.DevToolsServiceWrapper
 *  com.intellij.openapi.project.Project
 *  org.apache.commons.collections.CollectionUtils
 */
package com.huawei.deveco.insight.ohos.service.ark;

import com.huawei.deveco.ace.debug.connectserver.PandaDapServerManager;
import com.huawei.deveco.ace.debug.utils.AceDebuggerHelper;
import com.huawei.deveco.hdclib.ohos.devices.DebugClient;
import com.huawei.deveco.hdclib.ohos.devices.DebugClientData;
import com.huawei.deveco.insight.ohos.ability.connect.TcpConnector;
import com.huawei.deveco.insight.ohos.ability.connect.connectserver.ConnectServerWrapper;
import com.huawei.deveco.insight.ohos.ability.connect.connectserver.InstanceListener;
import com.huawei.deveco.insight.ohos.ability.connect.devtools.DevToolsServiceWrapperManager;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager;
import com.huawei.deveco.insight.ohos.common.ProjectContext;
import com.huawei.deveco.insight.ohos.model.dto.request.ark.ArkConnectRequest;
import com.huawei.deveco.insight.ohos.service.ark.ArkRecordManager;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.StringUtil;
import com.huawei.deveco.ohos.debugcommon.exception.SocketConnectException;
import com.huawei.deveco.ohos.debugcommon.socket.ConnectServerMessageListener;
import com.huawei.deveco.ohos.debugcommon.socket.ConnectServerSession;
import com.huawei.deveco.ohos.debugcommon.socket.ConnectServerSessionManager;
import com.huawei.deveco.panda.PandaDAPServer;
import com.huawei.deveco.panda.message.DevToolsServiceWrapper;
import com.intellij.openapi.project.Project;
import java.net.URISyntaxException;
import java.util.Collection;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicBoolean;
import org.apache.commons.collections.CollectionUtils;

public class ArkConnectService {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(ArkConnectService.class);
    private static volatile ArkConnectService arkConnectService = null;
    private final Map<Integer, InstanceListener> instanceListenerMap = new ConcurrentHashMap<Integer, InstanceListener>();
    private ConnectServerSession connectServerSession;
    private final Map<Thread, ConnectionInfo> connectionInfoMap = new ConcurrentHashMap<Thread, ConnectionInfo>();

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static ArkConnectService getInstance() {
        if (arkConnectService != null) return arkConnectService;
        Class<ArkConnectService> clazz = ArkConnectService.class;
        synchronized (ArkConnectService.class) {
            if (arkConnectService != null) return arkConnectService;
            arkConnectService = new ArkConnectService();
            // ** MonitorExit[var0] (shouldn't be in output)
            return arkConnectService;
        }
    }

    private boolean addEventListener(ArkConnectRequest request) {
        Optional debugClient;
        if (this.instanceListenerMap.containsKey(request.getPid())) {
            LOGGER.info("The event listener already exists, pid is {}.", new Object[]{request.getPid()});
            return true;
        }
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(request.getDeviceKey());
        if (device.isEmpty()) {
            LOGGER.info("The device is offline when add event listener.");
            return false;
        }
        Optional optional = debugClient = request.getIsDebug() != false ? ((IHarmonyDevice)device.get()).getDebugClient(request.getPackageName()) : ((IHarmonyDevice)device.get()).getAppClient(request.getPackageName());
        if (debugClient.isEmpty()) {
            LOGGER.warn("The debug client doesn't exist.");
            return false;
        }
        boolean hasDapServerClosed = this.isDebugDapServerNotExist(request.getPid().intValue());
        if (hasDapServerClosed) {
            TcpConnector.getInstance().connectDebugger(this.isNewSocketProtocol(request.getDeviceKey()), request.getDeviceKey(), request.getPid().intValue(), request.getPid().intValue());
        }
        InstanceListener instanceListener = new InstanceListener(request.getPid(), request.getDeviceKey(), !hasDapServerClosed);
        try {
            this.connectServerSession = ConnectServerSessionManager.getSession((Project)ProjectContext.getProject(), (DebugClient)((DebugClient)debugClient.get()), (String)request.getPackageName());
            this.connectServerSession.registerMessageListener((ConnectServerMessageListener)instanceListener);
            this.instanceListenerMap.put(request.getPid(), instanceListener);
        }
        catch (SocketConnectException | InterruptedException | URISyntaxException e) {
            LOGGER.warn("Failed to get connectServer session. PackageName is {}.", new Object[]{StringUtil.anonymousString((String)request.getPackageName())});
        }
        return true;
    }

    public void removeEventListener(int pid) {
        if (!this.instanceListenerMap.containsKey(pid)) {
            LOGGER.info("The event listener doesn't exist when remove, pid is {}.", new Object[]{pid});
            return;
        }
        this.connectServerSession.unRegisterMessageListener((ConnectServerMessageListener)this.instanceListenerMap.get(pid));
        this.connectServerSession = null;
        this.instanceListenerMap.remove(pid);
    }

    public boolean isNewSocketProtocol(String deviceKey) {
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("The device does not exist, deviceKey is {}.", new Object[]{StringUtil.anonymousString((String)deviceKey)});
            return false;
        }
        String productSoftwareVersion = ((IHarmonyDevice)device.get()).getRomImageVersion();
        if (productSoftwareVersion == null || productSoftwareVersion.isEmpty()) {
            LOGGER.warn("The rom image version does not exist, deviceKey is {}.", new Object[]{StringUtil.anonymousString((String)deviceKey)});
            return false;
        }
        return AceDebuggerHelper.isNewSocketProtocol((String)productSoftwareVersion);
    }

    /*
     * Exception decompiling
     */
    public boolean createConnect(ArkConnectRequest request) {
        /*
         * This method has failed to decompile.  When submitting a bug report, please provide this stack trace, and (if you hold appropriate legal rights) the relevant class file.
         * 
         * org.benf.cfr.reader.util.ConfusedCFRException: Tried to end blocks [5[DOLOOP]], but top level block is 2[TRYBLOCK]
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.processEndingBlocks(Op04StructuredStatement.java:435)
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.buildNestedBlocks(Op04StructuredStatement.java:484)
         *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op03SimpleStatement.createInitialStructuredBlock(Op03SimpleStatement.java:736)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisInner(CodeAnalyser.java:850)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisOrWrapFail(CodeAnalyser.java:278)
         *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysis(CodeAnalyser.java:201)
         *     at org.benf.cfr.reader.entities.attributes.AttributeCode.analyse(AttributeCode.java:94)
         *     at org.benf.cfr.reader.entities.Method.analyse(Method.java:531)
         *     at org.benf.cfr.reader.entities.ClassFile.analyseMid(ClassFile.java:1055)
         *     at org.benf.cfr.reader.entities.ClassFile.analyseTop(ClassFile.java:942)
         *     at org.benf.cfr.reader.Driver.doJarVersionTypes(Driver.java:257)
         *     at org.benf.cfr.reader.Driver.doJar(Driver.java:139)
         *     at org.benf.cfr.reader.CfrDriverImpl.analyse(CfrDriverImpl.java:76)
         *     at org.benf.cfr.reader.Main.main(Main.java:54)
         */
        throw new IllegalStateException("Decompilation failed");
    }

    private boolean attemptConnect(TcpConnector tcpConnector, boolean isNewSocket, ArkConnectRequest request) {
        if (tcpConnector.connectServer(isNewSocket, request.getDeviceKey(), request.getPid().intValue(), request.getPackageName(), request.getIsCangjie().booleanValue())) {
            if (request.getIsCangjie().booleanValue()) {
                return true;
            }
            return tcpConnector.connectDebugger(isNewSocket, request.getDeviceKey(), request.getPid().intValue(), request.getPid().intValue());
        }
        return false;
    }

    private boolean waitForReconnect(ConnectionInfo connectionInfo) {
        try {
            Thread.sleep(500L);
            return true;
        }
        catch (InterruptedException exception) {
            LOGGER.warn("Connection creation was interrupted during sleep for pid: {}", new Object[]{connectionInfo.pid});
            connectionInfo.stopRequested.set(true);
            return false;
        }
    }

    public synchronized void releaseConnect(int pid, String deviceKey) {
        this.releasePandaDebugger(pid, deviceKey);
        this.releaseConnectServer(pid);
    }

    private void releasePandaDebugger(int pid, String deviceKey) {
        Set instanceSet = (Set)ArkRecordManager.getInstance().getInstanceMap().get(pid);
        if (CollectionUtils.isEmpty((Collection)instanceSet)) {
            LOGGER.warn("The set for ark instance is empty.");
            return;
        }
        instanceSet.forEach(tid -> {
            Optional pandaDebugger = DevToolsServiceWrapperManager.getInstance().getDevToolsServiceWrapper(tid.intValue());
            pandaDebugger.ifPresent(com.huawei.deveco.insight.ohos.ability.connect.devtools.DevToolsServiceWrapper::dispose);
            String fportTid = tid.equals(pid) ? String.valueOf(tid) : pid + String.valueOf(tid);
            TcpConnector.getInstance().removeForwardPort(deviceKey, fportTid);
        });
    }

    private void releaseConnectServer(int pid) {
        ConnectServerWrapper.getInstance().closeConnection(pid);
        TcpConnector.getInstance().removeAllForwardPort();
    }

    public void requestStopConnection(int pid) {
        boolean found = false;
        for (Map.Entry<Thread, ConnectionInfo> entry : this.connectionInfoMap.entrySet()) {
            if (entry.getValue().pid != pid) continue;
            entry.getValue().stopRequested.set(true);
            LOGGER.info("Connection stop requested for pid: {}", new Object[]{pid});
            found = true;
        }
        if (!found) {
            LOGGER.warn("No connection thread found for pid: {}", new Object[]{pid});
        }
    }

    public boolean isConnectionExist(ArkConnectRequest request) {
        if (this.isDebugConnectServerExist(request)) {
            return this.addEventListener(request);
        }
        return ConnectServerWrapper.getInstance().isConnectionExist(request.getPid().intValue());
    }

    private boolean isDebugConnectServerExist(ArkConnectRequest request) {
        for (ConnectServerSession item : ConnectServerSessionManager.getSessions()) {
            DebugClientData debugClientData = item.getDebugClient().getClientData();
            if (debugClientData == null || !debugClientData.getPackageName().equals(request.getPackageName()) || !debugClientData.getPid().equals(String.valueOf(request.getPid()))) continue;
            return true;
        }
        return false;
    }

    private boolean isDebugDapServerNotExist(long pid) {
        PandaDAPServer pandaDapServer = PandaDapServerManager.getDapServer((Project)ProjectContext.getProject(), (String)"");
        if (pandaDapServer == null || (long)pandaDapServer.getClientPid() != pid) {
            LOGGER.warn("The dap server of the primary instance doesn't exist.");
            return true;
        }
        DevToolsServiceWrapper devToolsServiceWrapper = pandaDapServer.getServiceWrapper();
        if (devToolsServiceWrapper == null) {
            LOGGER.warn("The dap server wrapper of the primary instance doesn't exist.");
            return true;
        }
        return devToolsServiceWrapper.getService().isSessionClosed();
    }

    private static class ConnectionInfo {
        final int pid;
        final AtomicBoolean stopRequested;

        ConnectionInfo(int pid) {
            this.pid = pid;
            this.stopRequested = new AtomicBoolean(false);
        }
    }
}


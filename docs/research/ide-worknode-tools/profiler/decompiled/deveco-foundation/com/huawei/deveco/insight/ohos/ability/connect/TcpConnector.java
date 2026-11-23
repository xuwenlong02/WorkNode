/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.util.text.StringUtil
 */
package com.huawei.deveco.insight.ohos.ability.connect;

import com.huawei.deveco.insight.ohos.ability.connect.connectserver.ConnectServerWrapper;
import com.huawei.deveco.insight.ohos.ability.connect.devtools.DevToolsServiceWrapperManager;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager;
import com.huawei.deveco.insight.ohos.utils.ExecutableUtils;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.intellij.openapi.util.text.StringUtil;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.concurrent.locks.Lock;
import java.util.concurrent.locks.ReentrantLock;

public class TcpConnector {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(TcpConnector.class);
    private static final int DEFAULT_PORT = 20001;
    private static final HashMap<String, HashMap<String, List<String>>> F_PORT_MAP = new HashMap();
    private static volatile TcpConnector tcpConnector;
    private final Lock lock = new ReentrantLock();
    private final Lock fPortLock = new ReentrantLock();

    private TcpConnector() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static TcpConnector getInstance() {
        if (tcpConnector != null) return tcpConnector;
        Class<TcpConnector> clazz = TcpConnector.class;
        synchronized (TcpConnector.class) {
            if (tcpConnector != null) return tcpConnector;
            tcpConnector = new TcpConnector();
            // ** MonitorExit[var0] (shouldn't be in output)
            return tcpConnector;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public int getAvailablePort(int basePort) {
        try {
            this.lock.lock();
            for (int port = basePort; port < basePort + 100; ++port) {
                if (ExecutableUtils.isPortOccupied(port).booleanValue()) continue;
                int n = port;
                return n;
            }
            int n = -1;
            return n;
        }
        finally {
            this.lock.unlock();
        }
    }

    public int addForwardPort(String deviceKey, boolean isNewSocket, String ... param) {
        int port = this.getAvailablePort(20001);
        if (port == -1) {
            LOGGER.warn("Add forward port failed, cause get getAvailable port failed.");
            return -1;
        }
        Optional<IHarmonyDevice> device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("Add forward port failed, cause get device failed.");
            return -1;
        }
        String localNode = String.format(Locale.ENGLISH, "tcp:%s", port);
        String remoteNode = isNewSocket ? String.format(Locale.ENGLISH, "ark:%s", StringUtil.join((String[])param)) : String.format(Locale.ENGLISH, "localabstract:%s", StringUtil.join((String[])param));
        String command = String.format(Locale.ENGLISH, "fport %s %s", localNode, remoteNode);
        if (!device.get().addForwardPort(command).booleanValue()) {
            return -1;
        }
        this.saveRmPortCommand(deviceKey, param[0], localNode, remoteNode);
        return port;
    }

    public boolean connectDebugger(boolean isNewSoc, String deviceKey, int processId, int tid) {
        int port;
        String fPortTid = processId == tid ? String.valueOf(processId) : (isNewSoc ? processId + "@" + tid : processId + String.valueOf(tid));
        int n = port = isNewSoc ? this.addForwardPort(deviceKey, true, fPortTid, "@", "Debugger") : this.addForwardPort(deviceKey, false, fPortTid, "PandaDebugger");
        if (port == -1 || !DevToolsServiceWrapperManager.getInstance().createDevToolsServiceWrapper(port, tid)) {
            this.removeForwardPort(deviceKey, fPortTid);
            return false;
        }
        return true;
    }

    public boolean connectServer(boolean isNewSoc, String deviceKey, int processId, String packageName, boolean isCangjie) {
        int port;
        int n = port = isNewSoc ? this.addForwardPort(deviceKey, true, String.valueOf(processId), "@", packageName) : this.addForwardPort(deviceKey, false, String.valueOf(processId), packageName);
        if (port == -1 || !ConnectServerWrapper.getInstance().createConnectServer(processId, String.valueOf(port), deviceKey, isNewSoc, isCangjie)) {
            this.removeForwardPort(deviceKey, String.valueOf(processId));
            return false;
        }
        return ConnectServerWrapper.getInstance().sendMessage(processId, "{'type':'connected'}");
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public boolean removeForwardPort(String deviceKey, String pid) {
        Optional<IHarmonyDevice> rmForwardDevice = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (rmForwardDevice.isEmpty()) {
            LOGGER.warn("Rm forward port failed, because get device failed.");
            return false;
        }
        this.fPortLock.lock();
        try {
            HashMap<String, List<String>> deviceFPortMap = F_PORT_MAP.get(deviceKey);
            if (deviceFPortMap == null || deviceFPortMap.get(pid) == null) {
                boolean bl = true;
                return bl;
            }
            boolean isSuccess = true;
            List<String> commandList = deviceFPortMap.get(pid);
            for (String rmCommand : commandList) {
                boolean isRemoved = rmForwardDevice.get().removeForwardPort(rmCommand);
                isSuccess = isSuccess && isRemoved;
            }
            commandList.clear();
            boolean bl = isSuccess;
            return bl;
        }
        finally {
            this.fPortLock.unlock();
        }
    }

    public void removeAllForwardPort() {
        F_PORT_MAP.values().stream().flatMap(map -> map.keySet().stream()).forEach(pid -> F_PORT_MAP.keySet().forEach(device -> this.removeForwardPort((String)device, (String)pid)));
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void saveRmPortCommand(String deviceKey, String pid, String localNode, String remoteNode) {
        this.fPortLock.lock();
        try {
            F_PORT_MAP.computeIfAbsent(deviceKey, key -> new HashMap()).computeIfAbsent(pid, key -> new ArrayList()).add(String.format(Locale.ENGLISH, "fport rm %s %s", localNode, remoteNode));
        }
        finally {
            this.fPortLock.unlock();
        }
    }
}


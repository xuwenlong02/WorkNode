/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hdclib.ohos.devices;

import com.huawei.deveco.hdclib.ohos.devices.DebugClient;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector;
import com.huawei.deveco.hdclib.ohos.hdc.Hilog;
import com.huawei.deveco.hdclib.ohos.utils.ChannelHandShakeHelp;
import com.huawei.deveco.hdclib.ohos.utils.ChannelHelp;
import com.huawei.deveco.hdclib.ohos.utils.FormatUtil;
import com.huawei.deveco.hdclib.ohos.utils.HdcUtil;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import java.io.IOException;
import java.nio.channels.SelectionKey;
import java.nio.channels.Selector;
import java.nio.channels.SocketChannel;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeoutException;
import org.apache.commons.lang3.StringUtils;

public class DeviceClientMonitor {
    private static final Logger LOG = Logger.getInstance(DeviceClientMonitor.class);
    private static final String TAG = "DeviceClientMonitor";
    private static final String HDC_TRACK_DEBUG_COMMAND = "track-jpid";
    private static final String DEVICES_FAILED = "Device not found or connected";
    private static final String SEPARATOR = "\n";
    private final ExecutorService mCachedThreadPool = Executors.newCachedThreadPool();
    private Selector mDebugSelector;
    private volatile boolean isStarted;
    private final HarmonyDebugConnector mHdc;

    public DeviceClientMonitor(HarmonyDebugConnector hdc) {
        this.mHdc = hdc;
    }

    public boolean register(Devices device) {
        ChannelHelp.HdcResponse hdcResponse;
        SocketChannel socketChannel;
        try {
            socketChannel = SocketChannel.open(this.mHdc.getSocketAddress());
            socketChannel.socket().setTcpNoDelay(true);
            hdcResponse = ChannelHelp.getHeadResponse(socketChannel);
        }
        catch (IOException exception) {
            LOG.info(String.format("Unable to open connection to: %s, due to: %s", this.mHdc.getSocketAddress(), exception));
            return false;
        }
        if (hdcResponse == null || !hdcResponse.isOkay()) {
            LOG.info(String.format("Unable to open connection to: %s, due to connection no answer", this.mHdc.getSocketAddress()));
            return false;
        }
        try {
            if (this.mDebugSelector == null) {
                this.startDebugClientMonitorThread();
            }
            ChannelHelp.write(socketChannel, ChannelHandShakeHelp.getHeadData(device.getSerialNumber()));
            ChannelHelp.write(socketChannel, ChannelHandShakeHelp.getCommandByte(HDC_TRACK_DEBUG_COMMAND));
            device.setDebugClientMonitoringSocket(socketChannel);
            socketChannel.configureBlocking(false);
            this.mDebugSelector.wakeup();
            socketChannel.register(this.mDebugSelector, 1, device);
            LOG.info("The track-jpid communication channel is successfully established.");
            return true;
        }
        catch (IOException | TimeoutException exception) {
            try {
                socketChannel.close();
            }
            catch (IOException iOException) {
                // empty catch block
            }
            LOG.info(String.format("Connection Failure when starting to monitor device client'%s' : %s", device, exception.getMessage()));
            return false;
        }
    }

    private void startDebugClientMonitorThread() throws IOException {
        this.mDebugSelector = Selector.open();
        this.isStarted = true;
        LOG.info("Start DebugClientMonitorLoopThread");
        this.mCachedThreadPool.execute(() -> {
            Thread.currentThread().setName("DebugClientMonitorLoopThread");
            this.debugClientMonitorLoop();
        });
    }

    private void debugClientMonitorLoop() {
        do {
            int count = 0;
            try {
                count = this.mDebugSelector.select();
            }
            catch (IOException exception) {
                LOG.warn(String.format(Locale.ENGLISH, "Occurs error while monitoring clients: %s", exception.getMessage()));
                Hilog.error(TAG, "The debugging function is abnormal. Restart the device and IDE.");
                return;
            }
            if (!this.isStarted) {
                LOG.warn("hdc track-jpid communication channel is not open");
                return;
            }
            HdcUtil.threadSleep(100L);
            if (count == 0) continue;
            Set<SelectionKey> selectionKeys = this.mDebugSelector.selectedKeys();
            Iterator<SelectionKey> iterator = selectionKeys.iterator();
            while (iterator.hasNext()) {
                SelectionKey key = iterator.next();
                iterator.remove();
                if (!key.isValid() || !key.isReadable()) continue;
                this.processIncomingClientData(key);
            }
        } while (this.isStarted);
    }

    private void processIncomingClientData(SelectionKey key) {
        block7: {
            Object attachment = key.attachment();
            if (!(attachment instanceof Devices)) {
                LOG.warn("attachment not device instance: " + attachment.getClass().getName());
                return;
            }
            Devices device = (Devices)attachment;
            SocketChannel socket = device.getDebugClientMonitoringSocket();
            if (socket == null) {
                key.cancel();
                LOG.warn("socket is null.");
                return;
            }
            try {
                this.processAddDebugClient(device, socket, key);
            }
            catch (NumberFormatException numberFormatException) {
                LOG.warn("Error reading jdwp list " + numberFormatException.getMessage());
            }
            catch (IOException ioe) {
                LOG.warn("Error in:" + ioe.getMessage());
                device.setDebugClientMonitoringSocket(null);
                try {
                    key.cancel();
                    socket.close();
                }
                catch (IOException iOException) {
                    // empty catch block
                }
                HdcUtil.threadSleep(2000L);
                if (!device.isOnline()) break block7;
                LOG.info(String.format(Locale.ENGLISH, "Restarting monitoring client service for %s", FormatUtil.anonymousString(device.getSerialNumber())));
                if (this.register(device)) break block7;
                LOG.info(String.format("Failed to Restarting monitoring client service for %s", FormatUtil.anonymousString(device.getSerialNumber())));
            }
        }
    }

    private void processAddDebugClient(Devices device, SocketChannel monSC, SelectionKey key) throws NumberFormatException, IOException {
        byte[] bufferSize = new byte[4];
        ChannelHelp.readServer(monSC, bufferSize);
        String result = "";
        if ("5".equals(FormatUtil.bufferSizeToString(bufferSize))) {
            result = ChannelHelp.readServer(monSC, new byte[5]);
            LOG.info(String.format(Locale.ENGLISH, "5 byte content is: %s", result));
        } else {
            String realSize = ChannelHelp.readServer(monSC, bufferSize);
            if (StringUtils.isEmpty((CharSequence)realSize)) {
                return;
            }
            LOG.info(String.format(Locale.ENGLISH, "the real size is: %s", realSize));
            result = ChannelHelp.readServer(monSC, new byte[Integer.parseInt(realSize, 16) + SEPARATOR.length()]);
        }
        HashSet<String> newPids = new HashSet<String>();
        HashMap<Integer, String> debugData = new HashMap<Integer, String>();
        String[] pids = result.split(SEPARATOR);
        boolean isJsDevice = true;
        for (int i = 1; i < pids.length; ++i) {
            String[] jsPackage = pids[i].split(" ");
            newPids.add(jsPackage[0]);
            if (jsPackage.length == 2) {
                isJsDevice = true;
                debugData.put(Integer.valueOf(jsPackage[0]), jsPackage[1]);
                continue;
            }
            isJsDevice = false;
            debugData.put(Integer.valueOf(jsPackage[0]), "jdwp");
            LOG.info(String.format("%sJDWP", jsPackage[0]));
        }
        List<DebugClient> clients = device.getAllDebugClientList();
        HashMap<String, DebugClient> existingClients = new HashMap<String, DebugClient>();
        for (DebugClient client : clients) {
            existingClients.put(client.getClientData().getPid(), client);
        }
        this.updateDeviceApps(device, newPids, isJsDevice, debugData);
        this.removeClient(device, existingClients, newPids);
        this.closeDevice(result, monSC, key, device);
        this.addDebugClient(device, newPids, existingClients, isJsDevice, debugData);
    }

    private void addDebugClient(Devices device, Set<String> newPids, Map<String, DebugClient> existingClients, boolean isJsDevice, Map<Integer, String> debugData) {
        HashSet<String> pidsToAdd = new HashSet<String>(newPids);
        pidsToAdd.removeAll(existingClients.keySet());
        for (String newPid : pidsToAdd) {
            if (isJsDevice) {
                String packageNameAndProcessName = debugData.get(Integer.valueOf(newPid));
                String[] appInfo = packageNameAndProcessName.split("/");
                String processName = appInfo[0];
                String packageName = appInfo[0];
                if (appInfo.length > 1) {
                    processName = packageNameAndProcessName.substring(packageName.length() + 1);
                }
                DebugClient client = new DebugClient(device, newPid, packageName, processName);
                ApplicationManager.getApplication().executeOnPooledThread(() -> client.setAppProvisionDebug());
                device.addDebugClient(client);
                this.mHdc.jSDebugAdd(device, newPid, packageName);
                continue;
            }
            LOG.info("not js device");
        }
    }

    private void removeClient(Devices device, Map<String, DebugClient> existingClients, Set<String> newPids) {
        for (String pid : existingClients.keySet()) {
            if (newPids.contains(pid)) continue;
            DebugClient debugClient = device.getDebugClientName(pid);
            this.mHdc.jSDebugRemove(device, pid, debugClient.getClientData().getPackageName());
            device.removeClient(debugClient);
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void updateDeviceApps(Devices device, Set<String> newPidSet, boolean isJsDevice, Map<Integer, String> debugData) {
        HashSet<String> newPids = new HashSet<String>(newPidSet);
        device.getAppLock().lock();
        LOG.info(String.format(Locale.ENGLISH, "updating device apps%d", newPids.size()));
        try {
            List<DebugClient> clients = device.getAppClientList();
            HashMap<String, DebugClient> existApps = new HashMap<String, DebugClient>();
            HashMap<String, DebugClient> existDebugApps = new HashMap<String, DebugClient>();
            for (DebugClient client : clients) {
                existApps.put(client.getClientData().getPid(), client);
                if (!client.getClientData().getAppType().equals("debug")) continue;
                existDebugApps.put(client.getClientData().getPid(), client);
            }
            this.removeAppClient(device, existDebugApps, newPids);
            ArrayList<DebugClient> changeApps = new ArrayList<DebugClient>();
            ArrayList<DebugClient> newApps = new ArrayList<DebugClient>();
            newPids.removeAll(existDebugApps.keySet());
            for (String newPid : newPids) {
                if (existApps.containsKey(newPid)) {
                    DebugClient debugClient = (DebugClient)existApps.get(newPid);
                    debugClient.getClientData().setmAppType("debug");
                    changeApps.add(debugClient);
                    continue;
                }
                if (isJsDevice) {
                    String packageNameAndProcessName = debugData.get(Integer.valueOf(newPid));
                    String[] appInfo = packageNameAndProcessName.split("/");
                    String processName = appInfo[0];
                    String packageName = appInfo[0];
                    processName = appInfo.length > 1 ? packageNameAndProcessName.substring(packageName.length() + 1) : processName;
                    DebugClient client = new DebugClient(device, newPid, packageName, processName, "debug");
                    newApps.add(client);
                    ApplicationManager.getApplication().executeOnPooledThread(() -> client.setAppProvisionDebug());
                    continue;
                }
                LOG.info("not js device");
            }
            LOG.info(String.format(Locale.ENGLISH, "change device apps%d", changeApps.size()));
            device.changeDebugApp(changeApps);
            device.addAppClient(newApps);
        }
        finally {
            device.getAppLock().unlock();
        }
    }

    private void removeAppClient(Devices device, Map<String, DebugClient> existingClients, Set<String> newPids) {
        ArrayList<String> deadPids = new ArrayList<String>();
        for (String existDebugPid : existingClients.keySet()) {
            if (newPids.contains(existDebugPid)) continue;
            deadPids.add(existDebugPid);
        }
        device.removeAppClient(deadPids);
    }

    private void closeDevice(String result, SocketChannel monitorSocket, SelectionKey key, Devices device) {
        if (result.contains(DEVICES_FAILED) || result.isEmpty()) {
            try {
                if (monitorSocket != null) {
                    device.setDebugClientMonitoringSocket(null);
                    monitorSocket.close();
                    key.cancel();
                }
            }
            catch (IOException e) {
                LOG.info(String.format("processIncomingDebugData %s", e.getMessage()));
            }
        }
    }

    public void stop() {
        this.isStarted = false;
        if (this.mDebugSelector != null) {
            try {
                this.mDebugSelector.close();
            }
            catch (IOException exception) {
                LOG.info(exception.getMessage());
            }
        }
    }
}


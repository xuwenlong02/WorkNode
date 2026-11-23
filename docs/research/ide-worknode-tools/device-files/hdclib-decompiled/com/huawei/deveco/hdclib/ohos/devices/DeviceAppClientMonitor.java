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

public class DeviceAppClientMonitor {
    private static final Logger LOG = Logger.getInstance(DeviceAppClientMonitor.class);
    private static final String TAG = "DeviceAppClientMonitor";
    private static final String DEVICES_FAILED = "Device not found or connected";
    private static final String SEPARATOR = "\n";
    private final ExecutorService mCachedThreadPool = Executors.newCachedThreadPool();
    private Selector mAppSelector;
    private volatile boolean isMonitorStarted;
    private final HarmonyDebugConnector mHdc;

    public DeviceAppClientMonitor(HarmonyDebugConnector hdc) {
        this.mHdc = hdc;
    }

    public boolean register(Devices device) {
        ChannelHelp.HdcResponse hdcResponse;
        SocketChannel appSocketChannel;
        try {
            appSocketChannel = SocketChannel.open(this.mHdc.getSocketAddress());
            appSocketChannel.socket().setTcpNoDelay(true);
            hdcResponse = ChannelHelp.getHeadResponse(appSocketChannel);
        }
        catch (IOException exception) {
            LOG.info(String.format("Unable to open appSocketChannel connection to: %s, due to: %s", this.mHdc.getSocketAddress(), exception));
            return false;
        }
        if (hdcResponse == null || !hdcResponse.isOkay()) {
            LOG.info(String.format("Unable to open appSocketChannel connection to: %s, due to connection no answer", this.mHdc.getSocketAddress()));
            try {
                appSocketChannel.close();
            }
            catch (IOException e) {
                LOG.info(String.format("close appSocketChannel failed: %s", e.getMessage()));
            }
            return false;
        }
        try {
            if (this.mAppSelector == null) {
                this.startAppClientMonitorThread();
            }
            ChannelHelp.write(appSocketChannel, ChannelHandShakeHelp.getHeadData(device.getSerialNumber()));
            ChannelHelp.write(appSocketChannel, ChannelHandShakeHelp.getCommandByte(device.getHdcTrackAppCommand()));
            device.setAppClientMonitoringSocket(appSocketChannel);
            appSocketChannel.configureBlocking(false);
            this.mAppSelector.wakeup();
            appSocketChannel.register(this.mAppSelector, 1, device);
            LOG.info("The track-jpid -p communication channel is successfully established.");
            return true;
        }
        catch (IOException | TimeoutException exception) {
            try {
                appSocketChannel.close();
            }
            catch (IOException iOException) {
                // empty catch block
            }
            LOG.info(String.format("Connection Failure when starting to monitor device client'%s' : %s", FormatUtil.anonymousString(device.getSerialNumber()), exception.getMessage()));
            return false;
        }
    }

    private void startAppClientMonitorThread() throws IOException {
        this.mAppSelector = Selector.open();
        this.isMonitorStarted = true;
        LOG.info("Start AllClientMonitorLoopThread");
        this.mCachedThreadPool.execute(() -> {
            Thread.currentThread().setName("AllClientMonitorLoopThread");
            this.appClientMonitorLoop();
        });
    }

    private void appClientMonitorLoop() {
        do {
            int count = 0;
            try {
                count = this.mAppSelector.select();
            }
            catch (IOException exception) {
                LOG.warn(String.format(Locale.ENGLISH, "Occurs error while monitoring app clients: %s", exception.getMessage()));
                Hilog.error(TAG, "The debugging function is abnormal. Restart the device and IDE.");
                return;
            }
            if (!this.isMonitorStarted) {
                return;
            }
            HdcUtil.threadSleep(100L);
            if (count == 0) continue;
            Set<SelectionKey> selectionKeys = this.mAppSelector.selectedKeys();
            Iterator<SelectionKey> keyIterator = selectionKeys.iterator();
            while (keyIterator.hasNext()) {
                SelectionKey key = keyIterator.next();
                keyIterator.remove();
                if (!key.isValid() || !key.isReadable()) continue;
                this.processIncomingClientData(key);
            }
        } while (this.isMonitorStarted);
    }

    private void processIncomingClientData(SelectionKey key) {
        block7: {
            Object attachment = key.attachment();
            if (!(attachment instanceof Devices)) {
                LOG.warn("attachment not device instance: " + attachment.getClass().getName());
                return;
            }
            Devices device = (Devices)attachment;
            SocketChannel allClientMonitoringSocket = device.getAppClientMonitoringSocket();
            if (allClientMonitoringSocket == null) {
                key.cancel();
                LOG.warn("allClientMonitoringSocket is null.");
                return;
            }
            try {
                this.processAddAppClient(device, allClientMonitoringSocket, key);
            }
            catch (NumberFormatException numberFormatException) {
                LOG.warn("Error reading app jdwp list " + numberFormatException.getMessage());
            }
            catch (IOException ioe) {
                LOG.warn("Error in:" + ioe.getMessage());
                device.setAppClientMonitoringSocket(null);
                try {
                    key.cancel();
                    allClientMonitoringSocket.close();
                }
                catch (IOException iOException) {
                    // empty catch block
                }
                HdcUtil.threadSleep(2000L);
                if (!device.isOnline()) break block7;
                LOG.info(String.format(Locale.ENGLISH, "Restarting monitoring app client service for %s", FormatUtil.anonymousString(device.getSerialNumber())));
                if (this.register(device)) break block7;
                LOG.info(String.format("Failed to Restarting monitoring app client service for %s", FormatUtil.anonymousString(device.getSerialNumber())));
            }
        }
    }

    private void processAddAppClient(Devices device, SocketChannel socketChannel, SelectionKey key) throws NumberFormatException, IOException {
        byte[] bufferSize = new byte[4];
        ChannelHelp.readServer(socketChannel, bufferSize);
        String result = "";
        if ("5".equals(FormatUtil.bufferSizeToString(bufferSize))) {
            result = ChannelHelp.readServer(socketChannel, new byte[5]);
            LOG.info(String.format(Locale.ENGLISH, "5 byte content is: %s", result));
        } else {
            String realSize = ChannelHelp.readServer(socketChannel, bufferSize);
            if (StringUtils.isEmpty((CharSequence)realSize)) {
                return;
            }
            LOG.info(String.format(Locale.ENGLISH, "read the real size is: %s", realSize));
            result = ChannelHelp.readServer(socketChannel, new byte[Integer.parseInt(realSize, 16) + SEPARATOR.length()]);
        }
        HashSet<String> newPids = new HashSet<String>();
        HashMap<Integer, AppProperties> appData = new HashMap<Integer, AppProperties>();
        String[] pids = result.split(SEPARATOR);
        boolean isJsDevice = true;
        for (int i = 1; i < pids.length; ++i) {
            String[] jsPackage = pids[i].split(" ");
            newPids.add(jsPackage[0]);
            if (jsPackage.length == 2) {
                isJsDevice = true;
                appData.put(Integer.valueOf(jsPackage[0]), new AppProperties(jsPackage[1], null));
                continue;
            }
            if (jsPackage.length == 3) {
                isJsDevice = true;
                appData.put(Integer.valueOf(jsPackage[0]), new AppProperties(jsPackage[1], jsPackage[2]));
                continue;
            }
            isJsDevice = false;
            appData.put(Integer.valueOf(jsPackage[0]), new AppProperties("jdwp", null));
            LOG.info(String.format("%sJDWP", jsPackage[0]));
        }
        this.closeDevice(result, socketChannel, key, device);
        if (newPids.isEmpty()) {
            return;
        }
        this.updateDeviceApps(device, newPids, isJsDevice, appData);
        device.getCountDownLatch().countDown();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void updateDeviceApps(Devices device, Set<String> newPids, boolean isJsDevice, Map<Integer, AppProperties> appData) {
        device.getAppLock().lock();
        try {
            List<DebugClient> clients = device.getAppClientList();
            HashMap<String, DebugClient> existingClients = new HashMap<String, DebugClient>();
            for (DebugClient client : clients) {
                existingClients.put(client.getClientData().getPid(), client);
            }
            this.removeClient(device, existingClients, newPids);
            this.addAppClient(device, newPids, existingClients, isJsDevice, appData);
        }
        finally {
            device.getAppLock().unlock();
        }
    }

    private void addAppClient(Devices device, Set<String> newPids, Map<String, DebugClient> existingAppClients, boolean isJsDevice, Map<Integer, AppProperties> appData) {
        HashSet<String> pidsToAdd = new HashSet<String>(newPids);
        pidsToAdd.removeAll(existingAppClients.keySet());
        ArrayList<DebugClient> newClients = new ArrayList<DebugClient>();
        for (String newPid : pidsToAdd) {
            if (isJsDevice) {
                AppProperties properties = appData.get(Integer.valueOf(newPid));
                String[] appInfo = properties.processInfo.split("/");
                String processName = appInfo[0];
                String packageName = appInfo[0];
                if (appInfo.length > 1) {
                    processName = properties.processInfo.substring(packageName.length() + 1);
                }
                DebugClient client = new DebugClient(device, newPid, packageName, processName, properties.appType);
                ApplicationManager.getApplication().executeOnPooledThread(() -> {
                    client.setAppProvisionDebug();
                    this.mHdc.jSDebugAdd(device, newPid, packageName);
                });
                if (device.getHdcTrackAppCommand().equals("track-jpid -a") && client.getClientData().getAppType().equals("debug")) {
                    device.addDebugClient(client);
                    this.mHdc.jSDebugAdd(device, newPid, packageName);
                }
                newClients.add(client);
                continue;
            }
            LOG.info("not js device");
        }
        device.addAppClient(newClients);
    }

    private void removeClient(Devices device, Map<String, DebugClient> existingClients, Set<String> newPids) {
        ArrayList<String> deadPids = new ArrayList<String>();
        for (String pid : existingClients.keySet()) {
            if (newPids.contains(pid)) continue;
            deadPids.add(pid);
            if (!device.getHdcTrackAppCommand().equals("track-jpid -a") || !existingClients.get(pid).getClientData().getAppType().equals("debug")) continue;
            this.mHdc.jSDebugRemove(device, pid, existingClients.get(pid).getClientData().getPackageName());
            device.removeClient(existingClients.get(pid));
        }
        device.removeAppClient(deadPids);
    }

    private void closeDevice(String result, SocketChannel monitorSocket, SelectionKey key, Devices device) {
        if (result.contains(DEVICES_FAILED) || result.isEmpty()) {
            try {
                if (monitorSocket != null) {
                    device.setAppClientMonitoringSocket(null);
                    monitorSocket.close();
                    key.cancel();
                }
            }
            catch (IOException e) {
                LOG.info(String.format("processIncomingAppData %s", e.getMessage()));
            }
        }
    }

    public void stop() {
        this.isMonitorStarted = false;
        if (this.mAppSelector != null) {
            try {
                this.mAppSelector.close();
            }
            catch (IOException exception) {
                LOG.info(exception.getMessage());
            }
        }
        if (this.mCachedThreadPool != null) {
            this.mCachedThreadPool.shutdownNow();
        }
    }

    private static class AppProperties {
        String processInfo;
        String appType;

        AppProperties(String processInfo, String appType) {
            this.processInfo = processInfo;
            this.appType = appType;
        }
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.common.util.concurrent.ThreadFactoryBuilder
 *  com.intellij.openapi.diagnostic.Logger
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hdclib.ohos.devices;

import com.google.common.util.concurrent.ThreadFactoryBuilder;
import com.huawei.deveco.hdclib.ohos.devices.DeviceAppClientMonitor;
import com.huawei.deveco.hdclib.ohos.devices.DeviceClientMonitor;
import com.huawei.deveco.hdclib.ohos.devices.DevicePreferences;
import com.huawei.deveco.hdclib.ohos.devices.DeviceState;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector;
import com.huawei.deveco.hdclib.ohos.hdc.Hilog;
import com.huawei.deveco.hdclib.ohos.utils.ChannelHandShakeHelp;
import com.huawei.deveco.hdclib.ohos.utils.ChannelHelp;
import com.huawei.deveco.hdclib.ohos.utils.FormatUtil;
import com.huawei.deveco.hdclib.ohos.utils.HdcUtil;
import com.intellij.openapi.diagnostic.Logger;
import java.io.IOException;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.nio.channels.SocketChannel;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import javax.net.ServerSocketFactory;
import org.apache.commons.lang3.StringUtils;

public final class DeviceMonitor {
    public static final String PORT_HAS_BEEN_USED = "port.has.been.used";
    private static final Logger LOG = Logger.getInstance(DeviceMonitor.class);
    private static final String TAG = "DeviceMonitor";
    private static final String DEFAULT_HOST = "127.0.0.1";
    private static final String TCP = "tcp:";
    private static final String JDWP = "jdwp:";
    private static final String SEPARATOR = "\n";
    private static final String HDC_LONG_COMMAND = "alive";
    private static final String HDC_DEVICES_COMMAND = "list targets -v";
    private static final String FPORT_SUCCESS = "Forwardport result:OK";
    private static final String FPORT_REMOVE_FAILED = "Remove forward ruler failed";
    private static final int DEFAULT_RESTART = 29;
    private static final String READY_STATE = "Ready";
    private static final int START_HDC_SERVER_SLEEP_TIME = 3000;
    private static final String SOFTWARE_VERSION = "4.1.0.33";
    private static final String SDK_VERSION = "4.1.0.36";
    private static final String SOFTWARE_VERSION_A = "5.0.0.35";
    private static final String SDK_VERSION_A = "5.0.0.35";
    private static final String NULL_STR = "null";
    private static final int DEFAULT_TIME_OUT = 5000;
    private static final String ERROR_CODE_00403002 = "00403002";
    private static final int RETRY_SOCKET_COUNT = 3;
    private final ArrayList<Devices> mDevices = new ArrayList();
    private final ArrayList<Integer> mDebuggerPorts = new ArrayList();
    private HarmonyDebugConnector mHdc;
    private int mRestart;
    private boolean isStarted;
    private boolean isDebugMode;
    private boolean shouldExit;
    private boolean isNeedSetSocket;
    private boolean isDeviceListInitialDone;
    private int connectionAttempt = 0;
    private ExecutorService mCachedThreadPool = Executors.newCachedThreadPool();
    private DeviceClientMonitor deviceClientMonitor;
    private DeviceAppClientMonitor deviceAppClientMonitor;
    private Pattern pattern = Pattern.compile("\\d+\\.\\d+\\.\\d+\\.\\d+");
    private final ExecutorService readTimeoutCheck = new ThreadPoolExecutor(1, 64, 3000L, TimeUnit.MILLISECONDS, new LinkedBlockingQueue<Runnable>(100), new ThreadFactoryBuilder().setNameFormat("deviceMonitorTimeoutCheck-%d").setDaemon(true).setUncaughtExceptionHandler((t, e) -> LOG.warn(String.format(Locale.ROOT, "%s crashed: ", t.getName()), e)).build(), new ThreadPoolExecutor.DiscardOldestPolicy());
    private boolean isFirstCheckPortUsed = true;

    public DeviceMonitor(HarmonyDebugConnector hdc, boolean isDebug) {
        if (hdc == null) {
            LOG.info("hdc is null");
        }
        this.isStarted = false;
        this.shouldExit = false;
        this.isDeviceListInitialDone = false;
        this.isDebugMode = isDebug;
        this.mHdc = hdc;
        this.mDebuggerPorts.add(DevicePreferences.getDebugPort());
    }

    public void start() {
        this.isStarted = true;
        this.mCachedThreadPool.execute(() -> {
            Thread.currentThread().setName("DeviceMonitorLoopThread");
            HdcUtil.threadSleep(3000L);
            LOG.info(String.format("Start Monitor Devices: %s", this.isStarted && !this.shouldExit));
            this.deviceMonitorLoop();
        });
        this.deviceClientMonitor = new DeviceClientMonitor(this.mHdc);
        this.deviceAppClientMonitor = new DeviceAppClientMonitor(this.mHdc);
    }

    public void stop() {
        this.isStarted = false;
        this.deviceClientMonitor.stop();
        if (this.deviceAppClientMonitor != null) {
            this.deviceAppClientMonitor.stop();
        }
        this.shouldExit = true;
        this.isDeviceListInitialDone = false;
        this.mDevices.clear();
    }

    public HarmonyDebugConnector getHdc() {
        return this.mHdc;
    }

    public boolean isDeviceMonitorStart() {
        return this.isStarted;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public Devices[] getDevices() {
        ArrayList<Devices> arrayList = this.mDevices;
        synchronized (arrayList) {
            return this.mDevices.toArray(new Devices[0]);
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public boolean hasInitialDeviceList() {
        ArrayList<Devices> arrayList = this.mDevices;
        synchronized (arrayList) {
            return this.isDeviceListInitialDone;
        }
    }

    private void deviceMonitorLoop() {
        SocketChannel socketChannel = null;
        try {
            socketChannel = this.setHdcConnectVerify();
            while (this.isStarted && !this.shouldExit) {
                try {
                    HdcUtil.threadSleep(500L);
                    socketChannel = socketChannel == null ? this.establishHdcConnection() : socketChannel;
                    String result = this.getIncomingDeviceData(socketChannel);
                    this.updateDeviceList(result);
                    this.isDeviceListInitialDone = true;
                }
                catch (IOException e) {
                    this.closeSocketAndReader(socketChannel);
                    socketChannel = null;
                    LOG.warn(e.getMessage());
                }
            }
        }
        finally {
            this.isStarted = false;
            this.closeSocketAndReader(socketChannel);
        }
    }

    private void tryRestartHdc() {
        this.mDevices.clear();
        this.deviceClientMonitor.stop();
        this.deviceAppClientMonitor.stop();
        if (!this.isStarted) {
            LOG.info("The deviceMonitor is stopped");
            return;
        }
        HarmonyDebugConnector.startHdcServer();
        this.deviceClientMonitor = new DeviceClientMonitor(this.mHdc);
        this.deviceAppClientMonitor = new DeviceAppClientMonitor(this.mHdc);
        ++this.mRestart;
        if (this.mRestart > 29) {
            this.isStarted = false;
            LOG.warn(String.format(Locale.ENGLISH, "hdc server restart %d times failed, please check it", this.mRestart));
            this.mRestart = 0;
            return;
        }
        HdcUtil.threadSleep(3000L);
    }

    private void closeSocketAndReader(SocketChannel socketChannel) {
        if (socketChannel != null) {
            try {
                socketChannel.close();
            }
            catch (IOException error) {
                LOG.warn("DeviceMonitor mHdcConnection socket close failed.");
            }
        }
    }

    private SocketChannel establishHdcConnection() throws IOException {
        SocketChannel newConnection;
        ++this.connectionAttempt;
        if (this.connectionAttempt > 3) {
            List<Devices> devicesList = this.mDevices.stream().toList();
            this.tryRestartHdc();
            HarmonyDebugConnector.tryReconnectTcp(devicesList);
        }
        if ((newConnection = this.setHdcConnectVerify()) != null) {
            this.connectionAttempt = 0;
            this.mRestart = 0;
            return newConnection;
        }
        throw new IOException("retry connect socket fail, attempt count: " + this.connectionAttempt);
    }

    private SocketChannel setHdcConnectVerify() {
        SocketChannel socketChannel = this.setHdcSocketChannel(this.mHdc);
        if (socketChannel == null) {
            return null;
        }
        ChannelHelp.HdcResponse ohos = null;
        ohos = ChannelHelp.getHeadResponse(socketChannel);
        if (ohos != null && ohos.isOkay()) {
            this.sendHeadRequest("", socketChannel);
        }
        return socketChannel;
    }

    private SocketChannel setHdcSocketChannel(HarmonyDebugConnector hdc) {
        try {
            SocketChannel socketChannel = SocketChannel.open(hdc.getSocketAddress());
            socketChannel.socket().setTcpNoDelay(true);
            return socketChannel;
        }
        catch (IOException error) {
            if (this.isPortUsed(hdc.getSocketAddress().getPort())) {
                if (this.isFirstCheckPortUsed) {
                    Hilog.error(TAG, PORT_HAS_BEEN_USED);
                }
                LOG.warn("check port has been used.");
                this.isFirstCheckPortUsed = false;
                return null;
            }
            LOG.info(String.format("DeviceMonitor setHdcSocketChannel openHdcConnection failed %s", error.getMessage()));
            LOG.info(String.format("Check whether the HDC server is successfully started: %b", hdc.isHdcServerRun()));
            return null;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private boolean isPortUsed(int port) {
        ServerSocket serverSocket = null;
        try {
            serverSocket = ServerSocketFactory.getDefault().createServerSocket(port, 1, InetAddress.getByName("localhost"));
            boolean bl = false;
            return bl;
        }
        catch (IOException exception) {
            boolean bl = true;
            return bl;
        }
        finally {
            if (serverSocket != null) {
                try {
                    serverSocket.close();
                }
                catch (IOException e) {
                    LOG.warn("close server socket failed.");
                }
            }
        }
    }

    private String getIncomingDeviceData(SocketChannel mHdcConnection) throws IOException {
        long start = System.currentTimeMillis();
        Future<?> future = null;
        try {
            future = this.startTimeoutCheck(mHdcConnection, start);
            this.sendDeviceListMonitoringRequest(mHdcConnection);
            byte[] bufferSize = new byte[4];
            ChannelHelp.readServer(mHdcConnection, bufferSize);
            String string = ChannelHelp.readServer(mHdcConnection, new byte[Integer.parseInt(FormatUtil.bufferSizeToString(bufferSize))]);
            return string;
        }
        catch (IOException | NumberFormatException error) {
            throw new IOException("DeviceMonitor getIncomingDeviceData failed: " + error.getMessage());
        }
        finally {
            if (future != null) {
                future.cancel(true);
            }
        }
    }

    private Future<?> startTimeoutCheck(SocketChannel mHdcConnection, long start) {
        return this.readTimeoutCheck.submit(() -> {
            while (System.currentTimeMillis() - start <= 5000L) {
                if (Thread.currentThread().isInterrupted()) {
                    return;
                }
                try {
                    Thread.sleep(100L);
                }
                catch (InterruptedException e) {
                    return;
                }
            }
            try {
                mHdcConnection.close();
                LOG.info("get device list timeout.");
            }
            catch (IOException e) {
                LOG.info("close socket fail.");
            }
        });
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void updateDeviceList(String result) {
        if (result == null || result.isEmpty() || result.contains("Empty")) {
            return;
        }
        ArrayList<Devices> list = new ArrayList<Devices>();
        String[] allDeviceInfo = result.split(SEPARATOR);
        for (int deviceNo = 0; deviceNo < allDeviceInfo.length; ++deviceNo) {
            String[] arry = allDeviceInfo[deviceNo].split("\\s+");
            if (arry.length > 2 && READY_STATE.equals(arry[2])) continue;
            DeviceState deviceState = new DeviceState(arry[0]);
            if (arry.length == 3) {
                deviceState.setConnection(arry[1]);
                deviceState.setStatus(arry[2]);
            }
            if (arry.length == 4) {
                deviceState.setConnection(arry[1]);
                deviceState.setStatus(arry[2]);
                deviceState.setAddress(arry[3]);
            }
            Devices devices = new Devices(arry[0], deviceState);
            devices.setClient(this.mHdc);
            list.add(devices);
        }
        ArrayList<Devices> arrayList = this.mDevices;
        synchronized (arrayList) {
            this.updateDeviceList(list);
        }
    }

    private void updateDeviceList(ArrayList<Devices> list) {
        for (Devices device : this.mDevices) {
            boolean isFoundMatch = this.isFoundMatch(list, device);
            if (isFoundMatch) continue;
            this.mHdc.deviceDisconnected(device);
        }
        for (Devices newDevice : list) {
            LOG.info("add device and setProperties");
            this.setProperties(newDevice);
            this.mDevices.add(newDevice);
            this.mHdc.deviceConnected(newDevice);
            if (!this.isDebugMode || !newDevice.isOnline() || newDevice.getState().getAddress().isEmpty()) continue;
            this.setHilogLevel(newDevice);
            LOG.info("Registering ClientMonitor for a Device");
            this.deviceAppClientMonitorRegister(newDevice);
        }
    }

    private void setProperties(Devices device) {
        try {
            device.setFullApiVersion();
            device.setIsHarmonyDevice();
            device.setDeviceType();
            device.setSoftwareVersion();
            device.setDeviceName();
        }
        catch (TimeoutException exception) {
            LOG.info("Obtaining device attributes timed out.");
        }
    }

    private boolean isFoundMatch(ArrayList<Devices> list, Devices device) {
        boolean isMatch = false;
        Iterator<Devices> iterator = list.iterator();
        while (iterator.hasNext()) {
            Devices newDevice = iterator.next();
            if (!newDevice.getSerialNumber().equals(device.getSerialNumber())) continue;
            isMatch = true;
            this.updateDeviceStatus(device, newDevice);
            iterator.remove();
            break;
        }
        return isMatch;
    }

    private void updateDeviceStatus(Devices device, Devices newDevice) {
        boolean isChanged;
        if (device == null || newDevice == null) {
            return;
        }
        boolean bl = isChanged = !device.getState().getAddress().equals(newDevice.getState().getAddress()) || !device.getState().getStatus().equals(newDevice.getState().getStatus()) || !device.getState().getConnection().equals(newDevice.getState().getConnection());
        if (!isChanged) {
            if (device.isOnline() && device.getName().contains(NULL_STR)) {
                this.setProperties(device);
            }
            if (device.isOnline() && device.isNeedRegisterAppMonitor()) {
                this.deviceAppClientMonitorRegister(device);
            }
            return;
        }
        device.setState(newDevice.getState());
        this.setProperties(device);
        this.closeDebugClientMonitorSocket(device);
        this.mHdc.deviceChanged(device);
        if (this.isDebugMode && device.isOnline() && !newDevice.getState().getAddress().isEmpty()) {
            this.setHilogLevel(device);
            this.deviceAppClientMonitorRegister(device);
        }
    }

    private void setHilogLevel(Devices device) {
        device.setHilogLevel(5000);
    }

    private void deviceAppClientMonitorRegister(Devices newDevice) {
        if (newDevice == null) {
            return;
        }
        String softwareVersion = newDevice.getSoftwareVersion();
        if (StringUtils.isEmpty((CharSequence)softwareVersion) || softwareVersion.equals("UNKNOWN")) {
            LOG.warn("get software version fail");
            return;
        }
        Matcher matcher = this.pattern.matcher(softwareVersion);
        if (!matcher.find()) {
            newDevice.setNeedRegisterAppMonitor(false);
            LOG.warn("match software version fail: " + softwareVersion);
            FormatUtil.formatNotifyError(TAG, ERROR_CODE_00403002, "The ROM or SDK version is incorrect!");
            return;
        }
        String softVersion = matcher.group();
        String sdkVersion = HarmonyDebugConnector.getSdkVersion();
        try {
            if (sdkVersion != null && softVersion != null && HdcUtil.compareVersion("5.0.0.35", sdkVersion) <= 0 && HdcUtil.compareVersion("5.0.0.35", softVersion) <= 0) {
                newDevice.setHdcTrackAppCommand("track-jpid -a");
                this.deviceAppClientMonitor.register(newDevice);
                LOG.info(String.format("Registered a DeviceAppClientMonitor for a Device %s, software version: %s, sdk version: %s", FormatUtil.anonymousString(newDevice.getSerialNumber()), softVersion, sdkVersion));
                return;
            }
        }
        catch (HdcUtil.VersionException | NumberFormatException exception) {
            newDevice.setNeedRegisterAppMonitor(false);
            LOG.info(String.format("compareVersion fail, softwareVersion: %s, sdkVersion: %s", softwareVersion, sdkVersion));
            FormatUtil.formatNotifyError(TAG, ERROR_CODE_00403002, "The ROM or SDK version is incorrect!");
            return;
        }
        newDevice.setHdcTrackAppCommand("track-jpid -p");
        this.deviceClientMonitor.register(newDevice);
        this.deviceAppClientMonitor.register(newDevice);
        LOG.info(String.format("Registered DeviceClientMonitor and DeviceAppClientMonitor for a Device %s, software version: %s, sdk version: %s", FormatUtil.anonymousString(newDevice.getSerialNumber()), softVersion, sdkVersion));
    }

    private void closeDebugClientMonitorSocket(Devices device) {
        SocketChannel appClientSocket;
        if (device.isOnline()) {
            return;
        }
        SocketChannel socket = device.getDebugClientMonitoringSocket();
        if (socket != null) {
            try {
                device.setDebugClientMonitoringSocket(null);
                socket.close();
            }
            catch (IOException exception) {
                LOG.info(String.format("DebugClientMonitoringSocket Close Exception: %s", exception.getMessage()));
            }
        }
        if ((appClientSocket = device.getAppClientMonitoringSocket()) != null) {
            try {
                device.setAppClientMonitoringSocket(null);
                appClientSocket.close();
            }
            catch (IOException exception) {
                LOG.info(String.format("DeviceAppClientMonitor Close Exception: %s", exception.getMessage()));
            }
        }
    }

    private void sendHeadRequest(String connectKey, SocketChannel socketChannel) {
        try {
            ChannelHelp.write(socketChannel, ChannelHandShakeHelp.getHeadData(connectKey));
            ChannelHelp.write(socketChannel, ChannelHandShakeHelp.getCommandByte(HDC_LONG_COMMAND));
        }
        catch (IOException | TimeoutException error) {
            LOG.info(String.format("DeviceMonitor sendHeadRequest %s", error.getMessage()));
        }
    }

    private void sendDeviceListMonitoringRequest(SocketChannel socketChannel) throws IOException {
        try {
            ChannelHelp.write(socketChannel, ChannelHandShakeHelp.getCommandByte(HDC_DEVICES_COMMAND));
        }
        catch (IOException | TimeoutException error) {
            throw new IOException(String.format("DeviceMonitor sendDeviceListMonitoringRequest %s", error.getMessage()));
        }
    }
}


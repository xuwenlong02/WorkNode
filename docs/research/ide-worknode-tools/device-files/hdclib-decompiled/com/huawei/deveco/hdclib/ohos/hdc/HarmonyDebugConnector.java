/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl
 *  com.intellij.ide.BrowserUtil
 *  com.intellij.notification.Notification
 *  com.intellij.notification.NotificationType
 *  com.intellij.notification.Notifications$Bus
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.actionSystem.AnAction
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.util.io.FileUtil
 *  org.apache.commons.lang3.Strings
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.hdclib.ohos.hdc;

import com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl;
import com.huawei.deveco.hdclib.ohos.client.LocalClient;
import com.huawei.deveco.hdclib.ohos.devices.DeviceMonitor;
import com.huawei.deveco.hdclib.ohos.devices.DeviceState;
import com.huawei.deveco.hdclib.ohos.devices.Devices;
import com.huawei.deveco.hdclib.ohos.hdc.HdcCommand;
import com.huawei.deveco.hdclib.ohos.utils.HdcLibMessageBundle;
import com.intellij.ide.BrowserUtil;
import com.intellij.notification.Notification;
import com.intellij.notification.NotificationType;
import com.intellij.notification.Notifications;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.actionSystem.AnAction;
import com.intellij.openapi.actionSystem.AnActionEvent;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.util.io.FileUtil;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.UnknownHostException;
import java.security.InvalidParameterException;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;
import org.apache.commons.lang3.Strings;
import org.jetbrains.annotations.NotNull;

public class HarmonyDebugConnector {
    public static final String TAG = HdcLibMessageBundle.message("HARMONY_DEBUG_CONNECTOR", new Object[0]);
    private static final Logger LOG = Logger.getInstance(HarmonyDebugConnector.class);
    private static final Object MEM_LOCK = new Object();
    private static final String DEFAULT_HDC_HOST = "127.0.0.1";
    private static final String OHOS_HDC_SERVER_PORT = "OHOS_HDC_SERVER_PORT";
    private static final String HDC_SERVER_VERSION_ERROR = HdcLibMessageBundle.message("HDC_SERVER_VERSION_ERROR", new Object[0]);
    private static final int DEFAULT_HDC_PORT = 8710;
    private static final Pattern PATTERN = Pattern.compile("^[^|;&$<>`!]+$");
    private static final int MAX_PORT = 65535;
    private static final int ERROR_PORT = -1;
    private static String memHdcLocation;
    private static InetAddress memHostAddr;
    private static InetSocketAddress memSocketAddr;
    private static boolean isMemInitialized;
    private static boolean isHdcServerStarted;
    private static boolean isDeviceMonitorRun;
    private static boolean isDebug;
    private static HarmonyDebugConnector memThis;
    private static HdcCommand memHdcCommand;
    private static LocalClient localClient;
    private static ArrayList<IDeviceChangeListener> memDeviceListeners;
    private static ArrayList<IConnectorChangeListener> memHdcListeners;
    private static ArrayList<IJSChangeListener> memJsDebugClientListeners;
    private static boolean hasErrorPort;
    private static boolean isRegister;
    private static String mSdkVersion;
    private static final String USER_HOME = "user.home";
    private DeviceMonitor mDeviceMonitor;
    private final ThreadPoolExecutor appListenerExecutor = new ThreadPoolExecutor(1, 1, 0L, TimeUnit.MILLISECONDS, new LinkedBlockingQueue<Runnable>());

    private HarmonyDebugConnector(String binLocation) throws InvalidParameterException {
        LOG.info(String.format("init HDC lib with %s", FileUtil.toSystemDependentName((String)binLocation).replace(System.getProperty(USER_HOME), "$USER_HOME")));
        if (binLocation == null || binLocation.isEmpty()) {
            throw new InvalidParameterException("HarmonyDebugConnect value error");
        }
        memHdcLocation = binLocation;
        memHdcCommand = new HdcCommand(memHdcLocation);
        localClient = new LocalClient(this);
        if (!isRegister) {
            Disposer.register((Disposable)ApplicationManager.getApplication(), () -> memHdcListeners.clear());
            isRegister = true;
        }
    }

    public void initIfNeeded(boolean isDebugSupport, List<Devices> reconnectIpDevices) {
        if (isMemInitialized) {
            LOG.info("already init");
            return;
        }
        this.init(isDebugSupport, reconnectIpDevices);
    }

    public boolean isHdcServerRun() {
        return isHdcServerStarted;
    }

    private static boolean isHdcBin() {
        if (memHdcCommand != null) {
            return memHdcCommand.isCorrectVersion(memHdcLocation);
        }
        return false;
    }

    private void init(boolean isDebugSupport, List<Devices> reConnectIpDevices) {
        if (!HarmonyDebugConnector.initHdcSocketAddr()) {
            return;
        }
        isMemInitialized = true;
        isDebug = isDebugSupport;
        if (memThis != null) {
            if (memHdcCommand.killOldServerIfNeeded()) {
                Notification notification = new Notification(TAG, TAG, HDC_SERVER_VERSION_ERROR, NotificationType.INFORMATION);
                notification.addAction(new AnAction(this, HdcLibMessageBundle.message("FAQ", new Object[0])){

                    public void actionPerformed(@NotNull AnActionEvent anActionEvent) {
                        if (anActionEvent == null) {
                            1.$$$reportNull$$$0(0);
                        }
                        BrowserUtil.browse((String)HelpUrlPathServiceImpl.getInstance().getDevelopUrl("ide.debug.device"));
                    }

                    private static /* synthetic */ void $$$reportNull$$$0(int n) {
                        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "anActionEvent", "com/huawei/deveco/hdclib/ohos/hdc/HarmonyDebugConnector$1", "actionPerformed"));
                    }
                });
                Notifications.Bus.notify((Notification)notification);
            }
            HarmonyDebugConnector.startHdcServer();
            HarmonyDebugConnector.tryReconnectTcp(reConnectIpDevices);
        }
        if (this.waitForHdcService()) {
            this.startDevicesMonitor();
        }
    }

    public static void tryReconnectTcp(List<Devices> devicesList) {
        if (devicesList == null || localClient == null) {
            return;
        }
        devicesList.forEach(it -> {
            if (it == null) {
                return;
            }
            DeviceState state = it.getState();
            if (state == null) {
                return;
            }
            if (Strings.CI.equals(state.getConnection(), "TCP") && !Strings.CI.startsWith((CharSequence)state.getSerialNumber(), (CharSequence)DEFAULT_HDC_HOST) && it.isOnline()) {
                localClient.setRemoteConnect(it.getSerialNumber());
            }
        });
    }

    private boolean waitForHdcService() {
        int timeOut = 5;
        while (!isHdcServerStarted) {
            try {
                HarmonyDebugConnector.stopHdcServer();
                Thread.sleep(1000L);
                HarmonyDebugConnector.startHdcServer();
                if (--timeOut >= 0) continue;
                LOG.info("wait for hdc server start time out");
            }
            catch (InterruptedException error) {
                LOG.info(String.format("wait for hdc server start %s", error.getMessage()));
            }
            break;
        }
        return isHdcServerStarted;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void deviceConnected(Devices device) {
        IDeviceChangeListener[] listeners = null;
        IDeviceChangeListener[] iDeviceChangeListenerArray = MEM_LOCK;
        synchronized (MEM_LOCK) {
            listeners = memDeviceListeners.toArray(new IDeviceChangeListener[memDeviceListeners.size()]);
            // ** MonitorExit[var3_3] (shouldn't be in output)
            for (IDeviceChangeListener listener : listeners) {
                listener.deviceConnected(device);
            }
            return;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void deviceDisconnected(Devices device) {
        IDeviceChangeListener[] listenersCopy = null;
        IDeviceChangeListener[] iDeviceChangeListenerArray = MEM_LOCK;
        synchronized (MEM_LOCK) {
            listenersCopy = memDeviceListeners.toArray(new IDeviceChangeListener[memDeviceListeners.size()]);
            // ** MonitorExit[var3_3] (shouldn't be in output)
            for (IDeviceChangeListener listener : listenersCopy) {
                listener.deviceDisconnected(device);
            }
            return;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void deviceChanged(Devices device) {
        IDeviceChangeListener[] listenersCopy = null;
        IDeviceChangeListener[] iDeviceChangeListenerArray = MEM_LOCK;
        synchronized (MEM_LOCK) {
            listenersCopy = memDeviceListeners.toArray(new IDeviceChangeListener[memDeviceListeners.size()]);
            // ** MonitorExit[var3_3] (shouldn't be in output)
            for (IDeviceChangeListener listener : listenersCopy) {
                listener.deviceChanged(device);
            }
            return;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static void addJsDebugClientChangeListener(IJSChangeListener listener) {
        Object object = MEM_LOCK;
        synchronized (object) {
            if (!memJsDebugClientListeners.contains(listener)) {
                memJsDebugClientListeners.add(listener);
            }
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static void removeJsDebugClientChangeListener(IJSChangeListener listener) {
        Object object = MEM_LOCK;
        synchronized (object) {
            if (memJsDebugClientListeners.contains(listener)) {
                memJsDebugClientListeners.remove(listener);
            }
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void jSDebugAdd(Devices device, String pid, String name) {
        IJSChangeListener[] listeners;
        Object object = MEM_LOCK;
        synchronized (object) {
            listeners = memJsDebugClientListeners.toArray(new IJSChangeListener[memJsDebugClientListeners.size()]);
        }
        CountDownLatch countDownLatch = new CountDownLatch(listeners.length);
        for (IJSChangeListener listener : listeners) {
            this.appListenerExecutor.execute(() -> {
                try {
                    listener.jsDebugAdd(device, pid, name);
                }
                finally {
                    countDownLatch.countDown();
                }
            });
        }
        try {
            countDownLatch.await();
        }
        catch (InterruptedException e) {
            LOG.warn("jSDebugAdd interrupted");
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void jSDebugRemove(Devices device, String pid, String name) {
        IJSChangeListener[] listenersCopy;
        Object object = MEM_LOCK;
        synchronized (object) {
            listenersCopy = memJsDebugClientListeners.toArray(new IJSChangeListener[memJsDebugClientListeners.size()]);
        }
        CountDownLatch countDownLatch = new CountDownLatch(listenersCopy.length);
        for (IJSChangeListener listener : listenersCopy) {
            this.appListenerExecutor.execute(() -> {
                try {
                    listener.jsDebugRemove(device, pid, name);
                }
                finally {
                    countDownLatch.countDown();
                }
            });
        }
        try {
            countDownLatch.await();
        }
        catch (InterruptedException e) {
            LOG.warn("jSDebugRemove interrupted");
        }
    }

    public ArrayList<IJSChangeListener> getJsDebugClientListener() {
        return memJsDebugClientListeners;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static void addDeviceChangeListener(IDeviceChangeListener listener) {
        Object object = MEM_LOCK;
        synchronized (object) {
            if (!memDeviceListeners.contains(listener)) {
                memDeviceListeners.add(listener);
            }
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static void removeDeviceChangeListener(IDeviceChangeListener listener) {
        Object object = MEM_LOCK;
        synchronized (object) {
            if (memDeviceListeners.contains(listener)) {
                memDeviceListeners.remove(listener);
            }
        }
    }

    public ArrayList<IDeviceChangeListener> getDeviceChangeListener() {
        return memDeviceListeners;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static void addConnectorChangeListener(IConnectorChangeListener listener) {
        Object object = MEM_LOCK;
        synchronized (object) {
            if (!memHdcListeners.contains(listener)) {
                memHdcListeners.add(listener);
            }
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static void removeConnectorChangeListener(IConnectorChangeListener listener) {
        Object object = MEM_LOCK;
        synchronized (object) {
            if (memHdcListeners.contains(listener)) {
                memHdcListeners.remove(listener);
            }
        }
    }

    public ArrayList<IConnectorChangeListener> getConnetorListener() {
        return memHdcListeners;
    }

    public static synchronized HarmonyDebugConnector createConnectWithDefault(boolean isForceStart) {
        String sdkPath = System.getProperties().getProperty("huawei.sdk.location");
        return HarmonyDebugConnector.createConnect(sdkPath, isForceStart);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static synchronized HarmonyDebugConnector createConnect(String binLocation, boolean isForceStart) {
        if (!HarmonyDebugConnector.initHdcSocketAddr()) {
            return null;
        }
        Object object = MEM_LOCK;
        synchronized (object) {
            LOG.info("start HarmonyDebugConnector createConnect");
            if (binLocation == null) {
                return memThis;
            }
            if (memThis != null && memHdcLocation != null && memHdcLocation.equals(binLocation) && !isForceStart) {
                return memThis;
            }
            try {
                memThis = new HarmonyDebugConnector(binLocation);
                if (HarmonyDebugConnector.isHdcBin()) {
                    LOG.info("Hdc Version right");
                } else {
                    memThis = null;
                    LOG.info("Not Hdc Bin or Hdc version older");
                }
            }
            catch (InvalidParameterException error) {
                LOG.info(String.format("invalid parameter %s", error.getMessage()));
                memThis = null;
            }
            if (memThis != null) {
                for (IConnectorChangeListener listener : memHdcListeners) {
                    listener.connectorChanged(memThis);
                    listener.connectorCreated(memThis);
                }
            }
            return memThis;
        }
    }

    public static synchronized HarmonyDebugConnector createConnect(String binLocation, boolean isForceStart, String sdkVersion) {
        mSdkVersion = sdkVersion;
        return HarmonyDebugConnector.createConnect(binLocation, isForceStart);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static void destroyConnect() {
        if (memThis == null || memHdcCommand == null) {
            return;
        }
        Object object = MEM_LOCK;
        synchronized (object) {
            HarmonyDebugConnector.stopDevicesMonitor();
            HarmonyDebugConnector.stopHdcServer();
            isMemInitialized = false;
            isHdcServerStarted = false;
            memDeviceListeners.clear();
            memJsDebugClientListeners.clear();
            if (memThis != null) {
                for (IConnectorChangeListener listener : memHdcListeners) {
                    listener.connectorChanged(memThis);
                    listener.connectorDestroyed();
                }
                memThis = null;
            }
        }
    }

    private static boolean initHdcSocketAddr() {
        try {
            memHostAddr = InetAddress.getByName(DEFAULT_HDC_HOST);
            int port = HarmonyDebugConnector.getHdcServerPort();
            if (port == -1) {
                return false;
            }
            memSocketAddr = new InetSocketAddress(memHostAddr, port);
        }
        catch (UnknownHostException error) {
            LOG.info(String.format("Socket error %s", error.getMessage()));
            return false;
        }
        return true;
    }

    public InetSocketAddress getSocketAddress() {
        return memSocketAddr;
    }

    public static HarmonyDebugConnector getTestInit() {
        return new HarmonyDebugConnector("Test");
    }

    public static synchronized HarmonyDebugConnector getHdcConnector() {
        return memThis;
    }

    public String toString() {
        return "HDC Bin Path is : " + memHdcLocation + "HDC default port is : 8710";
    }

    private boolean startDevicesMonitor() {
        if (!isDeviceMonitorRun) {
            this.mDeviceMonitor = new DeviceMonitor(this, isDebug);
            this.mDeviceMonitor.start();
            isDeviceMonitorRun = true;
        } else {
            LOG.info("Device Monitor already run");
        }
        return true;
    }

    public static boolean stopDevicesMonitor() {
        if (!isDeviceMonitorRun) {
            LOG.info("Device Monitor already stop");
            return false;
        }
        if (HarmonyDebugConnector.memThis.mDeviceMonitor != null) {
            HarmonyDebugConnector.memThis.mDeviceMonitor.stop();
        }
        isDeviceMonitorRun = false;
        return true;
    }

    public boolean isDeviceMonitorRun() {
        return isDeviceMonitorRun;
    }

    public DeviceMonitor getDeviceMonitor() {
        return this.mDeviceMonitor;
    }

    public Devices[] getDevices() {
        if (this.mDeviceMonitor != null) {
            return this.mDeviceMonitor.getDevices();
        }
        return new Devices[0];
    }

    public static void startHdcServer() {
        if (memHdcCommand != null) {
            isHdcServerStarted = memHdcCommand.executeHdcCommand("start");
        }
    }

    public static void setHdcServerStatus(boolean isAlive) {
        isHdcServerStarted = isAlive;
    }

    private static void stopHdcServer() {
        if (memHdcCommand.executeHdcCommand("kill")) {
            isHdcServerStarted = false;
        }
    }

    public static HdcCommand getHdcCommand() {
        return memHdcCommand;
    }

    public String getHdcPath() {
        return memHdcLocation;
    }

    public static LocalClient getLocalClient() {
        return localClient;
    }

    public static String getSdkVersion() {
        return mSdkVersion;
    }

    public static int getHdcServerPort() {
        if (hasErrorPort) {
            return -1;
        }
        Integer prop = Integer.getInteger(OHOS_HDC_SERVER_PORT);
        if (prop != null) {
            try {
                return HarmonyDebugConnector.validatePort(prop.toString());
            }
            catch (IllegalArgumentException e) {
                String msg = String.format(Locale.ENGLISH, "Invalid value (%1$s) for OHOS_HDC_SERVER_PORT system property.", prop);
                LOG.info(msg);
                Notifications.Bus.notify((Notification)new Notification(TAG, TAG, msg, NotificationType.INFORMATION), null);
                hasErrorPort = true;
                return -1;
            }
        }
        String env = null;
        try {
            env = System.getenv(OHOS_HDC_SERVER_PORT);
            if (env != null) {
                return HarmonyDebugConnector.validatePort(env);
            }
        }
        catch (SecurityException ex) {
            LOG.info("No access to env variables allowed by current security manager. If you've set OHOS_HDC_SERVER_PORT: it's being ignored.");
        }
        catch (IllegalArgumentException e) {
            String msg = String.format(Locale.ENGLISH, "Invalid value %1$s for OHOS_HDC_SERVER_PORT environment variable (%2$s).", env, e.getMessage());
            LOG.info(msg);
            Notifications.Bus.notify((Notification)new Notification(TAG, TAG, msg, NotificationType.INFORMATION), null);
            hasErrorPort = true;
            return -1;
        }
        return 8710;
    }

    private static int validatePort(String environmentPort) throws IllegalArgumentException {
        if (environmentPort == null || environmentPort.length() == 0) {
            throw new IllegalArgumentException("Not a valid port number");
        }
        try {
            if (!PATTERN.matcher(environmentPort).find()) {
                LOG.info("hdc_std environment property port contains invalid characters");
                throw new IllegalArgumentException("hdc_std environment property port contains invalid characters");
            }
            int port = Integer.decode(environmentPort);
            if (port <= 0 || port > 65535) {
                LOG.info("port should be in the range (0, 65535]");
                throw new IllegalArgumentException("Should be in the range (0, 65535]");
            }
            return port;
        }
        catch (NumberFormatException e) {
            LOG.info(String.format("get environment property port exception %s", e.getMessage()));
            throw new IllegalArgumentException("Not a valid port number");
        }
    }

    static {
        memDeviceListeners = new ArrayList();
        memHdcListeners = new ArrayList();
        memJsDebugClientListeners = new ArrayList();
        hasErrorPort = false;
        isRegister = false;
    }

    public static interface IDeviceChangeListener {
        public void deviceConnected(Devices var1);

        public void deviceDisconnected(Devices var1);

        public void deviceChanged(Devices var1);
    }

    public static interface IJSChangeListener {
        public void jsDebugAdd(Devices var1, String var2, String var3);

        public void jsDebugRemove(Devices var1, String var2, String var3);
    }

    public static interface IConnectorChangeListener {
        public void connectorChanged(HarmonyDebugConnector var1);

        default public void connectorDestroyed() {
        }

        default public void connectorCreated(HarmonyDebugConnector connector) {
        }
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hdclib.ohos.devices;

import com.huawei.deveco.hdclib.ohos.client.Client;
import com.huawei.deveco.hdclib.ohos.devices.DebugClient;
import com.huawei.deveco.hdclib.ohos.devices.DebugClientData;
import com.huawei.deveco.hdclib.ohos.devices.DeviceAppListener;
import com.huawei.deveco.hdclib.ohos.devices.DeviceState;
import com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector;
import com.huawei.deveco.hdclib.ohos.utils.DebuggingAuthorizationUtil;
import com.huawei.deveco.hdclib.ohos.utils.FormatUtil;
import com.huawei.deveco.hdclib.ohos.utils.HdcUtil;
import com.intellij.openapi.diagnostic.Logger;
import java.nio.channels.SocketChannel;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.locks.Lock;
import java.util.concurrent.locks.ReentrantLock;
import org.apache.commons.lang3.StringUtils;

public class Devices {
    protected static final String UNKNOWN_PROP = "UNKNOWN";
    private static final Logger LOG = Logger.getInstance(Devices.class);
    private static final String ONLINE = "Connected";
    private static final String UNAUTHORIZED = "Unauthorized";
    private static final char SEPARATOR = '-';
    private static final String COLONS = ":";
    private static final String HARMONY_PRODUCT_BRAND = "HUAWEI";
    private static final String EMULATOR_PREFIX = "127.0.0.1";
    private static final String DOT = ".";
    private static final String UNKNOWN_PARAM_FAIL = "Get parameter";
    private static final String ZERO = "0";
    private static final int TIMEOUT = 2000;
    private static final String API_VERSION_26 = "26";
    private String mSerialNumber;
    private String mSdkVersion;
    private String mBuildType;
    private String mDebuggable;
    private String mManufacturer;
    private String mProductModel;
    private String mName;
    private boolean isHarmonyDevice;
    private String apiVersion;
    private String fullApiVersion;
    private Client mClient;
    private SocketChannel mSocketChannel;
    private SocketChannel mAppSocketChannel;
    private DeviceState mState;
    private String deviceType;
    private String softwareVersion;
    private String productBrand;
    private String deviceName;
    private List<DebugClient> memDebugClients = new ArrayList<DebugClient>();
    private List<DebugClient> memAppClients = new ArrayList<DebugClient>();
    private List<DeviceAppListener> appListeners = new ArrayList<DeviceAppListener>();
    private final Lock appLock = new ReentrantLock(true);
    private String hdcTrackAppCommand = "track-jpid -p";
    private CountDownLatch countDownLatch = new CountDownLatch(1);
    private boolean needRegisterAppMonitor = true;

    public Devices(String serialNumber, DeviceState deviceState) {
        if (serialNumber == null || Devices.isUnValid(serialNumber)) {
            this.mSerialNumber = "TestModeDeviceID";
        } else {
            this.mSerialNumber = serialNumber;
            this.mState = deviceState;
        }
    }

    void setDebugClientMonitoringSocket(SocketChannel socketChannel) {
        this.mSocketChannel = socketChannel;
        this.setNeedRegisterAppMonitor(socketChannel == null);
    }

    void setAppClientMonitoringSocket(SocketChannel appSocketChannel) {
        this.mAppSocketChannel = appSocketChannel;
        this.setNeedRegisterAppMonitor(appSocketChannel == null);
    }

    void setNeedRegisterAppMonitor(boolean needRegisterAppMonitor) {
        this.needRegisterAppMonitor = needRegisterAppMonitor;
    }

    boolean isNeedRegisterAppMonitor() {
        return this.needRegisterAppMonitor;
    }

    SocketChannel getDebugClientMonitoringSocket() {
        return this.mSocketChannel;
    }

    SocketChannel getAppClientMonitoringSocket() {
        return this.mAppSocketChannel;
    }

    public Client getClient() {
        return this.mClient;
    }

    protected void setClient(HarmonyDebugConnector hdc) {
        this.mClient = new Client(this.getSerialNumber(), hdc);
        if (this.mState != null) {
            this.mClient.setConnectType(this.mState.getConnection());
        }
    }

    public String getSerialNumber() {
        return this.mSerialNumber;
    }

    public boolean isOnline() {
        return DebuggingAuthorizationUtil.checkAndRequestAuthorization(this).equals((Object)DebuggingAuthorizationUtil.Status.ONLINE);
    }

    public DeviceState getState() {
        return this.mState;
    }

    protected void setState(DeviceState state) {
        this.mState = state;
    }

    public String getSdkVersion() {
        return this.mSdkVersion;
    }

    protected void setSdkVersion(String mSdkVersion) {
        this.mSdkVersion = mSdkVersion;
    }

    public String getBuildType() {
        return this.mBuildType;
    }

    protected void setBuildType(String mBuildType) {
        this.mBuildType = mBuildType;
    }

    public String getDebuggable() {
        return this.mDebuggable;
    }

    protected void setDebuggable(String mDebuggable) {
        this.mDebuggable = mDebuggable;
    }

    public String getManufacturer() {
        return this.mManufacturer;
    }

    protected void setManufacturer(String mManufacturer) {
        this.mManufacturer = mManufacturer;
    }

    public String getProductModel() {
        return this.mProductModel;
    }

    protected void setProductModel(String mProductModel) {
        this.mProductModel = mProductModel;
    }

    public void setDeviceName() throws TimeoutException {
        this.deviceName = this.mClient.getProp("const.product.name", null) + "[" + this.mSerialNumber + "]";
        this.deviceName = this.mClient.getProp("ohos.qemu.hvd.name", this.deviceName);
        this.mName = null;
    }

    public String getDeviceName() {
        if (this.deviceName == null || this.deviceName.startsWith(EMULATOR_PREFIX)) {
            try {
                this.setDeviceName();
            }
            catch (TimeoutException exception) {
                LOG.info("failed to get device name param");
            }
        }
        return this.deviceName;
    }

    public String getApiVersion() {
        if (this.apiVersion == null || UNKNOWN_PROP.equals(this.apiVersion)) {
            try {
                this.setApiVersion();
            }
            catch (TimeoutException exception) {
                LOG.info("failed to get api version");
            }
        }
        return this.apiVersion;
    }

    public String getFullApiVersion() {
        if (this.fullApiVersion == null || UNKNOWN_PROP.equals(this.fullApiVersion)) {
            try {
                this.setFullApiVersion();
            }
            catch (TimeoutException exception) {
                LOG.info("failed to get full api version");
            }
        }
        return this.fullApiVersion;
    }

    public void setApiVersion() throws TimeoutException {
        this.apiVersion = this.mClient.getProp("const.ohos.apiversion", UNKNOWN_PROP);
    }

    public void setFullApiVersion() throws TimeoutException {
        String minor = this.mClient.sendSyncCommand("shell param get const.ohos.apiminorversion", 2000);
        if (minor.contains(UNKNOWN_PARAM_FAIL)) {
            String majorVersion;
            this.apiVersion = majorVersion = this.mClient.getProp("const.ohos.apiversion", UNKNOWN_PROP);
            this.fullApiVersion = majorVersion;
            return;
        }
        String majorVersion = this.mClient.getProp("const.ohos.apiversion", UNKNOWN_PROP);
        String minorVersion = this.mClient.getProp("const.ohos.apiminorversion", UNKNOWN_PROP);
        String patchVersion = this.mClient.getProp("const.ohos.apipatchversion", UNKNOWN_PROP);
        if (majorVersion.equals(UNKNOWN_PROP) || minorVersion.equals(UNKNOWN_PROP) || patchVersion.equals(UNKNOWN_PROP)) {
            this.fullApiVersion = UNKNOWN_PROP;
            return;
        }
        this.apiVersion = majorVersion;
        try {
            if (HdcUtil.compareApiVersion(majorVersion, API_VERSION_26) >= 0) {
                this.fullApiVersion = majorVersion + DOT + minorVersion + DOT + patchVersion;
                return;
            }
        }
        catch (HdcUtil.VersionException | NumberFormatException e) {
            LOG.warn("compare api version fail.", (Throwable)e);
            this.fullApiVersion = UNKNOWN_PROP;
            return;
        }
        this.fullApiVersion = !patchVersion.equals(ZERO) ? majorVersion + DOT + minorVersion + DOT + patchVersion : (!minorVersion.equals(ZERO) ? majorVersion + DOT + minorVersion : majorVersion);
    }

    public String getHdcTrackAppCommand() {
        return this.hdcTrackAppCommand;
    }

    public void setHdcTrackAppCommand(String hdcTrackAppCommand) {
        this.hdcTrackAppCommand = hdcTrackAppCommand;
    }

    public void addAppListener(DeviceAppListener listener) {
        try {
            boolean await = this.countDownLatch.await(2000L, TimeUnit.MILLISECONDS);
            if (!await) {
                LOG.warn("await init timed out.");
            }
        }
        catch (InterruptedException exception) {
            LOG.info("interrupted while waiting for app listener");
        }
        this.appLock.lock();
        try {
            this.appListeners.add(listener);
            listener.notifyAppInit(this.memAppClients);
        }
        finally {
            this.appLock.unlock();
        }
    }

    public void removeAppListener(DeviceAppListener listener) {
        this.appLock.lock();
        try {
            this.appListeners.remove(listener);
        }
        finally {
            this.appLock.unlock();
        }
    }

    protected void setIsHarmonyDevice() throws TimeoutException {
        this.productBrand = this.mClient.getProp("const.product.brand", UNKNOWN_PROP);
        this.isHarmonyDevice = HARMONY_PRODUCT_BRAND.equals(this.productBrand);
    }

    protected void setDeviceType() throws TimeoutException {
        this.deviceType = this.mClient.getProp("const.product.devicetype", UNKNOWN_PROP);
    }

    protected void setSoftwareVersion() throws TimeoutException {
        this.softwareVersion = this.mClient.getProp("const.product.software.version", UNKNOWN_PROP);
    }

    public boolean isHarmonyDevice() {
        if (this.productBrand == null || UNKNOWN_PROP.equals(this.productBrand)) {
            try {
                this.setIsHarmonyDevice();
            }
            catch (TimeoutException exception) {
                LOG.info("failed to get product brand");
            }
        }
        return this.isHarmonyDevice;
    }

    public String getDeviceType() {
        if (this.deviceType == null || UNKNOWN_PROP.equals(this.deviceType)) {
            try {
                this.setDeviceType();
            }
            catch (TimeoutException e) {
                LOG.info("failed to get device type");
            }
        }
        return this.deviceType;
    }

    public String getSoftwareVersion() {
        if (this.softwareVersion == null || UNKNOWN_PROP.equals(this.softwareVersion)) {
            try {
                this.setSoftwareVersion();
            }
            catch (TimeoutException e) {
                LOG.info("failed to get software version");
            }
        }
        return this.softwareVersion;
    }

    public synchronized String getName() {
        if (this.mName != null && !this.mName.startsWith(EMULATOR_PREFIX) && !this.mName.contains(UNKNOWN_PROP)) {
            return this.mName;
        }
        String name = this.constructName();
        try {
            this.mName = this.constructNameWithVersion(name);
        }
        catch (HdcUtil.VersionException | NumberFormatException | TimeoutException e) {
            LOG.warn("constructNameWithVersion fail.", (Throwable)e);
        }
        if (this.mName == null || this.mName.contains(UNKNOWN_PROP)) {
            return name;
        }
        return this.mName;
    }

    protected void addDebugClient(DebugClient debugClient) {
        if (!this.memDebugClients.contains(debugClient)) {
            this.memDebugClients.add(debugClient);
            String maskedPackageName = FormatUtil.maskPackageName(debugClient.getClientData().getPackageName());
            LOG.info(String.format(Locale.ENGLISH, "add debug client: %s, %s", debugClient.getClientData().getPid(), maskedPackageName));
        }
    }

    protected void addAppClient(List<DebugClient> newAppClients) {
        if (newAppClients == null || newAppClients.isEmpty()) {
            return;
        }
        this.memAppClients.addAll(newAppClients);
        this.appListeners.forEach(listener -> listener.notifyAppAdd(this.memAppClients.stream().toList(), newAppClients));
        for (DebugClient debugClient : newAppClients) {
            String maskedPackageName = FormatUtil.maskPackageName(debugClient.getClientData().getPackageName());
            LOG.info(String.format(Locale.ENGLISH, "add app client: %s, %s, %s", debugClient.getClientData().getPid(), maskedPackageName, debugClient.getClientData().getAppType()));
        }
    }

    public DebugClient[] getAllDebugClients() {
        return this.memDebugClients.toArray(new DebugClient[this.memDebugClients.size()]);
    }

    public DebugClient[] getAppClients() {
        return this.memAppClients.toArray(new DebugClient[this.memAppClients.size()]);
    }

    public List<DebugClient> getAllDebugClientList() {
        return this.memDebugClients.stream().toList();
    }

    public List<DebugClient> getAppClientList() {
        return this.memAppClients.stream().toList();
    }

    public void removeClient(DebugClient debugClient) {
        this.memDebugClients.remove(debugClient);
        DebugClientData debugClientData = debugClient.getClientData();
        if (debugClientData != null) {
            LOG.info(String.format(Locale.ENGLISH, "remove debug client: %s, %s", debugClientData.getPid(), FormatUtil.maskPackageName(debugClientData.getPackageName())));
        } else {
            LOG.info("debug debugClientData is null");
        }
    }

    protected void removeAppClient(List<String> deadPids) {
        if (deadPids == null || deadPids.isEmpty()) {
            return;
        }
        ArrayList<DebugClient> deadApps = new ArrayList<DebugClient>();
        for (String pid : deadPids) {
            for (DebugClient memAppClient : this.memAppClients) {
                if (!memAppClient.getClientData().getPid().equals(pid)) continue;
                deadApps.add(memAppClient);
                DebugClientData debugClientData = memAppClient.getClientData();
                if (debugClientData == null) {
                    LOG.info("app debugClientData is null");
                    continue;
                }
                LOG.info(String.format(Locale.ENGLISH, "remove app client: %s, %s, %s", debugClientData.getPid(), FormatUtil.maskPackageName(debugClientData.getPackageName()), debugClientData.getAppType()));
            }
        }
        this.memAppClients.removeAll(deadApps);
        this.appListeners.forEach(listener -> listener.notifyAppRemove(this.memAppClients.stream().toList(), deadApps));
    }

    protected void changeDebugApp(List<DebugClient> changeApps) {
        if (changeApps == null || changeApps.isEmpty()) {
            return;
        }
        this.appListeners.forEach(listener -> listener.notifyAppChangeDebug(this.memAppClients.stream().toList(), changeApps));
    }

    public DebugClient getDebugClientName(String pid) {
        for (int count = 0; count < this.memDebugClients.size(); ++count) {
            if (!this.memDebugClients.get(count).getClientData().getPid().equals(pid)) continue;
            return this.memDebugClients.get(count);
        }
        return new DebugClient(null, "", "", "");
    }

    public DebugClient getAppClientName(String pid) {
        for (int count = 0; count < this.memAppClients.size(); ++count) {
            if (!this.memAppClients.get(count).getClientData().getPid().equals(pid)) continue;
            return this.memAppClients.get(count);
        }
        return new DebugClient(null, "", "", "");
    }

    public DebugClient getDebugClient(String appName) {
        for (int count = 0; count < this.memDebugClients.size(); ++count) {
            if (!this.memDebugClients.get(count).getClientData().getPackageName().equals(appName)) continue;
            return this.memDebugClients.get(count);
        }
        return new DebugClient(null, "", "", "");
    }

    public DebugClient getAppClient(String appName) {
        for (int count = 0; count < this.memAppClients.size(); ++count) {
            if (!this.memAppClients.get(count).getClientData().getPackageName().equals(appName)) continue;
            return this.memAppClients.get(count);
        }
        return new DebugClient(null, "", "", "");
    }

    private String constructNameWithVersion(String name) throws TimeoutException, HdcUtil.VersionException, NumberFormatException {
        String osVersion;
        if (name == null || name.equals(UNKNOWN_PROP)) {
            return UNKNOWN_PROP;
        }
        String api = this.getApiVersion();
        if (HdcUtil.compareApiVersion(api, API_VERSION_26) >= 0) {
            api = this.getFullApiVersion();
            osVersion = this.mClient.getProp("const.product.os.dist.version", UNKNOWN_PROP);
        } else {
            osVersion = this.mClient.getProp("const.product.os.dist.apiname", UNKNOWN_PROP);
        }
        return name + " " + osVersion + "(" + api + ")";
    }

    private String constructName() {
        String manufacturer = Devices.cleanUpStringForDisplay(this.mManufacturer);
        String model = Devices.cleanUpStringForDisplay(this.mProductModel);
        StringBuilder sb = new StringBuilder(30);
        if (!StringUtils.isEmpty((CharSequence)manufacturer)) {
            sb.append(manufacturer);
            sb.append('-');
        }
        if (!StringUtils.isEmpty((CharSequence)model)) {
            sb.append(model);
            sb.append('-');
        }
        sb.append(this.getDeviceName());
        return sb.toString();
    }

    private static String cleanUpStringForDisplay(String name) {
        if (name == null) {
            return "";
        }
        StringBuilder sb = new StringBuilder(name.length());
        for (int i = 0; i < name.length(); ++i) {
            char ch = name.charAt(i);
            if (Character.isLetterOrDigit(ch)) {
                sb.append(ch);
                continue;
            }
            sb.append('_');
        }
        return sb.toString();
    }

    private static boolean isUnValid(String string) {
        return string.trim().length() == 0;
    }

    public CountDownLatch getCountDownLatch() {
        return this.countDownLatch;
    }

    public Lock getAppLock() {
        return this.appLock;
    }

    public void setHilogLevel(int timeOut) {
        try {
            this.mClient.sendSyncShellCommand("hilog -b I", timeOut);
        }
        catch (TimeoutException e) {
            LOG.warn(String.format(Locale.ROOT, "setHilogLevel timeout: %s", e.getMessage()));
        }
    }
}


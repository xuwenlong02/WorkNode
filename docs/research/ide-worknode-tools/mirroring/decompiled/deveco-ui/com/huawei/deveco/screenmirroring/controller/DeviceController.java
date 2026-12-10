/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.hdclib.ohos.client.CallBackReceiver
 *  com.huawei.deveco.hdclib.ohos.client.Client
 *  com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector
 *  com.huawei.hosscrcpy.api.HosRemoteConfig
 *  com.huawei.hosscrcpy.api.HosRemoteDevice
 *  com.huawei.hosscrcpy.api.ScreenCapCallback
 *  com.intellij.openapi.diagnostic.Logger
 *  lombok.Generated
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.screenmirroring.controller;

import com.huawei.deveco.hdclib.ohos.client.CallBackReceiver;
import com.huawei.deveco.hdclib.ohos.client.Client;
import com.huawei.deveco.hdclib.ohos.hdc.HarmonyDebugConnector;
import com.huawei.deveco.screenmirroring.common.configuration.ConnectionState;
import com.huawei.deveco.screenmirroring.common.configuration.Constants;
import com.huawei.deveco.screenmirroring.common.model.DeviceInfo;
import com.huawei.deveco.screenmirroring.common.util.DecodeUtil;
import com.huawei.deveco.screenmirroring.common.util.KeyCodeMapBundle;
import com.huawei.deveco.screenmirroring.service.device.DeviceMonitor;
import com.huawei.deveco.screenmirroring.ui.component.VideoPanel;
import com.huawei.hosscrcpy.api.HosRemoteConfig;
import com.huawei.hosscrcpy.api.HosRemoteDevice;
import com.huawei.hosscrcpy.api.ScreenCapCallback;
import com.intellij.openapi.diagnostic.Logger;
import java.awt.Point;
import java.awt.event.KeyEvent;
import java.io.File;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.TimeoutException;
import lombok.Generated;
import org.jetbrains.annotations.NotNull;

public class DeviceController {
    private static final Logger LOGGER = Logger.getInstance(DeviceController.class);
    private static final int MOUSE_EVENT_TIMEOUT = 2000;
    private final HosRemoteDevice scrcpyDevice;
    @NotNull
    private final DeviceInfo device;

    public DeviceController(@NotNull DeviceInfo device) {
        if (device == null) {
            DeviceController.$$$reportNull$$$0(0);
        }
        this.device = device;
        HosRemoteConfig config = new HosRemoteConfig(device.getDeviceId());
        HarmonyDebugConnector connector = DeviceMonitor.getConnector();
        if (connector != null) {
            config.setHdcPath(connector.getHdcPath());
            config.setHdcPort(String.valueOf(connector.getSocketAddress().getPort()));
        }
        this.scrcpyDevice = new HosRemoteDevice(config);
        if (device.isFirstConnect()) {
            this.scrcpyDevice.stopCaptureScreen();
            device.setFirstConnect(false);
        }
    }

    public void connect(final VideoPanel videoPanel, final DecodeUtil decodeUtil, boolean shouldStop) {
        if (shouldStop) {
            this.scrcpyDevice.stopCaptureScreen();
        }
        this.scrcpyDevice.startCaptureScreen(new ScreenCapCallback(){

            public void onData(ByteBuffer byteBuffer) {
                decodeUtil.decLoop(byteBuffer.array());
            }

            public void onException(Throwable throwable) {
                videoPanel.clearDevice();
                videoPanel.updateFrame(null);
                LOGGER.warn(String.format(Locale.ENGLISH, "onException: %s", throwable.getMessage()));
            }

            public void onReady() {
                videoPanel.setConnectionState(ConnectionState.CONNECTED);
                try {
                    Client client = DeviceController.this.device.getDevice().getClient();
                    client.sendSyncShellCommand("uinput -M -m 100 100 120 100 1000 --trace", 2000);
                    client.sendSyncShellCommand("uinput -T -c 0 0", 2000);
                    DeviceController.this.scrcpyDevice.requestIDRFrame();
                }
                catch (TimeoutException exception) {
                    LOGGER.warn(String.format(Locale.ENGLISH, "onReady: %s", exception.getMessage()));
                }
            }
        });
    }

    public void mouseDown(String mouseType, Point point) {
        this.scrcpyDevice.onMouseDown(mouseType, point.x, point.y);
    }

    public void mouseUp(String mouseType, Point point) {
        this.scrcpyDevice.onMouseUp(mouseType, point.x, point.y);
    }

    public void mouseMove(String mouseType, Point point) {
        this.scrcpyDevice.onMouseMove(mouseType, point.x, point.y);
    }

    public void touchDown(Point point) {
        this.scrcpyDevice.onTouchDown(point.x, point.y);
    }

    public void touchUp(Point point) {
        this.scrcpyDevice.onTouchUp(point.x, point.y);
    }

    public void touchMove(Point point) {
        this.scrcpyDevice.onTouchMove(point.x, point.y);
    }

    public void keyPressed(String keyCode, KeyEvent event) {
        String input = String.format(Locale.ENGLISH, "-d %s -u %s", keyCode, keyCode);
        String command = "uinput -K %s";
        if (event.isShiftDown()) {
            command = String.format(Locale.ENGLISH, command, Constants.SHIFT_COMMAND);
        }
        if (event.isAltDown()) {
            command = String.format(Locale.ENGLISH, command, Constants.ALT_COMMAND);
        }
        if (event.isControlDown()) {
            command = String.format(Locale.ENGLISH, command, Constants.CTRL_COMMAND);
        }
        command = String.format(Locale.ENGLISH, command, input);
        try {
            this.device.getDevice().getClient().sendSyncShellCommand(command, 500);
        }
        catch (TimeoutException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "keyPressed: %s", exception.getMessage()));
        }
    }

    public void recentApplication() {
        String meta = KeyCodeMapBundle.message(String.valueOf(157));
        String tab = KeyCodeMapBundle.message(String.valueOf(9));
        String input = String.format(Locale.ENGLISH, "uinput -K -d %s -d %s -u %s -u %s", meta, tab, meta, tab);
        try {
            this.device.getDevice().getClient().sendSyncShellCommand(input, 500);
        }
        catch (TimeoutException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "recentApplication: %s", exception.getMessage()));
        }
    }

    public void keyReleased(String keyCode) {
        try {
            this.device.getDevice().getClient().sendSyncShellCommand(String.format(Locale.ENGLISH, "uinput -K -d %s -u %s", keyCode, keyCode), 500);
        }
        catch (TimeoutException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "keyReleased: %s", exception.getMessage()));
        }
    }

    public void uploadFile(File file, String remotePath, CallBackReceiver callBackReceiver) {
        try {
            this.device.getDevice().getClient().sendFile(String.format(Locale.ENGLISH, "\"%s\"", file.getCanonicalPath()), remotePath, 600000, callBackReceiver);
        }
        catch (IOException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "upload file: %s", exception.getMessage()));
        }
    }

    public String installHap(File file) {
        try {
            return this.device.getDevice().getClient().installHap("", String.format(Locale.ENGLISH, "\"%s\"", file.getCanonicalPath()), 600000);
        }
        catch (IOException | TimeoutException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "installHap: %s", exception.getMessage()));
            return exception.getMessage();
        }
    }

    public long getFileSize(String path) {
        String result = "0";
        try {
            String tempResult = this.device.getDevice().getClient().sendSyncShellCommand(String.format(Locale.ENGLISH, "ls -ld %s", path), 500);
            if (tempResult != null) {
                List<String> resultList = Arrays.asList(tempResult.split(" "));
                resultList.removeIf(String::isEmpty);
                if (resultList.size() > 4) {
                    result = resultList.get(4);
                }
            }
        }
        catch (TimeoutException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "installHap: %s", exception.getMessage()));
        }
        long size = 0L;
        try {
            size = Long.parseLong(result);
        }
        catch (NumberFormatException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "getFileSize: %s", exception.getMessage()));
        }
        return size;
    }

    public boolean isPC() {
        return "2in1".equals(this.device.getDevice().getDeviceType());
    }

    public void goToHomeScreen() {
        String meta = KeyCodeMapBundle.message(String.valueOf(157));
        String tab = KeyCodeMapBundle.message(String.valueOf(77));
        String input = String.format(Locale.ENGLISH, "uinput -K -d %s -d %s -u %s -u %s", meta, tab, meta, tab);
        try {
            this.device.getDevice().getClient().sendSyncShellCommand(input, 500);
        }
        catch (TimeoutException exception) {
            LOGGER.warn(String.format(Locale.ENGLISH, "goToHomeScreen: %s", exception.getMessage()));
        }
    }

    public void stopStream() {
        this.scrcpyDevice.stopCaptureScreen();
    }

    @NotNull
    @Generated
    public DeviceInfo getDevice() {
        DeviceInfo deviceInfo = this.device;
        if (deviceInfo == null) {
            DeviceController.$$$reportNull$$$0(1);
        }
        return deviceInfo;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 1 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "device";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/deveco/screenmirroring/controller/DeviceController";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/deveco/screenmirroring/controller/DeviceController";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[1] = "getDevice";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "<init>";
                break;
            }
            case 1: {
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 1 -> new IllegalStateException(string);
        };
    }
}


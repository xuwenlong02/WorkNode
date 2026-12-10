/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.project.ProjectManager
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.wm.ToolWindow
 *  com.intellij.openapi.wm.ToolWindowManager
 *  lombok.Generated
 */
package com.huawei.deveco.screenmirroring.service.video;

import com.huawei.deveco.screenmirroring.common.configuration.ConnectionState;
import com.huawei.deveco.screenmirroring.common.model.DeviceInfo;
import com.huawei.deveco.screenmirroring.common.util.DecodeUtil;
import com.huawei.deveco.screenmirroring.common.util.NotifyUtil;
import com.huawei.deveco.screenmirroring.controller.DeviceController;
import com.huawei.deveco.screenmirroring.ui.component.VideoPanel;
import com.huawei.deveco.screenmirroring.ui.main.ScreenMirroringPanel;
import com.huawei.deveco.screenmirroring.ui.window.ScreenMirroringWindow;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.project.ProjectManager;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.wm.ToolWindow;
import com.intellij.openapi.wm.ToolWindowManager;
import java.awt.Component;
import java.util.Locale;
import lombok.Generated;

public class VideoStreamConnectService
implements Disposable {
    private static final Logger LOGGER = Logger.getInstance(VideoStreamConnectService.class);
    private volatile DeviceController deviceController;
    private final VideoPanel videoPanel;
    private final DecodeUtil decodeUtil;
    private Project project;

    public VideoStreamConnectService(VideoPanel videoPanel, Project project) {
        this.videoPanel = videoPanel;
        this.project = project;
        this.decodeUtil = new DecodeUtil(videoPanel);
        Disposer.register((Disposable)videoPanel, (Disposable)this.decodeUtil);
        Disposer.register((Disposable)this.decodeUtil, (Disposable)this);
    }

    public void start(DeviceInfo device) {
        if (device == null) {
            LOGGER.warn("device is null");
            return;
        }
        LOGGER.info(String.format(Locale.ENGLISH, "Starting video stream for device: %s", NotifyUtil.anonymousString(device.getDeviceId())));
        ApplicationManager.getApplication().invokeLater(() -> this.videoPanel.setConnectionState(ConnectionState.CONNECTING));
        this.deviceController = new DeviceController(device);
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            this.deviceController.connect(this.videoPanel, this.decodeUtil, this.isRunning());
            this.videoPanel.setDevice(this.deviceController);
        });
    }

    public void stopStream() {
        if (this.videoPanel.getConnectionState() != ConnectionState.CONNECTED) {
            return;
        }
        LOGGER.info("Stopping video stream");
        ApplicationManager.getApplication().invokeLater(() -> this.videoPanel.setConnectionState(ConnectionState.CLOSING));
        if (this.deviceController != null) {
            this.deviceController.stopStream();
        }
        ApplicationManager.getApplication().invokeLater(this.videoPanel::clearDevice);
    }

    public void dispose() {
        this.project = null;
        ApplicationManager.getApplication().executeOnPooledThread(this::stopStream);
    }

    private boolean isRunning() {
        Project[] projects;
        for (Project tmpProject : projects = ProjectManager.getInstance().getOpenProjects()) {
            ScreenMirroringWindow window;
            ScreenMirroringPanel panel;
            Component component;
            ToolWindow toolWindow;
            if (tmpProject == null || tmpProject.isDisposed() || tmpProject.equals((Object)this.project) || (toolWindow = ToolWindowManager.getInstance((Project)tmpProject).getToolWindow("ScreenMirroring")) == null || toolWindow.getComponent().getComponents().length < 1 || !((component = toolWindow.getComponent().getComponent(0)) instanceof ScreenMirroringWindow) || (panel = (window = (ScreenMirroringWindow)((Object)component)).getScreenMirroringPanel()) == null) continue;
            VideoStreamConnectService service = panel.getVideoStreamConnectService();
            VideoPanel tmpVideoPanel = service.getVideoPanel();
            DeviceController device = service.getDeviceController();
            if (tmpVideoPanel == null || device == null || this.deviceController == null || tmpVideoPanel.getConnectionState() != ConnectionState.CONNECTED || !device.getDevice().getDeviceId().equals(this.deviceController.getDevice().getDeviceId())) continue;
            return true;
        }
        return false;
    }

    @Generated
    public DeviceController getDeviceController() {
        return this.deviceController;
    }

    @Generated
    public VideoPanel getVideoPanel() {
        return this.videoPanel;
    }
}


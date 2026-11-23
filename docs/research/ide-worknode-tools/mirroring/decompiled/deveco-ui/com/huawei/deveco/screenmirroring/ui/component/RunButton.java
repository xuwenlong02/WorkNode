/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.actionSystem.AnAction
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  com.intellij.openapi.actionSystem.Presentation
 *  com.intellij.openapi.application.ApplicationManager
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.screenmirroring.ui.component;

import com.huawei.deveco.screenmirroring.common.configuration.ConnectionState;
import com.huawei.deveco.screenmirroring.common.configuration.Icons;
import com.huawei.deveco.screenmirroring.common.model.DeviceComboBoxItem;
import com.huawei.deveco.screenmirroring.common.model.DeviceInfo;
import com.huawei.deveco.screenmirroring.common.util.ScreenMirroringBundle;
import com.huawei.deveco.screenmirroring.common.util.TraceHelp;
import com.huawei.deveco.screenmirroring.service.video.VideoStreamConnectService;
import com.huawei.deveco.screenmirroring.ui.component.VideoPanel;
import com.intellij.openapi.actionSystem.AnAction;
import com.intellij.openapi.actionSystem.AnActionEvent;
import com.intellij.openapi.actionSystem.Presentation;
import com.intellij.openapi.application.ApplicationManager;
import javax.swing.JComboBox;
import org.jetbrains.annotations.NotNull;

public class RunButton
extends AnAction {
    private final JComboBox<DeviceComboBoxItem> deviceComboBox;
    private final VideoStreamConnectService videoStreamConnectService;
    private final VideoPanel videoPanel;

    public RunButton(JComboBox<DeviceComboBoxItem> deviceComboBox, VideoStreamConnectService videoStreamConnectService, VideoPanel videoPanel) {
        super(Icons.RUN);
        this.deviceComboBox = deviceComboBox;
        this.videoStreamConnectService = videoStreamConnectService;
        this.videoPanel = videoPanel;
    }

    public void actionPerformed(@NotNull AnActionEvent anActionEvent) {
        Object object;
        if (anActionEvent == null) {
            RunButton.$$$reportNull$$$0(0);
        }
        if (!((object = this.deviceComboBox.getSelectedItem()) instanceof DeviceInfo)) {
            return;
        }
        DeviceInfo device = (DeviceInfo)object;
        if (device.getDevice() == null) {
            return;
        }
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            if (this.videoPanel.getConnectionState() == ConnectionState.NONE) {
                TraceHelp.traceStartScreenMirroring(System.currentTimeMillis(), device.getDevice().getDeviceType(), anActionEvent.getProject());
                this.videoStreamConnectService.start(device);
            }
            if (this.videoPanel.getConnectionState() == ConnectionState.CONNECTED) {
                TraceHelp.traceStopScreenMirroring(System.currentTimeMillis(), device.getDevice().getDeviceType(), anActionEvent.getProject());
                this.videoStreamConnectService.stopStream();
            }
        });
    }

    public void update(@NotNull AnActionEvent event) {
        if (event == null) {
            RunButton.$$$reportNull$$$0(1);
        }
        Presentation presentation = event.getPresentation();
        presentation.setEnabled(this.deviceComboBox.getSelectedItem() instanceof DeviceInfo);
        ConnectionState connectionState = this.videoPanel.getConnectionState();
        switch (connectionState) {
            case NONE: {
                presentation.setText(ScreenMirroringBundle.message("start.screen.mirroring"));
                presentation.setIcon(Icons.RUN);
                break;
            }
            case CONNECTED: {
                presentation.setText(ScreenMirroringBundle.message("stop.screen.mirroring"));
                presentation.setIcon(Icons.STOP);
                break;
            }
            case CONNECTING: {
                presentation.setText(ScreenMirroringBundle.message("connecting"));
                presentation.setIcon(Icons.LOADING);
                break;
            }
            case CLOSING: {
                presentation.setText(ScreenMirroringBundle.message("disconnecting"));
                presentation.setIcon(Icons.LOADING);
            }
        }
        this.deviceComboBox.setEnabled(connectionState == ConnectionState.NONE || connectionState == ConnectionState.CONNECTED);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "anActionEvent";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "event";
                break;
            }
        }
        objectArray2[1] = "com/huawei/deveco/screenmirroring/ui/component/RunButton";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "actionPerformed";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "update";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


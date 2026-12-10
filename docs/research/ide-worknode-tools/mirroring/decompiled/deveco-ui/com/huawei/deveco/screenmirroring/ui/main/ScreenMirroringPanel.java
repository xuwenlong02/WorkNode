/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.actionSystem.ActionGroup
 *  com.intellij.openapi.actionSystem.ActionManager
 *  com.intellij.openapi.actionSystem.ActionToolbar
 *  com.intellij.openapi.actionSystem.AnAction
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  com.intellij.openapi.actionSystem.DefaultActionGroup
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.ui.AncestorListenerAdapter
 *  lombok.Generated
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.screenmirroring.ui.main;

import com.huawei.deveco.screenmirroring.common.configuration.ConnectionState;
import com.huawei.deveco.screenmirroring.common.configuration.Icons;
import com.huawei.deveco.screenmirroring.common.model.DeviceComboBoxItem;
import com.huawei.deveco.screenmirroring.common.model.DeviceComboBoxLabel;
import com.huawei.deveco.screenmirroring.common.model.DeviceInfo;
import com.huawei.deveco.screenmirroring.common.util.KeyCodeMapBundle;
import com.huawei.deveco.screenmirroring.common.util.ScreenMirroringBundle;
import com.huawei.deveco.screenmirroring.controller.DeviceController;
import com.huawei.deveco.screenmirroring.service.device.DeviceManagerService;
import com.huawei.deveco.screenmirroring.service.device.DeviceMonitor;
import com.huawei.deveco.screenmirroring.service.video.VideoStreamConnectService;
import com.huawei.deveco.screenmirroring.ui.component.DeviceComboBoxCellRender;
import com.huawei.deveco.screenmirroring.ui.component.DeviceComboBoxModel;
import com.huawei.deveco.screenmirroring.ui.component.FunctionButton;
import com.huawei.deveco.screenmirroring.ui.component.RunButton;
import com.huawei.deveco.screenmirroring.ui.component.VideoPanel;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.actionSystem.ActionGroup;
import com.intellij.openapi.actionSystem.ActionManager;
import com.intellij.openapi.actionSystem.ActionToolbar;
import com.intellij.openapi.actionSystem.AnAction;
import com.intellij.openapi.actionSystem.AnActionEvent;
import com.intellij.openapi.actionSystem.DefaultActionGroup;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Disposer;
import com.intellij.ui.AncestorListenerAdapter;
import java.awt.BorderLayout;
import java.awt.Component;
import javax.swing.JComboBox;
import javax.swing.JComponent;
import javax.swing.JPanel;
import javax.swing.ListCellRenderer;
import javax.swing.event.AncestorEvent;
import javax.swing.event.AncestorListener;
import lombok.Generated;
import org.jetbrains.annotations.NotNull;

public class ScreenMirroringPanel
implements Disposable {
    private JComboBox<DeviceComboBoxItem> deviceComboBox;
    private volatile DeviceComboBoxItem curDevice = DeviceComboBoxLabel.NO_DEVICES;
    private JPanel contentPanel;
    private VideoPanel videoPanel;
    private AnAction startAction;
    private AnAction backAction;
    private AnAction recentAction;
    private AnAction homeAction;
    private JPanel toolBarPanel;
    private AnAction powerAction;
    private AnAction refreshAction;
    private AnAction mouseAction;
    private final DeviceManagerService deviceManagerService;
    private final VideoStreamConnectService videoStreamConnectService;

    public ScreenMirroringPanel(Project project) {
        this.$$$setupUI$$$();
        this.deviceManagerService = DeviceManagerService.getInstance();
        this.videoPanel.init(project);
        this.videoPanel.setConnectionState(ConnectionState.NONE);
        this.videoStreamConnectService = new VideoStreamConnectService(this.videoPanel, project);
        this.initDeviceComboBox();
        this.videoPanel.requestFocus();
        this.createActionToolBar();
        Disposer.register((Disposable)this, (Disposable)this.videoPanel);
    }

    private void createActionToolBar() {
        DefaultActionGroup group = new DefaultActionGroup();
        this.initRunGroupButton(group);
        group.addSeparator();
        this.initFunctionButtonGroup(group);
        ActionToolbar toolbar = ActionManager.getInstance().createActionToolbar("CompilerMessagesToolbar", (ActionGroup)group, false);
        toolbar.setTargetComponent((JComponent)this.toolBarPanel);
        toolbar.setOrientation(0);
        this.toolBarPanel.add((Component)toolbar.getComponent(), "East");
        this.toolBarPanel.addAncestorListener((AncestorListener)new AncestorListenerAdapter(){

            public void ancestorMoved(AncestorEvent e) {
                if (ScreenMirroringPanel.this.deviceComboBox.isPopupVisible()) {
                    ScreenMirroringPanel.this.deviceComboBox.setPopupVisible(false);
                }
            }
        });
    }

    private void initRunGroupButton(DefaultActionGroup group) {
        this.startAction = new RunButton(this.deviceComboBox, this.videoStreamConnectService, this.videoPanel);
        group.add(this.startAction);
        this.refreshAction = new AnAction(ScreenMirroringBundle.message("refresh"), null, Icons.REFRESH){

            public void actionPerformed(@NotNull AnActionEvent anActionEvent) {
                if (anActionEvent == null) {
                    2.$$$reportNull$$$0(0);
                }
                ApplicationManager.getApplication().executeOnPooledThread(() -> {
                    ScreenMirroringPanel.this.videoStreamConnectService.stopStream();
                    ScreenMirroringPanel.this.videoStreamConnectService.start(ScreenMirroringPanel.this.deviceManagerService.getCurrentDevice());
                });
            }

            public void update(@NotNull AnActionEvent event) {
                if (event == null) {
                    2.$$$reportNull$$$0(1);
                }
                event.getPresentation().setVisible(ScreenMirroringPanel.this.videoPanel.getConnectionState() == ConnectionState.CONNECTED);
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
                objectArray2[1] = "com/huawei/deveco/screenmirroring/ui/main/ScreenMirroringPanel$2";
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
        };
        group.add(this.refreshAction);
    }

    private void initFunctionButtonGroup(DefaultActionGroup group) {
        this.backAction = new FunctionButton(ScreenMirroringBundle.message("back"), this.videoPanel, Icons.GO_BACK, () -> this.inputKey(KeyCodeMapBundle.message("KEYCODE_BACK")));
        group.add(this.backAction);
        this.recentAction = new FunctionButton(ScreenMirroringBundle.message("recent.apps"), this.videoPanel, Icons.OPEN_RECENT_APP, () -> {
            DeviceController currentDevice = this.videoPanel.getDevice();
            if (currentDevice == null) {
                return;
            }
            currentDevice.recentApplication();
        });
        group.add(this.recentAction);
        this.homeAction = new FunctionButton(ScreenMirroringBundle.message("home"), this.videoPanel, Icons.GO_HOME, () -> {
            DeviceController currentDevice = this.videoPanel.getDevice();
            if (currentDevice != null && currentDevice.isPC()) {
                currentDevice.goToHomeScreen();
                return;
            }
            this.inputKey(KeyCodeMapBundle.message("KEYCODE_HOME"));
        });
        group.add(this.homeAction);
        this.powerAction = new FunctionButton(ScreenMirroringBundle.message("power"), this.videoPanel, Icons.POWER, () -> this.inputKey(KeyCodeMapBundle.message("KEYCODE_POWER")));
        group.add(this.powerAction);
        group.addSeparator();
        this.mouseAction = new FunctionButton(ScreenMirroringBundle.message("mouse"), this.videoPanel, Icons.MOUSE, () -> this.videoPanel.setMouse(!this.videoPanel.isMouse())){

            @Override
            public void update(@NotNull AnActionEvent event) {
                if (event == null) {
                    3.$$$reportNull$$$0(0);
                }
                super.update(event);
                if (ScreenMirroringPanel.this.videoPanel.isMouse()) {
                    event.getPresentation().setIcon(Icons.MOUSE);
                } else {
                    event.getPresentation().setIcon(Icons.TOUCH);
                }
            }

            private static /* synthetic */ void $$$reportNull$$$0(int n) {
                throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "event", "com/huawei/deveco/screenmirroring/ui/main/ScreenMirroringPanel$3", "update"));
            }
        };
        group.add(this.mouseAction);
    }

    private void inputKey(String keyCode) {
        DeviceController currentDevice = this.videoPanel.getDevice();
        if (currentDevice == null) {
            return;
        }
        currentDevice.keyReleased(keyCode);
    }

    private void initDeviceComboBox() {
        this.deviceComboBox.addActionListener(event -> {
            Object patt0$temp;
            Object selectedItem = this.deviceComboBox.getSelectedItem();
            if (this.curDevice.equals(selectedItem)) {
                return;
            }
            if (selectedItem instanceof DeviceComboBoxLabel) {
                if (DeviceManagerService.getInstance().isOnline(this.curDevice)) {
                    this.deviceComboBox.setSelectedItem(this.curDevice);
                } else {
                    this.curDevice = DeviceComboBoxLabel.NO_DEVICES;
                    this.deviceComboBox.setSelectedItem(DeviceComboBoxLabel.NO_DEVICES);
                }
            }
            if (!((patt0$temp = this.deviceComboBox.getSelectedItem()) instanceof DeviceInfo)) {
                return;
            }
            DeviceInfo device = (DeviceInfo)patt0$temp;
            if (!this.curDevice.equals(device)) {
                this.curDevice = device;
                this.deviceManagerService.setCurrentDevice(device);
                ApplicationManager.getApplication().executeOnPooledThread(this::refresh);
            }
        });
        DeviceComboBoxItem[] deviceComboBoxItems = new DeviceComboBoxItem[]{DeviceComboBoxLabel.HARMONY_DEVICE, DeviceComboBoxLabel.NO_DEVICES};
        DeviceComboBoxModel deviceModel = new DeviceComboBoxModel(deviceComboBoxItems);
        this.deviceComboBox.setSelectedItem(DeviceComboBoxLabel.NO_DEVICES);
        this.deviceComboBox.setModel(deviceModel);
        DeviceMonitor deviceMonitor = DeviceMonitor.getInstance();
        this.deviceComboBox.setRenderer((ListCellRenderer<DeviceComboBoxItem>)((Object)new DeviceComboBoxCellRender()));
        if (this.deviceComboBox.getItemCount() > 0) {
            this.deviceComboBox.setSelectedIndex(0);
        }
        deviceMonitor.addDeviceListener(this.deviceComboBox);
    }

    private void refresh() {
        this.videoStreamConnectService.stopStream();
    }

    public void dispose() {
        DeviceMonitor.getInstance().removeDeviceListener(this.deviceComboBox);
    }

    @Generated
    public JPanel getContentPanel() {
        return this.contentPanel;
    }

    @Generated
    public VideoStreamConnectService getVideoStreamConnectService() {
        return this.videoStreamConnectService;
    }

    private /* synthetic */ void $$$setupUI$$$() {
        VideoPanel videoPanel;
        JPanel jPanel;
        JPanel jPanel2;
        this.contentPanel = jPanel2 = new JPanel();
        jPanel2.setLayout(new BorderLayout(0, 0));
        this.toolBarPanel = jPanel = new JPanel();
        jPanel.setLayout(new BorderLayout(0, 0));
        jPanel2.add((Component)jPanel, "North");
        JComboBox jComboBox = new JComboBox();
        this.deviceComboBox = jComboBox;
        jPanel.add(jComboBox, "Center");
        this.videoPanel = videoPanel = new VideoPanel();
        jPanel2.add((Component)videoPanel, "Center");
    }

    public /* synthetic */ JComponent $$$getRootComponent$$$() {
        return this.contentPanel;
    }
}


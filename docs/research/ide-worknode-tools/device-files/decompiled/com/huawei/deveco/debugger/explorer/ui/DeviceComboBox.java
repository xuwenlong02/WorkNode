/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ui.PopupMenuListenerAdapter
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceTypeEntry;
import com.huawei.deveco.debugger.explorer.ui.DeviceComboBoxCellRender;
import com.huawei.deveco.debugger.explorer.ui.DeviceFileExplorerEditor;
import com.huawei.deveco.debugger.explorer.ui.ListenerBuilder;
import com.huawei.deveco.debugger.explorer.ui.UIUtils;
import com.intellij.ui.PopupMenuListenerAdapter;
import java.util.ArrayList;
import java.util.List;
import javax.swing.DefaultComboBoxModel;
import javax.swing.JComboBox;
import javax.swing.event.PopupMenuEvent;
import javax.swing.event.PopupMenuListener;

public class DeviceComboBox
extends JComboBox<DeviceEntry> {
    private final List<DeviceEntry> deviceList = new ArrayList<DeviceEntry>();
    private final List<DeviceEntry> openHarmonyDeviceList = new ArrayList<DeviceEntry>();
    private final List<DeviceEntry> harmonyDeviceList = new ArrayList<DeviceEntry>();
    private DeviceFileExplorerEditor editor;

    public DeviceComboBox(DeviceFileExplorerEditor explorerEditor) {
        this.editor = explorerEditor;
        this.setRenderer(new DeviceComboBoxCellRender());
        this.addComponentListener(ListenerBuilder.getDeviceComboResizeListener(this));
        this.addPopupMenuListener((PopupMenuListener)new PopupMenuListenerAdapter(){

            public void popupMenuWillBecomeVisible(PopupMenuEvent e) {
                if (DeviceComboBox.this.deviceList == null || DeviceComboBox.this.deviceList.isEmpty()) {
                    return;
                }
                Object selectedItem = DeviceComboBox.this.getSelectedItem();
                DefaultComboBoxModel<DeviceEntry> newDataModel = new DefaultComboBoxModel<DeviceEntry>();
                newDataModel.addElement(DeviceTypeEntry.OPEN_HARMONY_DEVICE);
                if (DeviceComboBox.this.openHarmonyDeviceList.isEmpty()) {
                    newDataModel.addElement(DeviceTypeEntry.NO_OPEN_HARMONY_DEVICE);
                } else {
                    newDataModel.addAll(DeviceComboBox.this.openHarmonyDeviceList);
                }
                newDataModel.addElement(DeviceTypeEntry.HARMONY_DEVICE);
                if (DeviceComboBox.this.harmonyDeviceList.isEmpty()) {
                    newDataModel.addElement(DeviceTypeEntry.NO_HARMONY_DEVICE);
                } else {
                    newDataModel.addAll(DeviceComboBox.this.harmonyDeviceList);
                }
                if (selectedItem != null) {
                    newDataModel.setSelectedItem(selectedItem);
                }
                DeviceComboBox.this.setModel(newDataModel);
            }
        });
        this.addItemListener(event -> {
            if (event.getStateChange() != 1 || this.getSelectedItem() instanceof DeviceTypeEntry) {
                return;
            }
            explorerEditor.deviceChanged();
        });
    }

    protected void updateDevices(List<DeviceEntry> deviceEntryList) {
        this.deviceList.clear();
        this.openHarmonyDeviceList.clear();
        this.harmonyDeviceList.clear();
        if (deviceEntryList == null || deviceEntryList.isEmpty()) {
            UIUtils.runSyncInUIThread(() -> {
                this.setModel(new DefaultComboBoxModel());
                this.editor.updatePanel();
            });
            return;
        }
        this.deviceList.addAll(deviceEntryList);
        boolean isSelectDeviceOffline = true;
        Object selectedDevice = this.getSelectedItem();
        for (DeviceEntry deviceEntry : deviceEntryList) {
            if (deviceEntry.equals(selectedDevice)) {
                isSelectDeviceOffline = false;
            }
            if (deviceEntry.isHarmonyDevice()) {
                this.harmonyDeviceList.add(deviceEntry);
                continue;
            }
            this.openHarmonyDeviceList.add(deviceEntry);
        }
        if (!isSelectDeviceOffline) {
            return;
        }
        if (selectedDevice instanceof DeviceEntry) {
            DeviceEntry deviceEntry = (DeviceEntry)selectedDevice;
            deviceEntry.cancelOperation();
        }
        UIUtils.runSyncInUIThread(() -> {
            DefaultComboBoxModel<DeviceEntry> newDataModel = new DefaultComboBoxModel<DeviceEntry>();
            this.setModel(newDataModel);
            newDataModel.addElement(DeviceTypeEntry.OPEN_HARMONY_DEVICE);
            if (this.openHarmonyDeviceList.isEmpty()) {
                newDataModel.addElement(DeviceTypeEntry.NO_OPEN_HARMONY_DEVICE);
            } else {
                newDataModel.addAll(this.openHarmonyDeviceList);
            }
            newDataModel.addElement(DeviceTypeEntry.HARMONY_DEVICE);
            if (this.harmonyDeviceList.isEmpty()) {
                newDataModel.addElement(DeviceTypeEntry.NO_HARMONY_DEVICE);
            } else {
                newDataModel.addAll(this.harmonyDeviceList);
            }
            this.setSelectedItem(deviceEntryList.getFirst());
        });
    }
}


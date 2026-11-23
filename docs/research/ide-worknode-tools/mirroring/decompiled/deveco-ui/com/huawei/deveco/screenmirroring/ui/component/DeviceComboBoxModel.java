/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.screenmirroring.ui.component;

import com.huawei.deveco.screenmirroring.common.model.DeviceComboBoxItem;
import com.huawei.deveco.screenmirroring.common.model.DeviceComboBoxLabel;
import com.huawei.deveco.screenmirroring.common.model.DeviceInfo;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import javax.swing.DefaultComboBoxModel;

public class DeviceComboBoxModel
extends DefaultComboBoxModel<DeviceComboBoxItem> {
    private final List<DeviceInfo> harmonyDevices = new CopyOnWriteArrayList<DeviceInfo>();
    private final List<DeviceInfo> openHarmonyDevices = new CopyOnWriteArrayList<DeviceInfo>();
    private final List<DeviceInfo> allDevices = new CopyOnWriteArrayList<DeviceInfo>();

    public DeviceComboBoxModel(DeviceComboBoxItem[] deviceComboBoxItems) {
        super(deviceComboBoxItems);
    }

    public void addItem(DeviceInfo deviceInfo) {
        if (this.harmonyDevices.isEmpty() && this.getSize() > 0) {
            this.removeElementAt(this.getSize() - 1);
        }
        this.harmonyDevices.add(deviceInfo);
        this.addElement(deviceInfo);
        if (this.allDevices.isEmpty()) {
            this.setSelectedItem(deviceInfo);
        }
        this.allDevices.add(deviceInfo);
    }

    public void removeItemAt(int index) {
        DeviceComboBoxItem device = (DeviceComboBoxItem)this.getElementAt(index);
        this.removeElementAt(index);
        if (!(device instanceof DeviceInfo)) {
            return;
        }
        DeviceInfo deviceInfo = (DeviceInfo)device;
        if (this.harmonyDevices.contains(deviceInfo)) {
            this.harmonyDevices.remove(deviceInfo);
            if (this.harmonyDevices.isEmpty()) {
                this.addElement(DeviceComboBoxLabel.NO_DEVICES);
            }
        } else {
            this.openHarmonyDevices.remove(deviceInfo);
            if (this.openHarmonyDevices.isEmpty()) {
                this.insertElementAt(DeviceComboBoxLabel.NO_DEVICES, this.getIndexOf(DeviceComboBoxLabel.HARMONY_DEVICE));
            }
        }
        this.allDevices.remove(device);
        Object selectedItem = this.getSelectedItem();
        if (selectedItem instanceof DeviceInfo && !device.equals(selectedItem)) {
            return;
        }
        if (this.allDevices.isEmpty()) {
            this.setSelectedItem(DeviceComboBoxLabel.NO_DEVICES);
        } else {
            this.setSelectedItem(this.allDevices.getFirst());
        }
    }
}


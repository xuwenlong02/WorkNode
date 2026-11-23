/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.Icons;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceTypeEntry;
import com.huawei.deveco.debugger.explorer.ui.DeviceComboBox;
import com.huawei.deveco.debugger.explorer.ui.DeviceFileExplorerEditor;
import com.huawei.deveco.debugger.explorer.ui.FileNodeBuilder;
import com.huawei.deveco.debugger.explorer.ui.UIUtils;
import javax.swing.tree.DefaultMutableTreeNode;

public class DeviceOption {
    protected static void deviceSelectOption(DeviceFileExplorerEditor editor) {
        DeviceComboBox deviceCombo = editor.deviceCombo;
        if (null == deviceCombo) {
            return;
        }
        Object object = deviceCombo.getSelectedItem();
        if (!(object instanceof DeviceEntry)) {
            return;
        }
        DeviceEntry device = (DeviceEntry)object;
        DeviceEntry deviceEntry = editor.device;
        if (deviceEntry != null && deviceEntry.getId().equals(device.getId())) {
            return;
        }
        if (device instanceof DeviceTypeEntry) {
            for (int i = 0; i < deviceCombo.getItemCount(); ++i) {
                DeviceEntry deviceComboItemAt = (DeviceEntry)deviceCombo.getItemAt(i);
                if (null == deviceComboItemAt || deviceEntry == null || !deviceEntry.getId().equals(deviceComboItemAt.getId())) continue;
                deviceCombo.setSelectedIndex(i);
                return;
            }
        }
        device.setIsSandboxView(false);
        editor.device = device;
        editor.normalView.setIcon(Icons.NORMAL_VIEW_SELECTED);
        editor.sandboxView.setIcon(Icons.SANDBOX_VIEW);
        editor.sandboxFilterView.setIcon(Icons.SANDBOX_FILTER_VIEW);
        UIUtils.runInSingleThreadPool(() -> {
            DefaultMutableTreeNode root = FileNodeBuilder.getRootNode(device);
            UIUtils.runSyncInUIThread(() -> {
                editor.treeModel.setRoot(root);
                editor.treeModel.reload();
            });
        });
    }
}


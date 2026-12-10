/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.wm.ToolWindow
 *  lombok.Generated
 */
package com.huawei.deveco.screenmirroring.ui.window;

import com.huawei.deveco.screenmirroring.ui.main.ScreenMirroringPanel;
import com.huawei.deveco.screenmirroring.ui.window.BaseWindow;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.wm.ToolWindow;
import java.awt.BorderLayout;
import lombok.Generated;

public class ScreenMirroringWindow
extends BaseWindow
implements Disposable {
    private static final Logger LOG = Logger.getInstance(ScreenMirroringWindow.class);
    private ScreenMirroringPanel screenMirroringPanel;

    public ScreenMirroringWindow(Project project) {
        super(project);
    }

    @Override
    public void initWindow(ToolWindow window) {
        this.setLayout(new BorderLayout());
        this.screenMirroringPanel = new ScreenMirroringPanel(this.project);
        this.add(this.screenMirroringPanel.getContentPanel(), "Center");
        Disposer.register((Disposable)this, (Disposable)this.screenMirroringPanel);
    }

    public void dispose() {
        if (this.screenMirroringPanel != null) {
            this.screenMirroringPanel = null;
        }
    }

    @Generated
    public ScreenMirroringPanel getScreenMirroringPanel() {
        return this.screenMirroringPanel;
    }
}


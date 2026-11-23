/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.wm.ToolWindow
 *  com.intellij.ui.components.JBLoadingPanel
 *  lombok.Generated
 */
package com.huawei.deveco.screenmirroring.ui.window;

import com.intellij.openapi.Disposable;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.wm.ToolWindow;
import com.intellij.ui.components.JBLoadingPanel;
import java.awt.BorderLayout;
import java.awt.LayoutManager;
import lombok.Generated;

public abstract class BaseWindow
extends JBLoadingPanel {
    protected Project project = null;

    protected BaseWindow(Project project) {
        super((LayoutManager)new BorderLayout(), (Disposable)project);
        this.project = project;
    }

    abstract void initWindow(ToolWindow var1);

    @Generated
    public Project getProject() {
        return this.project;
    }
}


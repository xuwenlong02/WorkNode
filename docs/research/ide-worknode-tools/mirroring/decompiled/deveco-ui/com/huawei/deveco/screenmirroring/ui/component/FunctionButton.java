/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.actionSystem.AnAction
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.screenmirroring.ui.component;

import com.huawei.deveco.screenmirroring.common.configuration.ConnectionState;
import com.huawei.deveco.screenmirroring.ui.component.VideoPanel;
import com.intellij.openapi.actionSystem.AnAction;
import com.intellij.openapi.actionSystem.AnActionEvent;
import javax.swing.Icon;
import org.jetbrains.annotations.NotNull;

public class FunctionButton
extends AnAction {
    private final VideoPanel videoPanel;
    private final Runnable task;

    public FunctionButton(String text, VideoPanel videoPanel, Icon icon, Runnable task) {
        super(text, null, icon);
        this.videoPanel = videoPanel;
        this.task = task;
    }

    public void actionPerformed(@NotNull AnActionEvent anActionEvent) {
        if (anActionEvent == null) {
            FunctionButton.$$$reportNull$$$0(0);
        }
        this.task.run();
    }

    public void update(@NotNull AnActionEvent event) {
        if (event == null) {
            FunctionButton.$$$reportNull$$$0(1);
        }
        event.getPresentation().setEnabled(this.videoPanel.getConnectionState() == ConnectionState.CONNECTED);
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
        objectArray2[1] = "com/huawei/deveco/screenmirroring/ui/component/FunctionButton";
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


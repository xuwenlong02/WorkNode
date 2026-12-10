/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.wm.ToolWindow
 *  com.intellij.openapi.wm.ToolWindowFactory
 *  com.intellij.ui.NewUI
 *  com.intellij.ui.content.ContentFactory
 *  com.intellij.ui.content.ContentManager
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.screenmirroring.ui.window;

import com.huawei.deveco.screenmirroring.common.configuration.Constants;
import com.huawei.deveco.screenmirroring.common.configuration.Icons;
import com.huawei.deveco.screenmirroring.ui.window.ScreenMirroringWindow;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.wm.ToolWindow;
import com.intellij.openapi.wm.ToolWindowFactory;
import com.intellij.ui.NewUI;
import com.intellij.ui.content.ContentFactory;
import com.intellij.ui.content.ContentManager;
import javax.swing.Icon;
import javax.swing.JComponent;
import org.jetbrains.annotations.NotNull;

public class ScreenMirroringWindowFactory
implements ToolWindowFactory {
    private static final Logger LOGGER = Logger.getInstance(ScreenMirroringWindowFactory.class);

    public void createToolWindowContent(@NotNull Project project, @NotNull ToolWindow toolWindow) {
        if (project == null) {
            ScreenMirroringWindowFactory.$$$reportNull$$$0(0);
        }
        if (toolWindow == null) {
            ScreenMirroringWindowFactory.$$$reportNull$$$0(1);
        }
        ContentFactory factory = ContentFactory.getInstance();
        ContentManager manager = toolWindow.getContentManager();
        ScreenMirroringWindow screenMirroringWindow = new ScreenMirroringWindow(project);
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            screenMirroringWindow.initWindow(toolWindow);
            ApplicationManager.getApplication().invokeLater(() -> manager.addContent(factory.createContent((JComponent)((Object)screenMirroringWindow), "", false)));
        });
    }

    public void init(@NotNull ToolWindow toolWindow) {
        if (toolWindow == null) {
            ScreenMirroringWindowFactory.$$$reportNull$$$0(2);
        }
        toolWindow.setStripeTitle(Constants.SCREEN_MIRRORING_WINDOW_NAME);
        super.init(toolWindow);
        ApplicationManager.getApplication().invokeLater(() -> toolWindow.setAvailable(true));
    }

    public boolean shouldBeAvailable(@NotNull Project project) {
        if (project == null) {
            ScreenMirroringWindowFactory.$$$reportNull$$$0(3);
        }
        return false;
    }

    public Icon getIcon() {
        if (NewUI.isEnabled()) {
            return Icons.SCREEN_MIRRORING_NEW_UI;
        }
        return Icons.SCREEN_MIRRORING;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "project";
                break;
            }
            case 1: 
            case 2: {
                objectArray2 = objectArray3;
                objectArray3[0] = "toolWindow";
                break;
            }
        }
        objectArray2[1] = "com/huawei/deveco/screenmirroring/ui/window/ScreenMirroringWindowFactory";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "createToolWindowContent";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[2] = "init";
                break;
            }
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "shouldBeAvailable";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


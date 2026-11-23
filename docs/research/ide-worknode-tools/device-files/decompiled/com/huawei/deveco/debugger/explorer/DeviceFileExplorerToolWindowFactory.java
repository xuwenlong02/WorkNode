/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl
 *  com.intellij.ide.BrowserUtil
 *  com.intellij.idea.ActionsBundle
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.actionSystem.AnAction
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  com.intellij.openapi.actionSystem.DataProvider
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.project.DumbAware
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.wm.ToolWindow
 *  com.intellij.openapi.wm.ToolWindowFactory
 *  com.intellij.openapi.wm.ex.ToolWindowManagerListener
 *  com.intellij.ui.content.Content
 *  com.intellij.ui.content.ContentManager
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer;

import com.huawei.deveco.common.url.service.HelpUrlPathServiceImpl;
import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import com.huawei.deveco.debugger.explorer.Icons;
import com.huawei.deveco.debugger.explorer.TraceHelp;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.ui.DeviceComboBox;
import com.huawei.deveco.debugger.explorer.ui.DeviceFileExplorerEditor;
import com.huawei.deveco.debugger.explorer.ui.DeviceMonitor;
import com.huawei.deveco.debugger.explorer.ui.UIUtils;
import com.intellij.ide.BrowserUtil;
import com.intellij.idea.ActionsBundle;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.actionSystem.AnAction;
import com.intellij.openapi.actionSystem.AnActionEvent;
import com.intellij.openapi.actionSystem.DataProvider;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.project.DumbAware;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.wm.ToolWindow;
import com.intellij.openapi.wm.ToolWindowFactory;
import com.intellij.openapi.wm.ex.ToolWindowManagerListener;
import com.intellij.ui.content.Content;
import com.intellij.ui.content.ContentManager;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Map;
import javax.swing.JComboBox;
import javax.swing.JComponent;
import org.jetbrains.annotations.NotNull;

public class DeviceFileExplorerToolWindowFactory
implements DumbAware,
ToolWindowFactory,
ToolWindowManagerListener {
    public static final String TOOL_WINDOW_ID = ExplorerMessageBundle.message("device.file.browser.title", new Object[0]);
    private static final String HELP_INFO = ActionsBundle.message((String)"action.HelpTopics.description", (Object[])new Object[0]);
    private static Map<Project, DeviceFileExplorerEditor> explorerEditorMap = new HashMap<Project, DeviceFileExplorerEditor>();

    public void createToolWindowContent(@NotNull Project project, @NotNull ToolWindow toolWindow) {
        if (project == null) {
            DeviceFileExplorerToolWindowFactory.$$$reportNull$$$0(0);
        }
        if (toolWindow == null) {
            DeviceFileExplorerToolWindowFactory.$$$reportNull$$$0(1);
        }
        toolWindow.setIcon(Icons.DEVICE_EXPLORER);
        toolWindow.setAvailable(true);
        toolWindow.setToHideOnEmptyContent(true);
        toolWindow.setTitle(TOOL_WINDOW_ID);
        project.getMessageBus().connect().subscribe(ToolWindowManagerListener.TOPIC, (Object)this);
        DeviceFileExplorerEditor editor = new DeviceFileExplorerEditor(project, toolWindow);
        explorerEditorMap.put(project, editor);
        editor.initFileNameTree();
        ContentManager contentManager = toolWindow.getContentManager();
        Content toolWindowContent = contentManager.getFactory().createContent((JComponent)editor.getPanel(), "", false);
        contentManager.addContent(toolWindowContent);
        contentManager.addDataProvider((DataProvider)editor);
        editor.updatePanel();
        TraceHelp.traceStartFileExplorer(project, System.currentTimeMillis());
        ArrayList<HelpButtonAction> actions = new ArrayList<HelpButtonAction>();
        actions.add(new HelpButtonAction());
        toolWindow.setTitleActions(actions);
        Disposer.register((Disposable)toolWindow.getDisposable(), () -> {
            explorerEditorMap.remove(project);
            UIUtils.clearTreeExpand(project);
            JComboBox<DeviceEntry> patt0$temp = editor.getDeviceCombo();
            if (patt0$temp instanceof DeviceComboBox) {
                DeviceComboBox deviceComboBox = (DeviceComboBox)patt0$temp;
                DeviceMonitor.stopDeviceMonitor(deviceComboBox);
            }
            Disposer.dispose((Disposable)editor);
        });
    }

    public void toolWindowShown(@NotNull ToolWindow toolWindow) {
        if (toolWindow == null) {
            DeviceFileExplorerToolWindowFactory.$$$reportNull$$$0(2);
        }
        if (TOOL_WINDOW_ID.equals(toolWindow.getId())) {
            toolWindow.getComponent().requestFocusInWindow();
        }
    }

    public static DeviceFileExplorerEditor getExplorerEditor(Project project) {
        return explorerEditorMap.get(project);
    }

    public void init(@NotNull ToolWindow toolWindow) {
        if (toolWindow == null) {
            DeviceFileExplorerToolWindowFactory.$$$reportNull$$$0(3);
        }
        toolWindow.setStripeTitle(TOOL_WINDOW_ID);
        super.init(toolWindow);
        ApplicationManager.getApplication().invokeLater(() -> toolWindow.setAvailable(true));
    }

    public boolean shouldBeAvailable(@NotNull Project project) {
        if (project == null) {
            DeviceFileExplorerToolWindowFactory.$$$reportNull$$$0(4);
        }
        return false;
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
            case 2: 
            case 3: {
                objectArray2 = objectArray3;
                objectArray3[0] = "toolWindow";
                break;
            }
        }
        objectArray2[1] = "com/huawei/deveco/debugger/explorer/DeviceFileExplorerToolWindowFactory";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "createToolWindowContent";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[2] = "toolWindowShown";
                break;
            }
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "init";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[2] = "shouldBeAvailable";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }

    private static class HelpButtonAction
    extends AnAction {
        public HelpButtonAction() {
            super(HELP_INFO, HELP_INFO, Icons.HELP_ICON);
        }

        public void actionPerformed(@NotNull AnActionEvent event) {
            if (event == null) {
                HelpButtonAction.$$$reportNull$$$0(0);
            }
            BrowserUtil.browse((String)HelpUrlPathServiceImpl.getInstance().getDevelopUrl("file.explorer.help.url"));
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "event", "com/huawei/deveco/debugger/explorer/DeviceFileExplorerToolWindowFactory$HelpButtonAction", "actionPerformed"));
        }
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.CommonBundle
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.DialogWrapper
 *  com.intellij.openapi.ui.DialogWrapper$DialogWrapperAction
 *  com.intellij.openapi.util.NlsContexts$Label
 *  com.intellij.ui.components.JBLabel
 *  com.intellij.util.ui.JBFont
 *  com.intellij.util.ui.JBUI$Borders
 *  com.intellij.util.ui.JBUI$Panels
 *  org.jetbrains.annotations.NonNls
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.hos.login.ui;

import com.huawei.deveco.hos.login.resource.I18nBundle;
import com.huawei.deveco.hos.login.service.HiAiLogOut;
import com.huawei.deveco.hos.login.task.LogoutTask;
import com.huawei.deveco.hos.login.ui.LoggedPanel;
import com.huawei.deveco.hos.login.web.HttpRequestListener;
import com.intellij.CommonBundle;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.DialogWrapper;
import com.intellij.openapi.util.NlsContexts;
import com.intellij.ui.components.JBLabel;
import com.intellij.util.ui.JBFont;
import com.intellij.util.ui.JBUI;
import java.awt.Component;
import java.awt.event.ActionEvent;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.Future;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import javax.swing.Box;
import javax.swing.JComponent;
import javax.swing.border.Border;
import org.jetbrains.annotations.NonNls;
import org.jetbrains.annotations.Nullable;

public class LogoutDialog
extends DialogWrapper {
    private static final Logger LOG = Logger.getInstance(LoggedPanel.class);
    private static final HashMap<Project, HiAiLogOut> HASH_MAP = new HashMap();
    private static final int CAPACITY = 100;
    private static final int CORE_POOL_SIZE = 5;
    private static final long KEEP_ALIVE_TIME = 0L;
    private static final HttpRequestListener HTTP_REQUEST_LISTENER = new HttpRequestListener(){

        @Override
        public void requestStart() {
        }

        @Override
        public void requestSuccessed(Object object) {
            LOG.info("logout success");
        }

        @Override
        public void requestFaild(String message) {
            LOG.info("logout failed");
        }
    };
    private static HiAiLogOut hiAILogOut;
    private static Project hiaiProject;
    private final ThreadPoolExecutor executorService = new ThreadPoolExecutor(5, 5, 0L, TimeUnit.MILLISECONDS, new LinkedBlockingQueue<Runnable>(100));
    private final Project project;

    public LogoutDialog(Project project) {
        super(project, false);
        this.project = project;
        this.setResizable(false);
        this.initPanel();
        this.setModal(true);
        this.init();
    }

    public static void outLogin(HiAiLogOut logOut, Project project) {
        hiAILogOut = logOut;
        hiaiProject = project;
        HASH_MAP.put(hiaiProject, hiAILogOut);
    }

    public static void unregisterToolWindows() {
        LOG.info("unregisterToolWindows initialization");
    }

    @Nullable
    protected JComponent createCenterPanel() {
        Box box = this.getText();
        box.setBorder((Border)JBUI.Borders.empty((int)20, (int)50, (int)0, (int)70));
        return JBUI.Panels.simplePanel().addToCenter((Component)box);
    }

    protected void createDefaultActions() {
        super.createDefaultActions();
        this.myOKAction = new DialogWrapper.DialogWrapperAction(CommonBundle.getOkButtonText()){
            {
                this.putValue("DefaultAction", Boolean.TRUE);
            }

            protected void doAction(ActionEvent event) {
                LogoutDialog.this.onOK();
            }
        };
    }

    @NonNls
    private Box getText() {
        Box lines = Box.createVerticalBox();
        this.addLine(lines, I18nBundle.message("LOGIN_QA_QUESTION", new Object[0]));
        LogoutDialog.addEmptyLine(lines);
        return lines;
    }

    private void addLine(JComponent panel, @NlsContexts.Label String text, JBFont font) {
        JBLabel label = new JBLabel(text).withFont(font);
        panel.add((Component)label);
    }

    private void addLine(JComponent panel, @NlsContexts.Label String text) {
        this.addLine(panel, text, LogoutDialog.getDefaultTextFont());
    }

    private static void addEmptyLine(Box box) {
        box.add(Box.createVerticalStrut(18));
    }

    private static JBFont getDefaultTextFont() {
        return JBFont.medium();
    }

    private void initPanel() {
        this.setTitle(I18nBundle.message("LOGIN_CONFIRM_QUIT", new Object[0]));
    }

    private void onOK() {
        LogoutTask logoutTask = new LogoutTask(HTTP_REQUEST_LISTENER, this.project);
        Future<?> submit = this.executorService.submit(logoutTask);
        if (submit != null && submit.isCancelled()) {
            LOG.info("logout task is cancelled");
        }
        for (Map.Entry<Project, HiAiLogOut> projectHiAILogOutEntry : HASH_MAP.entrySet()) {
            HiAiLogOut logOut = projectHiAILogOutEntry.getValue();
            if (logOut == null) continue;
            logOut.getLogOut();
        }
        this.close(0);
    }
}


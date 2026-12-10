/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.intellij.openapi.actionSystem.ActionUpdateThread
 *  com.intellij.openapi.actionSystem.AnAction
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  com.intellij.openapi.actionSystem.PlatformDataKeys
 *  com.intellij.openapi.actionSystem.RightAlignedToolbarAction
 *  com.intellij.openapi.project.DumbAware
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.popup.JBPopupFactory
 *  com.intellij.openapi.wm.ex.WindowManagerEx
 *  com.intellij.ui.awt.RelativePoint
 *  com.intellij.util.ui.UIUtil
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.hos.login.action;

import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.LogSubject;
import com.huawei.deveco.hos.login.LogoutObserver;
import com.huawei.deveco.hos.login.resource.I18nBundle;
import com.huawei.deveco.hos.login.service.HiAiLoginService;
import com.huawei.deveco.hos.login.service.RefreshTokenService;
import com.huawei.deveco.hos.login.ui.LoggedPanel;
import com.huawei.deveco.hos.login.ui.LoginPanel;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.hos.login.util.Icons;
import com.intellij.openapi.actionSystem.ActionUpdateThread;
import com.intellij.openapi.actionSystem.AnAction;
import com.intellij.openapi.actionSystem.AnActionEvent;
import com.intellij.openapi.actionSystem.PlatformDataKeys;
import com.intellij.openapi.actionSystem.RightAlignedToolbarAction;
import com.intellij.openapi.project.DumbAware;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.popup.JBPopupFactory;
import com.intellij.openapi.wm.ex.WindowManagerEx;
import com.intellij.ui.awt.RelativePoint;
import com.intellij.util.ui.UIUtil;
import java.awt.Component;
import java.awt.Point;
import java.awt.Rectangle;
import javax.swing.Icon;
import javax.swing.JComponent;
import org.jetbrains.annotations.NotNull;

public class UserCenterAction
extends AnAction
implements DumbAware,
RightAlignedToolbarAction {
    public UserCenterAction() {
        this(I18nBundle.message("LOGIN_TITLE_SIGN_IN", new Object[0]), "", UIUtil.isUnderDarcula() ? Icons.AI_LOGIN_BEFORE_LIGHT : Icons.AI_LOGIN_BEFORE);
    }

    public UserCenterAction(String text, String description, Icon icon) {
        super(text, description, icon);
    }

    public void update(AnActionEvent anActionEvent) {
        if (HiAiLoginService.getLoginFlag().booleanValue()) {
            this.setLoginInfo(anActionEvent, LoginAccount.getInstance().getHdxhdxwv(), Icons.AI_LOGIN_AFTER_LIGHT, Icons.AI_LOGIN_AFTER);
        } else {
            this.setLoginInfo(anActionEvent, I18nBundle.message("LOGIN_TITLE_SIGN_IN", new Object[0]), Icons.AI_LOGIN_BEFORE_LIGHT, Icons.AI_LOGIN_BEFORE);
        }
    }

    @NotNull
    public ActionUpdateThread getActionUpdateThread() {
        ActionUpdateThread actionUpdateThread = ActionUpdateThread.BGT;
        if (actionUpdateThread == null) {
            UserCenterAction.$$$reportNull$$$0(0);
        }
        return actionUpdateThread;
    }

    private void setLoginInfo(AnActionEvent anActionEvent, String loginTitleSignIn, Icon aiLoginBeforeLight, Icon aiLoginBefore) {
        anActionEvent.getPresentation().setText(loginTitleSignIn);
        anActionEvent.getPresentation().setIcon(UIUtil.isUnderDarcula() ? aiLoginBeforeLight : aiLoginBefore);
    }

    public void actionPerformed(AnActionEvent anActionEvent) {
        Project project = (Project)anActionEvent.getData(PlatformDataKeys.PROJECT);
        if (project == null) {
            CommonUtils.showProjectDisposedTip();
            return;
        }
        if (project.isDisposed()) {
            CommonUtils.showProjectDisposedTip();
            return;
        }
        Rectangle rectangle = WindowManagerEx.getInstanceEx().getMostRecentFocusedWindow().getBounds();
        if (!HiAiLoginService.getLoginFlag().booleanValue()) {
            LoginPanel loginDialog = new LoginPanel(project);
            LogSubject.addLogoutObserver(new MyLogoutObserver(), project);
            this.showPopUpWindow(anActionEvent, rectangle, loginDialog);
        } else {
            if (LoginAccount.getInstance().isRealName()) {
                RefreshTokenService.getInstance().refresh(project, false);
            }
            LoggedPanel loggedDialog = new LoggedPanel(project);
            this.showPopUpWindow(anActionEvent, rectangle, loggedDialog);
        }
    }

    private void showPopUpWindow(AnActionEvent anActionEvent, Rectangle rectangle, JComponent loginDialog) {
        if (anActionEvent.getInputEvent() == null) {
            JBPopupFactory.getInstance().createComponentPopupBuilder(loginDialog, null).setCancelOnWindowDeactivation(true).createPopup().show(new RelativePoint(new Point(rectangle.width, 54)));
            return;
        }
        Object object = anActionEvent.getInputEvent().getSource();
        if (object instanceof JComponent) {
            JBPopupFactory.getInstance().createComponentPopupBuilder(loginDialog, null).setCancelOnWindowDeactivation(true).createPopup().showUnderneathOf((Component)((JComponent)object));
        }
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", "com/huawei/deveco/hos/login/action/UserCenterAction", "getActionUpdateThread"));
    }

    private static class MyLogoutObserver
    implements LogoutObserver {
        private MyLogoutObserver() {
        }

        @Override
        public void logout() {
        }
    }
}


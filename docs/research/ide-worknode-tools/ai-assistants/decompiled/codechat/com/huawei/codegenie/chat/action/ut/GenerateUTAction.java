/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.exception.ExceptionCaptureUtil
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.huawei.codegenie.common.login.LoginService
 *  com.huawei.codegenie.common.util.NotificationUtil
 *  com.huawei.codegenie.common.util.PluginInfoUtils
 *  com.huawei.codegenie.common.util.VersionUtil
 *  com.intellij.notification.NotificationAction
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  com.intellij.openapi.actionSystem.CommonDataKeys
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.editor.Editor
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.psi.PsiFile
 *  lombok.Generated
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.action.ut;

import com.huawei.codegenie.chat.action.ChatBaseAction;
import com.huawei.codegenie.chat.action.ut.UTActionHandler;
import com.huawei.codegenie.chat.common.enums.MenuTaskEnum;
import com.huawei.codegenie.chat.components.ChatMessageManager;
import com.huawei.codegenie.chat.ut.UTCodeInspector;
import com.huawei.codegenie.chat.util.ChatAvailableUtil;
import com.huawei.codegenie.chat.util.ChatMessageUtil;
import com.huawei.codegenie.chat.util.LoginStatusChangedHandler;
import com.huawei.codegenie.common.exception.ExceptionCaptureUtil;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.common.login.LoginService;
import com.huawei.codegenie.common.util.NotificationUtil;
import com.huawei.codegenie.common.util.PluginInfoUtils;
import com.huawei.codegenie.common.util.VersionUtil;
import com.intellij.notification.NotificationAction;
import com.intellij.openapi.actionSystem.AnActionEvent;
import com.intellij.openapi.actionSystem.CommonDataKeys;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.psi.PsiFile;
import java.lang.reflect.InvocationTargetException;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import lombok.Generated;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class GenerateUTAction
extends ChatBaseAction {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(GenerateUTAction.class);
    private static final Set<String> SUPPORT_LANGUAGES = new HashSet<String>(List.of("arkts"));
    protected MenuTaskEnum menuTaskEnum;
    private Map<String, UTActionHandler> handlerMap = new HashMap<String, UTActionHandler>(){
        {
            this.put("default", new UTActionHandler());
        }
    };
    private UTActionHandler handler;

    public GenerateUTAction() {
        super(I18nBundle.message((String)"generate.ut.action.text", (Object[])new Object[0]));
        this.addArkTSUTActionHandler();
    }

    public void beforeUpdateMenuTaskEnum() {
        this.menuTaskEnum = MenuTaskEnum.UT;
    }

    private void addArkTSUTActionHandler() {
        try {
            Class<?> clazz = Class.forName("com.huawei.codegenie.chat.action.ut.ArkTSUTActionHandler");
            if (UTActionHandler.class.isAssignableFrom(clazz)) {
                Object instance = clazz.getDeclaredConstructor(new Class[0]).newInstance(new Object[0]);
                if (instance instanceof UTActionHandler) {
                    UTActionHandler arkTSUTActionHandler = (UTActionHandler)instance;
                    this.handlerMap.put("arkts", arkTSUTActionHandler);
                    this.handlerMap.put("typescript", arkTSUTActionHandler);
                    this.handlerMap.put("javascript", arkTSUTActionHandler);
                } else {
                    log.warn("The instantiated object is not an instance of UTActionHandler.");
                }
            } else {
                log.warn("The class is not assignable to UTActionHandler.");
            }
        }
        catch (InstantiationException e) {
            log.warn("Failed to instantiate ArkTSUTActionHandler: {}", (Object)e.getMessage());
        }
        catch (InvocationTargetException e) {
            log.warn("Invocation target exception for ArkTSUTActionHandler: {}", (Object)e.getMessage());
        }
        catch (IllegalAccessException e) {
            log.warn("Illegal access exception for ArkTSUTActionHandler: {}", (Object)e.getMessage());
        }
        catch (NoSuchMethodException e) {
            log.warn("No such method exception for ArkTSUTActionHandler: {}", (Object)e.getMessage());
        }
        catch (ClassNotFoundException e) {
            log.warn("Failed to find ArkTSUTActionHandler class: {}", (Object)e.getMessage());
        }
    }

    @Override
    public void update(@NotNull AnActionEvent e) {
        if (e == null) {
            GenerateUTAction.$$$reportNull$$$0(0);
        }
        if (VersionUtil.isInternal()) {
            e.getPresentation().setEnabledAndVisible(false);
            return;
        }
        Project project = e.getProject();
        if (project == null) {
            e.getPresentation().setVisible(false);
            return;
        }
        String language = ChatAvailableUtil.getLanguageByActionEvent(e);
        if (!SUPPORT_LANGUAGES.contains(language)) {
            e.getPresentation().setEnabled(false);
        }
        if (!this.isUTEnable(e)) {
            e.getPresentation().setEnabled(false);
        }
        if (ChatMessageManager.getInstance(project).isInit() && !ChatMessageManager.getInstance(project).isDone()) {
            e.getPresentation().setEnabled(false);
        }
        ChatMessageManager.getInstance(project).resetPreviewTextDetail();
        this.updateByCountry(e);
    }

    public void actionPerformed(@NotNull AnActionEvent e) {
        if (e == null) {
            GenerateUTAction.$$$reportNull$$$0(1);
        }
        this.beforeUpdateMenuTaskEnum();
        Project project = e.getProject();
        if (project == null) {
            return;
        }
        String language = ChatAvailableUtil.getLanguageByActionEvent(e);
        if (!SUPPORT_LANGUAGES.contains(language)) {
            return;
        }
        if (!this.isUTEnable(e)) {
            return;
        }
        this.handler = this.handlerMap.getOrDefault(ChatAvailableUtil.getLanguageByActionEvent(e), this.handlerMap.get("default"));
        if (!ChatMessageManager.getInstance(project).isEnterFromWebView() && !this.handler.update(e, this.menuTaskEnum)) {
            NotificationUtil.info((Project)project, (String)PluginInfoUtils.getPluginName(), (String)I18nBundle.message((String)"ut.availability.unsupported.file", (Object[])new Object[0]), null);
            return;
        }
        if (!LoginService.getInstance().checkLogin(project)) {
            NotificationAction action = LoginStatusChangedHandler.getNotificationAction(project, I18nBundle.message((String)"login.quick.title", (Object[])new Object[0]));
            LoginService.getInstance().showLoginTip(project, I18nBundle.message((String)"login.chat.tip.info", (Object[])new Object[]{PluginInfoUtils.getPluginName()}), action);
            return;
        }
        if (ChatMessageManager.getInstance(project).isInit() && !ChatMessageManager.getInstance(project).isDone()) {
            return;
        }
        this.handler = this.handlerMap.getOrDefault(ChatAvailableUtil.getLanguageByActionEvent(e), this.handlerMap.get("default"));
        if (!this.handler.checkAvailability(e, project)) {
            return;
        }
        VirtualFile virtualFile = (VirtualFile)CommonDataKeys.VIRTUAL_FILE.getData(e.getDataContext());
        if (virtualFile != null && virtualFile.isDirectory()) {
            this.handler.processForDir(e, project, virtualFile);
            return;
        }
        ApplicationManager.getApplication().invokeLater(() -> {
            ChatMessageUtil.showChatToolWindow(project);
            String selectedText = this.getSelectText(e);
            if (StringUtil.isEmpty((String)selectedText)) {
                this.handler.processForClick(e, project);
            } else {
                ChatMessageManager.getInstance(project).setPreviewTextDetail(this.getContextTextDetail(e));
                this.handler.processForSelected(e, project);
            }
        });
    }

    private boolean isUTEnable(AnActionEvent event) {
        Editor editor = (Editor)event.getData(CommonDataKeys.EDITOR);
        PsiFile psiFile = (PsiFile)event.getData(CommonDataKeys.PSI_FILE);
        if (editor == null || psiFile == null) {
            return false;
        }
        return (Boolean)ExceptionCaptureUtil.executeWithExceptionHandling(() -> UTCodeInspector.inspectSelection(editor, psiFile).isValid(), (Object)false, (String)"UT inspect fail");
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        objectArray2[0] = "e";
        objectArray2[1] = "com/huawei/codegenie/chat/action/ut/GenerateUTAction";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "update";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "actionPerformed";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


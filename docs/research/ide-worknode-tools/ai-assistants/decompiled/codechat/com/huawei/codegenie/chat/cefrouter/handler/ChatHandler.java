/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.codegenie.common.deveco.login.TokenManager
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.huawei.codegenie.common.jcefcallback.NotifyCallback
 *  com.huawei.codegenie.common.login.LoginService
 *  com.huawei.codegenie.common.statusbar.PluginStatus
 *  com.huawei.codegenie.common.util.I18nUtil
 *  com.huawei.codegenie.common.util.NotificationUtil
 *  com.huawei.codegenie.common.util.PluginInfoUtils
 *  com.huawei.codegenie.common.util.UiUtils
 *  com.huawei.codegenie.common.util.VersionUtil
 *  com.huawei.codegenie.infrastructure.utils.ThreadUtil
 *  com.huawei.deveco.intelligent.handle.components.IntellijCmdExecutor
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.registry.Registry
 *  com.intellij.openapi.util.text.StringUtil
 *  lombok.Generated
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.cefrouter.handler;

import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.chat.cefrouter.scanner.Handler;
import com.huawei.codegenie.chat.cefrouter.scanner.RequestMapping;
import com.huawei.codegenie.chat.common.enums.ActionTypeEnum;
import com.huawei.codegenie.chat.common.enums.CodegenieMessagePostType;
import com.huawei.codegenie.chat.compilefix.CompileFixService;
import com.huawei.codegenie.chat.components.ChatMessageManager;
import com.huawei.codegenie.chat.components.ChatMessageService;
import com.huawei.codegenie.chat.components.helper.VoteHelper;
import com.huawei.codegenie.chat.inline.InlineChatService;
import com.huawei.codegenie.chat.model.InitConfigData;
import com.huawei.codegenie.chat.service.FontService;
import com.huawei.codegenie.chat.service.ServiceWidgetService;
import com.huawei.codegenie.chat.util.AICodeConfig;
import com.huawei.codegenie.chat.util.ChatMessageUtil;
import com.huawei.codegenie.chat.util.LoginStatusChangedHandler;
import com.huawei.codegenie.chat.util.Response;
import com.huawei.codegenie.common.deveco.login.TokenManager;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.common.jcefcallback.NotifyCallback;
import com.huawei.codegenie.common.login.LoginService;
import com.huawei.codegenie.common.statusbar.PluginStatus;
import com.huawei.codegenie.common.util.I18nUtil;
import com.huawei.codegenie.common.util.NotificationUtil;
import com.huawei.codegenie.common.util.PluginInfoUtils;
import com.huawei.codegenie.common.util.UiUtils;
import com.huawei.codegenie.common.util.VersionUtil;
import com.huawei.codegenie.infrastructure.utils.ThreadUtil;
import com.huawei.deveco.intelligent.handle.components.IntellijCmdExecutor;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.registry.Registry;
import com.intellij.openapi.util.text.StringUtil;
import lombok.Generated;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Handler
public class ChatHandler {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ChatHandler.class);
    private static final int DELAY_REPAINT_UI = 100;
    private static final boolean IS_JCEF_OUT_OF_PROCESS = Registry.is((String)"ide.browser.jcef.out-of-process.enabled");

    @RequestMapping(value="addFreeTextQuestion")
    public static void addFreeTextQuestion(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(0);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(1);
        }
        log.info("chat answer question");
        ChatMessageManager.getInstance(myProject).addQuestion(jsonObjectMessage);
        callback.success(Response.success());
    }

    @RequestMapping(value="clearConversation")
    public static void clearConversation(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(2);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(3);
        }
        log.info("chat clear conversation");
        ChatMessageManager.getInstance(myProject).clearConversation();
        CompileFixService compileFixService = CompileFixService.getInstance(myProject);
        if (compileFixService != null && compileFixService.getSocketClient() != null) {
            compileFixService.onAbort();
        }
        callback.success(Response.success());
    }

    @RequestMapping(value="copyText")
    public static void copyText(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(4);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(5);
        }
        log.info("chat copy code");
        String copiedText = jsonObjectMessage.getString("value");
        ChatMessageManager.getInstance(myProject).copyText(copiedText);
        callback.success(Response.success());
    }

    @RequestMapping(value="getGenerateDT")
    public static void getGenerateDT(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(6);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(7);
        }
        log.info("chat show select GET_GENERATE_DT");
        ChatMessageService.getInstance().showDTMethodDialog(myProject);
        callback.success(Response.success());
    }

    @RequestMapping(value="getInitConfigInfo")
    public static void getInitConfigInfo(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(8);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(9);
        }
        log.info("chat show select text getInitPagePng");
        InitConfigData pngData = new InitConfigData();
        pngData.setLocale(I18nUtil.getLocaleLanguage());
        pngData.setPluginVersion(PluginInfoUtils.getPluginVersion());
        pngData.setEnv(AICodeConfig.get("environment"));
        pngData.setVersionType(VersionUtil.getVersionType());
        pngData.setColorTheme(UiUtils.getThemeColor());
        callback.success(Response.success(pngData));
    }

    @RequestMapping(value="getThreatFunction")
    public static void getThreatFunction(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(10);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(11);
        }
        log.info("chat show select GET_THREAT_FUNCTION");
        ChatMessageService.getInstance().pushDangerousFunctionList(myProject, jsonObjectMessage.getString("value"), jsonObjectMessage);
        callback.success(Response.success());
    }

    @RequestMapping(value="getUpdateStep")
    public static void getUpdateStep(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(12);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(13);
        }
        log.info("chat show select GET_UPDATE_STEP");
        ChatMessageService.getInstance().showStepDialog(myProject, jsonObjectMessage);
        callback.success(Response.success());
    }

    @RequestMapping(value="insertCode")
    public static void insertCode(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(14);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(15);
        }
        log.info("chat insert code");
        String menuTask = jsonObjectMessage.getString("menuTask");
        String utFilePath = jsonObjectMessage.getString("test_FilePath");
        String language = jsonObjectMessage.getString("language");
        String insertText = jsonObjectMessage.getString("value");
        ChatMessageManager.getInstance(myProject).insertCode(insertText, menuTask, language);
        callback.success(Response.success());
    }

    @RequestMapping(value="setChatId")
    public static void setChatId(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(16);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(17);
        }
        log.info("update chatId");
        String messageChatId = jsonObjectMessage.getString("chatId");
        ChatMessageManager.getInstance(myProject).setChatID(messageChatId);
        callback.success(Response.success());
    }

    @RequestMapping(value="showInformationMessage")
    public static void showInformationMessage(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(18);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(19);
        }
        log.info("chat show select text message");
        boolean isNeedCheckLogin = jsonObjectMessage.getBooleanValue("needCheckLogin");
        String message1 = jsonObjectMessage.getString("value");
        if (isNeedCheckLogin && !LoginService.getInstance().isLogin()) {
            NotificationUtil.warn((Project)myProject, (String)PluginInfoUtils.getPluginName(), (String)I18nBundle.message((String)"login.required", (Object[])new Object[0]), null);
            LoginService.getInstance().checkLogin(myProject);
            callback.success(Response.success());
            return;
        }
        String msg = StringUtil.isEmptyOrSpaces((String)message1) ? I18nBundle.message((String)"select.text.required", (Object[])new Object[0]) : message1;
        NotificationUtil.warn((Project)myProject, (String)PluginInfoUtils.getPluginName(), (String)msg, null);
        callback.success(Response.success());
    }

    @RequestMapping(value="stopGenerating")
    public static void stopGenerating(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(20);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(21);
        }
        log.info("chat stop answer");
        String agentId = jsonObjectMessage.getString("agentId");
        ChatMessageService.getInstance().stopAnswer(myProject, false);
        CompileFixService compileFixService = CompileFixService.getInstance(myProject);
        if (compileFixService != null && compileFixService.getSocketClient() != null) {
            IntellijCmdExecutor.setCancelCompileVerification((Project)myProject);
            compileFixService.onAbort();
        }
        if (ActionTypeEnum.SERVICE_WIDGET.getActionId().equals(ChatMessageManager.getInstance(myProject).getMySelectedAction())) {
            ServiceWidgetService.getInstance(myProject).sendMapperMessage(CodegenieMessagePostType.STOP_SERVICE_WIDGET.getType(), "");
        }
        callback.success(Response.success());
    }

    @RequestMapping(value="userComplaint")
    public static void userComplaint(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(22);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(23);
        }
        log.info("chat web load complete");
        ChatMessageManager.getInstance(myProject).showComplainInterfaceDialog(jsonObjectMessage.toString());
        callback.success(Response.success());
    }

    @RequestMapping(value="validateText")
    public static void validateText(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        boolean isReLogin;
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(24);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(25);
        }
        log.info("chat validate text length");
        String text = jsonObjectMessage.getString("value");
        if (InlineChatService.getInstance(myProject).isInlineChatShown() && !ChatMessageManager.getInstance(myProject).isDone()) {
            NotificationUtil.info((Project)myProject, (String)PluginInfoUtils.getPluginName(), (String)I18nBundle.message((String)"chat.wait.inline.chat.end", (Object[])new Object[0]), null);
            callback.success(Response.success());
            return;
        }
        if (!LoginService.getInstance().checkLogin(myProject)) {
            LoginStatusChangedHandler.notifyWithLogin(myProject);
            callback.success(Response.success());
            return;
        }
        if (TokenManager.getInstance().isExpired() && !(isReLogin = TokenManager.getInstance().refreshAuthInfoByToken(myProject))) {
            LoginStatusChangedHandler.handleLoginStatusChanged(PluginStatus.LOGOUT);
            LoginStatusChangedHandler.notifyWithLogin(myProject, I18nBundle.message((String)"auth.expired", (Object[])new Object[0]));
            callback.success(Response.success());
            return;
        }
        ChatMessageUtil.validateTextLength(myProject, text);
        callback.success(Response.success());
    }

    @RequestMapping(value="voteForAnswer")
    public static void voteForAnswer(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            ChatHandler.$$$reportNull$$$0(26);
        }
        if (jsonObjectMessage == null) {
            ChatHandler.$$$reportNull$$$0(27);
        }
        log.info("chat vote");
        String messageAnswerId = jsonObjectMessage.getString("answerId");
        String messageChatId = jsonObjectMessage.getString("chatId");
        VoteHelper.voteForAnswer(myProject, messageAnswerId, messageChatId, jsonObjectMessage);
        callback.success(Response.success());
    }

    @RequestMapping(value="webviewRenderingDone")
    public static void webviewRenderingDone(@NotNull Project project, @NotNull JSONObject jsonObject, CefQueryCallback callback) {
        if (project == null) {
            ChatHandler.$$$reportNull$$$0(28);
        }
        if (jsonObject == null) {
            ChatHandler.$$$reportNull$$$0(29);
        }
        log.info("webviewRenderingDone");
        ChatMessageManager.getInstance(project).setDone(true);
        callback.success(Response.success());
    }

    @RequestMapping(value="setFontSize")
    public static void setFontSize(@NotNull Project project, @NotNull JSONObject jsonObject, CefQueryCallback callback) {
        if (project == null) {
            ChatHandler.$$$reportNull$$$0(30);
        }
        if (jsonObject == null) {
            ChatHandler.$$$reportNull$$$0(31);
        }
        log.info("setFontSize");
        try {
            int fontSize = jsonObject.getIntValue("value");
            FontService.getInstance().setFontSize(fontSize);
            callback.success(Response.success());
        }
        catch (JSONException e) {
            callback.failure(-1, "value object is null");
        }
        catch (NumberFormatException e) {
            callback.failure(-1, "invalid font size format");
        }
    }

    @RequestMapping(value="repaintUI")
    public static void repaintUI(@NotNull Project project, @NotNull JSONObject jsonObject, CefQueryCallback callback) {
        if (project == null) {
            ChatHandler.$$$reportNull$$$0(32);
        }
        if (jsonObject == null) {
            ChatHandler.$$$reportNull$$$0(33);
        }
        if (PluginInfoUtils.IS_NEW_INTELLIJ_VERSION && IS_JCEF_OUT_OF_PROCESS) {
            ThreadUtil.execute(() -> {
                ThreadUtil.sleep((long)100L);
                log.info("repaintUI");
                NotifyCallback.getInstance((Project)project).repaintUI();
            });
        }
        callback.success(Response.success());
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "myProject";
                break;
            }
            case 1: 
            case 3: 
            case 5: 
            case 7: 
            case 9: 
            case 11: 
            case 13: 
            case 15: 
            case 17: 
            case 19: 
            case 21: 
            case 23: 
            case 25: 
            case 27: {
                objectArray2 = objectArray3;
                objectArray3[0] = "jsonObjectMessage";
                break;
            }
            case 28: 
            case 30: 
            case 32: {
                objectArray2 = objectArray3;
                objectArray3[0] = "project";
                break;
            }
            case 29: 
            case 31: 
            case 33: {
                objectArray2 = objectArray3;
                objectArray3[0] = "jsonObject";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/chat/cefrouter/handler/ChatHandler";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "addFreeTextQuestion";
                break;
            }
            case 2: 
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "clearConversation";
                break;
            }
            case 4: 
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "copyText";
                break;
            }
            case 6: 
            case 7: {
                objectArray = objectArray2;
                objectArray2[2] = "getGenerateDT";
                break;
            }
            case 8: 
            case 9: {
                objectArray = objectArray2;
                objectArray2[2] = "getInitConfigInfo";
                break;
            }
            case 10: 
            case 11: {
                objectArray = objectArray2;
                objectArray2[2] = "getThreatFunction";
                break;
            }
            case 12: 
            case 13: {
                objectArray = objectArray2;
                objectArray2[2] = "getUpdateStep";
                break;
            }
            case 14: 
            case 15: {
                objectArray = objectArray2;
                objectArray2[2] = "insertCode";
                break;
            }
            case 16: 
            case 17: {
                objectArray = objectArray2;
                objectArray2[2] = "setChatId";
                break;
            }
            case 18: 
            case 19: {
                objectArray = objectArray2;
                objectArray2[2] = "showInformationMessage";
                break;
            }
            case 20: 
            case 21: {
                objectArray = objectArray2;
                objectArray2[2] = "stopGenerating";
                break;
            }
            case 22: 
            case 23: {
                objectArray = objectArray2;
                objectArray2[2] = "userComplaint";
                break;
            }
            case 24: 
            case 25: {
                objectArray = objectArray2;
                objectArray2[2] = "validateText";
                break;
            }
            case 26: 
            case 27: {
                objectArray = objectArray2;
                objectArray2[2] = "voteForAnswer";
                break;
            }
            case 28: 
            case 29: {
                objectArray = objectArray2;
                objectArray2[2] = "webviewRenderingDone";
                break;
            }
            case 30: 
            case 31: {
                objectArray = objectArray2;
                objectArray2[2] = "setFontSize";
                break;
            }
            case 32: 
            case 33: {
                objectArray = objectArray2;
                objectArray2[2] = "repaintUI";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }

    private record ClearConversationRequest(String currentChatId) {
    }
}


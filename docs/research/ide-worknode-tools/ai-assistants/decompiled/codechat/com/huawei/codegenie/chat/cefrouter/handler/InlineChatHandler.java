/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.codegenie.common.deveco.trace.TaskTypeEnum
 *  com.huawei.codegenie.common.diff.DiffTool
 *  com.huawei.codegenie.common.diff.util.GeneratedFileUtil
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.huawei.codegenie.common.login.LoginService
 *  com.huawei.codegenie.common.util.NotificationUtil
 *  com.huawei.codegenie.common.util.PluginInfoUtils
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.editor.Editor
 *  com.intellij.openapi.editor.Inlay
 *  com.intellij.openapi.fileEditor.FileEditorManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VirtualFile
 *  lombok.Generated
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.cefrouter.handler;

import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.codegenie.chat.cefrouter.scanner.Handler;
import com.huawei.codegenie.chat.cefrouter.scanner.RequestMapping;
import com.huawei.codegenie.chat.common.enums.ChatMessageGetType;
import com.huawei.codegenie.chat.components.ChatMessageManager;
import com.huawei.codegenie.chat.components.ChatMessageService;
import com.huawei.codegenie.chat.components.PaletteItemService;
import com.huawei.codegenie.chat.components.helper.InlineChatHelper;
import com.huawei.codegenie.chat.components.helper.VoteHelper;
import com.huawei.codegenie.chat.inline.InlineChatHTMLPanel;
import com.huawei.codegenie.chat.inline.InlineChatHTMLPanelRenderer;
import com.huawei.codegenie.chat.inline.InlineChatHtml;
import com.huawei.codegenie.chat.inline.InlineChatService;
import com.huawei.codegenie.chat.util.ActionUtil;
import com.huawei.codegenie.chat.util.Response;
import com.huawei.codegenie.common.deveco.trace.TaskTypeEnum;
import com.huawei.codegenie.common.diff.DiffTool;
import com.huawei.codegenie.common.diff.util.GeneratedFileUtil;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.common.login.LoginService;
import com.huawei.codegenie.common.util.NotificationUtil;
import com.huawei.codegenie.common.util.PluginInfoUtils;
import com.huawei.codegenie.inlinechat.ChatModelObject;
import com.huawei.codegenie.inlinechat.ChatObject;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.editor.Inlay;
import com.intellij.openapi.fileEditor.FileEditorManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VirtualFile;
import java.awt.Rectangle;
import java.util.List;
import java.util.Optional;
import lombok.Generated;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Handler
public class InlineChatHandler {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(InlineChatHandler.class);
    private static final int HEIGHT_ADD_VALUE = 8;
    private static final int WIDTH_ADD_VALUE = 10;

    @RequestMapping(value="abort")
    public static void abort(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(0);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(1);
        }
        ChatMessageService.getInstance().stopAnswer(myProject, true);
        InlineChatHTMLPanel.getInstance(myProject).postMessage("abortFinish");
        callback.success(Response.success());
    }

    @RequestMapping(value="accept")
    public static void accept(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(2);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(3);
        }
        ActionUtil.executeInlineChatAction("codegenie.chat.inline.accept");
        callback.success(Response.success());
    }

    @RequestMapping(value="exit")
    public static void exit(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(4);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(5);
        }
        ActionUtil.executeInlineChatAction("codegenie.chat.inline.close");
        callback.success(Response.success());
    }

    @RequestMapping(value="furtherEdit")
    public static void furtherEdit(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(6);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(7);
        }
        ActionUtil.executeInlineChatAction("codegenie.chat.inline.furtherEdit");
        callback.success(Response.success());
    }

    @RequestMapping(value="status")
    public static void getStatus(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(8);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(9);
        }
        InlineChatService.getInstance(myProject).setLastWebStatus(jsonObjectMessage.getString("value"));
        callback.success(Response.success());
    }

    @RequestMapping(value="input")
    public static void input(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(10);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(11);
        }
        ChatObject chatObject = ChatObject.getInstance();
        JSONObject palette = jsonObjectMessage.getJSONObject("value");
        String selectChosenTag = PaletteItemService.getPaletteTag(palette.getString("chosenTag")).orElse(null);
        String selectQuery = palette.getString("query");
        InlineChatService.getInstance(myProject).setLastInput(chatObject.getInputQuery(selectChosenTag, selectQuery));
        callback.success(Response.success());
    }

    @RequestMapping(value="openDiffView")
    public static void openDiffView(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(12);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(13);
        }
        String requestId = jsonObjectMessage.getString("requestId");
        int index = jsonObjectMessage.getIntValue("index");
        String sourceFilePath = jsonObjectMessage.getString("sourceFilePath");
        String generatedFilePath = GeneratedFileUtil.getGeneratedFilePath((String)requestId, (int)index, (String)sourceFilePath);
        VirtualFile src = LocalFileSystem.getInstance().refreshAndFindFileByPath(sourceFilePath);
        VirtualFile dest = LocalFileSystem.getInstance().refreshAndFindFileByPath(generatedFilePath);
        if (src == null || dest == null) {
            NotificationUtil.error((Project)myProject, (String)PluginInfoUtils.getPluginName(), (String)I18nBundle.message((String)"diff.view.open.fail.file.not.found", (Object[])new Object[0]), null);
            callback.success(Response.success());
            return;
        }
        DiffTool.asyncShowDiff((Project)myProject, (VirtualFile)src, (VirtualFile)dest);
        callback.success(Response.success());
    }

    @RequestMapping(value="vote")
    public static void vote(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(14);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(15);
        }
        String answerId = ChatMessageManager.getInstance(myProject).getAnswerId();
        String myChatId = ChatMessageManager.getInstance(myProject).getMyChatId();
        jsonObjectMessage.put((Object)"action", (Object)jsonObjectMessage.getString("value"));
        jsonObjectMessage.put((Object)"type", (Object)"voteForAnswer");
        jsonObjectMessage.put((Object)"answerId", (Object)answerId);
        jsonObjectMessage.put((Object)"chatId", (Object)myChatId);
        JSONObject codegenieInfo = new JSONObject();
        codegenieInfo.put((Object)"menuTask", (Object)TaskTypeEnum.INLINE_CHAT.getValue());
        codegenieInfo.put((Object)"question", (Object)InlineChatService.getInstance(myProject).getLastInput());
        jsonObjectMessage.put((Object)"codegenieInfo", (Object)codegenieInfo);
        VoteHelper.voteForAnswer(myProject, jsonObjectMessage.getString("answerId"), jsonObjectMessage.getString("chatId"), jsonObjectMessage);
        InlineChatHTMLPanel.getInstance(myProject).postMessage("changeVoteIcon", jsonObjectMessage.getString("value"));
        callback.success(Response.success());
    }

    @RequestMapping(value="ChatLLM")
    public static void chatLLM(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(16);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(17);
        }
        ChatModelObject modelObject = ChatModelObject.getInstance(myProject);
        JSONObject chatLLMList = modelObject.getModelCustomList();
        String defaultModel = modelObject.getDefaultModel();
        jsonObjectMessage.put((Object)"type", (Object)"chatLLM");
        jsonObjectMessage.put((Object)"chatLLMList", (Object)chatLLMList);
        jsonObjectMessage.put((Object)"defaultModel", (Object)defaultModel);
        jsonObjectMessage.put((Object)"isThirdParty", (Object)modelObject.checkIsThirdPartyModel());
        jsonObjectMessage.put((Object)"loginStatus", (Object)LoginService.getInstance().checkLogin(myProject));
        callback.success(JSONObject.toJSONString((Object)jsonObjectMessage, (JSONWriter.Feature[])new JSONWriter.Feature[0]));
    }

    @RequestMapping(value="defaultLLM")
    public static void defaultLLM(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(18);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(19);
        }
        ChatModelObject modelObject = ChatModelObject.getInstance(myProject);
        String defaultModelName = jsonObjectMessage.getJSONObject("value").getString("defaultModelID");
        modelObject.updateDefaultModel(defaultModelName);
        callback.success(Response.success());
    }

    @RequestMapping(value="getPromptMessage")
    public static void getPromptMessage(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(20);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(21);
        }
        jsonObjectMessage.put((Object)"type", (Object)"PromptMessage");
        ChatModelObject modelObject = ChatModelObject.getInstance(myProject);
        jsonObjectMessage.put((Object)"inputPrompt", (Object)modelObject.getStringResourceTemplate());
        jsonObjectMessage.put((Object)"inputPosition", (Object)modelObject.promptInsertPosition());
        callback.success(JSONObject.toJSONString((Object)jsonObjectMessage, (JSONWriter.Feature[])new JSONWriter.Feature[0]));
    }

    @RequestMapping(value="quickAccessPalette")
    public static void quickAccessPalette(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(22);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(23);
        }
        List<String> paletteList = PaletteItemService.getPaletteList(myProject);
        jsonObjectMessage.put((Object)"type", (Object)"quickAccessPalette");
        jsonObjectMessage.put((Object)"paletteList", paletteList);
        callback.success(JSONObject.toJSONString((Object)jsonObjectMessage, (JSONWriter.Feature[])new JSONWriter.Feature[0]));
    }

    @RequestMapping(value="height")
    public static void height(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(24);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(25);
        }
        try {
            int newHeight = Integer.parseInt(jsonObjectMessage.getString("value")) + 8;
            if (newHeight < 0) {
                log.error("heightChanged: new height is less than 0");
                callback.success(Response.success());
                return;
            }
            ApplicationManager.getApplication().invokeLater(() -> {
                if (myProject.isDisposed()) {
                    return;
                }
                InlineChatHTMLPanel chatHTMLPanel = InlineChatHTMLPanel.getInstance(myProject);
                Rectangle bounds = chatHTMLPanel.getComponent().getBounds();
                bounds.height = newHeight;
                chatHTMLPanel.getComponent().setBounds(bounds);
                Editor selectedTextEditor = FileEditorManager.getInstance((Project)myProject).getSelectedTextEditor();
                if (selectedTextEditor != null) {
                    Optional<Inlay<?>> mayBeInlay = InlineChatHTMLPanelRenderer.getInlineChatInlay(selectedTextEditor);
                    mayBeInlay.ifPresent(Inlay::update);
                }
            });
        }
        catch (NumberFormatException e) {
            log.error("handleMessage: message type error");
        }
        callback.success(Response.success());
    }

    @RequestMapping(value="width")
    public static void width(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(26);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(27);
        }
        try {
            int width = Integer.parseInt(jsonObjectMessage.getString("value"));
            int newWidth = width + 10;
            if (newWidth < 0) {
                log.error("widthChanged: new width is less than 0");
                callback.success(Response.success());
                return;
            }
            ApplicationManager.getApplication().invokeLater(() -> {
                if (myProject.isDisposed()) {
                    return;
                }
                InlineChatHTMLPanel chatHTMLPanel = InlineChatHTMLPanel.getInstance(myProject);
                Rectangle bounds = chatHTMLPanel.getComponent().getBounds();
                bounds.width = newWidth;
                chatHTMLPanel.getComponent().setBounds(bounds);
                Editor selectedTextEditor = FileEditorManager.getInstance((Project)myProject).getSelectedTextEditor();
                if (selectedTextEditor != null) {
                    Optional<Inlay<?>> mayBeInlay = InlineChatHTMLPanelRenderer.getInlineChatInlay(selectedTextEditor);
                    mayBeInlay.ifPresent(Inlay::update);
                }
            });
        }
        catch (NumberFormatException e) {
            log.error("Invalid number format in message: " + String.valueOf(jsonObjectMessage), (Throwable)e);
        }
        callback.success(Response.success());
    }

    @RequestMapping(value="codeComment")
    public static void codeComment(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(28);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(29);
        }
        ChatMessageManager.getInstance(myProject).setLastMessageType(ChatMessageGetType.CODE_COMMENT);
        InlineChatHelper.commentCodeInline();
        callback.success(Response.success());
    }

    @RequestMapping(value="codeFix")
    public static void codeFix(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(30);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(31);
        }
        ChatMessageManager.getInstance(myProject).setLastMessageType(ChatMessageGetType.CODE_FIX);
        InlineChatHelper.codeFixInline();
        callback.success(Response.success());
    }

    @RequestMapping(value="codeGenerate")
    public static void codeGenerate(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(32);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(33);
        }
        ChatMessageManager.getInstance(myProject).setLastMessageType(ChatMessageGetType.CODE_GENERATE);
        InlineChatHelper.generateCodeInline();
        callback.success(Response.success());
    }

    @RequestMapping(value="regenerate")
    public static void regenerate(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(34);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(35);
        }
        ApplicationManager.getApplication().invokeLater(() -> {
            InlineChatService service = InlineChatService.getInstance(myProject);
            service.clearDiffCache();
            Editor selectedTextEditor = FileEditorManager.getInstance((Project)myProject).getSelectedTextEditor();
            if (selectedTextEditor != null) {
                InlineChatHtml.removeDiff(selectedTextEditor);
            }
            InlineChatHtml.insertTextFormatted(service.getInitialText().getCompleteText(), myProject, true);
            ChatMessageGetType lastMessageType = ChatMessageManager.getInstance(myProject).getLastMessageType();
            switch (lastMessageType) {
                case CODE_FIX: {
                    InlineChatHelper.codeFixInline();
                    break;
                }
                case CODE_COMMENT: {
                    InlineChatHelper.commentCodeInline();
                    break;
                }
                case SUBMIT: {
                    InlineChatHelper.submit(myProject, true);
                    break;
                }
                case CODE_GENERATE: {
                    InlineChatHelper.generateCodeInline();
                    break;
                }
            }
        });
        callback.success(Response.success());
    }

    @RequestMapping(value="submit")
    public static void submit(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(36);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(37);
        }
        ChatMessageManager.getInstance(myProject).setLastMessageType(ChatMessageGetType.SUBMIT);
        InlineChatHelper.submit(myProject, false);
        callback.success(Response.success());
    }

    @RequestMapping(value="pageLoaded")
    public static void pageLoaded(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            InlineChatHandler.$$$reportNull$$$0(38);
        }
        if (jsonObjectMessage == null) {
            InlineChatHandler.$$$reportNull$$$0(39);
        }
        InlineChatHTMLPanel.setPanelTheme(myProject);
        InlineChatService.getInstance(myProject).setInlineChatFocus();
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
            case 27: 
            case 29: 
            case 31: 
            case 33: 
            case 35: 
            case 37: 
            case 39: {
                objectArray2 = objectArray3;
                objectArray3[0] = "jsonObjectMessage";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/chat/cefrouter/handler/InlineChatHandler";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "abort";
                break;
            }
            case 2: 
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "accept";
                break;
            }
            case 4: 
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "exit";
                break;
            }
            case 6: 
            case 7: {
                objectArray = objectArray2;
                objectArray2[2] = "furtherEdit";
                break;
            }
            case 8: 
            case 9: {
                objectArray = objectArray2;
                objectArray2[2] = "getStatus";
                break;
            }
            case 10: 
            case 11: {
                objectArray = objectArray2;
                objectArray2[2] = "input";
                break;
            }
            case 12: 
            case 13: {
                objectArray = objectArray2;
                objectArray2[2] = "openDiffView";
                break;
            }
            case 14: 
            case 15: {
                objectArray = objectArray2;
                objectArray2[2] = "vote";
                break;
            }
            case 16: 
            case 17: {
                objectArray = objectArray2;
                objectArray2[2] = "chatLLM";
                break;
            }
            case 18: 
            case 19: {
                objectArray = objectArray2;
                objectArray2[2] = "defaultLLM";
                break;
            }
            case 20: 
            case 21: {
                objectArray = objectArray2;
                objectArray2[2] = "getPromptMessage";
                break;
            }
            case 22: 
            case 23: {
                objectArray = objectArray2;
                objectArray2[2] = "quickAccessPalette";
                break;
            }
            case 24: 
            case 25: {
                objectArray = objectArray2;
                objectArray2[2] = "height";
                break;
            }
            case 26: 
            case 27: {
                objectArray = objectArray2;
                objectArray2[2] = "width";
                break;
            }
            case 28: 
            case 29: {
                objectArray = objectArray2;
                objectArray2[2] = "codeComment";
                break;
            }
            case 30: 
            case 31: {
                objectArray = objectArray2;
                objectArray2[2] = "codeFix";
                break;
            }
            case 32: 
            case 33: {
                objectArray = objectArray2;
                objectArray2[2] = "codeGenerate";
                break;
            }
            case 34: 
            case 35: {
                objectArray = objectArray2;
                objectArray2[2] = "regenerate";
                break;
            }
            case 36: 
            case 37: {
                objectArray = objectArray2;
                objectArray2[2] = "submit";
                break;
            }
            case 38: 
            case 39: {
                objectArray = objectArray2;
                objectArray2[2] = "pageLoaded";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


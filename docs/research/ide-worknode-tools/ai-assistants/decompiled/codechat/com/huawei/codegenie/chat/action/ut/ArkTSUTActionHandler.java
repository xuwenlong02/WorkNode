/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.ace.language.psi.JavaScriptConstructorDeclaration
 *  com.huawei.ace.language.psi.JavaScriptIdentifierName
 *  com.huawei.ace.language.psi.JavaScriptMethodDefinition
 *  com.huawei.ace.language.psi.impl.JavaScriptAccessibilityModifierImpl
 *  com.huawei.ace.language.psi.impl.JavaScriptIdentifierNameImpl
 *  com.huawei.ace.language.psi.query.JavaScriptFunction
 *  com.huawei.ace.language.psi.query.JavaScriptMethod
 *  com.huawei.codegenie.codearkts.code.hos.util.ArkTSContextUtil
 *  com.huawei.codegenie.codearkts.code.hos.util.PathCollector
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.huawei.codegenie.common.jcefcallback.NotifyCallback
 *  com.huawei.codegenie.common.model.LanguageMapEnum
 *  com.huawei.codegenie.common.util.CommonUtil
 *  com.huawei.codegenie.common.util.NotificationUtil
 *  com.huawei.codegenie.common.util.PluginInfoUtils
 *  com.huawei.codegenie.common.util.UiUtils
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  com.intellij.openapi.actionSystem.CommonDataKeys
 *  com.intellij.openapi.editor.Document
 *  com.intellij.openapi.editor.Editor
 *  com.intellij.openapi.editor.SelectionModel
 *  com.intellij.openapi.fileEditor.FileEditorManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.psi.PsiDocumentManager
 *  com.intellij.psi.PsiElement
 *  com.intellij.psi.PsiFile
 *  com.intellij.psi.PsiWhiteSpace
 *  com.intellij.psi.util.PsiTreeUtil
 *  lombok.Generated
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.action.ut;

import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.ace.language.psi.JavaScriptConstructorDeclaration;
import com.huawei.ace.language.psi.JavaScriptIdentifierName;
import com.huawei.ace.language.psi.JavaScriptMethodDefinition;
import com.huawei.ace.language.psi.impl.JavaScriptAccessibilityModifierImpl;
import com.huawei.ace.language.psi.impl.JavaScriptIdentifierNameImpl;
import com.huawei.ace.language.psi.query.JavaScriptFunction;
import com.huawei.ace.language.psi.query.JavaScriptMethod;
import com.huawei.codegenie.chat.action.ut.UTActionHandler;
import com.huawei.codegenie.chat.common.enums.ChatMessagePostType;
import com.huawei.codegenie.chat.common.enums.MenuTaskEnum;
import com.huawei.codegenie.chat.components.ChatMessageManager;
import com.huawei.codegenie.chat.context.model.FileInfo;
import com.huawei.codegenie.chat.context.utils.ChatUtil;
import com.huawei.codegenie.chat.model.ChatMessage;
import com.huawei.codegenie.chat.model.ut.ArkTsContextInfo;
import com.huawei.codegenie.chat.postprocess.UTPostProcessUtil;
import com.huawei.codegenie.chat.util.ChatAvailableUtil;
import com.huawei.codegenie.chat.util.ut.UTPromptUtils;
import com.huawei.codegenie.codearkts.code.hos.util.ArkTSContextUtil;
import com.huawei.codegenie.codearkts.code.hos.util.PathCollector;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.common.jcefcallback.NotifyCallback;
import com.huawei.codegenie.common.model.LanguageMapEnum;
import com.huawei.codegenie.common.util.CommonUtil;
import com.huawei.codegenie.common.util.NotificationUtil;
import com.huawei.codegenie.common.util.PluginInfoUtils;
import com.huawei.codegenie.common.util.UiUtils;
import com.intellij.openapi.actionSystem.AnActionEvent;
import com.intellij.openapi.actionSystem.CommonDataKeys;
import com.intellij.openapi.editor.Document;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.editor.SelectionModel;
import com.intellij.openapi.fileEditor.FileEditorManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.psi.PsiDocumentManager;
import com.intellij.psi.PsiElement;
import com.intellij.psi.PsiFile;
import com.intellij.psi.PsiWhiteSpace;
import com.intellij.psi.util.PsiTreeUtil;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.function.BiConsumer;
import lombok.Generated;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class ArkTSUTActionHandler
extends UTActionHandler {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ArkTSUTActionHandler.class);

    @Override
    public boolean update(@NotNull AnActionEvent e, MenuTaskEnum menuTaskEnum) {
        if (e == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(0);
        }
        VirtualFile virtualFile = (VirtualFile)CommonDataKeys.VIRTUAL_FILE.getData(e.getDataContext());
        this.menuTaskEnum = menuTaskEnum;
        return this.canDevEcoPatchUT(virtualFile, ChatAvailableUtil.getLanguageByActionEvent(e));
    }

    @Override
    public void processForClickedElement(@NotNull AnActionEvent event, @NotNull Project project, @NotNull PsiElement clickedPsiElement) {
        if (event == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(1);
        }
        if (project == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(2);
        }
        if (clickedPsiElement == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(3);
        }
        Optional<JavaScriptFunction> javaScriptFunction = ArkTSUTActionHandler.getValidArkTSFunctionByClick(clickedPsiElement);
        ArkTSUTActionHandler.dealWithJavaScriptFuntion(project, javaScriptFunction, (functionText, arkTsContextInfo) -> this.sendChatMessageToWebView(project, LanguageMapEnum.ETS.getLanguage(), (ArkTsContextInfo)arkTsContextInfo), () -> NotificationUtil.info((Project)project, (String)PluginInfoUtils.getPluginName(), (String)I18nBundle.message((String)"deveco.arkts.not.support.tip", (Object[])new Object[0]), null));
    }

    @Override
    protected void processForSelectedElement(@NotNull AnActionEvent event, @NotNull Project project, PsiElement psiElement) {
        if (event == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(4);
        }
        if (project == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(5);
        }
        Optional<JavaScriptFunction> javaScriptFunction = ArkTSUTActionHandler.getValidArkTSFunctionByClickFunName(psiElement);
        ArkTSUTActionHandler.dealWithJavaScriptFuntion(project, javaScriptFunction, (functionText, arkTsContextInfo) -> this.sendChatMessageToWebView(project, LanguageMapEnum.ETS.getLanguage(), (ArkTsContextInfo)arkTsContextInfo), () -> NotificationUtil.info((Project)project, (String)PluginInfoUtils.getPluginName(), (String)I18nBundle.message((String)"deveco.arkts.not.support.tip", (Object[])new Object[0]), null));
    }

    @Override
    protected void processForSelectedText(@NotNull AnActionEvent event, @NotNull Project project) {
        if (event == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(6);
        }
        if (project == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(7);
        }
        Optional<JavaScriptFunction> optionalJavaScriptFunction = ArkTSUTActionHandler.getValidArkTSFunction(event);
        ArkTSUTActionHandler.dealWithJavaScriptFuntion(project, optionalJavaScriptFunction, (functionText, arkTsContextInfo) -> this.sendChatMessageToWebView(project, LanguageMapEnum.ETS.getLanguage(), (ArkTsContextInfo)arkTsContextInfo), () -> NotificationUtil.info((Project)project, (String)PluginInfoUtils.getPluginName(), (String)I18nBundle.message((String)"deveco.arkts.select.valid.method.tip", (Object[])new Object[0]), null));
    }

    private void sendChatMessageToWebView(@NotNull Project project, String language, ArkTsContextInfo arkTsContextInfo) {
        if (project == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(8);
        }
        ChatMessage messageToChat = this.initMessageToChat(project, language, arkTsContextInfo);
        this.sendChatMessageToWebView(project, JSONObject.toJSONString((Object)messageToChat, (JSONWriter.Feature[])new JSONWriter.Feature[0]));
    }

    private void sendChatMessageToWebView(@NotNull Project myProject, @NotNull String chatMessage) {
        if (myProject == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(9);
        }
        if (chatMessage == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(10);
        }
        UiUtils.invokeOnEdt(() -> {
            try {
                NotifyCallback.getInstance((Project)myProject).sendMessage(chatMessage, false);
            }
            catch (JSONException ex) {
                log.error("Send message to webview failed: {}", (Object)ex.getMessage());
            }
        });
    }

    private ChatMessage initMessageToChat(@NotNull Project project, String language, ArkTsContextInfo arkTsContextInfo) {
        FileInfo currentFileInfo;
        if (project == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(11);
        }
        if ((currentFileInfo = ChatUtil.getCurrentFileInfo(project)) == null) {
            return null;
        }
        ChatMessage message = new ChatMessage();
        message.setType(ChatMessagePostType.SEND_CHAT_ACTION_EVENT.getType());
        String prompt = UTPromptUtils.buildUserPrompt(arkTsContextInfo);
        message.setValue(prompt);
        message.setReAnswer(false);
        message.setSlash(false);
        message.setLanguage(language);
        message.setMenuTask(MenuTaskEnum.UT.getType());
        message.setFileName(currentFileInfo.getFileName());
        message.setFilePath(currentFileInfo.getFilePath());
        message.setFileExtension(currentFileInfo.getFileExtension());
        message.setArkTsContextInfo(arkTsContextInfo);
        int startLineNum = ChatMessageManager.getInstance(project).getUtFunctionStartLineNum();
        int endLineNum = ChatMessageManager.getInstance(project).getUtFunctionEndLineNum();
        message.setStartLine(startLineNum);
        message.setEndLine(endLineNum);
        return message;
    }

    private boolean canDevEcoPatchUT(VirtualFile virtualFile, String language) {
        return CommonUtil.isInDevEco() && virtualFile != null && !virtualFile.isDirectory() && ("arkts".equals(language) || "typescript".equals(language) || "javascript".equals(language));
    }

    private static boolean checkPrivateArkTSFunction(JavaScriptFunction function) {
        Object psiElement = function instanceof JavaScriptMethodDefinition || function instanceof JavaScriptConstructorDeclaration ? function : PsiTreeUtil.getParentOfType((PsiElement)function, JavaScriptMethodDefinition.class);
        if (psiElement == null) {
            log.error("function {} is error", (Object)function.getClass());
            return false;
        }
        do {
            if (!((psiElement = psiElement.getPrevSibling()) instanceof JavaScriptAccessibilityModifierImpl)) continue;
            return psiElement.getText().contains("private");
        } while (psiElement instanceof PsiWhiteSpace);
        return false;
    }

    private static Optional<JavaScriptFunction> getValidArkTSFunctionByClick(PsiElement clickedPsiElement) {
        PsiElement parent = clickedPsiElement.getParent();
        if (parent instanceof JavaScriptConstructorDeclaration) {
            return Optional.of((JavaScriptFunction)parent);
        }
        if ((parent = parent.getParent()) instanceof JavaScriptFunction) {
            return Optional.of((JavaScriptFunction)parent);
        }
        return Optional.empty();
    }

    private static Optional<JavaScriptFunction> getValidArkTSFunctionByClickFunName(PsiElement clickedPsiElement) {
        if (clickedPsiElement.getParent() instanceof JavaScriptIdentifierNameImpl && clickedPsiElement.getParent().getParent() instanceof JavaScriptFunction) {
            return Optional.of((JavaScriptFunction)clickedPsiElement.getParent().getParent());
        }
        if (clickedPsiElement.getParent() instanceof JavaScriptConstructorDeclaration) {
            return Optional.of((JavaScriptConstructorDeclaration)clickedPsiElement.getParent());
        }
        return Optional.empty();
    }

    private static void dealWithJavaScriptFuntion(Project project, Optional<JavaScriptFunction> javaScriptFunction, BiConsumer<String, ArkTsContextInfo> callFun, Runnable failAction) {
        javaScriptFunction.ifPresentOrElse(function -> {
            String functionText = ArkTSUTActionHandler.getFunctionText(function);
            if (ArkTSUTActionHandler.checkPrivateArkTSFunction(function)) {
                NotificationUtil.warn((Project)project, (String)PluginInfoUtils.getPluginName(), (String)I18nBundle.message((String)"deveco.arkts.private.method.tip", (Object[])new Object[0]), null);
                return;
            }
            ArkTSUTActionHandler.saveFunctionStartEndLineNum(project, function);
            UTPostProcessUtil.getInstance(project).setJavaScriptFunction((PsiElement)function);
            ArkTsContextInfo arkTsContextInfo = ArkTSUTActionHandler.parseContextInfo(function);
            callFun.accept(functionText, arkTsContextInfo);
        }, failAction);
    }

    private static void saveFunctionStartEndLineNum(Project project, JavaScriptFunction function) {
        Editor editor = FileEditorManager.getInstance((Project)project).getSelectedTextEditor();
        if (editor == null) {
            log.warn("editor is null");
            return;
        }
        Document document = editor.getDocument();
        int startLineNum = document.getLineNumber(function.getTextRange().getStartOffset()) + 1;
        int endLineNum = document.getLineNumber(function.getTextRange().getEndOffset()) + 1;
        ChatMessageManager.getInstance(project).setUtFunctionStartLineNum(startLineNum);
        ChatMessageManager.getInstance(project).setUtFunctionEndLineNum(endLineNum);
    }

    private static ChatMessage buildChatMessage(JavaScriptFunction function) {
        ArkTsContextInfo arkTsContextInfo = ArkTSUTActionHandler.parseContextInfo(function);
        ChatMessage message = new ChatMessage();
        message.setArkTsContextInfo(arkTsContextInfo);
        return message;
    }

    private static ArkTsContextInfo parseContextInfo(JavaScriptFunction function) {
        if (function == null) {
            log.warn("function is null");
            return null;
        }
        ArkTsContextInfo arkTsContextInfo = new ArkTsContextInfo();
        arkTsContextInfo.setTestCode(function.getText());
        arkTsContextInfo.setClassName(ArkTSContextUtil.parseClass((JavaScriptFunction)function));
        arkTsContextInfo.setFields(new ArrayList<String>(ArkTSContextUtil.parseFieldsByFile((JavaScriptFunction)function)));
        arkTsContextInfo.setParametersDefinitions(new ArrayList<String>(ArkTSContextUtil.parseParameters((JavaScriptFunction)function)));
        arkTsContextInfo.setSourceMethodSignature(ArkTSContextUtil.parseMethodSignature((JavaScriptFunction)function));
        arkTsContextInfo.setSourceClassConstructor(ArkTSContextUtil.parseConstructor((JavaScriptFunction)function));
        arkTsContextInfo.setSourceFileImportInfo(JSONObject.toJSONString((Object)ArkTSContextUtil.parseImportInfo((JavaScriptFunction)function), (JSONWriter.Feature[])new JSONWriter.Feature[0]));
        arkTsContextInfo.setOtherFunctions(ArkTSContextUtil.parseOtherMethodsByFile((JavaScriptFunction)function));
        arkTsContextInfo.setSourceMethodName(ArkTSContextUtil.parseMethodName((JavaScriptFunction)function));
        arkTsContextInfo.setVariableFields(JSONObject.toJSONString((Object)ArkTSContextUtil.parseFieldsByFile((JavaScriptFunction)function), (JSONWriter.Feature[])new JSONWriter.Feature[0]));
        arkTsContextInfo.setIsStaticMethod(ArkTSContextUtil.isStatic((JavaScriptFunction)function));
        arkTsContextInfo.setIsPrivateMethod(ArkTSContextUtil.getAccessibility((JavaScriptFunction)function).equals("private"));
        arkTsContextInfo.setIsSingleton(ArkTSContextUtil.isSingleton((JavaScriptFunction)function));
        arkTsContextInfo.setIsClassMethod(ArkTSContextUtil.isClassMethod((JavaScriptFunction)function));
        arkTsContextInfo.setTestClassContext(ArkTSContextUtil.getTestClassContext((JavaScriptFunction)function));
        arkTsContextInfo.setNamespace(ArkTSContextUtil.getNamespaceName((PsiElement)function));
        arkTsContextInfo.setIsNamespace(ArkTSContextUtil.isNamespace((PsiElement)function));
        List calleeEntries = ArkTSContextUtil.getCalleeList((PsiElement)function);
        arkTsContextInfo.setCallees(calleeEntries);
        arkTsContextInfo.setReturnTypeConstructor(ArkTSContextUtil.getReturnTypeConstructor((PsiElement)function));
        arkTsContextInfo.setCalleeList(JSONObject.toJSONString((Object)calleeEntries, (JSONWriter.Feature[])new JSONWriter.Feature[0]));
        String testCode = function.getParent() != null ? function.getParent().getText() : function.getText();
        arkTsContextInfo.setTestCode(testCode);
        arkTsContextInfo.setSourceClassConstructors(ArkTSContextUtil.parseConstructors((JavaScriptFunction)function));
        arkTsContextInfo.setSourceCalleeSignatures(ArkTSContextUtil.parseCalleeInformation((JavaScriptFunction)function));
        arkTsContextInfo.setSourceMethodParameterConstructors(JSONObject.toJSONString((Object)ArkTSContextUtil.parseSourceMethodParameterConstructors((PsiElement)function), (JSONWriter.Feature[])new JSONWriter.Feature[0]));
        arkTsContextInfo.setSourceMethodBranchInstructs(PathCollector.collectPaths((PsiElement)function));
        String testFilePath = ArkTSContextUtil.getUtTestFilePath((JavaScriptFunction)function);
        arkTsContextInfo.setUtTestFilePath(testFilePath);
        arkTsContextInfo.setSourceClassConstructorMap(ArkTSContextUtil.parseSourceClassConstructorMap((PsiElement)function));
        arkTsContextInfo.setParamTypeAndDefinition(ArkTSContextUtil.parseParamTypeAndDefinition((PsiElement)function));
        arkTsContextInfo.setReturnTypeAndDefinition(ArkTSContextUtil.parseReturnTypeAndDefinition((PsiElement)function));
        arkTsContextInfo.setUsedFields(ArkTSContextUtil.parseFieldUse((PsiElement)function));
        return arkTsContextInfo;
    }

    private static String getFunctionText(JavaScriptFunction javaScriptFunction) {
        if (javaScriptFunction == null) {
            log.error("javaScriptFunction is null , please check the info");
            return "";
        }
        String functionText = javaScriptFunction.getText();
        if (javaScriptFunction instanceof JavaScriptMethod) {
            functionText = javaScriptFunction.getParent().getText();
        }
        return functionText;
    }

    private static Optional<JavaScriptFunction> getValidArkTSFunction(@NotNull AnActionEvent e) {
        if (e == null) {
            ArkTSUTActionHandler.$$$reportNull$$$0(12);
        }
        Editor editor = FileEditorManager.getInstance((Project)e.getProject()).getSelectedTextEditor();
        SelectionModel selectionModel = editor.getSelectionModel();
        int start = selectionModel.getSelectionStart();
        int end = selectionModel.getSelectionEnd();
        Document document = editor.getDocument();
        PsiFile psiFile = PsiDocumentManager.getInstance((Project)editor.getProject()).getPsiFile(document);
        PsiElement element = psiFile.findElementAt(start);
        return ArkTSUTActionHandler.findArkTSFunction(element, end, selectionModel);
    }

    private static Optional<JavaScriptFunction> findArkTSFunction(PsiElement psiElement, int end, SelectionModel selectionModel) {
        PsiElement element;
        JavaScriptFunction function = null;
        PsiElement psiElement2 = element = psiElement instanceof PsiWhiteSpace ? psiElement : psiElement.getParent();
        while (element != null && element.getTextOffset() <= end) {
            PsiElement psiElement3;
            if (element instanceof JavaScriptFunction) {
                function = (JavaScriptFunction)element;
                break;
            }
            if (element instanceof JavaScriptIdentifierName && (psiElement3 = element.getParent()) instanceof JavaScriptFunction) {
                JavaScriptFunction javaScriptFunction;
                function = javaScriptFunction = (JavaScriptFunction)psiElement3;
                break;
            }
            function = (JavaScriptFunction)PsiTreeUtil.getChildOfType((PsiElement)element, JavaScriptFunction.class);
            if (function != null) break;
            element = element.getNextSibling();
        }
        if (function == null) {
            return Optional.empty();
        }
        if (!selectionModel.getSelectedText().contains(function.getText())) {
            return Optional.empty();
        }
        return Optional.of(function);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "e";
                break;
            }
            case 1: 
            case 4: 
            case 6: {
                objectArray2 = objectArray3;
                objectArray3[0] = "event";
                break;
            }
            case 2: 
            case 5: 
            case 7: 
            case 8: 
            case 11: {
                objectArray2 = objectArray3;
                objectArray3[0] = "project";
                break;
            }
            case 3: {
                objectArray2 = objectArray3;
                objectArray3[0] = "clickedPsiElement";
                break;
            }
            case 9: {
                objectArray2 = objectArray3;
                objectArray3[0] = "myProject";
                break;
            }
            case 10: {
                objectArray2 = objectArray3;
                objectArray3[0] = "chatMessage";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/chat/action/ut/ArkTSUTActionHandler";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "update";
                break;
            }
            case 1: 
            case 2: 
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "processForClickedElement";
                break;
            }
            case 4: 
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "processForSelectedElement";
                break;
            }
            case 6: 
            case 7: {
                objectArray = objectArray2;
                objectArray2[2] = "processForSelectedText";
                break;
            }
            case 8: 
            case 9: 
            case 10: {
                objectArray = objectArray2;
                objectArray2[2] = "sendChatMessageToWebView";
                break;
            }
            case 11: {
                objectArray = objectArray2;
                objectArray2[2] = "initMessageToChat";
                break;
            }
            case 12: {
                objectArray = objectArray2;
                objectArray2[2] = "getValidArkTSFunction";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


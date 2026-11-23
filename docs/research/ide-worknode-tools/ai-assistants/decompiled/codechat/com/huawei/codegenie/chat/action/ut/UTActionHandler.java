/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.huawei.codegenie.common.model.TextDetail
 *  com.huawei.codegenie.common.util.NotificationUtil
 *  com.huawei.codegenie.common.util.PluginInfoUtils
 *  com.huawei.codegenie.common.util.SelectUtil
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  com.intellij.openapi.actionSystem.CommonDataKeys
 *  com.intellij.openapi.editor.Editor
 *  com.intellij.openapi.fileEditor.FileEditorManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.psi.PsiElement
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.codegenie.chat.action.ut;

import com.huawei.codegenie.chat.action.ChatBaseAction;
import com.huawei.codegenie.chat.common.enums.ChatActionAvailableEnum;
import com.huawei.codegenie.chat.common.enums.MenuTaskEnum;
import com.huawei.codegenie.chat.util.ChatAvailableUtil;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.common.model.TextDetail;
import com.huawei.codegenie.common.util.NotificationUtil;
import com.huawei.codegenie.common.util.PluginInfoUtils;
import com.huawei.codegenie.common.util.SelectUtil;
import com.intellij.openapi.actionSystem.AnActionEvent;
import com.intellij.openapi.actionSystem.CommonDataKeys;
import com.intellij.openapi.editor.Editor;
import com.intellij.openapi.fileEditor.FileEditorManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.psi.PsiElement;
import java.util.ArrayList;
import java.util.Optional;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class UTActionHandler {
    protected MenuTaskEnum menuTaskEnum;

    public static boolean isUtGenerateTask(@Nullable String menuTask) {
        return menuTask != null && (menuTask.equals("ut-generate") || menuTask.equals("ut-QA-show"));
    }

    public boolean update(@NotNull AnActionEvent e, MenuTaskEnum menuTaskEnum) {
        if (e == null) {
            UTActionHandler.$$$reportNull$$$0(0);
        }
        VirtualFile virtualFile = (VirtualFile)CommonDataKeys.VIRTUAL_FILE.getData(e.getDataContext());
        this.menuTaskEnum = menuTaskEnum;
        return this.canOthersPatchUT(virtualFile);
    }

    public boolean checkAvailability(@NotNull AnActionEvent e, @NotNull Project project) {
        if (e == null) {
            UTActionHandler.$$$reportNull$$$0(1);
        }
        if (project == null) {
            UTActionHandler.$$$reportNull$$$0(2);
        }
        return true;
    }

    public void processForClick(@NotNull AnActionEvent e, @NotNull Project project) {
        Optional<PsiElement> clickedPsiElementOptional;
        if (e == null) {
            UTActionHandler.$$$reportNull$$$0(3);
        }
        if (project == null) {
            UTActionHandler.$$$reportNull$$$0(4);
        }
        if ((clickedPsiElementOptional = ChatAvailableUtil.getClickPsiElement(e)).isEmpty()) {
            NotificationUtil.info((Project)project, (String)PluginInfoUtils.getPluginName(), (String)I18nBundle.message((String)"ut.availability.unsupported.file.click", (Object[])new Object[0]), null);
            return;
        }
        this.processForClickedElement(e, project, clickedPsiElementOptional.get());
    }

    public void processForClickedElement(@NotNull AnActionEvent e, @NotNull Project project, @NotNull PsiElement clickedPsiElement) {
        if (e == null) {
            UTActionHandler.$$$reportNull$$$0(5);
        }
        if (project == null) {
            UTActionHandler.$$$reportNull$$$0(6);
        }
        if (clickedPsiElement == null) {
            UTActionHandler.$$$reportNull$$$0(7);
        }
        NotificationUtil.info((Project)project, (String)PluginInfoUtils.getPluginName(), (String)ChatActionAvailableEnum.NOT_EMPTY_TEXT.getDescription(), null);
    }

    public void processForSelected(@NotNull AnActionEvent e, @NotNull Project project) {
        PsiElement endPsiElement;
        Optional<ArrayList<PsiElement>> psiElementsOptional;
        if (e == null) {
            UTActionHandler.$$$reportNull$$$0(8);
        }
        if (project == null) {
            UTActionHandler.$$$reportNull$$$0(9);
        }
        if ((psiElementsOptional = ChatAvailableUtil.getSelectedPsiElement(e)).isEmpty()) {
            NotificationUtil.info((Project)project, (String)PluginInfoUtils.getPluginName(), (String)ChatActionAvailableEnum.NO_VALID_METHOD.getDescription(), null);
            return;
        }
        ArrayList<PsiElement> psiElements = psiElementsOptional.get();
        if (psiElements.size() != 2) {
            return;
        }
        PsiElement startPsiElement = psiElements.get(0);
        if (startPsiElement == (endPsiElement = psiElements.get(1))) {
            this.processForSelectedElement(e, project, startPsiElement);
        } else {
            this.processForSelectedText(e, project);
        }
    }

    protected void processForSelectedElement(@NotNull AnActionEvent e, @NotNull Project project, PsiElement psiElement) {
        if (e == null) {
            UTActionHandler.$$$reportNull$$$0(10);
        }
        if (project == null) {
            UTActionHandler.$$$reportNull$$$0(11);
        }
        this.sendMessageForOtherMethod(e, project);
    }

    protected void processForSelectedText(@NotNull AnActionEvent e, @NotNull Project project) {
        if (e == null) {
            UTActionHandler.$$$reportNull$$$0(12);
        }
        if (project == null) {
            UTActionHandler.$$$reportNull$$$0(13);
        }
        this.sendMessageForOtherMethod(e, project);
    }

    public void processForDir(@NotNull AnActionEvent e, @NotNull Project project, @NotNull VirtualFile virtualFile) {
        if (e == null) {
            UTActionHandler.$$$reportNull$$$0(14);
        }
        if (project == null) {
            UTActionHandler.$$$reportNull$$$0(15);
        }
        if (virtualFile == null) {
            UTActionHandler.$$$reportNull$$$0(16);
        }
    }

    private boolean canOthersPatchUT(VirtualFile virtualFile) {
        return virtualFile != null && !virtualFile.isDirectory();
    }

    private void sendMessageForOtherMethod(@NotNull AnActionEvent e, @NotNull Project project) {
        Editor editor;
        TextDetail textDetail;
        if (e == null) {
            UTActionHandler.$$$reportNull$$$0(17);
        }
        if (project == null) {
            UTActionHandler.$$$reportNull$$$0(18);
        }
        if ((textDetail = SelectUtil.getSelectedTextDetail((Editor)(editor = FileEditorManager.getInstance((Project)project).getSelectedTextEditor()))) == null) {
            return;
        }
        String completeText = textDetail.getCompleteText();
        this.sendMessageForOtherMethod(e, project, completeText);
    }

    private void sendMessageForOtherMethod(@NotNull AnActionEvent e, @NotNull Project project, String text) {
        if (e == null) {
            UTActionHandler.$$$reportNull$$$0(19);
        }
        if (project == null) {
            UTActionHandler.$$$reportNull$$$0(20);
        }
        ChatBaseAction.sendPromptMessage(e, text, this.menuTaskEnum, null, null);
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
            case 2: 
            case 4: 
            case 6: 
            case 9: 
            case 11: 
            case 13: 
            case 15: 
            case 18: 
            case 20: {
                objectArray2 = objectArray3;
                objectArray3[0] = "project";
                break;
            }
            case 7: {
                objectArray2 = objectArray3;
                objectArray3[0] = "clickedPsiElement";
                break;
            }
            case 16: {
                objectArray2 = objectArray3;
                objectArray3[0] = "virtualFile";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/chat/action/ut/UTActionHandler";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "update";
                break;
            }
            case 1: 
            case 2: {
                objectArray = objectArray2;
                objectArray2[2] = "checkAvailability";
                break;
            }
            case 3: 
            case 4: {
                objectArray = objectArray2;
                objectArray2[2] = "processForClick";
                break;
            }
            case 5: 
            case 6: 
            case 7: {
                objectArray = objectArray2;
                objectArray2[2] = "processForClickedElement";
                break;
            }
            case 8: 
            case 9: {
                objectArray = objectArray2;
                objectArray2[2] = "processForSelected";
                break;
            }
            case 10: 
            case 11: {
                objectArray = objectArray2;
                objectArray2[2] = "processForSelectedElement";
                break;
            }
            case 12: 
            case 13: {
                objectArray = objectArray2;
                objectArray2[2] = "processForSelectedText";
                break;
            }
            case 14: 
            case 15: 
            case 16: {
                objectArray = objectArray2;
                objectArray2[2] = "processForDir";
                break;
            }
            case 17: 
            case 18: 
            case 19: 
            case 20: {
                objectArray = objectArray2;
                objectArray2[2] = "sendMessageForOtherMethod";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.ModalityState
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.fileChooser.FileChooser
 *  com.intellij.openapi.fileChooser.FileChooserDescriptor
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VirtualFile
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.ModalityState;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.fileChooser.FileChooser;
import com.intellij.openapi.fileChooser.FileChooserDescriptor;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VirtualFile;
import java.awt.Component;
import java.util.HashMap;
import java.util.Locale;
import javax.swing.JPanel;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class ChooseDirHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(ChooseDirHandler.class);
    private final Project project;
    private final JPanel rootPanel;

    public ChooseDirHandler(Project project, JPanel rootPanel) {
        this.project = project;
        this.rootPanel = rootPanel;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            ChooseDirHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            ChooseDirHandler.$$$reportNull$$$0(1);
        }
        LOGGER.info("upload product query choose dir");
        ApplicationManager.getApplication().invokeLater(() -> {
            try {
                VirtualFile virtualFile;
                JSONObject jsonObject = JSONObject.parseObject((String)data);
                if (jsonObject == null) {
                    callback.failure(0, "invalid data.");
                    return;
                }
                String field = jsonObject.getString("field");
                if (field == null || field.isEmpty()) {
                    callback.failure(0, "field is required.");
                    return;
                }
                String currentPath = jsonObject.getString("currentPath");
                VirtualFile toSelect = null;
                if (currentPath != null && !currentPath.isEmpty()) {
                    toSelect = LocalFileSystem.getInstance().findFileByPath(currentPath);
                }
                if ((virtualFile = FileChooser.chooseFile((FileChooserDescriptor)AutoSignPathUtil.createFileChooserDescriptor((String)field), (Project)this.project, toSelect)) != null && virtualFile.getCanonicalPath() != null) {
                    String respond = this.chooseDirRespond(field, FileUtil.toSystemIndependentName((String)virtualFile.getCanonicalPath()));
                    LOGGER.info(String.format(Locale.ROOT, "ChooseMaterialDir:%s", respond));
                    callback.success(respond);
                } else {
                    LOGGER.warn("cannot choose empty");
                }
            }
            catch (JSONException e) {
                LOGGER.warn("parse json failed");
                callback.failure(0, "parse json failed.");
            }
        }, ModalityState.stateForComponent((Component)this.rootPanel));
    }

    private String chooseDirRespond(String data, String path) {
        HashMap<String, String> jsonObject = new HashMap<String, String>();
        jsonObject.put(data, path);
        return JSON.toJSONString(jsonObject);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[0] = "data";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[0] = "callback";
                break;
            }
        }
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/ChooseDirHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


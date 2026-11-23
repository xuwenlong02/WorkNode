/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.intellij.openapi.project.Project
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.projectmgmt.hos.resignature.PackageContent;
import com.huawei.deveco.projectmgmt.hos.resignature.ReSignService;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.intellij.openapi.project.Project;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class LoadPackageContentHandler
implements CefQueryHandler {
    private final Project project;

    public LoadPackageContentHandler(Project project) {
        this.project = project;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        ProjectModel projectModel;
        if (data == null) {
            LoadPackageContentHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            LoadPackageContentHandler.$$$reportNull$$$0(1);
        }
        if (!((projectModel = ProjectModelManager.getInstance().getTargetProjectModel(this.project)) instanceof HvigorProjectModelV2)) {
            return;
        }
        HvigorProjectModelV2 hvigorProjectModel = (HvigorProjectModelV2)projectModel;
        PackageContent packageContent = ReSignService.getInstance().parsePackageContent(data, hvigorProjectModel);
        callback.success(JSONObject.toJSONString((Object)packageContent, (JSONWriter.Feature[])new JSONWriter.Feature[0]));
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
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/LoadPackageContentHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


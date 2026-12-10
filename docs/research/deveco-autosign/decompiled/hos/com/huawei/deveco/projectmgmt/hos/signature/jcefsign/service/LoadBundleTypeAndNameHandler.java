/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.ProjectBundleType;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.util.concurrent.ExecutorService;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class LoadBundleTypeAndNameHandler
implements CefQueryHandler {
    private static final String KEY_BUNDLE_TYPE = "bundleType";
    private static final String KEY_BUNDLE_NAME = "bundleName";
    private static final String BUNDLE_TYPE_ATOMIC_SERVICE_TO_SHOW = "AtomicService";
    private static final String BUNDLE_TYPE_APPLICATION_TO_SHOW = "Application";
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-NEW_APP_ID_LOAD_BUNDLE_INFO", (int)1);
    private HvigorProjectModelV2<?> projectModel;

    public LoadBundleTypeAndNameHandler(HvigorProjectModelV2<?> projectModel) {
        this.projectModel = projectModel;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            LoadBundleTypeAndNameHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            LoadBundleTypeAndNameHandler.$$$reportNull$$$0(1);
        }
        EXECUTOR.execute(() -> {
            JSONObject jsonObject = new JSONObject();
            String bundleType = this.projectModel.getBundleType();
            if (ProjectBundleType.NEW_APP_ID_APPLICATION_BUNDLE_TYPES.contains(bundleType)) {
                jsonObject.put((Object)KEY_BUNDLE_TYPE, (Object)BUNDLE_TYPE_APPLICATION_TO_SHOW);
            } else if (ProjectBundleType.ATOMIC_SERVICE.getBundleTypeInSDK().equals(bundleType)) {
                jsonObject.put((Object)KEY_BUNDLE_TYPE, (Object)BUNDLE_TYPE_ATOMIC_SERVICE_TO_SHOW);
            } else {
                jsonObject.put((Object)KEY_BUNDLE_TYPE, (Object)"");
            }
            String bundleName = this.projectModel.getBundleName();
            jsonObject.put((Object)KEY_BUNDLE_NAME, (Object)bundleName);
            callback.success(jsonObject.toJSONString(new JSONWriter.Feature[0]));
        });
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
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/LoadBundleTypeAndNameHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


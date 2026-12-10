/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.AclPermissionConfig
 *  com.huawei.deveco.projectmodel.ohos.model.ModuleModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosModuleModel
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.SignManager;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.AclPermissionResp;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AclPermissionConfig;
import com.huawei.deveco.projectmodel.ohos.model.ModuleModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosModuleModel;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class AclPermissionHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(AclPermissionHandler.class);
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT_LOAD_ACL_PERMISSIONS", (int)1);
    private static final String PERMISSION_SEPARATOR = ".";

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            AclPermissionHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            AclPermissionHandler.$$$reportNull$$$0(1);
        }
        EXECUTOR.execute(() -> {
            List<AclPermissionResp> result2 = this.importAclPer();
            String successJson = JSONObject.toJSONString(result2, (JSONWriter.Feature[])new JSONWriter.Feature[0]);
            callback.success(successJson);
        });
    }

    private List<AclPermissionResp> importAclPer() {
        HashMap<String, Set> permissionMap = new HashMap<String, Set>();
        for (ModuleModel moduleModel : SignManager.getInstance().getProjectModel().getModuleModelList()) {
            if (!(moduleModel instanceof OhosModuleModel)) continue;
            String moduleName = moduleModel.getModuleName();
            List permissions = moduleModel.getReqPermissions();
            Set aclPermissionNames = AclPermissionConfig.getAclPermissionNames((ProjectModel)SignManager.getInstance().getProjectModel());
            List<String> aclPermissions = permissions.stream().filter(aclPermissionNames::contains).toList();
            if (aclPermissions == null) continue;
            Iterator<String> iterator2 = aclPermissions.iterator();
            while (iterator2.hasNext()) {
                String aclPermissionRaw;
                String aclPermission = aclPermissionRaw = iterator2.next();
                if (aclPermissionRaw.contains(PERMISSION_SEPARATOR)) {
                    aclPermission = aclPermissionRaw.substring(aclPermissionRaw.lastIndexOf(PERMISSION_SEPARATOR) + 1);
                }
                permissionMap.computeIfAbsent(aclPermission, k -> new HashSet()).add(moduleName);
            }
        }
        ArrayList<AclPermissionResp> result2 = new ArrayList<AclPermissionResp>();
        for (Map.Entry entry : permissionMap.entrySet()) {
            result2.add(new AclPermissionResp((String)entry.getKey(), (Set)entry.getValue()));
        }
        return result2;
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
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/AclPermissionHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


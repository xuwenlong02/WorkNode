/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.FetchAclPermissionDetailsHandler;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.CapabilityService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.util.CapabilityUtil;
import com.huawei.deveco.projectmgmt.ohos.cef.CefQueryHandler;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.concurrent.ExecutorService;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;

public class NoApprovalRequiredHandler
implements CefQueryHandler {
    private static final Logger LOGGER = Logger.getInstance(NoApprovalRequiredHandler.class);
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT_REQUEST_NO_APPROVAL_KITS", (int)1);
    private final ProjectModel projectModel;

    public NoApprovalRequiredHandler(ProjectModel projectModel) {
        this.projectModel = projectModel;
    }

    public void onQuery(@NotNull String data, @NotNull CefQueryCallback callback) {
        if (data == null) {
            NoApprovalRequiredHandler.$$$reportNull$$$0(0);
        }
        if (callback == null) {
            NoApprovalRequiredHandler.$$$reportNull$$$0(1);
        }
        EXECUTOR.execute(() -> {
            try {
                JSONObject dataObject = JSON.parseObject((String)data);
                JSONArray kits = dataObject.getJSONArray("kits");
                Optional<String> teamIdOption = FetchAclPermissionDetailsHandler.getCurrentTeamId(dataObject, this.projectModel.getProject());
                String teamId = teamIdOption.orElseGet(() -> LoginAccount.getInstance().getUserId());
                List noApprovalKits = JSON.parseArray((String)kits.toJSONString(new JSONWriter.Feature[0]), CapabilityService.Service.class);
                ResultInfo resultInfo = new ResultInfo();
                CapabilityUtil.subscribe(resultInfo, noApprovalKits, this.projectModel, teamId);
                if (!resultInfo.isSuccess()) {
                    LOGGER.warn(String.format(Locale.ROOT, "request no approval kits failed: %s", resultInfo.getResultContent()));
                    callback.failure(-1, HosProjectMgmtBundle.message("capabilities.subscribe.fail", new Object[0]));
                    return;
                }
                callback.success("");
            }
            catch (JSONException exception) {
                LOGGER.warn("failed to parse no approval required kits handler data.");
                callback.failure(-1, HosProjectMgmtBundle.message("capabilities.subscribe.fail", new Object[0]));
            }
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
        objectArray[1] = "com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/NoApprovalRequiredHandler";
        objectArray[2] = "onQuery";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


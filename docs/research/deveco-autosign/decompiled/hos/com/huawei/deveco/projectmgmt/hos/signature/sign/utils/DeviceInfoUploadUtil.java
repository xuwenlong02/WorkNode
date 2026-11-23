/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.common.privacy.setting.SendUsageSettingState
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.intellij.openapi.application.ApplicationInfo
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.SystemInfo
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.apache.http.client.methods.CloseableHttpResponse
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.utils;

import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.common.privacy.setting.SendUsageSettingState;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.SignManager;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.AutoSignParam;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.DeviceProjectUploadRequest;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ExtAttribute;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.intellij.openapi.application.ApplicationInfo;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import org.apache.http.client.methods.CloseableHttpResponse;

public class DeviceInfoUploadUtil {
    private static final Logger LOGGER = Logger.getInstance(DeviceInfoUploadUtil.class);
    private static final String EVENT_ID = "CREATE_LOCAL_DEBUG_PROFILE";
    private static final String ENTITY_TYPE = "APP";
    private static final String EVENT_ACTION = "PKG_UPLOADED";
    private static final String SOURCE_SYSTEM = "DevEco Studio";
    private static final String SOURCE_ID = "";
    private static final String KEY_DEVICE_TYPE = "const.product.devicetype";
    private static final String KEY_SDK_API_VER_DIST = "const.product.os.dist.apiname";
    private static final String KEY_SDK_API_VER = "const.ohos.apiversion";
    private static final String KEY_ROM_VER = "const.product.software.version";
    private static final String KEY_MARKET_NAME = "const.product.name";
    private static final String KEY_MODEL = "const.product.model";
    private static final String KEY_HARMONY_OS_NAME = "const.product.os.dist.name";
    private static final String KEY_HARMONY_OS_VERSION = "const.product.os.dist.version";
    private static final String FAIL_PREFIX = "[Fail]";
    private static final String HDC_SHELL_PARAM = "shell";
    private static final String HDC_PARAM_PARAM = "param";
    private static final String HDC_PARAM_GET = "get";
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"DEVICE_INFO_UPLOAD", (int)1);

    private DeviceInfoUploadUtil() {
    }

    private static String getHdcTool() {
        String hdc = "hdc.exe";
        if (SystemInfo.isLinux || SystemInfo.isMac) {
            hdc = "hdc";
        }
        return hdc;
    }

    public static void uploadDeviceInfoList(ResultInfo deviceResultInfo, AutoSigningConfigsService service) {
        ProjectModel projectModel = SignManager.getInstance().getProjectModel();
        if (projectModel == null) {
            LOGGER.warn("DeviceInfoUploadUtil: projectModel is null, skip upload");
            return;
        }
        if (deviceResultInfo == null || deviceResultInfo.getResult() == null || deviceResultInfo.getResult().isEmpty()) {
            LOGGER.warn("DeviceInfoUploadUtil: device list is empty, skip upload");
            return;
        }
        if (!SendUsageSettingState.getInstance().isSendByDefault()) {
            LOGGER.warn("DeviceInfoUploadUtil: user not agreed to send usage, skip upload");
            return;
        }
        EXECUTOR.execute(() -> {
            List<String> deviceIdList = deviceResultInfo.getResult();
            for (String deviceId : deviceIdList) {
                DeviceInfoUploadUtil.uploadDeviceInfo(projectModel, deviceId, service);
            }
        });
    }

    private static void uploadDeviceInfo(ProjectModel projectModel, String deviceId, AutoSigningConfigsService service) {
        DeviceProjectUploadRequest request = DeviceInfoUploadUtil.buildUploadParams(projectModel, deviceId, service);
        String url = CommonUtil.getCloudRequestUrl("upload.device.project.info");
        DeviceInfoUploadUtil.postUploadRequest(url, request, projectModel.getProject(), service);
    }

    private static DeviceProjectUploadRequest buildUploadParams(ProjectModel projectModel, String deviceId, AutoSigningConfigsService service) {
        DeviceProjectUploadRequest request = new DeviceProjectUploadRequest();
        request.setEventId(EVENT_ID);
        request.setEntityType(ENTITY_TYPE);
        request.setEventAction(EVENT_ACTION);
        request.setSourceSystem(SOURCE_SYSTEM);
        request.setSourceId(SOURCE_ID);
        request.setOperatorId(LoginAccount.getInstance().getUserId());
        request.setEntityId(LoginAccount.getInstance().getUserId());
        ResultInfo sdkPathResult = CommonUtil.getAutoSignToolchainsPath();
        String sdkPath = SOURCE_ID;
        String hdcTool = DeviceInfoUploadUtil.getHdcTool();
        if (!sdkPathResult.isSuccess() || sdkPathResult.getResultContent() == null) {
            LOGGER.warn("Failed to get SDK path, reason: " + sdkPathResult.getResultContent());
            request.setExtAttributes(new ArrayList<ExtAttribute>());
            return request;
        }
        sdkPath = sdkPathResult.getResultContent();
        ArrayList<ExtAttribute> extAttributes = new ArrayList<ExtAttribute>();
        extAttributes.add(new ExtAttribute("appID", AutoSignParam.getInstance().getAppId()));
        extAttributes.add(new ExtAttribute("deviceType", DeviceInfoUploadUtil.getDeviceParam(deviceId, KEY_DEVICE_TYPE, sdkPath, hdcTool, service)));
        extAttributes.add(new ExtAttribute("sdkAPIVer", DeviceInfoUploadUtil.getSdkApiVer(deviceId, sdkPath, hdcTool, service)));
        extAttributes.add(new ExtAttribute("romVer", DeviceInfoUploadUtil.getDeviceParam(deviceId, KEY_ROM_VER, sdkPath, hdcTool, service)));
        extAttributes.add(new ExtAttribute("bundleName", DeviceInfoUploadUtil.getBundleName(projectModel)));
        extAttributes.add(new ExtAttribute("marketName", DeviceInfoUploadUtil.getDeviceParam(deviceId, KEY_MARKET_NAME, sdkPath, hdcTool, service)));
        extAttributes.add(new ExtAttribute("model", DeviceInfoUploadUtil.getDeviceParam(deviceId, KEY_MODEL, sdkPath, hdcTool, service)));
        extAttributes.add(new ExtAttribute("harmonyOSVer", DeviceInfoUploadUtil.getHarmonyOsVer(deviceId, sdkPath, hdcTool, service)));
        extAttributes.add(new ExtAttribute("devEcoStudioVer", DeviceInfoUploadUtil.getDevEcoStudioVer()));
        request.setExtAttributes(extAttributes);
        return request;
    }

    private static String getBundleName(ProjectModel projectModel) {
        if (projectModel != null) {
            return projectModel.getBundleName();
        }
        return SOURCE_ID;
    }

    private static String getDevEcoStudioVer() {
        ApplicationInfo applicationInfo = ApplicationInfo.getInstance();
        return applicationInfo.getFullApplicationName();
    }

    private static String getDeviceParam(String deviceId, String key, String sdkPath, String hdcTool, AutoSigningConfigsService service) {
        ArrayList<String> commandList = new ArrayList<String>();
        commandList.add(sdkPath + hdcTool);
        commandList.add("-t");
        commandList.add(deviceId);
        commandList.add(HDC_SHELL_PARAM);
        commandList.add(HDC_PARAM_PARAM);
        commandList.add(HDC_PARAM_GET);
        commandList.add(key);
        ProcessBuilder processBuilder = new ProcessBuilder(commandList);
        ResultInfo resultInfo = service.runCommand(processBuilder, null);
        if (resultInfo.getResult() == null || resultInfo.getResult().isEmpty()) {
            LOGGER.warn("DeviceInfoUploadUtil: get device param failed, key: " + key + ", reason: command result is empty");
            return SOURCE_ID;
        }
        String output = resultInfo.getResult().get(0).trim();
        if (output.startsWith(FAIL_PREFIX)) {
            LOGGER.warn("DeviceInfoUploadUtil: get device param failed, key: " + key + ", reason: " + output);
            return SOURCE_ID;
        }
        return output;
    }

    private static String getSdkApiVer(String deviceId, String sdkPath, String hdcTool, AutoSigningConfigsService service) {
        String distVer = DeviceInfoUploadUtil.getDeviceParam(deviceId, KEY_SDK_API_VER_DIST, sdkPath, hdcTool, service);
        String apiVer = DeviceInfoUploadUtil.getDeviceParam(deviceId, KEY_SDK_API_VER, sdkPath, hdcTool, service);
        return String.format(Locale.ENGLISH, "%s(%s)", distVer, apiVer);
    }

    private static String getHarmonyOsVer(String deviceId, String sdkPath, String hdcTool, AutoSigningConfigsService service) {
        String osName = DeviceInfoUploadUtil.getDeviceParam(deviceId, KEY_HARMONY_OS_NAME, sdkPath, hdcTool, service);
        String osVersion = DeviceInfoUploadUtil.getDeviceParam(deviceId, KEY_HARMONY_OS_VERSION, sdkPath, hdcTool, service);
        if (osName.isEmpty() || osVersion.isEmpty()) {
            return SOURCE_ID;
        }
        return osName + " " + osVersion;
    }

    private static void postUploadRequest(String url, DeviceProjectUploadRequest request, Project project, AutoSigningConfigsService service) {
        if (project == null) {
            LOGGER.warn("DeviceInfoUploadUtil: project is null, skip upload");
            return;
        }
        String oauth2Token = DeviceInfoUploadUtil.getOAuth2Token();
        if (oauth2Token == null || oauth2Token.isEmpty()) {
            LOGGER.warn("DeviceInfoUploadUtil: OAuth2 token is empty, skip upload");
            return;
        }
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("oauth2Token", oauth2Token);
        JSONObject params = JSONObject.parseObject((String)JSONObject.toJSONString((Object)request, (JSONWriter.Feature[])new JSONWriter.Feature[0]));
        CloseableHttpResponse response = RequestAdapter.getInstance().doPost(url, header, params);
        int statusCode = 0;
        if (response != null && response.getStatusLine() != null) {
            statusCode = response.getStatusLine().getStatusCode();
        }
        if (statusCode == 200 || statusCode == 201) {
            String responseContent = service.buildPostResponseContent(response, project, url, header, params);
            LOGGER.info(String.format(Locale.ENGLISH, "uploadDeviceInfo_responseContent: %s", responseContent));
            if (responseContent == null || responseContent.isEmpty()) {
                LOGGER.warn("DeviceInfoUploadUtil: upload device info failed, response content is empty");
            } else if (!responseContent.contains("\"code\":0")) {
                LOGGER.warn("DeviceInfoUploadUtil: upload device info failed, response code is not 0");
            } else {
                LOGGER.info("DeviceInfoUploadUtil: upload device info success");
            }
        } else {
            LOGGER.warn("DeviceInfoUploadUtil: upload device info failed, statusCode: " + statusCode);
        }
    }

    private static String getOAuth2Token() {
        Map headers = HttpHeader.getInstance().getHeaders();
        if (headers != null) {
            return (String)headers.get("accessToken");
        }
        return SOURCE_ID;
    }
}


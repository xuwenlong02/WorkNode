/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice
 *  com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager
 *  com.huawei.deveco.insight.ohos.common.ProfilerError
 *  com.huawei.deveco.insight.ohos.common.Response
 *  com.huawei.deveco.insight.ohos.model.dto.request.common.DeviceKeyRequest
 *  com.huawei.deveco.insight.ohos.model.dto.request.process.ProcessMonitorRequest
 *  com.huawei.deveco.insight.ohos.model.dto.response.process.ApplicationResponse
 *  com.huawei.deveco.insight.ohos.model.dto.response.process.ProcessResponse
 *  com.huawei.deveco.insight.ohos.resourcehandler.controller.RequestMapping
 *  com.huawei.deveco.insight.ohos.service.common.AppProcessService
 *  com.huawei.deveco.insight.ohos.utils.JsonUtil
 *  com.huawei.deveco.insight.ohos.utils.StringUtil
 *  com.huawei.deveco.insight.ohos.utils.ValidateUtil
 *  com.huawei.deveco.insight.ohos.utils.annotations.ParsedJson
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.insight.ohos.processor;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.Response;
import com.huawei.deveco.insight.ohos.model.dto.request.common.DeviceKeyRequest;
import com.huawei.deveco.insight.ohos.model.dto.request.process.ProcessMonitorRequest;
import com.huawei.deveco.insight.ohos.model.dto.response.process.AppProvisionTypeResponse;
import com.huawei.deveco.insight.ohos.model.dto.response.process.ApplicationDebugResponse;
import com.huawei.deveco.insight.ohos.model.dto.response.process.ApplicationProfileableResponse;
import com.huawei.deveco.insight.ohos.model.dto.response.process.ApplicationResponse;
import com.huawei.deveco.insight.ohos.model.dto.response.process.ApplicationTypeResponse;
import com.huawei.deveco.insight.ohos.model.dto.response.process.DeviceResponse;
import com.huawei.deveco.insight.ohos.model.dto.response.process.ForegroundAppsResponse;
import com.huawei.deveco.insight.ohos.model.dto.response.process.ProcessResponse;
import com.huawei.deveco.insight.ohos.resourcehandler.controller.RequestMapping;
import com.huawei.deveco.insight.ohos.service.common.AppProcessService;
import com.huawei.deveco.insight.ohos.utils.JsonUtil;
import com.huawei.deveco.insight.ohos.utils.StringUtil;
import com.huawei.deveco.insight.ohos.utils.ValidateUtil;
import com.huawei.deveco.insight.ohos.utils.annotations.ParsedJson;
import java.util.List;
import java.util.Optional;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@RequestMapping(path="hdc.deviceProcess")
public class ProcessProcessor {
    @Generated
    private static final Logger LOGGER = LoggerFactory.getLogger(ProcessProcessor.class);

    @RequestMapping(path="hdc.listDevice")
    public static Response<?> queryDevice(JSONObject params) {
        DeviceResponse deviceResponse = DeviceResponse.builder().deviceList(AppProcessService.getInstance().queryDevice()).build();
        return Response.success((Object)deviceResponse);
    }

    @RequestMapping(path="hdc.addSystemProcessAndApplicationsMonitor")
    public static Response<?> startApplicationMonitor(JSONObject params) {
        DeviceKeyRequest request = (DeviceKeyRequest)JsonUtil.parseObject((JSONObject)params, DeviceKeyRequest.class);
        ValidateUtil.validate((Object)request);
        String deviceKey = request.getDeviceKey();
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("process processor startApplicationMonitor, HarmonyDeviceManager connectDevice failed");
            return Response.failure((ProfilerError)ProfilerError.SERVER_INTERNAL_ERROR);
        }
        AppProcessService.getInstance().startMonitorApplication((IHarmonyDevice)device.get());
        return Response.success();
    }

    @RequestMapping(path="hdc.listSystemProcessAndApplications")
    public static Response<?> queryApplication(JSONObject params) {
        DeviceKeyRequest request = (DeviceKeyRequest)JsonUtil.parseObject((JSONObject)params, DeviceKeyRequest.class);
        ValidateUtil.validate((Object)request);
        String deviceKey = request.getDeviceKey();
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("process processor queryApplication, device is empty");
            return Response.failure((ProfilerError)ProfilerError.SERVER_INTERNAL_ERROR);
        }
        ApplicationResponse applicationResponse = AppProcessService.getInstance().queryApplication();
        applicationResponse.setDeviceKey(deviceKey);
        return Response.success((Object)applicationResponse);
    }

    @RequestMapping(path="hdc.addApplicationMonitor")
    public static Response<?> startProcessMonitor(JSONObject params) {
        ProcessMonitorRequest request = (ProcessMonitorRequest)JsonUtil.parseObject((JSONObject)params, ProcessMonitorRequest.class);
        ValidateUtil.validate((Object)request);
        String deviceKey = request.getDeviceKey();
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("process processor startProcessMonitor, HarmonyDeviceManager connectDevice failed");
            return Response.failure((ProfilerError)ProfilerError.SERVER_INTERNAL_ERROR);
        }
        AppProcessService.getInstance().startMonitorProcess((IHarmonyDevice)device.get(), request.getBundleName());
        return Response.success();
    }

    @RequestMapping(path="hdc.listApplicationProcess")
    public static Response<?> queryAppProcess(JSONObject params) {
        ProcessMonitorRequest request = (ProcessMonitorRequest)JsonUtil.parseObject((JSONObject)params, ProcessMonitorRequest.class);
        ValidateUtil.validate((Object)request);
        String deviceKey = request.getDeviceKey();
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("process processor queryProcess, device is empty");
            return Response.failure((ProfilerError)ProfilerError.SERVER_INTERNAL_ERROR);
        }
        ProcessResponse processResponse = AppProcessService.getInstance().queryProcess(deviceKey, request.getBundleName());
        processResponse.setDeviceKey(deviceKey);
        processResponse.setBundleName(request.getBundleName());
        return Response.success((Object)processResponse);
    }

    @RequestMapping(path="hdc.stopSystemProcessAndApplicationsMonitor")
    public static Response<?> stopApplicationMonitor(@ParsedJson DeviceKeyRequest request) {
        String deviceKey = request.getDeviceKey();
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("process processor stopApplicationMonitor, device is empty");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        LOGGER.info("start stopApplicationMonitor, device key is {}", (Object)StringUtil.anonymousString((String)deviceKey));
        AppProcessService.getInstance().stopApplicationMonitor(deviceKey, request.isShouldClearCache());
        return Response.success();
    }

    @RequestMapping(path="hdc.stopApplicationMonitor")
    public static Response<?> stopProcessMonitor(@ParsedJson ProcessMonitorRequest request) {
        String deviceKey = request.getDeviceKey();
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("process processor stopProcessMonitor, device is empty");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        LOGGER.info("start stopProcessMonitor, device is {}, name is {}", (Object)StringUtil.anonymousString((String)deviceKey), (Object)StringUtil.anonymousString((String)request.getBundleName()));
        AppProcessService.getInstance().stopProcessMonitor(deviceKey, request.getBundleName(), request.isShouldClearCache());
        return Response.success();
    }

    @RequestMapping(path="hdc.getApplicationDebugInfo")
    public static Response<?> getApplicationDebugInfo(JSONObject params) {
        ProcessMonitorRequest request = (ProcessMonitorRequest)JsonUtil.parseObject((JSONObject)params, ProcessMonitorRequest.class);
        ValidateUtil.validate((Object)request);
        String deviceKey = request.getDeviceKey();
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("process processor getApplicationDebugInfo, device is empty");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        boolean isDebug = AppProcessService.getInstance().getApplicationDebugInfo((IHarmonyDevice)device.get(), request.getBundleName());
        return Response.success((Object)ApplicationDebugResponse.builder().isDebug(isDebug).build());
    }

    @RequestMapping(path="hdc.getAppProvisionTypeInfo")
    public static Response<?> getAppProvisionTypeInfo(JSONObject params) {
        ProcessMonitorRequest request = (ProcessMonitorRequest)JsonUtil.parseObject((JSONObject)params, ProcessMonitorRequest.class);
        ValidateUtil.validate((Object)request);
        String deviceKey = request.getDeviceKey();
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("process processor getAppProvisionType, device is empty");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        String provisionType = AppProcessService.getInstance().getAppProvisionType((IHarmonyDevice)device.get(), request.getBundleName());
        return Response.success((Object)AppProvisionTypeResponse.builder().appProvisionType(provisionType).build());
    }

    @RequestMapping(path="hdc.getApplicationProfileableInfo")
    public static Response<?> getApplicationProfileableInfo(JSONObject params) {
        ProcessMonitorRequest request = (ProcessMonitorRequest)JsonUtil.parseObject((JSONObject)params, ProcessMonitorRequest.class);
        ValidateUtil.validate((Object)request);
        String deviceKey = request.getDeviceKey();
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("process processor getApplicationProfileableInfo, device is empty");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        String profileable = AppProcessService.getInstance().getAppProfileable((IHarmonyDevice)device.get(), request.getBundleName());
        return Response.success((Object)ApplicationProfileableResponse.builder().profileable(profileable).build());
    }

    @RequestMapping(path="hdc.monitorProcessState")
    public static Response<?> monitorProfiledProcess(@ParsedJson ProcessMonitorRequest request) {
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(request.getDeviceKey());
        if (device.isEmpty()) {
            LOGGER.warn("Failed to execute monitorProfiledProcess, caused: device is empty.");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        if ("start".equals(request.getType())) {
            AppProcessService.getInstance().startMonitorProfiledProcess((IHarmonyDevice)device.get(), request);
        } else {
            AppProcessService.getInstance().stopMonitorProfiledProcess((IHarmonyDevice)device.get(), request);
        }
        return Response.success();
    }

    @RequestMapping(path="hdc.getApplicationTypeInfo")
    public static Response<?> getApplicationTypeInfo(@ParsedJson ProcessMonitorRequest request) {
        String deviceKey = request.getDeviceKey();
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("process processor getApplicationTypeInfo, device is empty");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        boolean isCangjie = AppProcessService.getInstance().getApplicationTypeInfo((IHarmonyDevice)device.get(), request.getBundleName());
        return Response.success((Object)ApplicationTypeResponse.builder().cangjie(isCangjie).build());
    }

    @RequestMapping(path="hdc.getForegroundApplications")
    public static Response<?> getForegroundApplications(JSONObject params) {
        DeviceKeyRequest request = (DeviceKeyRequest)JsonUtil.parseObject((JSONObject)params, DeviceKeyRequest.class);
        ValidateUtil.validate((Object)request);
        String deviceKey = request.getDeviceKey();
        Optional device = OpenHarmonyDeviceManager.getInstance().getDeviceByKey(deviceKey);
        if (device.isEmpty()) {
            LOGGER.warn("process processor getForegroundApplications, device is empty");
            return Response.failure((ProfilerError)ProfilerError.DEVICE_EMPTY);
        }
        List foregroundApps = AppProcessService.getInstance().getForegroundApplications((IHarmonyDevice)device.get());
        return Response.success((Object)ForegroundAppsResponse.builder().foregroundApps(foregroundApps).build());
    }
}


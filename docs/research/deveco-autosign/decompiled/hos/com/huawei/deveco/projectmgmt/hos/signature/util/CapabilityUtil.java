/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONReader$Feature
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.alibaba.fastjson2.TypeReference
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.util.ProjectUtil
 *  com.huawei.deveco.projectmodel.ohos.util.TraceUtils
 *  com.huawei.deveco.projectmodel.ohos.v2.ProductV2
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProductV2
 *  com.intellij.DynamicBundle
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.project.ProjectManager
 *  com.intellij.openapi.util.Pair
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.client.methods.CloseableHttpResponse
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.util;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONReader;
import com.alibaba.fastjson2.JSONWriter;
import com.alibaba.fastjson2.TypeReference;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.resources.WhiteCapabilityBundle;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.SignManager;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.AutoSignParam;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.CapabilityApplyTraceData;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.CapabilityInfo;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.CapabilityService;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.SignatureCodeInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.util.ProjectUtil;
import com.huawei.deveco.projectmodel.ohos.util.TraceUtils;
import com.huawei.deveco.projectmodel.ohos.v2.ProductV2;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProductV2;
import com.intellij.DynamicBundle;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.project.ProjectManager;
import com.intellij.openapi.util.Pair;
import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.jetbrains.annotations.NotNull;

public class CapabilityUtil {
    private static final Logger LOGGER = Logger.getInstance(CapabilityUtil.class);
    private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
    private static final int OPERATION_ENABLE = 1;
    private static final int ALREADY_APPLY_FLAG = 1;
    private static final int NO_NEED_APPROVAL_FLAG = 0;
    private static final String NO_APPROVAL_DESC = "Permission exempt from approval";
    private static final int NEED_APPROVAL_FLAG = 1;
    private static final int ALLOW_OPEN_IDE = 1;
    private static final int APPLY_STATUS_APPLYING = 0;
    private static final int APPLY_STATUS_APPROVED = 1;
    private static final int APPLY_STATUS_REJECTED = 2;
    private static final String CHINESE_LANGUAGE_FLAG = "zh";
    private static final String SERVICE_LANGUAGE_ZH = "zh_CN";
    private static final String SERVICE_LANGUAGE_EN = "en_US";
    private static final String SUBSERVICE_LANGUAGE_ZH = "CN";
    private static final String SUBSERVICE_LANGUAGE_EN = "EN";
    private static final Set<String> DEFAULT_SHOW_LANGUAGE = Set.of("en_US", "EN");
    private static final Set<String> WHITE_CAPABILITY_LIST = CapabilityUtil.loadWhiteCapabilityList();
    private static final Set<String> REQUIRE_APPROVAL_BLACKLIST = Set.of();
    private static Map<String, String> reqBodyMap = Map.of("AppOrder", "appOrderReq", "AGC", "agcReq", "Alliance", "allianceReq");

    private static Set<String> loadWhiteCapabilityList() {
        String whiteCapabilityStr = WhiteCapabilityBundle.message("white.capability.list", new Object[0]);
        return Set.of(whiteCapabilityStr.split(",")).stream().map(String::trim).collect(Collectors.toSet());
    }

    public static JsonParseResult parseAndValidateJson(String data) {
        try {
            JSONObject jsonObject = JSON.parseObject((String)data);
            if (jsonObject == null || jsonObject.isEmpty()) {
                return JsonParseResult.failure("JSON data is empty");
            }
            return JsonParseResult.success(jsonObject);
        }
        catch (JSONException e) {
            return JsonParseResult.failure("JSON parse error");
        }
    }

    public static CapabilityService search(JSONObject jsonObject, ProjectModel projectModel) {
        Pair<String, String> appProjectInfo;
        String bundleName;
        String teamId;
        String url = CommonUtil.getAgcUpsRequestUrl("get.aggregate.info");
        HashMap<String, String> header = new HashMap<String, String>();
        Object teamIdInfo = jsonObject.get("teamId");
        String string = teamId = teamIdInfo != null ? teamIdInfo.toString() : "";
        if (StringUtils.isBlank((CharSequence)teamId)) {
            Map<String, String> userTeamList = SERVICE.getUserTeamList(projectModel.getProject());
            Optional firstTeamInfo = userTeamList.keySet().stream().findFirst();
            if (firstTeamInfo.isEmpty()) {
                LOGGER.info("fetch team info is null");
                return null;
            }
            teamId = (String)firstTeamInfo.get();
        }
        header.put("Content-Type", "application/json");
        header.put("uid", LoginAccount.getInstance().getUserId());
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put("teamId", teamId);
        HashMap<String, String> params = new HashMap<String, String>();
        ProductV2 activeProduct = projectModel.getActiveProduct();
        if (!(activeProduct instanceof HvigorProductV2)) {
            LOGGER.info("current active product is not HvigorProductV2");
            return null;
        }
        HvigorProductV2 hvigorProductV2 = (HvigorProductV2)activeProduct;
        Object bundleNameObject = jsonObject.get("bundleName");
        String string2 = bundleName = bundleNameObject != null ? bundleNameObject.toString() : "";
        if (StringUtils.isBlank((CharSequence)bundleName)) {
            String string3 = bundleName = StringUtils.isEmpty((CharSequence)hvigorProductV2.getBundleName()) ? hvigorProductV2.getBundleName() : projectModel.getBundleName();
        }
        if ((appProjectInfo = SERVICE.getAppProjectInfo(projectModel.getProject(), bundleName)) == null) {
            LOGGER.warn("failed to find app info.");
            return new CapabilityService();
        }
        CapabilityUtil.setProjectIdAndAppId(params, (String)appProjectInfo.getSecond(), (String)appProjectInfo.getFirst());
        Optional<CloseableHttpResponse> responseResult = Optional.ofNullable(RequestAdapter.getInstance().doGet(url, header, params));
        if (responseResult.isEmpty()) {
            return new CapabilityService();
        }
        String responseContent = SERVICE.buildGetResponseContent(responseResult.get(), ProjectManager.getInstance().getDefaultProject(), url, header);
        try {
            return (CapabilityService)JSON.parseObject((String)responseContent, (TypeReference)new TypeReference<CapabilityService>(){}, (JSONReader.Feature[])new JSONReader.Feature[0]);
        }
        catch (JSONException e) {
            LOGGER.error("response parse error");
            return new CapabilityService();
        }
    }

    private static void setProjectIdAndAppId(@NotNull Map<String, String> params, String projectId, String appId) {
        if (params == null) {
            CapabilityUtil.$$$reportNull$$$0(0);
        }
        params.put("projectId", projectId);
        params.put("appId", appId);
        AutoSignParam.getInstance().setProjectId(projectId);
        AutoSignParam.getInstance().setAppId(appId);
    }

    public static void subscribe(ResultInfo resultInfo, List<CapabilityService.Service> noApprovalKits, ProjectModel projectModel, String teamId) {
        String projectId = ProjectUtil.getProjectId((String)projectModel.getProjectPath());
        String bundleName = projectModel.getBundleName();
        Map<String, List<JSONObject>> reqBodyInfMap = CapabilityUtil.getKeywordMap(resultInfo, noApprovalKits, bundleName, teamId);
        if (reqBodyInfMap.isEmpty() || !resultInfo.isSuccess()) {
            return;
        }
        CapabilityUtil.traceCapabilityApplyResult(reqBodyInfMap, projectId, bundleName);
        Object url = CommonUtil.getAgcUpsRequestUrl("subscribe.aggregate.info");
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("Content-Type", "application/json");
        header.put("uid", LoginAccount.getInstance().getUserId());
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put("teamId", teamId);
        url = (String)url + "?projectId=" + AutoSignParam.getInstance().getProjectId();
        url = (String)url + "&appId=" + AutoSignParam.getInstance().getAppId();
        JSONObject reqBodyJson = JSONObject.from(reqBodyInfMap);
        CloseableHttpResponse closeableHttpResponse = RequestAdapter.getInstance().doPost((String)url, header, reqBodyJson);
        String responseContent = SERVICE.buildPostResponseContent(closeableHttpResponse, SignManager.getInstance().getProject(), (String)url, header, reqBodyJson);
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.info("addDevice responseContent is null.");
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.SUBSCRIBE_CAPABILITIES_ERROR, new Object[0]);
        }
    }

    private static void traceCapabilityApplyResult(Map<String, List<JSONObject>> reqBodyInfMap, String projectId, String bundleName) {
        List jsonObjectList = reqBodyInfMap.values().stream().flatMap(Collection::stream).toList();
        CapabilityApplyTraceData traceData = new CapabilityApplyTraceData();
        ArrayList<CapabilityInfo> capabilityInfos = new ArrayList<CapabilityInfo>();
        for (JSONObject jsonObject : jsonObjectList) {
            CapabilityInfo capabilityInfo = new CapabilityInfo();
            capabilityInfo.setServiceName(CapabilityUtil.getStringOrDefault(jsonObject, "serviceName"));
            capabilityInfo.setCapabilityKey(CapabilityUtil.getStringOrDefault(jsonObject, "permission"));
            capabilityInfo.setCapabilityName("");
            capabilityInfos.add(capabilityInfo);
        }
        traceData.setCapability(capabilityInfos);
        traceData.setApplyResult("success");
        traceData.setFailedCause("");
        TraceUtils.trace((String)"CapabilityApply", (String)JSONObject.toJSONString((Object)traceData, (JSONWriter.Feature[])new JSONWriter.Feature[0]), (String)bundleName, (String)projectId);
    }

    private static String getStringOrDefault(JSONObject jsonObject, String key) {
        if (Objects.isNull(jsonObject) || !jsonObject.containsKey(key)) {
            return "";
        }
        String value = jsonObject.getString(key);
        return Objects.isNull(value) ? "" : value;
    }

    public static List<CapabilityService.Service> filterCapabilityServiceInfo(CapabilityService capabilityService, boolean hasSubScribe) {
        if (capabilityService == null || capabilityService.getServices() == null || capabilityService.getServices().isEmpty()) {
            return new ArrayList<CapabilityService.Service>();
        }
        String serviceLocale = CHINESE_LANGUAGE_FLAG.equals(DynamicBundle.getLocale().getLanguage()) ? SERVICE_LANGUAGE_ZH : SERVICE_LANGUAGE_EN;
        String subServiceLocale = CHINESE_LANGUAGE_FLAG.equals(DynamicBundle.getLocale().getLanguage()) ? SUBSERVICE_LANGUAGE_ZH : SUBSERVICE_LANGUAGE_EN;
        return CapabilityUtil.filterAndProcessServices(capabilityService.getServices(), serviceLocale, subServiceLocale, hasSubScribe);
    }

    public static List<CapabilityService.Service> filterRequireApprovalCapabilityServiceInfo(CapabilityService capabilityService, boolean hasSubScribe) {
        if (capabilityService == null || capabilityService.getServices() == null || capabilityService.getServices().isEmpty()) {
            return new ArrayList<CapabilityService.Service>();
        }
        String serviceLocale = CHINESE_LANGUAGE_FLAG.equals(DynamicBundle.getLocale().getLanguage()) ? SERVICE_LANGUAGE_ZH : SERVICE_LANGUAGE_EN;
        String subServiceLocale = CHINESE_LANGUAGE_FLAG.equals(DynamicBundle.getLocale().getLanguage()) ? SUBSERVICE_LANGUAGE_ZH : SUBSERVICE_LANGUAGE_EN;
        return CapabilityUtil.filterAndProcessRequireApprovalServices(capabilityService.getServices(), serviceLocale, subServiceLocale, hasSubScribe);
    }

    public static List<CapabilityService.Service> getFlatNoApprovalServices(CapabilityService capabilityService, boolean hasSubScribe) {
        if (capabilityService == null || capabilityService.getServices() == null || capabilityService.getServices().isEmpty()) {
            return new ArrayList<CapabilityService.Service>();
        }
        String serviceLocale = CHINESE_LANGUAGE_FLAG.equals(DynamicBundle.getLocale().getLanguage()) ? SERVICE_LANGUAGE_ZH : SERVICE_LANGUAGE_EN;
        String subServiceLocale = CHINESE_LANGUAGE_FLAG.equals(DynamicBundle.getLocale().getLanguage()) ? SUBSERVICE_LANGUAGE_ZH : SUBSERVICE_LANGUAGE_EN;
        return capabilityService.getServices().stream().flatMap(service -> CapabilityUtil.flattenService(service, serviceLocale, subServiceLocale, hasSubScribe, false)).collect(Collectors.toList());
    }

    public static List<CapabilityService.Service> getFlatRequireApprovalServices(CapabilityService capabilityService, boolean hasSubScribe) {
        if (capabilityService == null || capabilityService.getServices() == null || capabilityService.getServices().isEmpty()) {
            return new ArrayList<CapabilityService.Service>();
        }
        String serviceLocale = CHINESE_LANGUAGE_FLAG.equals(DynamicBundle.getLocale().getLanguage()) ? SERVICE_LANGUAGE_ZH : SERVICE_LANGUAGE_EN;
        String subServiceLocale = CHINESE_LANGUAGE_FLAG.equals(DynamicBundle.getLocale().getLanguage()) ? SUBSERVICE_LANGUAGE_ZH : SUBSERVICE_LANGUAGE_EN;
        return capabilityService.getServices().stream().filter(service -> !REQUIRE_APPROVAL_BLACKLIST.contains(service.getServiceName())).flatMap(service -> CapabilityUtil.flattenService(service, serviceLocale, subServiceLocale, hasSubScribe, true)).collect(Collectors.toList());
    }

    public static CapabilityService getWhiteListCapabilities(CapabilityService capabilityService) {
        if (capabilityService != null && capabilityService.getServices() != null) {
            capabilityService.setServices(capabilityService.getServices().stream().filter(service -> WHITE_CAPABILITY_LIST.contains(service.getServiceName())).collect(Collectors.toList()));
        }
        return capabilityService;
    }

    private static Stream<CapabilityService.Service> flattenService(CapabilityService.Service service, String serviceLocale, String subServiceLocale, boolean hasSubScribe, boolean isRequireApproval) {
        ArrayList result2 = new ArrayList();
        if (service.getSubServices() == null || service.getSubServices().isEmpty()) {
            return CapabilityUtil.flattenServiceWithoutSubServices(service, serviceLocale, isRequireApproval);
        }
        return CapabilityUtil.flattenServiceWithSubServices(service, serviceLocale, hasSubScribe, isRequireApproval);
    }

    private static Stream<CapabilityService.Service> flattenServiceWithoutSubServices(CapabilityService.Service service, String serviceLocale, boolean isRequireApproval) {
        ArrayList<CapabilityService.Service> result2 = new ArrayList<CapabilityService.Service>();
        if (isRequireApproval && service.getApply() == 1) {
            CapabilityUtil.setServiceLanguageInfo(service, serviceLocale);
            result2.add(service);
        } else if (!isRequireApproval && service.getApply() == 0) {
            CapabilityUtil.setServiceLanguageInfo(service, serviceLocale);
            service.setNoApprovalDesc(NO_APPROVAL_DESC);
            result2.add(service);
        }
        return result2.stream();
    }

    private static Stream<CapabilityService.Service> flattenServiceWithSubServices(CapabilityService.Service service, String serviceLocale, boolean hasSubScribe, boolean isRequireApproval) {
        ArrayList<CapabilityService.Service> result2 = new ArrayList<CapabilityService.Service>();
        if (isRequireApproval) {
            for (CapabilityService.SubService subService : service.getSubServices()) {
                if (CapabilityUtil.isSubServiceExcluded(subService)) continue;
                CapabilityService.Service newService = CapabilityUtil.createServiceFromSubService(subService, serviceLocale);
                if (subService.getApply() != 1) continue;
                result2.add(newService);
            }
        } else {
            CapabilityUtil.addMainServiceOrSubServices(service, serviceLocale, hasSubScribe, result2);
        }
        return result2.stream();
    }

    private static void addMainServiceOrSubServices(CapabilityService.Service service, String serviceLocale, boolean hasSubScribe, List<CapabilityService.Service> result2) {
        if (service.getApply() == 0) {
            CapabilityUtil.setServiceLanguageInfo(service, serviceLocale);
            service.setNoApprovalDesc(NO_APPROVAL_DESC);
            result2.add(service);
        } else if (service.getApply() == 1) {
            CapabilityUtil.setServiceLanguageInfo(service, serviceLocale);
            result2.add(service);
        }
        if (service.getSubServices() == null || service.getSubServices().isEmpty()) {
            return;
        }
        for (CapabilityService.SubService subService : service.getSubServices()) {
            if (CapabilityUtil.isSubServiceExcluded(subService)) continue;
            CapabilityService.Service newService = CapabilityUtil.createServiceFromSubService(subService, serviceLocale);
            if (subService.getApply() == 0) {
                newService.setNoApprovalDesc(NO_APPROVAL_DESC);
            }
            result2.add(newService);
        }
    }

    private static boolean isSubServiceExcluded(CapabilityService.SubService subService) {
        return REQUIRE_APPROVAL_BLACKLIST.contains(subService.getServiceName());
    }

    private static CapabilityService.Service createServiceFromSubService(CapabilityService.SubService subService, String serviceLocale) {
        CapabilityService.Service service = new CapabilityService.Service();
        service.setServiceName(subService.getServiceName());
        service.setServiceType(subService.getServiceType());
        service.setStatus(subService.getStatus());
        service.setApply(subService.getApply());
        service.setCapabilityKey(subService.getCapabilityKey());
        service.setReasonTemplate(subService.getReasonTemplate());
        service.setReasonPrompt(subService.getReasonPrompt());
        service.setTitlePrompt(subService.getTitlePrompt());
        service.setUploadPrompt(subService.getUploadPrompt());
        service.setAgreementURL(subService.getAgreementURL());
        service.setSampleAddress(subService.getSampleAddress());
        service.setNeedUpload(subService.getNeedUpload());
        service.setAllowOpenInIDE(subService.getAllowOpenInIDE());
        service.setLanguages(subService.getLanguages());
        service.setApprovalStatus(subService.getApprovalStatus());
        CapabilityUtil.setServiceLanguageInfo(service, serviceLocale);
        return service;
    }

    private static List<CapabilityService.Service> filterAndProcessRequireApprovalServices(List<CapabilityService.Service> services, String serviceLocale, String subServiceLocale, boolean hasSubScribe) {
        return services.stream().filter(CapabilityUtil::shouldRequireApproval).filter(service -> !REQUIRE_APPROVAL_BLACKLIST.contains(service.getServiceName())).peek(service -> CapabilityUtil.processRequireApprovalService(service, serviceLocale, subServiceLocale, hasSubScribe)).collect(Collectors.toList());
    }

    private static boolean shouldRequireApproval(CapabilityService.Service service) {
        if (CapabilityUtil.hasSubServices(service)) {
            return CapabilityUtil.hasRequireApprovalSubService(service);
        }
        return service.getApply() == 1;
    }

    private static boolean hasSubServices(CapabilityService.Service service) {
        return service.getSubServices() != null && !service.getSubServices().isEmpty();
    }

    private static boolean hasRequireApprovalSubService(CapabilityService.Service service) {
        if (service.getSubServices() == null || service.getSubServices().isEmpty()) {
            return false;
        }
        return service.getSubServices().stream().anyMatch(sub -> sub.getApply() == 1);
    }

    private static List<CapabilityService.Service> filterAndProcessServices(List<CapabilityService.Service> services, String serviceLocale, String subServiceLocale, boolean hasSubScribe) {
        return services.stream().filter(service -> StringUtils.isNotBlank((CharSequence)service.getCapabilityKey()) && CapabilityUtil.shouldNoNeedApproval(service, hasSubScribe)).peek(service -> CapabilityUtil.processService(service, serviceLocale, subServiceLocale, hasSubScribe)).collect(Collectors.toList());
    }

    private static boolean shouldNoNeedApproval(CapabilityService.Service service, boolean hasSubScribe) {
        return service.getApply() == 0 && (!hasSubScribe || service.getStatus() == 1);
    }

    private static void processRequireApprovalService(CapabilityService.Service service, String serviceLocale, String subServiceLocale, boolean hasSubScribe) {
        String serviceName = service.getServiceName();
        if (!REQUIRE_APPROVAL_BLACKLIST.isEmpty() && serviceName != null && REQUIRE_APPROVAL_BLACKLIST.contains(serviceName)) {
            service.setSubServices(new ArrayList<CapabilityService.SubService>());
            return;
        }
        CapabilityUtil.setServiceLanguageInfo(service, serviceLocale);
        Optional.ofNullable(service.getSubServices()).ifPresent(subServices -> {
            List<CapabilityService.SubService> filteredSubServices = subServices.stream().filter(subService -> subService.getApply() == 1).filter(subService -> StringUtils.isNotBlank((CharSequence)subService.getCapabilityKey())).filter(subService -> {
                String subServiceName = subService.getServiceName();
                return REQUIRE_APPROVAL_BLACKLIST.isEmpty() || subServiceName != null && !REQUIRE_APPROVAL_BLACKLIST.contains(subServiceName);
            }).peek(subService -> CapabilityUtil.setServiceLanguageInfo(subService, subServiceLocale)).collect(Collectors.toList());
            service.setSubServices(filteredSubServices);
        });
    }

    private static void processService(CapabilityService.Service service, String serviceLocale, String subServiceLocale, boolean hasSubScribe) {
        CapabilityUtil.setServiceLanguageInfo(service, serviceLocale);
        service.setNoApprovalDesc(NO_APPROVAL_DESC);
        Optional.ofNullable(service.getSubServices()).ifPresent(subServices -> {
            List<CapabilityService.SubService> filteredSubServices = subServices.stream().filter(subService -> subService.getApply() == 0 && (!hasSubScribe || service.getStatus() == 1)).filter(subService -> StringUtils.isNotBlank((CharSequence)subService.getCapabilityKey())).peek(subService -> CapabilityUtil.setServiceLanguageInfo(subService, subServiceLocale)).collect(Collectors.toList());
            service.setSubServices(filteredSubServices);
        });
    }

    private static void setServiceLanguageInfo(CapabilityService.SubService subService, String locale) {
        if (subService instanceof CapabilityService.Service) {
            CapabilityService.Service service = (CapabilityService.Service)subService;
            service.getLanguages().stream().filter(item -> locale.equals(item.getLanguage())).findFirst().ifPresent(language -> service.setServiceDescription(language.getShortDesc()));
        }
        subService.getLanguages().stream().filter(item -> DEFAULT_SHOW_LANGUAGE.contains(item.getLanguage())).findFirst().ifPresent(language -> {
            if (subService.getShowName() == null) {
                subService.setShowName(language.getName());
            }
        });
    }

    private static Map<String, List<JSONObject>> getKeywordMap(ResultInfo resultInfo, List<CapabilityService.Service> noApprovalKits, String bundleName, String teamId) {
        JSONObject jsonObject = new JSONObject();
        jsonObject.put((Object)"bundleName", (Object)bundleName);
        jsonObject.put((Object)"teamId", (Object)teamId);
        CapabilityService capabilityService = CapabilityUtil.search(jsonObject, SignManager.getInstance().getProjectModel());
        if (capabilityService == null) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.SEARCH_CAPABILITIES_ERROR, new Object[0]);
            return new HashMap<String, List<JSONObject>>();
        }
        List<CapabilityService.Service> services = capabilityService.getServices();
        HashSet<String> servicesNameSet = new HashSet<String>();
        if (services == null) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.SEARCH_CAPABILITIES_ERROR, new Object[0]);
            return new HashMap<String, List<JSONObject>>();
        }
        services.stream().flatMap(service -> {
            Stream mainServiceStream = service.getStatus() == 1 ? Stream.ofNullable(service.getServiceName()) : Stream.empty();
            Stream<String> subServicesStream = Optional.ofNullable(service.getSubServices()).orElse(Collections.emptyList()).stream().filter(subService -> subService.getStatus() == 1).map(CapabilityService.SubService::getServiceName);
            return Stream.concat(mainServiceStream, subServicesStream);
        }).filter(Objects::nonNull).forEach(servicesNameSet::add);
        HashMap<String, List<JSONObject>> result2 = new HashMap<String, List<JSONObject>>();
        for (CapabilityService.Service service2 : noApprovalKits) {
            CapabilityUtil.filterByNameRecursive(service2, result2, servicesNameSet, services);
        }
        return result2;
    }

    private static void filterByNameRecursive(CapabilityService.SubService subService, Map<String, List<JSONObject>> result2, HashSet<String> servicesNameSet, List<CapabilityService.Service> services) {
        CapabilityService.SubService targetService = CapabilityUtil.findTargetService(subService.getServiceName(), services);
        if (targetService == null) {
            LOGGER.warn("targetService is null, serviceName: " + subService.getServiceName());
            return;
        }
        if (servicesNameSet.contains(targetService.getServiceName())) {
            LOGGER.warn("servicesNameSet already contains: " + subService.getServiceName());
            return;
        }
        String requestBodyName = reqBodyMap.get(targetService.getServiceType());
        if (requestBodyName == null) {
            LOGGER.warn("requestBodyName is null, serviceType: " + targetService.getServiceType());
            return;
        }
        if (!result2.containsKey(requestBodyName)) {
            result2.put(requestBodyName, new ArrayList());
        }
        JSONObject jsonObject = new JSONObject();
        jsonObject.put((Object)"serviceType", (Object)targetService.getServiceType());
        jsonObject.put((Object)"serviceName", (Object)targetService.getServiceName());
        jsonObject.put((Object)"operation", (Object)1);
        if (targetService instanceof CapabilityService.Service) {
            CapabilityService.Service service = (CapabilityService.Service)targetService;
            if (service.getApi() != null) {
                jsonObject.put((Object)"api", (Object)service.getApi());
            }
            if (service.getPermission() != null) {
                jsonObject.put((Object)"permission", (Object)service.getPermission());
            }
        }
        result2.get(requestBodyName).add(jsonObject);
    }

    private static CapabilityService.SubService findTargetService(String serviceName, List<CapabilityService.Service> services) {
        return services.stream().flatMap(service -> Stream.concat(Stream.of(service), Optional.ofNullable(service.getSubServices()).orElse(Collections.emptyList()).stream())).filter(subService -> CapabilityUtil.containsServiceNameInLanguage(subService, serviceName) || subService.getServiceName().equals(serviceName)).findFirst().orElse(null);
    }

    private static boolean containsServiceNameInLanguage(CapabilityService.SubService subService, String serviceName) {
        return subService.getLanguages().stream().filter(lang -> DEFAULT_SHOW_LANGUAGE.contains(lang.getLanguage())).map(CapabilityService.Language::getName).anyMatch(serviceName::equals);
    }

    public static CapabilityService queryApprovalStatus(CapabilityService capabilityService, ProjectModel projectModel) throws IOException {
        if (!CapabilityUtil.isValidCapabilityService(capabilityService)) {
            return capabilityService;
        }
        List<String> serviceNames = CapabilityUtil.collectServiceNames(capabilityService);
        if (serviceNames.isEmpty()) {
            return capabilityService;
        }
        Map<String, Integer> approvalStatusMap = CapabilityUtil.queryApprovalStatusMap(projectModel, serviceNames);
        CapabilityUtil.applyApprovalStatusToServices(capabilityService, approvalStatusMap);
        return capabilityService;
    }

    private static boolean isValidCapabilityService(CapabilityService capabilityService) {
        return capabilityService != null && capabilityService.getServices() != null && !capabilityService.getServices().isEmpty();
    }

    private static List<String> collectServiceNames(CapabilityService capabilityService) {
        ArrayList<String> serviceNames = new ArrayList<String>();
        for (CapabilityService.Service service : capabilityService.getServices()) {
            if (service.getAllowOpenInIDE() == 1 && service.getServiceName() != null) {
                serviceNames.add(service.getServiceName());
            }
            CapabilityUtil.collectSubServiceNames(service, serviceNames);
        }
        return serviceNames;
    }

    private static void collectSubServiceNames(CapabilityService.Service service, List<String> serviceNames) {
        if (service.getSubServices() == null) {
            return;
        }
        for (CapabilityService.SubService subService : service.getSubServices()) {
            if (subService.getAllowOpenInIDE() != 1 || subService.getServiceName() == null) continue;
            serviceNames.add(subService.getServiceName());
        }
    }

    public static Map<String, Integer> queryApprovalStatusMap(ProjectModel projectModel, List<String> serviceNames) throws IOException {
        String bundleName = projectModel.getBundleName();
        Project project = projectModel.getProject();
        Pair<String, String> appProjectInfo = SERVICE.getAppProjectInfo(project, bundleName);
        if (appProjectInfo == null) {
            return new HashMap<String, Integer>();
        }
        return CapabilityUtil.queryServiceOrderApplyStatus(projectModel, serviceNames, (String)appProjectInfo.second, (String)appProjectInfo.first);
    }

    private static void applyApprovalStatusToServices(CapabilityService capabilityService, Map<String, Integer> approvalStatusMap) {
        for (CapabilityService.Service service : capabilityService.getServices()) {
            if (service.getApply() == 1) {
                CapabilityUtil.setApprovalStatusFromMap(service, approvalStatusMap);
            }
            CapabilityUtil.applyApprovalStatusToSubServices(service, approvalStatusMap);
        }
    }

    private static void applyApprovalStatusToSubServices(CapabilityService.Service service, Map<String, Integer> approvalStatusMap) {
        if (service.getSubServices() == null) {
            return;
        }
        for (CapabilityService.SubService subService : service.getSubServices()) {
            CapabilityUtil.setApprovalStatusFromMap(subService, approvalStatusMap);
        }
    }

    private static Map<String, Integer> queryServiceOrderApplyStatus(ProjectModel projectModel, List<String> serviceNames, String projectId, String appId) throws IOException {
        String url = CapabilityUtil.buildQueryUrl(projectId, appId);
        if (url == null) {
            return new HashMap<String, Integer>();
        }
        return CapabilityUtil.doQueryServiceOrderApplyStatus(serviceNames, url);
    }

    private static String buildQueryUrl(String projectId, String appId) {
        String url = CommonUtil.getCloudRequestUrl("agc.app.service.order.apply.query");
        if (StringUtils.isBlank((CharSequence)url) || StringUtils.isBlank((CharSequence)projectId) || StringUtils.isBlank((CharSequence)appId)) {
            return null;
        }
        String encodedProjectId = URLEncoder.encode(projectId, StandardCharsets.UTF_8);
        String encodedAppId = URLEncoder.encode(appId, StandardCharsets.UTF_8);
        return url + "?projectId=" + encodedProjectId + "&appId=" + encodedAppId;
    }

    private static Map<String, Integer> doQueryServiceOrderApplyStatus(List<String> serviceNames, String url) throws IOException {
        Map<String, String> header = CapabilityUtil.buildRequestHeader();
        JSONObject requestBody = new JSONObject();
        requestBody.put((Object)"serviceNames", serviceNames);
        try (CloseableHttpResponse response = RequestAdapter.getInstance().doPost(url, header, requestBody);){
            Map<String, Integer> map = CapabilityUtil.parseQueryResponse(response);
            return map;
        }
    }

    private static Map<String, String> buildRequestHeader() {
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("Content-Type", "application/json");
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put("uid", LoginAccount.getInstance().getUserId());
        header.put("teamId", AutoSignParam.getInstance().getTeamId());
        return header;
    }

    private static Map<String, Integer> parseQueryResponse(CloseableHttpResponse response) {
        HashMap<String, Integer> resultMap = new HashMap<String, Integer>();
        if (response == null) {
            return resultMap;
        }
        String responseContent = SERVICE.buildPostResponseContent(response, ProjectManager.getInstance().getDefaultProject(), (String)null, (Map<String, String>)null, (JSONObject)null);
        if (StringUtils.isBlank((CharSequence)responseContent)) {
            return resultMap;
        }
        JSONObject jsonObject = JSONObject.parseObject((String)responseContent);
        JSONObject ret = jsonObject.getJSONObject("ret");
        if (!CapabilityUtil.isSuccessResponse(ret)) {
            return resultMap;
        }
        return CapabilityUtil.extractApplyInfos(jsonObject);
    }

    private static boolean isSuccessResponse(JSONObject ret) {
        return ret != null && ret.getIntValue("code") == 0;
    }

    private static Map<String, Integer> extractApplyInfos(JSONObject jsonObject) {
        HashMap<String, Integer> resultMap = new HashMap<String, Integer>();
        JSONArray applyInfos = jsonObject.getJSONArray("applyInfos");
        if (applyInfos == null) {
            return resultMap;
        }
        for (int i = 0; i < applyInfos.size(); ++i) {
            JSONObject applyInfo = applyInfos.getJSONObject(i);
            String serviceName = applyInfo.getString("serviceName");
            Integer status = applyInfo.getInteger("status");
            if (serviceName == null || status == null) continue;
            resultMap.put(serviceName, status);
        }
        return resultMap;
    }

    private static void setApprovalStatusFromMap(CapabilityService.SubService subService, Map<String, Integer> statusMap) {
        String serviceName = subService.getServiceName();
        if (serviceName != null && statusMap.containsKey(serviceName)) {
            subService.setApprovalStatus(statusMap.get(serviceName));
        }
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "params", "com/huawei/deveco/projectmgmt/hos/signature/util/CapabilityUtil", "setProjectIdAndAppId"));
    }

    public static class JsonParseResult {
        public final JSONObject jsonObject;
        public final boolean valid;
        public final String errorMessage;

        private JsonParseResult(JSONObject jsonObject, boolean valid, String errorMessage) {
            this.jsonObject = jsonObject;
            this.valid = valid;
            this.errorMessage = errorMessage;
        }

        public static JsonParseResult success(JSONObject jsonObject) {
            return new JsonParseResult(jsonObject, true, null);
        }

        public static JsonParseResult failure(String errorMessage) {
            return new JsonParseResult(null, false, errorMessage);
        }
    }
}


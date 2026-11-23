/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.certificate.util.FilePermissionUtil
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.hos.login.http.HttpClient
 *  com.huawei.deveco.hos.login.service.RefreshTokenService
 *  com.huawei.deveco.hos.login.util.CommonUtils
 *  com.huawei.deveco.hos.login.web.HttpHeader
 *  com.huawei.deveco.projectmgmt.ohos.signature.common.SignException
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil
 *  com.huawei.deveco.projectmgmt.ohos.utils.CommonProjectUtil
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager
 *  com.huawei.deveco.projectmodel.ohos.util.ProjectUtil
 *  com.huawei.deveco.sdkmanager.core.domain.ApiVersion
 *  com.huawei.deveco.sdkmanager.core.util.ComponentVersionUtil
 *  com.intellij.ide.util.PropertiesComponent
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Pair
 *  com.intellij.openapi.util.SystemInfo
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  com.intellij.util.io.HttpRequests
 *  com.intellij.util.io.HttpRequests$Request
 *  com.intellij.util.io.RequestBuilder
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.http.HttpEntity
 *  org.apache.http.HttpResponse
 *  org.apache.http.client.methods.CloseableHttpResponse
 *  org.apache.http.entity.ByteArrayEntity
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.service;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.certificate.util.FilePermissionUtil;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.hos.login.http.HttpClient;
import com.huawei.deveco.hos.login.service.RefreshTokenService;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.hos.login.web.HttpHeader;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.SignManager;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.AutoSignParam;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.SignatureCodeInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.AppBriefInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.DeviceInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.DownloadUrlList;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.HarmonyCertListResp;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ProvisionInfoList;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ProvisionInfoListResponse;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.QueryAppBriefInfoListRsp;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.QueryDeviceRspDto;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.QueryUserTeamResp;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.RspRetDto;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.UserTeamInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.resources.SignatureMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.AutoGenerateKeyCSRUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.JsonUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.LocalStoreUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignException;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.huawei.deveco.projectmgmt.ohos.utils.CommonProjectUtil;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.huawei.deveco.projectmodel.ohos.util.ProjectUtil;
import com.huawei.deveco.sdkmanager.core.domain.ApiVersion;
import com.huawei.deveco.sdkmanager.core.util.ComponentVersionUtil;
import com.intellij.ide.util.PropertiesComponent;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Pair;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.util.concurrency.AppExecutorUtil;
import com.intellij.util.io.HttpRequests;
import com.intellij.util.io.RequestBuilder;
import java.io.BufferedInputStream;
import java.io.BufferedReader;
import java.io.ByteArrayInputStream;
import java.io.Closeable;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.OpenOption;
import java.nio.file.Path;
import java.security.KeyStore;
import java.security.KeyStoreException;
import java.security.NoSuchAlgorithmException;
import java.security.PublicKey;
import java.security.SecureRandom;
import java.security.cert.Certificate;
import java.security.cert.CertificateException;
import java.security.cert.CertificateExpiredException;
import java.security.cert.CertificateFactory;
import java.security.cert.CertificateNotYetValidException;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Base64;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.TimeUnit;
import java.util.function.Supplier;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.apache.commons.lang3.StringUtils;
import org.apache.http.HttpEntity;
import org.apache.http.HttpResponse;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.apache.http.entity.ByteArrayEntity;

public class AutoSigningConfigsService {
    private static final Logger LOGGER = Logger.getInstance(AutoSigningConfigsService.class);
    public static final Pattern ATOMIC_SERVICE_BUNDLE_NAME_REG = Pattern.compile("^com\\.atomicservice\\.(?<appId>[0-9]+)$");
    private static final String CER_FILE_SUFFIX = ".cer";
    private static final String EMPTY_STRING = "";
    private static final Pattern CERTIFICATE_PATTERN = Pattern.compile("-----BEGIN CERTIFICATE-----[\\s\\S]*?-----END CERTIFICATE-----");
    private static final String ROUTER_RESULT_SUCCESS = "resp : 200";
    private static final int DEVICE_INFO_INDEX = 1;
    private static final String EMPTY_DEVICE = "Empty";
    private static final int CONNECT_TIME_OUT = 5000;
    private static final String HDC_LIST_TARGETS = "List of targets attached:";
    private static final String DEFAULT_PHONE = "phone";
    private static final String SQUARE_BRACKETS = "[]";
    private static final int UDID_LENGTH = 64;
    private static final ApiVersion SDK_VERSION_API9 = new ApiVersion("9");
    private static final String BEGIN_HEADER = "-----BEGIN CERTIFICATE-----";
    private static final String NEW_LINE = "\n";
    private static final String ENTER_LINE = "\\r";
    private static final String INVALID_FILE_NAME_CHARS_REGEX = "[\\\\/.:]";
    private static final Pattern INVALID_DEVICE_ID_CHARS_REGEX = Pattern.compile("[;&$><`!|\\-\n\r\t#(){} /\\\\]");
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-AUTO_SIGN_RUN_COMMAND", (int)1);

    public Map<String, String> getUserTeamList(Project project) {
        String url = CommonUtil.getAgcUpsRequestUrl("user.team");
        if (StringUtils.isEmpty((CharSequence)url)) {
            return new HashMap<String, String>();
        }
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("uid", LoginAccount.getInstance().getUserId());
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        Optional<CloseableHttpResponse> responseResult = RequestAdapter.getInstance().get(url, header, new HashMap<String, String>());
        if (responseResult.isEmpty()) {
            return new HashMap<String, String>();
        }
        String responseContent = this.buildGetResponseContent(responseResult.get(), project, url, header);
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.info("responseContent is null, getUserTeamList");
            return new HashMap<String, String>();
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (jsonObject.isEmpty() || jsonObject.get("teams") == null) {
            return new HashMap<String, String>();
        }
        QueryUserTeamResp result2 = JsonUtil.fromJson(JsonUtil.toJson(jsonObject), QueryUserTeamResp.class);
        if (result2 == null || result2.getTeams().isEmpty()) {
            return new HashMap<String, String>();
        }
        HashMap<String, String> teamMap = new HashMap<String, String>();
        for (UserTeamInfo info : result2.getTeams()) {
            teamMap.put(info.getId(), info.getName());
        }
        return teamMap;
    }

    public Optional<HarmonyCertListResp> getCertificateList(String teamId, Project project) {
        Map<String, String> header = this.buildHeaderMap(teamId);
        String url = CommonUtil.getCloudRequestUrl("get.cert");
        if (StringUtils.isEmpty((CharSequence)url)) {
            return Optional.empty();
        }
        CloseableHttpResponse response = RequestAdapter.getInstance().doPost(url, header, new HashMap<String, Object>());
        if (response == null) {
            return Optional.empty();
        }
        String responseContent = this.buildGetResponseContent(response, project, url, header);
        LOGGER.info(String.format(Locale.ENGLISH, "getCertificateList_responseContent: %s", this.responseMessage(responseContent, new ResultInfo())));
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            return Optional.empty();
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (jsonObject.isEmpty() || jsonObject.get("certList") == null || SQUARE_BRACKETS.equals(jsonObject.get("certList").toString())) {
            return Optional.empty();
        }
        HarmonyCertListResp result2 = JsonUtil.fromJson(JsonUtil.toJson(jsonObject), HarmonyCertListResp.class);
        return Optional.ofNullable(result2);
    }

    public void addCertificate(String teamId, ResultInfo resultInfo, Project project, String certificateContent, String cerType) {
        HashMap<String, Object> params = new HashMap<String, Object>();
        if (StringUtils.isEmpty((CharSequence)certificateContent)) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_READ_CSR, new Object[0]);
            return;
        }
        params.put("csr", certificateContent);
        String sanitizedTeamId = teamId.replaceAll(INVALID_FILE_NAME_CHARS_REGEX, EMPTY_STRING);
        String certName = "2".equals(cerType) ? CommonUtil.getManualSignCerFileName(sanitizedTeamId, EMPTY_STRING) : CommonUtil.getAutoSignCerFileName(sanitizedTeamId, CER_FILE_SUFFIX);
        params.put("certName", certName);
        params.put("certType", cerType);
        if (AutoSignParam.getInstance().isEnableCapability()) {
            params.put("reqSource", "IDE");
        }
        String url = CommonUtil.getCloudRequestUrl("add.cert");
        Map<String, String> header = this.buildHeaderMap(teamId);
        CloseableHttpResponse response = RequestAdapter.getInstance().doPost(url, header, params);
        String responseContent = this.buildPostResponseContent(response, project, url, header, params);
        LOGGER.info(String.format(Locale.ENGLISH, "addCertificate_responseContent: %s", this.responseMessage(responseContent, new ResultInfo())));
        if (StringUtils.isEmpty((CharSequence)responseContent) || !responseContent.contains("\"code\":0")) {
            LOGGER.info("addCertificate fail");
            if (response == null || response.getStatusLine() == null) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_DOWNLOAD_CER, new Object[0]);
                return;
            }
            if (response.getStatusLine().getStatusCode() == 403) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.NO_AGC_PERMISSION, new Object[0]);
                return;
            }
            this.responseErrorMessage(response.getStatusLine().getStatusCode(), response.getStatusLine().getReasonPhrase(), responseContent, resultInfo);
        }
    }

    public Optional<List<DeviceInfo>> getDeviceList(String teamId, Project project) {
        int pageSize = 100;
        QueryDeviceRspDto deviceRspDto = this.queryDevices(teamId, project, 1, pageSize);
        if (deviceRspDto == null) {
            return Optional.empty();
        }
        ArrayList<DeviceInfo> deviceInfos = new ArrayList<DeviceInfo>(deviceRspDto.getList());
        int totalCount = deviceRspDto.getTotalCount();
        int pages = totalCount / pageSize + (totalCount % pageSize == 0 ? 0 : 1);
        for (int i = 2; i <= pages; ++i) {
            QueryDeviceRspDto dto = this.queryDevices(teamId, project, i, pageSize);
            if (dto == null) {
                return Optional.empty();
            }
            deviceInfos.addAll(dto.getList());
        }
        return Optional.of(deviceInfos);
    }

    private QueryDeviceRspDto queryDevices(String teamId, Project project, int startPage, int pageSize) {
        Map<String, String> header = this.buildHeaderMap(teamId);
        String url = CommonUtil.getCloudRequestUrl("get.device");
        HashMap<String, String> params = new HashMap<String, String>();
        params.put("encodeFlag", "0");
        params.put("start", String.valueOf(startPage));
        params.put("pageSize", String.valueOf(pageSize));
        Optional<CloseableHttpResponse> responseResult = RequestAdapter.getInstance().get(url, header, params);
        if (responseResult.isEmpty()) {
            LOGGER.warn("queryDevices: response is null");
            return null;
        }
        CloseableHttpResponse response = responseResult.get();
        String responseContent = this.buildGetResponseContent(response, project, url, header);
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.warn("queryDevices: response content is null");
            return null;
        }
        LOGGER.info(String.format(Locale.ENGLISH, "queryDevices_responseContent: %s", this.responseMessage(responseContent, new ResultInfo())));
        QueryDeviceRspDto queryDeviceRspDto = JsonUtil.parseObject(responseContent, QueryDeviceRspDto.class);
        if (queryDeviceRspDto == null) {
            LOGGER.warn("queryDevices: parse responseContent json failed");
            return null;
        }
        int code = Optional.ofNullable(queryDeviceRspDto.getRet()).map(RspRetDto::getCode).orElse(-1);
        if (code != 0) {
            LOGGER.warn("queryDevices: code is " + code);
            return null;
        }
        if (queryDeviceRspDto.getList() == null) {
            LOGGER.warn("queryDevices: device list is null," + responseContent);
            return null;
        }
        return queryDeviceRspDto;
    }

    public void addDevice(ResultInfo resultInfo, String teamId, String udid, String deviceType, Project project) {
        String url = CommonUtil.getCloudRequestUrl("add.device");
        Map<String, String> header = this.buildHeaderMap(teamId);
        HashMap<String, Object> params = new HashMap<String, Object>();
        params.put("deviceName", "auto_sign_device_No." + new SecureRandom().nextInt(3000) + System.currentTimeMillis());
        params.put("udid", udid);
        params.put("deviceType", this.coverDeviceType(deviceType));
        CloseableHttpResponse response = RequestAdapter.getInstance().doPost(url, header, params);
        String responseContent = this.buildPostResponseContent(response, project, url, header, params);
        LOGGER.info(String.format(Locale.ENGLISH, "addDevice_responseContent: %s", this.responseMessage(responseContent, new ResultInfo())));
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.info("addDevice responseContent is null.");
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_ADD_DEVICE, new Object[0]);
            return;
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (jsonObject.isEmpty()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_ADD_DEVICE, new Object[0]);
            return;
        }
        Object resultObject = jsonObject.get("ret");
        if (resultObject == null || SQUARE_BRACKETS.equals(resultObject.toString()) || !responseContent.contains("\"code\":0")) {
            LOGGER.info("addDevice responseContent is failed.");
            if (responseContent.contains("205389859")) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.DEVICE_LIMIT_REACHED, new Object[0]);
                return;
            }
            if (responseContent.contains("205389857")) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.DEVICE_NAME_REPEAT, new Object[0]);
                return;
            }
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_ADD_DEVICE, new Object[0]);
            return;
        }
        LOGGER.info(String.format(Locale.ENGLISH, "addDevice_responseContent: %s", this.responseMessage(responseContent, new ResultInfo())));
    }

    public boolean download(Optional<DownloadUrlList> downloadUrlList, String filePath, ResultInfo resultInfo) {
        return this.download(downloadUrlList, filePath, resultInfo, true);
    }

    public boolean download(Optional<DownloadUrlList> downloadUrlList, String filePath, ResultInfo resultInfo, boolean changeFilePermission) {
        if (downloadUrlList.isPresent()) {
            return this.downloadFile(downloadUrlList.get().getUrlsInfo().get(0).getNewUrl(), filePath, resultInfo, changeFilePermission);
        }
        return false;
    }

    public Optional<DownloadUrlList> getDownLoadList(String teamId, String sourceUrl, Project project, boolean[] hasPermission) {
        String url = CommonUtil.getCloudRequestUrl("reapply.url");
        HashMap<String, Object> params = new HashMap<String, Object>();
        params.put("sourceUrls", sourceUrl);
        Map<String, String> header = this.buildHeaderMap(teamId);
        CloseableHttpResponse response = RequestAdapter.getInstance().doPost(url, header, params);
        String responseContent = this.buildPostResponseContent(response, project, url, header, params);
        LOGGER.info(String.format(Locale.ENGLISH, "download responseContent is: %s", this.responseMessage(responseContent, new ResultInfo())));
        if (response != null && response.getStatusLine() != null && response.getStatusLine().getStatusCode() == 403) {
            hasPermission[0] = false;
            return Optional.empty();
        }
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.info("download responseContent is null.");
            return Optional.empty();
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (jsonObject.isEmpty()) {
            return Optional.empty();
        }
        Object resultObject = jsonObject.get("urlsInfo");
        if (resultObject == null || SQUARE_BRACKETS.equals(resultObject.toString())) {
            LOGGER.info("download: The application does not exist.");
            return Optional.empty();
        }
        return Optional.ofNullable(JsonUtil.fromJson(responseContent, DownloadUrlList.class));
    }

    private boolean downloadFile(String newUrl, String filePath, ResultInfo resultInfo, boolean changeFilePermission) {
        try {
            RequestBuilder requestBuilder = HttpRequests.request((String)newUrl).productNameAsUserAgent().connectTimeout(5000);
            return this.requestConnect(requestBuilder, filePath, changeFilePermission);
        }
        catch (IOException e) {
            LOGGER.warn("downloadFile: " + e.getMessage(), (Throwable)e);
            if (e.getMessage().contains("403 Openproxy_Blocked_URL_list")) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_DOWNLOAD_FILE_403, new Object[0]);
            }
            return false;
        }
    }

    private boolean requestConnect(RequestBuilder requestBuilder, String filePath, boolean changeFilePermission) throws IOException {
        return (Boolean)requestBuilder.connect(request -> this.processConnectRequest(request, filePath, changeFilePermission));
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Loose catch block
     */
    private boolean processConnectRequest(HttpRequests.Request request, String filePath, boolean changeFilePermission) {
        BufferedInputStream in;
        block22: {
            byte[] fileData;
            InputStream inputStream2;
            block19: {
                int readBytes;
                block20: {
                    int offset;
                    in = null;
                    inputStream2 = request.getInputStream();
                    in = new BufferedInputStream(inputStream2);
                    int contentLength = request.getConnection().getContentLength();
                    fileData = new byte[contentLength];
                    for (offset = 0; offset < contentLength && (readBytes = ((InputStream)in).read(fileData, offset, fileData.length - offset)) != -1; offset += readBytes) {
                    }
                    if (offset == contentLength) break block19;
                    readBytes = 0;
                    if (inputStream2 == null) break block20;
                    inputStream2.close();
                }
                CommonUtils.closeStream((Closeable)in);
                return readBytes != 0;
            }
            try {
                File file = new File(filePath);
                FileUtil.createIfNotExists((File)file);
                try (FileOutputStream outputStream2 = new FileOutputStream(file);){
                    outputStream2.write(fileData);
                    outputStream2.flush();
                }
                if (changeFilePermission) {
                    FilePermissionUtil.changeFilePermission((String)filePath);
                }
                break block22;
                {
                    catch (Throwable throwable) {
                        throw throwable;
                    }
                }
                finally {
                    if (inputStream2 != null) {
                        inputStream2.close();
                    }
                }
            }
            catch (IOException e) {
                boolean bl;
                try {
                    LOGGER.info(String.format(Locale.ENGLISH, "downloadFile: %s", e.getMessage()));
                    bl = false;
                }
                catch (Throwable throwable) {
                    CommonUtils.closeStream(in);
                    throw throwable;
                }
                CommonUtils.closeStream((Closeable)in);
                return bl;
            }
        }
        CommonUtils.closeStream((Closeable)in);
        return true;
    }

    public ProvisionInfoListResponse getProvisionList(String teamId, String appId, Project project) {
        Map<String, String> header = this.buildHeaderMap(teamId);
        header.put("appId", appId);
        String url = CommonUtil.getCloudRequestUrl("get.provision");
        HashMap<String, String> params = new HashMap<String, String>();
        params.put("encodeFlag", "0");
        params.put("start", "1");
        params.put("pageSize", "100");
        Optional<CloseableHttpResponse> responseResult = RequestAdapter.getInstance().get(url, header, params);
        if (responseResult.isEmpty()) {
            LOGGER.info("getProvisionList responseResult is null.");
            return new ProvisionInfoListResponse(-1, Optional.empty());
        }
        CloseableHttpResponse response = responseResult.get();
        int statusCode = response.getStatusLine().getStatusCode();
        String responseContent = this.buildGetResponseContent(response, project, url, header);
        LOGGER.info(String.format(Locale.ENGLISH, "getProvisionList_responseContent: %s", this.responseMessage(responseContent, new ResultInfo())));
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.info("getProvisionList responseContent is null.");
            return new ProvisionInfoListResponse(statusCode, Optional.empty());
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (jsonObject.isEmpty()) {
            return new ProvisionInfoListResponse(statusCode, Optional.empty());
        }
        Object resultObject = jsonObject.get("list");
        if (resultObject == null || SQUARE_BRACKETS.equals(resultObject.toString())) {
            LOGGER.info("getProvisionList: The application does not exist.");
            return new ProvisionInfoListResponse(statusCode, Optional.empty());
        }
        ProvisionInfoList result2 = JsonUtil.fromJson(JsonUtil.toJson(jsonObject), ProvisionInfoList.class);
        return new ProvisionInfoListResponse(statusCode, Optional.ofNullable(result2));
    }

    public void addProvision(String url, String teamId, Project project, ResultInfo resultInfo, String bundleName) {
        Map<String, String> header = this.buildHeaderMap(teamId);
        String configName = AutoSignParam.getInstance().getConfigName();
        Object configPart = StringUtils.isEmpty((CharSequence)configName) ? EMPTY_STRING : configName + "_";
        String provisionName = (AutoSignParam.getInstance().isEnableCapability() ? "auto_" : EMPTY_STRING) + CommonUtil.getHashString((String)configPart + String.valueOf(project) + "_" + String.valueOf(project));
        ByteArrayEntity entity = this.buildProvisionEntity(teamId, resultInfo, bundleName, project, provisionName);
        if (entity == null) {
            return;
        }
        resultInfo.setProvisionName(provisionName);
        CloseableHttpResponse response = RequestAdapter.getInstance().doPostEntity(url, (HttpEntity)entity, header);
        if (ProjectUtil.isAtomicService((ProjectModel)CommonProjectUtil.getProjectModel((Project)project)) && response.getStatusLine().getStatusCode() == 403 && this.getAppIdFromBundleName(bundleName) != null) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.INVALID_APPID, new Object[0]);
            return;
        }
        String responseContent = this.buildPostResponseContent(response, project, url, header, new HashMap<String, Object>());
        LOGGER.info(String.format(Locale.ENGLISH, "addProvision_responseContent: %s", this.responseMessage(responseContent, new ResultInfo())));
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.info("addProvision responseContent is null.");
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ADD_PROFILE_FAIL, new Object[0]);
            return;
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (jsonObject.isEmpty()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ADD_PROFILE_FAIL, new Object[0]);
            return;
        }
        if (StringUtils.isEmpty((CharSequence)responseContent) || !responseContent.contains("\"code\":0")) {
            this.responseMessage(responseContent, resultInfo);
            this.parsingAddProvisionException(resultInfo, responseContent, provisionName);
            if (!resultInfo.isSuccess()) {
                return;
            }
        }
        this.parsingProvisionUrl(jsonObject, resultInfo);
    }

    private void parsingAddProvisionException(ResultInfo resultInfo, String responseContent, String provisionName) {
        resultInfo.setSuccess(Boolean.FALSE);
        if (responseContent.contains("205389938")) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.TEST_PROVISION_EXCEEDS_LIMIT, new Object[0]);
            return;
        }
        if (responseContent.contains("205389959")) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.INVALID_APPID, new Object[0]);
            return;
        }
        if (responseContent.contains("205389830")) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.PROFILE_NAME_REPEAT, provisionName, HosProjectMgmtBundle.message("auto.sign.agc.provision", new Object[0]));
        }
    }

    private void parsingProvisionUrl(JSONObject jsonObject, ResultInfo resultInfo) {
        JSONObject resultJsonObject = jsonObject;
        if (AutoSignParam.getInstance().isEnableCapability()) {
            JSONObject provisionInfoJsonObject = resultJsonObject.getJSONObject("provisionInfo");
            if (provisionInfoJsonObject != null) {
                resultJsonObject = provisionInfoJsonObject;
            } else {
                resultInfo.setSuccess(Boolean.FALSE);
            }
        }
        if (resultJsonObject.get("provisionFileUrl") != null) {
            ArrayList<String> result2 = new ArrayList<String>();
            result2.add(resultJsonObject.get("provisionFileUrl").toString());
            resultInfo.setResult(result2);
        }
        if (resultJsonObject.get("id") != null) {
            resultInfo.setProvisionId(resultJsonObject.get("id").toString());
        }
    }

    public boolean deleteProvision(String teamId, String id) {
        if (StringUtils.isBlank((CharSequence)id)) {
            return true;
        }
        String url = CommonUtil.getCloudRequestUrl("delete.provision") + "?id=" + id;
        Map<String, String> header = this.buildHeaderMap(teamId);
        ByteArrayEntity entity = this.buildDeleteProvisionEntity(new HashMap<String, Object>());
        CloseableHttpResponse response = RequestAdapter.getInstance().doDelete(url, header, (HttpEntity)entity);
        if (response == null) {
            return false;
        }
        LOGGER.info("deleteProvision_responseContent");
        return this.parseDeleteResult(response);
    }

    public boolean deleteCertificate(String teamId, String id, Project project) {
        String url = CommonUtil.getCloudRequestUrl("delete.cert");
        Map<String, String> header = this.buildHeaderMap(teamId);
        HashMap<String, Object> params = new HashMap<String, Object>();
        ArrayList<String> certIdList = new ArrayList<String>();
        certIdList.add(id);
        params.put("certIds", certIdList);
        ByteArrayEntity entity = this.buildDeleteProvisionEntity(params);
        CloseableHttpResponse response = RequestAdapter.getInstance().doDelete(url, header, (HttpEntity)entity);
        if (response == null) {
            return false;
        }
        LOGGER.info("deleteCertificate_responseContent");
        return this.parseDeleteResult(response);
    }

    private Map<String, String> buildHeaderMap(String teamId) {
        HashMap<String, String> params = new HashMap<String, String>();
        params.put("uid", LoginAccount.getInstance().getUserId());
        params.put("teamId", teamId);
        params.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        return params;
    }

    public String buildGetResponseContent(CloseableHttpResponse response, Project project, String url, Map<String, String> header) {
        if (RequestAdapter.getInstance().checkResponse(response, "buildGetResponseContent")) {
            return EMPTY_STRING;
        }
        String responseContent = HttpClient.getInstance().getString((HttpResponse)response);
        if (RequestAdapter.getInstance().checkWhetherRetry(response, responseContent)) {
            this.refreshAndSetHeader(project, header);
            Optional<CloseableHttpResponse> responseOptional = RequestAdapter.getInstance().get(url, header, new HashMap<String, String>());
            if (responseOptional.isEmpty()) {
                return EMPTY_STRING;
            }
            CloseableHttpResponse retryResponse = responseOptional.get();
            if (RequestAdapter.getInstance().checkResponse(retryResponse, "retry getResponseContent")) {
                return EMPTY_STRING;
            }
            responseContent = HttpClient.getInstance().getString((HttpResponse)retryResponse);
        }
        return responseContent;
    }

    private void refreshAndSetHeader(Project project, Map<String, String> header) {
        RefreshTokenService.getInstance().refresh(project, false);
        String newToken = (String)HttpHeader.getInstance().getHeaders().get("accessToken");
        for (Map.Entry<String, String> entry : header.entrySet()) {
            String key = entry.getKey();
            if (!"oauth2Token".equals(key) && !"accessToken".equals(key)) continue;
            entry.setValue(newToken);
        }
    }

    private String handlePostResponse(CloseableHttpResponse response, Project project, Map<String, String> header, Supplier<CloseableHttpResponse> retryRequestSupplier) {
        if (RequestAdapter.getInstance().checkResponse(response, "buildPostResponseContent")) {
            return EMPTY_STRING;
        }
        String responseContent = HttpClient.getInstance().getString((HttpResponse)response);
        if (RequestAdapter.getInstance().checkWhetherRetry(response, responseContent)) {
            this.refreshAndSetHeader(project, header);
            CloseableHttpResponse retryResponse = retryRequestSupplier.get();
            if (RequestAdapter.getInstance().checkResponse(retryResponse, "retry buildPostResponseContent")) {
                LOGGER.info("buildPostResponseContent responseContent is null.");
                return EMPTY_STRING;
            }
            responseContent = HttpClient.getInstance().getString((HttpResponse)retryResponse);
        }
        return responseContent;
    }

    public String buildPostResponseContent(CloseableHttpResponse response, Project project, String url, Map<String, String> header, Map<String, Object> params) {
        return this.handlePostResponse(response, project, header, () -> RequestAdapter.getInstance().doPost(url, header, params));
    }

    public String buildPostResponseContent(CloseableHttpResponse response, Project project, String url, Map<String, String> header, JSONObject jsonObject) {
        return this.handlePostResponse(response, project, header, () -> RequestAdapter.getInstance().doPost(url, header, jsonObject));
    }

    private String getAppIdFromBundleName(String bundleName) {
        if (bundleName == null) {
            return null;
        }
        Matcher matcher = ATOMIC_SERVICE_BUNDLE_NAME_REG.matcher(bundleName);
        return matcher.find() ? matcher.group("appId") : null;
    }

    private ByteArrayEntity buildProvisionEntity(String teamId, ResultInfo resultInfo, String bundleName, Project project, String provisionName) {
        try {
            AutoSignPathUtil.validateBundleName((String)bundleName);
        }
        catch (SignException e) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.APPLICATION_BUNDLE_NAME_VALIDATE_ERROR, new Object[0]);
            resultInfo.setResultContent(e.getErrorMessage());
            return null;
        }
        HashMap<String, Object> params = new HashMap<String, Object>();
        params.put("certList", resultInfo.getCertList());
        params.put("packageName", bundleName);
        String appId = this.getAppIdFromBundleName(bundleName);
        if (appId != null && ProjectUtil.isAtomicService((ProjectModel)CommonProjectUtil.getProjectModel((Project)project))) {
            params.put("appId", appId);
        }
        params.put("deviceList", resultInfo.getDeviceList());
        ProjectModel projectModel = ProjectModelManager.getInstance().getTargetProjectModel(project);
        if (projectModel != null) {
            params.put("provisionName", provisionName);
            if (AutoSignParam.getInstance().isEnableCapability()) {
                this.buildRealProvisionMap(params, projectModel);
            } else {
                this.buildTestProvisionMap(params, projectModel);
            }
        } else {
            LOGGER.warn("buildTestProvisionEntity: cannot get projectModel from project " + project.getName());
            params.put("permissionList", Collections.emptySet());
            params.put("provisionName", UUID.randomUUID().toString());
        }
        LocalStoreUtil.store(project, "auto_debug_package_name", bundleName);
        LocalStoreUtil.store(project, "auto_debug_team_id", teamId);
        LocalStoreUtil.store(project, "auto_debug_bundleName", bundleName);
        String requestBody = JsonUtil.toJson(params);
        ByteArrayEntity entity = new ByteArrayEntity(requestBody.getBytes(StandardCharsets.UTF_8));
        entity.setContentType("application/json");
        return entity;
    }

    private void buildTestProvisionMap(Map<String, Object> params, ProjectModel projectModel) {
        Set<String> projectReqPermissions = AutoSignParam.getInstance().getAclPermissionSet();
        params.put("aclPermissionList", projectReqPermissions);
        PropertiesComponent.getInstance((Project)projectModel.getProject()).setList("reqPermissions", projectReqPermissions);
    }

    private void buildRealProvisionMap(Map<String, Object> params, ProjectModel projectModel) {
        params.put("appId", AutoSignParam.getInstance().getAppId());
        params.put("provisionType", "1");
        params.put("reqSource", "IDE");
        params.put("aclPermissionList", AutoSignParam.getInstance().getAclPermissionSet());
        PropertiesComponent.getInstance((Project)projectModel.getProject()).setList("reqPermissions", AutoSignParam.getInstance().getAclPermissionSet());
    }

    private ByteArrayEntity buildDeleteProvisionEntity(Map<String, Object> params) {
        String requestBody = JsonUtil.toJson(params);
        ByteArrayEntity entity = new ByteArrayEntity(requestBody.getBytes(StandardCharsets.UTF_8));
        entity.setContentType("application/json");
        return entity;
    }

    public static String getLocalFileContent(String filePath) {
        StringBuilder stringBuilder;
        block15: {
            stringBuilder = new StringBuilder();
            File file = new File(filePath);
            if (file.exists()) {
                try (InputStreamReader reader = new InputStreamReader(Files.newInputStream(file.toPath(), new OpenOption[0]), StandardCharsets.UTF_8);
                     BufferedReader bufferedReader = new BufferedReader(reader);){
                    String line = bufferedReader.readLine();
                    while (line != null) {
                        stringBuilder.append(line).append(System.lineSeparator());
                        line = bufferedReader.readLine();
                    }
                    break block15;
                }
                catch (IOException e) {
                    LOGGER.info(String.format(Locale.ENGLISH, "getCertificateFile: %s", e.getMessage()));
                    return EMPTY_STRING;
                }
            }
            return EMPTY_STRING;
        }
        String result2 = stringBuilder.toString();
        if (StringUtils.isEmpty((CharSequence)result2)) {
            return EMPTY_STRING;
        }
        return result2.substring(0, result2.length() - 1);
    }

    public ResultInfo getHarmonyDeviceInfo() {
        ResultInfo resultInfo = CommonUtil.getAutoSignToolchainsPath();
        if (!resultInfo.isSuccess()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.NO_SDK_INFO, resultInfo.getResultContent());
            return resultInfo;
        }
        resultInfo = this.checkDeviceInfo(resultInfo.getResultContent(), AutoSigningConfigsService.getHdcTool(), 1);
        return resultInfo;
    }

    private ResultInfo checkDeviceInfo(String sdkPath, String hdcTool, int deviceIndex) {
        ResultInfo resultInfo = this.checkHarmonyDeviceInfo(sdkPath, hdcTool);
        LOGGER.info(String.format(Locale.ENGLISH, "deviceInfoMap is empty: %s", resultInfo.getDeviceInfoMap().isEmpty()));
        if (!resultInfo.isSuccess()) {
            return resultInfo;
        }
        if (!resultInfo.getResult().isEmpty()) {
            if (deviceIndex == 1) {
                this.getUdidList(resultInfo, sdkPath, hdcTool, 1);
            } else {
                this.getUdidList(resultInfo, sdkPath, hdcTool, 0);
            }
            LOGGER.info(String.format(Locale.ENGLISH, "(after getUdidList) deviceInfoMap is empty: %s", resultInfo.getDeviceInfoMap().isEmpty()));
        } else {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.NO_DEVICE, resultInfo.getResultContent());
        }
        if (resultInfo.getDeviceInfoMap().isEmpty()) {
            LOGGER.info(String.format(Locale.ENGLISH, "checkDeviceInfo:: %s", HosProjectMgmtBundle.message("auto.sign.no.device.error", new Object[0])));
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.NO_DEVICE, resultInfo.getResultContent());
        }
        return resultInfo;
    }

    private void getUdidList(ResultInfo resultInfo, String sdkPath, String hdcTool, int deviceIndex) {
        HashMap<String, String> deviceInfoMap = new HashMap<String, String>();
        if (deviceIndex == 0 && resultInfo.getResult().get(0).contains(EMPTY_DEVICE)) {
            return;
        }
        for (int i = 0; i < resultInfo.getResult().size(); ++i) {
            if (HDC_LIST_TARGETS.equals(resultInfo.getResult().get(i))) continue;
            String[] data = resultInfo.getResult().get(i).split("\t");
            ResultInfo result2 = this.getDeviceUdidAndType(data[0], deviceIndex, sdkPath, hdcTool);
            LOGGER.info(String.format(Locale.ENGLISH, "getDeviceUdidAndType-result is success: %s, deviceInfoMap is empty: %s", result2.isSuccess(), result2.getDeviceInfoMap().isEmpty()));
            if (result2.isSuccess() && !result2.getDeviceInfoMap().isEmpty()) {
                String key = (String)result2.getDeviceInfoMap().keySet().stream().findFirst().get();
                String value = result2.getDeviceInfoMap().values().stream().findFirst().get();
                deviceInfoMap.put(key, value);
            }
            resultInfo.setSuccess(result2.isSuccess());
            resultInfo.setResultContent(result2.getResultContent());
        }
        if (!deviceInfoMap.isEmpty()) {
            resultInfo.setSuccess(true);
            resultInfo.setResultContent(EMPTY_STRING);
        }
        resultInfo.setDeviceInfoMap(deviceInfoMap);
    }

    private ResultInfo checkHarmonyDeviceInfo(String path, String hdcTool) {
        if (StringUtils.isEmpty((CharSequence)path)) {
            return SignatureCodeInfo.setCodeMessage(new ResultInfo(), SignatureCodeInfo.NO_DEVICE, new Object[0]);
        }
        ProcessBuilder processBuilder = new ProcessBuilder(path + hdcTool, "list", "targets");
        LOGGER.info(String.format(Locale.ENGLISH, "runCommand: %s", processBuilder.command().toString()));
        File file = new File(path);
        processBuilder.directory(file);
        ResultInfo resultInfo = this.runCommand(processBuilder, SignatureCodeInfo.NO_DEVICE);
        LOGGER.info(String.format(Locale.ENGLISH, "checkHarmonyDeviceInfo-result is success: %s, result is empty: %s", resultInfo.isSuccess(), resultInfo.getResult().isEmpty()));
        if (!resultInfo.isSuccess() || resultInfo.getResult().isEmpty()) {
            SignatureCodeInfo.setCodeMessage(new ResultInfo(), SignatureCodeInfo.NO_DEVICE, new Object[0]);
            LOGGER.info(String.format(Locale.ENGLISH, "checkHarmonyDeviceInfo: %s", resultInfo.getResultContent()));
        }
        return resultInfo;
    }

    private boolean isValidDeviceId(String deviceId) {
        return StringUtils.isNotEmpty((CharSequence)deviceId) && !INVALID_DEVICE_ID_CHARS_REGEX.matcher(deviceId).find();
    }

    private ResultInfo getDeviceUdidAndType(String deviceId, int deviceIndex, String sdkPath, String hdcTool) {
        if (!this.isValidDeviceId(deviceId)) {
            LOGGER.warn("deviceId contains invalid characters: " + deviceId);
            ResultInfo resultInfo = new ResultInfo();
            resultInfo.setSuccess(false);
            resultInfo.setResultContent("Invalid deviceId");
            return resultInfo;
        }
        ResultInfo resultDeviceInfo = this.getDeviceUdid(deviceId, sdkPath, hdcTool);
        LOGGER.info(String.format(Locale.ENGLISH, "getDeviceUdid-result is success: %s, result is empty: %s", resultDeviceInfo.isSuccess(), resultDeviceInfo.getResult().isEmpty()));
        if (!resultDeviceInfo.isSuccess()) {
            return resultDeviceInfo;
        }
        HashMap<String, String> deviceInfoMap = new HashMap<String, String>();
        if (deviceIndex == 1) {
            ResultInfo resultInfo = this.coverDeviceType(deviceId, sdkPath);
            LOGGER.info(String.format(Locale.ENGLISH, "coverDeviceType-result is success: %s, result is empty: %s", resultInfo.isSuccess(), resultInfo.getResult().isEmpty()));
            if (!resultInfo.isSuccess()) {
                return resultInfo;
            }
            for (String udid : resultDeviceInfo.getResult()) {
                if (!StringUtils.isNotEmpty((CharSequence)udid) || udid.length() != 64) continue;
                deviceInfoMap.put(udid, resultInfo.getResult().get(0));
                LOGGER.info("put deviceInfoMap");
            }
        } else {
            for (String udid : resultDeviceInfo.getResult()) {
                if (!StringUtils.isNotEmpty((CharSequence)udid) || udid.length() != 64) continue;
                deviceInfoMap.put(udid, DEFAULT_PHONE);
            }
        }
        LOGGER.info(String.format(Locale.ENGLISH, "getDeviceUdidAndType: %s", deviceInfoMap.size()));
        resultDeviceInfo.setDeviceInfoMap(deviceInfoMap);
        return resultDeviceInfo;
    }

    private ResultInfo getDeviceUdid(String deviceId, String path, String hdcTool) {
        ProcessBuilder processBuilder = new ProcessBuilder(path + hdcTool, "-t", deviceId, "shell", "bm", "get", "-u");
        ApiVersion apiVersion = SignManager.getInstance().getProjectModel().getFullCompileSdkVersion();
        if (ComponentVersionUtil.compareApiVersion((ApiVersion)apiVersion, (ApiVersion)SDK_VERSION_API9) >= 0) {
            processBuilder = new ProcessBuilder(path + hdcTool, "-c", "-t", deviceId, "shell", "bm", "get", "-u");
        }
        LOGGER.info(String.format(Locale.ENGLISH, "runCommand: %s", processBuilder.command().toString().replace(deviceId, "deviceId")));
        File file = new File(path);
        processBuilder.directory(file);
        ResultInfo responseInfo = this.runCommand(processBuilder, SignatureCodeInfo.NO_DEVICE);
        if (responseInfo.getResult().isEmpty()) {
            responseInfo.setSuccess(false);
            LOGGER.info("getDeviceUdid: result is empty");
            return responseInfo;
        }
        return responseInfo;
    }

    private ResultInfo coverDeviceType(String deviceId, String path) {
        ProcessBuilder processBuilder = new ProcessBuilder(path + AutoSigningConfigsService.getHdcTool(), "-t", deviceId, "shell", "getprop", "hw_sc.build.os.devicetype");
        ApiVersion apiVersion = SignManager.getInstance().getProjectModel().getFullCompileSdkVersion();
        if (ComponentVersionUtil.compareApiVersion((ApiVersion)apiVersion, (ApiVersion)SDK_VERSION_API9) >= 0) {
            processBuilder = new ProcessBuilder(path + AutoSigningConfigsService.getHdcTool(), "-c", "-t", deviceId, "shell", "getprop", "hw_sc.build.os.devicetype");
        }
        LOGGER.info(String.format(Locale.ENGLISH, "runCommand: %s", processBuilder.command().toString().replace(deviceId, "deviceId")));
        File file = new File(path);
        processBuilder.directory(file);
        ResultInfo responseInfo = this.runCommand(processBuilder, SignatureCodeInfo.NO_DEVICE);
        LOGGER.info(String.format(Locale.ENGLISH, "coverDeviceType-runCommand-result=%s", responseInfo.getResult().toString()));
        if (responseInfo.getResult().isEmpty() || responseInfo.getResult().toString().contains("error") || responseInfo.getResult().toString().contains("fail") || responseInfo.getResult().toString().contains("inaccessible")) {
            LOGGER.info(String.format(Locale.ENGLISH, "coverDeviceType: %s", JSON.toJSONString(responseInfo.getResult())));
            responseInfo.setResult(Arrays.asList(DEFAULT_PHONE));
        }
        return responseInfo;
    }

    public ResultInfo runCommand(ProcessBuilder processBuilder, SignatureCodeInfo signatureCodeInfo) {
        processBuilder.redirectErrorStream(true);
        ResultInfo responseInfo = new ResultInfo();
        try {
            Process process = processBuilder.start();
            EXECUTOR.execute(() -> {
                try (InputStream is = process.getInputStream();
                     InputStreamReader isr = new InputStreamReader(is, StandardCharsets.UTF_8);
                     BufferedReader bufferedReader = new BufferedReader(isr);){
                    this.readResult(bufferedReader, responseInfo);
                }
                catch (IOException e) {
                    LOGGER.info(String.format(Locale.ENGLISH, "runCommand_IOException: %s", e.getMessage()));
                    responseInfo.setSuccess(false);
                }
            });
            if (!process.waitFor(10L, TimeUnit.SECONDS)) {
                LOGGER.warn("hdcCommand=time out!");
                process.destroy();
                if (process.waitFor(5L, TimeUnit.SECONDS)) {
                    LOGGER.info(String.format(Locale.ENGLISH, "runCommand-exitCode=%s", process.exitValue()));
                } else {
                    LOGGER.info("process destroy fail");
                }
            } else {
                LOGGER.info(String.format(Locale.ENGLISH, "runCommand-exitCode=%s", process.exitValue()));
            }
        }
        catch (IOException | InterruptedException e) {
            LOGGER.info(String.format(Locale.ENGLISH, "runCommand_InterruptedException: %s", e.getMessage()));
            return SignatureCodeInfo.setCodeMessage(responseInfo, signatureCodeInfo, new Object[0]);
        }
        return responseInfo;
    }

    private void readResult(BufferedReader bufferedReader, ResultInfo responseInfo) throws IOException {
        String line = bufferedReader.readLine();
        while (line != null) {
            if (StringUtils.isNotEmpty((CharSequence)line)) {
                responseInfo.getResult().add(line);
            }
            line = bufferedReader.readLine();
        }
    }

    private static String getHdcTool() {
        String hdc = "hdc.exe";
        if (SystemInfo.isLinux || SystemInfo.isMac) {
            hdc = "hdc";
        }
        return hdc;
    }

    private static String getLastPath(String originalPath) {
        int index = originalPath.lastIndexOf(File.separator);
        if (index >= 0) {
            return originalPath.substring(originalPath.lastIndexOf(File.separator));
        }
        return originalPath;
    }

    private static String getOpenHdcTool() {
        ApiVersion compileSdkVersion;
        String hdc = "hdc_std.exe";
        if (SystemInfo.isLinux || SystemInfo.isMac) {
            hdc = "hdc_std";
        }
        if (ComponentVersionUtil.compareApiVersion((ApiVersion)(compileSdkVersion = SignManager.getInstance().getProjectModel().getFullCompileSdkVersion()), (ApiVersion)SDK_VERSION_API9) >= 0) {
            hdc = AutoSigningConfigsService.getHdcTool();
        }
        return hdc;
    }

    private String responseMessage(String responseContent, ResultInfo resultInfo) {
        Object message;
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (!jsonObject.isEmpty() && jsonObject.get("ret") != null && (message = CommonUtil.parseProcess(jsonObject.get("ret").toString()).get("msg")) != null) {
            resultInfo.setResultContent(message.toString());
        }
        return resultInfo.getResultContent();
    }

    private String coverDeviceType(String deviceType) {
        switch (deviceType) {
            case "liteWearable": {
                return "1";
            }
            case "wearable": {
                return "2";
            }
            case "tv": {
                return "8";
            }
            case "router": {
                return "9";
            }
        }
        return "4";
    }

    private void responseErrorMessage(int errorCode, String reasonPhrase, String responseContent, ResultInfo resultInfo) {
        String response = EMPTY_STRING;
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            if (errorCode == 403 && "Openproxy_Blocked_URL_list".equals(reasonPhrase)) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_DOWNLOAD_FILE_403, new Object[0]);
                return;
            }
            if (errorCode == 403) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.NO_AGC_PERMISSION, new Object[0]);
                return;
            }
            if (errorCode == 401 && reasonPhrase.contains("accessToken invalid")) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.LOGIN_INVALIDATE, new Object[0]);
                return;
            }
        } else {
            if (responseContent.contains("205389904")) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.USER_NOT_HARMONY_ALLOW, new Object[0]);
                return;
            }
            if (responseContent.contains("205389872")) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.CERTIFICATES_EXCEEDS_LIMIT, new Object[0]);
                return;
            }
            LOGGER.info(String.format(Locale.ENGLISH, "responseErrorMessage: %s", responseContent));
        }
        if (StringUtils.isEmpty((CharSequence)response) && !responseContent.contains("\"code\":0")) {
            response = this.responseMessage(responseContent, resultInfo);
        }
        resultInfo.setResultContent(response);
        LOGGER.info(String.format(Locale.ENGLISH, "responseErrorMessage: %s", response));
    }

    public boolean checkCertificateValidate() {
        String cerFileContent;
        try {
            cerFileContent = Files.readString(Path.of(CommonUtil.getAutoSignFilePath() + CER_FILE_SUFFIX, new String[0]), StandardCharsets.UTF_8);
        }
        catch (IOException e) {
            LOGGER.warn(String.format(Locale.ENGLISH, "read Certificate file to string error: %s", e.getMessage()));
            return false;
        }
        Matcher matcher = CERTIFICATE_PATTERN.matcher(cerFileContent);
        return matcher.find();
    }

    public void checkCertificateInProfile(ResultInfo resultInfo, String profileContent, String certificateContent, String storeFile) {
        LOGGER.info("checkCertificateInProfile");
        this.containCerInProfile(resultInfo, profileContent, certificateContent);
        if (!resultInfo.isSuccess()) {
            return;
        }
        this.checkCertificateInValidityPeriod(resultInfo, certificateContent, storeFile, CommonUtil.getStoreKey());
    }

    public void containCerInProfile(ResultInfo resultInfo, String profileContent, String certificateContent) {
        if (certificateContent.lastIndexOf(BEGIN_HEADER) < 0) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_PARSE_PROFILE, new Object[0]);
            return;
        }
        String lastCertificate = JSON.toJSONString((Object)(certificateContent.substring(certificateContent.lastIndexOf(BEGIN_HEADER)) + NEW_LINE)).replace(ENTER_LINE, EMPTY_STRING);
        if (!profileContent.contains(lastCertificate)) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.CERTIFICATE_AND_PROFILE_NOT_INCONSISTENT, new Object[0]);
        }
    }

    public String getCerFingerprint(String storeFilePath, String storePassword, String keyAlias) {
        String keyToolPath = AutoGenerateKeyCSRUtil.getKeyToolPath();
        if (!(AutoSignPathUtil.validateFilePath((String)keyToolPath) && AutoSignPathUtil.validateFilePath((String)storeFilePath) && AutoSignPathUtil.validatePassword((String)storePassword))) {
            return EMPTY_STRING;
        }
        ProcessBuilder processBuilder = new ProcessBuilder(AutoGenerateKeyCSRUtil.getKeyToolPath(), "-list", "-v", "-keystore", storeFilePath, "-storepass", storePassword);
        ResultInfo responseInfo = this.runCommand(processBuilder, SignatureCodeInfo.DEFAULT_SUCCESS);
        if (responseInfo.isSuccess()) {
            boolean isFind = false;
            for (String data : responseInfo.getResult()) {
                if (data.contains(keyAlias.toLowerCase(Locale.ROOT))) {
                    isFind = true;
                }
                if (!isFind || !data.contains("SHA256")) continue;
                return data.substring(data.indexOf(":") + 1);
            }
        }
        return EMPTY_STRING;
    }

    private boolean parseDeleteResult(CloseableHttpResponse response) {
        String responseContent = HttpClient.getInstance().getString((HttpResponse)response);
        LOGGER.info(String.format(Locale.ENGLISH, "deleteFile_responseContent: %s", this.responseMessage(responseContent, new ResultInfo())));
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.info("deleteFile responseContent is null.");
            return false;
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (jsonObject.isEmpty()) {
            return false;
        }
        Object resultObject = jsonObject.get("ret");
        if (resultObject == null || SQUARE_BRACKETS.equals(resultObject.toString()) || !responseContent.contains("\"code\":0")) {
            LOGGER.info("deleteFile: The application does not exist.");
            return false;
        }
        return true;
    }

    public void checkCertificateInValidityPeriod(ResultInfo resultInfo, String cerFileContent, String storeFile, String key) {
        Matcher matcher = CERTIFICATE_PATTERN.matcher(cerFileContent);
        ArrayList<X509Certificate> x509CertificateChain = new ArrayList<X509Certificate>();
        while (matcher.find()) {
            X509Certificate certificate;
            try {
                certificate = AutoSigningConfigsService.decodeBase64ToX509Certificate(matcher.group());
                certificate.checkValidity();
            }
            catch (IOException | CertificateExpiredException | CertificateNotYetValidException e) {
                LOGGER.info(String.format(Locale.ENGLISH, "checkCertificateInValidityPeriod: %s", e.getMessage()));
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.CERTIFICATE_HAS_EXPIRED, new Object[0]);
                return;
            }
            x509CertificateChain.add(certificate);
        }
        PublicKey pubKey = null;
        try (FileInputStream keyStoreStream = new FileInputStream(storeFile);){
            KeyStore keyStore = KeyStore.getInstance("JKS");
            keyStore.load(keyStoreStream, key.toCharArray());
            pubKey = keyStore.getCertificate(SignatureMgmtBundle.message("debug.keyAlias", new Object[0])).getPublicKey();
        }
        catch (IOException | KeyStoreException | NoSuchAlgorithmException | CertificateException ioException) {
            LOGGER.info(String.format(Locale.ENGLISH, "KeyStoreException: %s", ioException.getMessage()));
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.CERTIFICATE_AND_PROFILE_NOT_INCONSISTENT, new Object[0]);
            return;
        }
        if (pubKey == null) {
            LOGGER.info("pubKey is null");
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.CERTIFICATE_AND_PROFILE_NOT_INCONSISTENT, new Object[0]);
            return;
        }
        PublicKey finalPubKey = pubKey;
        X509Certificate certificate = null;
        try {
            certificate = x509CertificateChain.stream().filter(cer -> cer.getPublicKey().equals(finalPubKey)).findFirst().orElseThrow(IOException::new);
        }
        catch (IOException exception) {
            LOGGER.info("Failed to compare certificates.");
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.CERTIFICATE_AND_PROFILE_NOT_INCONSISTENT, new Object[0]);
            return;
        }
        if (certificate == null) {
            LOGGER.info("certificate is null");
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.CERTIFICATE_AND_PROFILE_NOT_INCONSISTENT, new Object[0]);
            return;
        }
        LOGGER.info("check certificate String invalid success");
    }

    public static X509Certificate decodeBase64ToX509Certificate(String encodeString) throws IOException {
        String header = BEGIN_HEADER;
        try {
            CertificateFactory cf = CertificateFactory.getInstance("X.509");
            byte[] certificateDatas = encodeString.startsWith(header) ? encodeString.getBytes(StandardCharsets.UTF_8) : Base64.getUrlDecoder().decode(encodeString);
            Certificate certificate = cf.generateCertificate(new ByteArrayInputStream(certificateDatas));
            if (certificate instanceof X509Certificate) {
                return (X509Certificate)certificate;
            }
            throw new IOException("certificate String invalid, can not transform to X509Certificate object");
        }
        catch (CertificateException e) {
            LOGGER.info(String.format(Locale.ENGLISH, "certificate String invalid, can not transform to X509Certificate object: %s", e.getMessage()));
            throw new IOException("certificate String invalid, can not transform to X509Certificate object");
        }
    }

    public Pair<String, String> getAppProjectInfo(Project project, String bundleName) {
        Map<String, String> userTeamList = this.getUserTeamList(project);
        for (String teamId : userTeamList.keySet()) {
            List<AppBriefInfo> appInfos = this.getAppBriefInfoList(project, teamId, bundleName);
            if (appInfos.isEmpty()) continue;
            AppBriefInfo appBriefInfo = appInfos.get(0);
            if (appBriefInfo == null) {
                return null;
            }
            return Pair.pair((Object)appBriefInfo.getAppId(), (Object)appBriefInfo.getProjectId());
        }
        return null;
    }

    public List<AppBriefInfo> getAppBriefInfoList(Project project, String teamId, String bundleName) {
        String url = CommonUtil.getCloudRequestUrl("app.info");
        if (StringUtils.isEmpty((CharSequence)url)) {
            return Collections.emptyList();
        }
        HashMap<String, String> header = new HashMap<String, String>();
        header.put("uid", LoginAccount.getInstance().getUserId());
        header.put("oauth2Token", (String)HttpHeader.getInstance().getHeaders().get("accessToken"));
        header.put("teamId", teamId);
        Map<String, String> params = Map.of("packageNames", bundleName);
        Optional<CloseableHttpResponse> responseResult = RequestAdapter.getInstance().get(url, header, params);
        if (responseResult.isEmpty()) {
            return Collections.emptyList();
        }
        String responseContent = this.buildGetResponseContent(responseResult.get(), project, url, header);
        if (StringUtils.isEmpty((CharSequence)responseContent)) {
            LOGGER.info("responseContent is null, in getAppBriefInfoList");
            return Collections.emptyList();
        }
        JSONObject jsonObject = CommonUtil.parseProcess(responseContent);
        if (jsonObject.isEmpty() || jsonObject.get("appInfos") == null) {
            return Collections.emptyList();
        }
        QueryAppBriefInfoListRsp rsp = JsonUtil.fromJson(JsonUtil.toJson(jsonObject), QueryAppBriefInfoListRsp.class);
        if (rsp == null) {
            LOGGER.warn("QueryAppBriefInfoListRsp object built from json object is null, json data: " + String.valueOf(jsonObject));
            return Collections.emptyList();
        }
        return rsp.getAppInfos();
    }
}


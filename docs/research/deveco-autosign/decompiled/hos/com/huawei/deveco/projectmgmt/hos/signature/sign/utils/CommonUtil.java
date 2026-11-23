/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.google.common.hash.Hasher
 *  com.google.common.hash.Hashing
 *  com.huawei.deveco.certificate.util.FilePermissionUtil
 *  com.huawei.deveco.common.ide.InnerToolsLocationUtil
 *  com.huawei.deveco.common.security.util.DRBG
 *  com.huawei.deveco.hos.login.util.CommonUtils
 *  com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager
 *  com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil
 *  com.huawei.deveco.projectmodel.hos.v2.impl.HosProjectModelV2
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.util.CommonConstants
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.huawei.deveco.sdkmanager.core.domain.ApiVersion
 *  com.huawei.deveco.sdkmanager.core.domain.Component
 *  com.huawei.deveco.sdkmanager.core.util.ComponentVersionUtil
 *  com.huawei.deveco.sdkmanager.hos.common.api.HosPrjSdkType
 *  com.huawei.deveco.sdkmanager.hos.common.api.UniSdkInfoHandler
 *  com.huawei.deveco.sdkmanager.hos.core.domain.HosSdkVersion
 *  com.huawei.deveco.sdkmanager.hos.idea.api.IdeHosPrjSdkHandlerV2
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.SystemInfo
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.util.io.HttpRequests
 *  com.intellij.util.io.HttpRequests$Request
 *  com.intellij.util.io.RequestBuilder
 *  org.apache.commons.codec.binary.Base64
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.utils;

import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.google.common.hash.Hasher;
import com.google.common.hash.Hashing;
import com.huawei.deveco.certificate.util.FilePermissionUtil;
import com.huawei.deveco.common.ide.InnerToolsLocationUtil;
import com.huawei.deveco.common.security.util.DRBG;
import com.huawei.deveco.hos.login.util.CommonUtils;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.SignManager;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.AutoSignParam;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.resources.SignatureMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.AutoGenerateKeyCSRUtil;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.GrsAddress;
import com.huawei.deveco.projectmgmt.hos.utils.PathSecurityUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.common.SignConfigManager;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.huawei.deveco.projectmodel.hos.v2.impl.HosProjectModelV2;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.util.CommonConstants;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.huawei.deveco.sdkmanager.core.domain.ApiVersion;
import com.huawei.deveco.sdkmanager.core.domain.Component;
import com.huawei.deveco.sdkmanager.core.util.ComponentVersionUtil;
import com.huawei.deveco.sdkmanager.hos.common.api.HosPrjSdkType;
import com.huawei.deveco.sdkmanager.hos.common.api.UniSdkInfoHandler;
import com.huawei.deveco.sdkmanager.hos.core.domain.HosSdkVersion;
import com.huawei.deveco.sdkmanager.hos.idea.api.IdeHosPrjSdkHandlerV2;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.util.io.HttpRequests;
import com.intellij.util.io.RequestBuilder;
import java.io.BufferedInputStream;
import java.io.Closeable;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.Base64;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public final class CommonUtil {
    public static final String DEBUG_STORE;
    public static final String DEBUG_KEY_STORE;
    private static final int CONNECT_TIME_OUT = 5000;
    private static final String HTTPS_PREFIX = "https://";
    private static final Logger LOG;
    private static final ApiVersion USE_OPENHARMONY_HDC_API;

    public static String getCloudRequestUrl(String key) {
        String grsUrl = GrsAddress.SPACE_CLOUD.getGrsAddress();
        if (StringUtils.isEmpty((CharSequence)grsUrl)) {
            LOG.info("The obtained domain name is empty.");
            return grsUrl;
        }
        if (!grsUrl.startsWith(HTTPS_PREFIX)) {
            throw new IllegalStateException("HTTPS required for cloud request URL: " + key);
        }
        return grsUrl + SignatureMgmtBundle.message(key, new Object[0]);
    }

    public static String getDevEcoServiceUrl(String key) {
        return SignatureMgmtBundle.message("deveco.service.harmonyos", new Object[0]) + SignatureMgmtBundle.message(key, new Object[0]);
    }

    public static String getAgcUpsRequestUrl(String key) {
        String grsUrl = GrsAddress.AGC_UPS.getGrsAddress();
        if (StringUtils.isEmpty((CharSequence)grsUrl)) {
            LOG.info("The obtained domain name is empty.");
            return grsUrl;
        }
        return grsUrl + SignatureMgmtBundle.message(key, new Object[0]);
    }

    public static String getAgrCloudRequestUrl(String key) {
        String grsUrl = GrsAddress.KEY_SPACE_INTRODUCE.getGrsAddress();
        return grsUrl + SignatureMgmtBundle.message(key, new Object[0]);
    }

    public static String getAutoSignFilePath() {
        String configPart = StringUtils.isEmpty((CharSequence)AutoSignParam.getInstance().getConfigName()) ? "" : AutoSignParam.getInstance().getConfigName() + "_";
        String currenPath = AutoSignParam.getInstance().getPath();
        Object path = !PathSecurityUtil.isPathSafe(currenPath) ? CommonUtil.getUserHome() + "\\.ohos\\config\\" + configPart + CommonUtil.getProjectBaseName() + "_" + CommonUtil.getHashValueOfProjectPath() : currenPath + "\\" + configPart + CommonUtil.getProjectBaseName() + "_" + CommonUtil.getHashValueOfProjectPath();
        if (SystemInfo.isLinux || SystemInfo.isMac) {
            path = ((String)path).replace("\\", "/");
        }
        return CommonUtil.getCanonicalPath((String)path);
    }

    private static String getHashValueOfProjectPath() {
        HvigorProjectModelV2 projectModel = SignConfigManager.getInstance().getProjectModel();
        if (projectModel == null) {
            return "";
        }
        String projectPath = projectModel.getProjectPath();
        if (StringUtils.isEmpty((CharSequence)projectPath)) {
            return "";
        }
        return CommonUtil.base64EncodedHashValue(projectPath);
    }

    private static String base64EncodedHashValue(String content) {
        Hasher hasher = Hashing.sha256().newHasher();
        hasher.putBytes(content.getBytes(StandardCharsets.UTF_8));
        byte[] hashBytes = hasher.hash().asBytes();
        return Base64.getUrlEncoder().encodeToString(hashBytes);
    }

    public static String checkAutoFilePath() {
        String path = CommonUtil.getUserHome() + "\\.ohos\\config\\";
        if (SystemInfo.isLinux || SystemInfo.isMac) {
            return path.replace("\\", "/");
        }
        return path;
    }

    public static String getAutoSignCerFileName(String teamId, String fileType) {
        return "auto_debug_" + teamId + fileType;
    }

    public static String getManualSignCerFileName(String teamId, String fileType) {
        return "manual_release_" + teamId + fileType;
    }

    @NotNull
    private static ResultInfo getToolchainsPath(ResultInfo resultInfo, Map<String, ? extends Component> localComponents) {
        if (localComponents == null) {
            resultInfo.setSuccess(false);
            ResultInfo resultInfo2 = resultInfo;
            if (resultInfo2 == null) {
                CommonUtil.$$$reportNull$$$0(0);
            }
            return resultInfo2;
        }
        Component sdkComponent = localComponents.get("toolchains");
        if (sdkComponent != null && sdkComponent.getLocation() != null) {
            String sdkPath = sdkComponent.getLocation().toString();
            Object path = CommonUtil.getCanonicalPath(sdkPath) + File.separator;
            if (SystemInfo.isLinux || SystemInfo.isMac) {
                path = ((String)path).replace("\\", "/");
            }
            LOG.info("getSdkPath");
            if (!AutoSignPathUtil.validateFilePath((String)path)) {
                resultInfo.setSuccess(false);
                ResultInfo resultInfo3 = resultInfo;
                if (resultInfo3 == null) {
                    CommonUtil.$$$reportNull$$$0(1);
                }
                return resultInfo3;
            }
            resultInfo.setResultContent((String)path);
            ResultInfo resultInfo4 = resultInfo;
            if (resultInfo4 == null) {
                CommonUtil.$$$reportNull$$$0(2);
            }
            return resultInfo4;
        }
        resultInfo.setSuccess(false);
        ResultInfo resultInfo5 = resultInfo;
        if (resultInfo5 == null) {
            CommonUtil.$$$reportNull$$$0(3);
        }
        return resultInfo5;
    }

    public static ResultInfo getAutoSignToolchainsPath() {
        String version;
        UniSdkInfoHandler sdkInfoHandler;
        IdeHosPrjSdkHandlerV2 prjSdkHandler = new IdeHosPrjSdkHandlerV2();
        ProjectModel projectModel = SignManager.getInstance().getProjectModel();
        ApiVersion apiVersion = projectModel.getFullCompileSdkVersion();
        ResultInfo resultInfo = new ResultInfo();
        if (ComponentVersionUtil.compareApiVersion((ApiVersion)apiVersion, (ApiVersion)CommonConstants.UNKNOWN_API_VERSION) > 0) {
            resultInfo.setResultContent(String.valueOf(apiVersion));
        }
        if (ComponentVersionUtil.compareApiVersion((ApiVersion)apiVersion, (ApiVersion)USE_OPENHARMONY_HDC_API) >= 0) {
            sdkInfoHandler = prjSdkHandler.getSdkHandler(HosPrjSdkType.OPENHARMONY);
            version = String.valueOf(apiVersion);
        } else {
            sdkInfoHandler = prjSdkHandler.getSdkHandler(HosPrjSdkType.HARMONYOS);
            version = CommonUtil.getVersionString(projectModel, apiVersion);
        }
        Map localComponents = sdkInfoHandler.getLocalSdks(version);
        return CommonUtil.getToolchainsPath(resultInfo, localComponents);
    }

    public static String getToolchainsPath() {
        try {
            Path sdkLocation = Path.of(InnerToolsLocationUtil.getSdkLocation(), new String[0]);
            Path toolchainsPath = sdkLocation.resolve(Path.of("default", "openharmony", "toolchains"));
            return toolchainsPath.toString();
        }
        catch (IllegalArgumentException | NullPointerException e) {
            LOG.warn(String.format(Locale.ENGLISH, "Failed to get toolchains path: %s", e.getMessage()));
            return null;
        }
    }

    public static String getUserHome() {
        String userHome = System.getProperty("user.home");
        return CommonUtil.getCanonicalPath(userHome);
    }

    public static String getCanonicalPath(String path) {
        try {
            if (!AutoSignPathUtil.validateFilePath((String)path)) {
                return "";
            }
            return new File(path).getCanonicalPath();
        }
        catch (IOException e) {
            LOG.info(String.format(Locale.ENGLISH, "Invalid path: %s", e.getMessage()));
            return "";
        }
    }

    @Nullable
    private static String getVersionString(ProjectModel projectModel, ApiVersion apiVersion) {
        if (ComponentVersionUtil.compareApiVersion((ApiVersion)apiVersion, (ApiVersion)USE_OPENHARMONY_HDC_API) >= 0 && projectModel instanceof HosProjectModelV2) {
            HosProjectModelV2 hosProjectModelV2 = (HosProjectModelV2)projectModel;
            HosSdkVersion hosCompileSdkVersion = hosProjectModelV2.getHosCompileSdkVersion();
            if (hosCompileSdkVersion == null) {
                LOG.warn("hosCompileSdkVersion is null");
                return "";
            }
            return hosCompileSdkVersion.getPlatformVersion().getVersion();
        }
        return String.valueOf(apiVersion);
    }

    public static String getDebugData() {
        byte[] ivKey = new byte[8];
        DRBG.getSecureRandom().nextBytes(ivKey);
        return org.apache.commons.codec.binary.Base64.encodeBase64URLSafeString((byte[])ivKey).replaceAll("[-_=]", "");
    }

    @NotNull
    public static JSONObject parseProcess(String jsonContent) {
        JSONObject jSONObject;
        try {
            JSONObject object = JSONObject.parseObject((String)jsonContent);
            if (object == null) {
                object = new JSONObject();
            }
            jSONObject = object;
        }
        catch (JSONException e) {
            LOG.info("Failed to parse data.");
            return new JSONObject();
        }
        if (jSONObject == null) {
            CommonUtil.$$$reportNull$$$0(4);
        }
        return jSONObject;
    }

    public static void deleteFile(String path) {
        File debugFile = new File(path);
        if (debugFile.exists() && !FileUtil.delete((File)debugFile)) {
            LOG.info("Failed to create the file directory.");
        }
    }

    public static String getStoreKey() {
        if (StringUtils.isNotEmpty((CharSequence)SignManager.getInstance().getRepeatKey())) {
            return SignManager.getInstance().getRepeatKey();
        }
        return DEBUG_KEY_STORE;
    }

    public static String getProjectBaseName() {
        if (SignManager.getInstance().getProjectModel() == null) {
            return "";
        }
        Project project = SignManager.getInstance().getProjectModel().getProject();
        if (project != null && project.getBasePath() != null && project.getBasePath().lastIndexOf("/") + 1 < project.getBasePath().length()) {
            return project.getBasePath().substring(project.getBasePath().lastIndexOf("/") + 1);
        }
        return "";
    }

    public static String getHashString(String string) {
        Hasher hasher = Hashing.sha256().newHasher();
        hasher.putBytes(string.getBytes(StandardCharsets.UTF_8));
        byte[] hashBytes = hasher.hash().asBytes();
        return Base64.getUrlEncoder().encodeToString(hashBytes);
    }

    public static boolean downloadFile(String url, String filePath, ResultInfo resultInfo) {
        if (StringUtils.isEmpty((CharSequence)url)) {
            LOG.warn("Download URL cannot be empty");
            return false;
        }
        if (StringUtils.isEmpty((CharSequence)filePath)) {
            LOG.warn("File path cannot be empty");
            return false;
        }
        try {
            RequestBuilder requestBuilder = HttpRequests.request((String)url).productNameAsUserAgent().connectTimeout(5000);
            return CommonUtil.requestConnect(requestBuilder, filePath);
        }
        catch (IOException e) {
            LOG.warn(String.format(Locale.ENGLISH, "downloadFile failed: %s", e.getMessage()));
            if (resultInfo != null && e.getMessage() != null && e.getMessage().contains("403 Openproxy_Blocked_URL_list")) {
                resultInfo.setSuccess(false);
                resultInfo.setResultContent("Download file failed: 403 Openproxy_Blocked_URL_list");
            }
            return false;
        }
    }

    public static boolean downloadFile(String url, String filePath) {
        return CommonUtil.downloadFile(url, filePath, null);
    }

    private static boolean requestConnect(RequestBuilder requestBuilder, String filePath) throws IOException {
        return (Boolean)requestBuilder.connect(request -> CommonUtil.processConnectRequest(request, filePath));
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private static boolean processConnectRequest(HttpRequests.Request request, String filePath) {
        byte[] fileData;
        BufferedInputStream in;
        block11: {
            int offset;
            int readBytes;
            in = null;
            InputStream inputStream2 = request.getInputStream();
            in = new BufferedInputStream(inputStream2);
            int contentLength = request.getConnection().getContentLength();
            fileData = new byte[contentLength];
            for (offset = 0; offset < contentLength && (readBytes = ((InputStream)in).read(fileData, offset, fileData.length - offset)) != -1; offset += readBytes) {
            }
            if (offset == contentLength) break block11;
            LOG.warn(String.format(Locale.ENGLISH, "Download incomplete: expected %s bytes, got %s bytes", contentLength, offset));
            readBytes = 0;
            CommonUtils.closeStream((Closeable)in);
            return readBytes != 0;
        }
        try {
            try (FileOutputStream outputStream2 = new FileOutputStream(new File(filePath));){
                outputStream2.write(fileData);
                outputStream2.flush();
            }
            FilePermissionUtil.changeFilePermission((String)filePath);
        }
        catch (IOException e) {
            boolean bl;
            try {
                LOG.warn(String.format(Locale.ENGLISH, "processConnectRequest failed: %s", e.getMessage()));
                bl = false;
            }
            catch (Throwable throwable) {
                CommonUtils.closeStream(in);
                throw throwable;
            }
            CommonUtils.closeStream((Closeable)in);
            return bl;
        }
        CommonUtils.closeStream((Closeable)in);
        return true;
    }

    public static Optional<String> findHapSignTool() {
        try {
            String toolchainsPath = CommonUtil.getToolchainsPath();
            if (toolchainsPath != null) {
                File toolFile = new File(new File(toolchainsPath, "lib"), "hap-sign-tool.jar");
                String toolPath = toolFile.getCanonicalPath();
                if (toolFile.exists()) {
                    return Optional.of(toolPath);
                }
            }
            LOG.warn("Cannot find hap-sign-tool.jar");
            return Optional.empty();
        }
        catch (IOException e) {
            LOG.warn(String.format(Locale.ENGLISH, "Find hap-sign-tool.jar failed %s", e));
            return Optional.empty();
        }
    }

    public static File createTempProfileFile() {
        try {
            String uuid = UUID.randomUUID().toString();
            File tempDir = new File(PathManager.getSystemPath(), "tmp" + File.separator + "sign" + File.separator + uuid);
            if (!tempDir.exists() && !tempDir.mkdirs()) {
                throw new IllegalStateException("Failed to create temporary directory: " + tempDir.getAbsolutePath());
            }
            return new File(tempDir, uuid + ".p7b");
        }
        catch (NullPointerException | SecurityException e) {
            LOG.warn(String.format(Locale.ENGLISH, "Create temporary profile file failed %s", e));
            throw new IllegalStateException("Create temporary profile file failed: " + e.getMessage(), e);
        }
    }

    public static File createTempCertChainFile() {
        try {
            String uuid = UUID.randomUUID().toString();
            File tempDir = new File(PathManager.getSystemPath(), "tmp" + File.separator + "sign" + File.separator + uuid);
            if (!tempDir.exists() && !tempDir.mkdirs()) {
                throw new IllegalStateException("Failed to create temporary directory: " + tempDir.getAbsolutePath());
            }
            return new File(tempDir, uuid + ".cer");
        }
        catch (NullPointerException | SecurityException e) {
            LOG.warn(String.format(Locale.ENGLISH, "Create temporary cert chain file failed %s", e));
            throw new IllegalStateException("Create temporary cert chain file failed: " + e.getMessage(), e);
        }
    }

    public static ProcessBuilder buildExtractProfileProcess(String toolPath, String appPath, String outProfilePath, String outCertChainPath) {
        String javaToolPath = AutoGenerateKeyCSRUtil.getJavaToolPath();
        return new ProcessBuilder(javaToolPath, "-jar", toolPath, "verify-app", "-inFile", appPath, "-outProfile", outProfilePath, "-outCertChain", outCertChainPath);
    }

    public static String createTempProfilePath() {
        String systemPath = PathManager.getSystemPath();
        String uuid = UUID.randomUUID().toString();
        String signDir = systemPath + File.separator + "tmp" + File.separator + "sign" + File.separator + uuid;
        new File(signDir).mkdirs();
        return signDir + File.separator + uuid + ".p7b";
    }

    public static String createTempCertChainPath() {
        String systemPath = PathManager.getSystemPath();
        String uuid = UUID.randomUUID().toString();
        String signDir = systemPath + File.separator + "tmp" + File.separator + "sign" + File.separator + uuid;
        new File(signDir).mkdirs();
        return signDir + File.separator + uuid + ".cer";
    }

    static {
        DEBUG_KEY_STORE = DEBUG_STORE = CommonUtil.getDebugData();
        LOG = Logger.getInstance(CommonUtil.class);
        USE_OPENHARMONY_HDC_API = new ApiVersion("10");
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[2];
        objectArray2[0] = "com/huawei/deveco/projectmgmt/hos/signature/sign/utils/CommonUtil";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "getToolchainsPath";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[1] = "parseProcess";
                break;
            }
        }
        throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", objectArray));
    }
}


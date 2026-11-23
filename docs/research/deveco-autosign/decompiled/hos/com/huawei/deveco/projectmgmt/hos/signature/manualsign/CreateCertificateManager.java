/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.huawei.deveco.certificate.common.CertificateBundle
 *  com.huawei.deveco.certificate.exception.CertificateException
 *  com.huawei.deveco.certificate.manager.CertificateManager
 *  com.huawei.deveco.certificate.util.CryptUtil
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.manualsign;

import com.alibaba.fastjson2.JSON;
import com.huawei.deveco.certificate.common.CertificateBundle;
import com.huawei.deveco.certificate.exception.CertificateException;
import com.huawei.deveco.certificate.manager.CertificateManager;
import com.huawei.deveco.certificate.util.CryptUtil;
import com.huawei.deveco.projectmgmt.hos.resignature.CreateCerReq;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.SignatureCodeInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.DownloadUrlList;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.HarmonyCertInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.HarmonyCertListResp;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.AutoSigningConfigsService;
import com.huawei.deveco.projectmgmt.hos.utils.HosCommonConstant;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.util.concurrency.AppExecutorUtil;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.InvalidPathException;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.concurrent.ExecutorService;
import java.util.function.Consumer;
import java.util.regex.Matcher;
import org.jetbrains.annotations.NotNull;

public class CreateCertificateManager {
    private static final CreateCertificateManager CREATECERMANAGER = new CreateCertificateManager();
    private static final Logger LOGGER = Logger.getInstance(CreateCertificateManager.class);
    private static final AutoSigningConfigsService SERVICE = new AutoSigningConfigsService();
    private static final ExecutorService EXECUTOR = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"PROJECT_MGMT-CREATE_CERTIFICATE_MANAGER", (int)1);

    public static CreateCertificateManager getInstance() {
        return CREATECERMANAGER;
    }

    public void doImport(@NotNull CreateCerReq request, Project project, Consumer<String> onSuccess, Consumer<Exception> onError) throws CertificateException {
        if (request == null) {
            CreateCertificateManager.$$$reportNull$$$0(0);
        }
        this.prepareGenerateKey(request, project, cerFilePath -> {
            block3: {
                try {
                    String p12FullPath = request.getP12FullPath();
                    String keyAlias = request.getKeyAlias();
                    String keyPassword = request.getPassword();
                    String finalCerFilePath = FileUtil.toSystemIndependentName((String)cerFilePath);
                    if (onSuccess != null) {
                        HashMap<String, String> response = new HashMap<String, String>();
                        response.put("certpath", finalCerFilePath);
                        response.put("storeFile", p12FullPath);
                        response.put("storePassword", keyPassword);
                        response.put("keyPassword", keyPassword);
                        response.put("alias", keyAlias);
                        onSuccess.accept(JSON.toJSONString(response));
                    }
                }
                catch (CertificateException | InvalidPathException exception) {
                    if (onError == null) break block3;
                    onError.accept((Exception)exception);
                }
            }
        }, exception -> {
            if (onError != null) {
                onError.accept((Exception)exception);
            }
        });
    }

    private void prepareGenerateKey(@NotNull CreateCerReq request, Project project, Consumer<String> onSuccess, Consumer<CertificateException> onError) throws CertificateException {
        String p12FullPath;
        File p12File;
        if (request == null) {
            CreateCertificateManager.$$$reportNull$$$0(1);
        }
        if ((p12File = new File(p12FullPath = request.getP12FullPath())).exists() && p12File.isFile()) {
            this.doCreateCsrAndCer(request, project, onSuccess, onError);
            return;
        }
        CertificateManager.asyncGenerateKeyOrCSR(this.getGenerateKeyCommand(request), (String)"generateKey", cmdResult -> {
            if (!cmdResult) {
                if (onError != null) {
                    onError.accept(new CertificateException(CertificateBundle.message((String)"generate.key.error", (Object[])new Object[0]), CertificateBundle.message((String)"generate.key.title", (Object[])new Object[0])));
                }
                return;
            }
            EXECUTOR.execute(() -> this.doCreateCsrAndCer(request, project, onSuccess, onError));
        });
    }

    private void doCreateCsrAndCer(CreateCerReq request, Project project, Consumer<String> onSuccess, Consumer<CertificateException> onError) {
        block3: {
            try {
                this.createCsr(request, project, onError);
                String cerFilePath = this.createCer(request, project);
                if (onSuccess != null) {
                    onSuccess.accept(cerFilePath);
                }
            }
            catch (CertificateException exception) {
                if (onError == null) break block3;
                onError.accept(exception);
            }
        }
    }

    private void createCsr(@NotNull CreateCerReq request, Project project, Consumer<CertificateException> onError) throws CertificateException {
        String csrFullPath;
        File csrFile;
        if (request == null) {
            CreateCertificateManager.$$$reportNull$$$0(2);
        }
        if ((csrFile = new File(csrFullPath = request.getCsrFullPath())).exists() && csrFile.isFile()) {
            return;
        }
        CertificateManager.asyncGenerateKeyOrCSR(this.getCsrCommand(request), (String)"generateCSR", cmdResult -> {
            if (!cmdResult) {
                onError.accept(new CertificateException(CertificateBundle.message((String)"generate.csr.error", (Object[])new Object[0]), CertificateBundle.message((String)"generate.csr.title", (Object[])new Object[0])));
                return;
            }
        });
    }

    private void addCertificate(String teamId, ResultInfo resultInfo, Project project, String certificateContent) throws CertificateException {
        SERVICE.addCertificate(teamId, resultInfo, project, certificateContent, "2");
        if (!resultInfo.isSuccess()) {
            if (Objects.equals(resultInfo.getCode(), SignatureCodeInfo.CERTIFICATES_EXCEEDS_LIMIT.getCode())) {
                throw new CertificateException(HosProjectMgmtBundle.message("upload.product.certificate.exceed.limit.error", new Object[0]), "Error");
            }
            throw new CertificateException(resultInfo.getResultContent(), "Error");
        }
    }

    private String createCer(@NotNull CreateCerReq request, Project project) throws CertificateException {
        if (request == null) {
            CreateCertificateManager.$$$reportNull$$$0(3);
        }
        ResultInfo resultInfo = new ResultInfo();
        String teamId = request.getTeamId();
        String p12Path = request.getP12Path();
        String csrFile = request.getCsrFullPath();
        String cerFilePath = this.getLocalCerFilePath(teamId, p12Path);
        this.deleteRemoteSignData(teamId, project);
        String certificateContent = AutoSigningConfigsService.getLocalFileContent(csrFile);
        this.addCertificate(teamId, resultInfo, project, certificateContent);
        Optional<HarmonyCertListResp> harmonyCertListResp = SERVICE.getCertificateList(teamId, project);
        if (harmonyCertListResp.isEmpty()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_DOWNLOAD_CER, new Object[0]);
            throw new CertificateException("Failed to get certificate list from AGC", "Error");
        }
        String targetCertName = this.getManualSignCerFileName(teamId);
        Optional<HarmonyCertInfo> targetCert = harmonyCertListResp.get().getCertList().stream().filter(certInfo -> certInfo.getCertName().equals(targetCertName)).findFirst();
        if (targetCert.isEmpty()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.ERROR_WHILE_DOWNLOAD_CER, new Object[0]);
            throw new CertificateException("Generated certificate not found in AGC response", "Error");
        }
        boolean[] hasPermission = new boolean[]{true};
        Optional<DownloadUrlList> downloadUrlList = SERVICE.getDownLoadList(teamId, targetCert.get().getCertObjectId(), project, hasPermission);
        if (downloadUrlList.isEmpty()) {
            if (!hasPermission[0]) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.NO_AGC_PERMISSION, new Object[0]);
            }
            throw new CertificateException("Failed to get download URL", "Error");
        }
        boolean downloadSuccess = SERVICE.download(downloadUrlList, cerFilePath, resultInfo);
        if (!downloadSuccess) {
            if (!hasPermission[0]) {
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.NO_AGC_PERMISSION, new Object[0]);
            }
            throw new CertificateException("Failed to download certificate", "Error");
        }
        if (!this.checkCertificateValidate(cerFilePath)) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.CER_OR_PROFILE_INVALID, new Object[0]);
            throw new CertificateException("Certificate validation failed", "Error");
        }
        resultInfo.getCertList().add(targetCert.get().getId());
        return cerFilePath;
    }

    private boolean checkCertificateValidate(String cerFile) {
        String cerFileContent;
        try {
            cerFileContent = Files.readString(Path.of(cerFile, new String[0]), StandardCharsets.UTF_8);
        }
        catch (IOException e) {
            LOGGER.warn(String.format(Locale.ENGLISH, "read Certificate file to string error: %s", e.getMessage()));
            return false;
        }
        Matcher matcher = HosCommonConstant.CERTIFICATE_PATTERN.matcher(cerFileContent);
        return matcher.find();
    }

    private String getLocalCerFilePath(String teamId, String p12Path) {
        String cerFileName = CreateCertificateManager.getLocalManualSignCerFileName(teamId, ".cer");
        return Path.of(p12Path, cerFileName).toString();
    }

    private String getManualSignCerFileName(String teamId) {
        return "manual_release_" + teamId;
    }

    public static String getLocalManualSignCerFileName(String teamId, String fileType) {
        LocalDateTime now = LocalDateTime.now();
        String timestamp = now.format(DateTimeFormatter.ofPattern("yyyyMMddHHmmss"));
        return "manual_release_" + teamId + "_" + timestamp + fileType;
    }

    private void deleteRemoteSignData(String teamId, Project project) {
        Optional<HarmonyCertListResp> harmonyCertListResp = SERVICE.getCertificateList(teamId, project);
        if (harmonyCertListResp.isEmpty()) {
            return;
        }
        String targetCertName = this.getManualSignCerFileName(teamId);
        Optional<HarmonyCertInfo> existingCert = harmonyCertListResp.get().getCertList().stream().filter(certInfo -> certInfo.getCertName().equals(targetCertName)).findFirst();
        if (existingCert.isPresent()) {
            SERVICE.deleteCertificate(teamId, existingCert.get().getId(), project);
        }
    }

    public Map<String, String> getGenerateKeyCommand(@NotNull CreateCerReq request) throws CertificateException {
        if (request == null) {
            CreateCertificateManager.$$$reportNull$$$0(4);
        }
        HashMap<String, String> command = new HashMap<String, String>();
        String aliasValue = request.getKeyAlias();
        String keyStoreFile = request.getP12FullPath();
        String keyPassValue = CryptUtil.getEncryptPassword((String)keyStoreFile, (char[])request.getPassword().toCharArray());
        String keyStorePassword = CryptUtil.getEncryptPassword((String)keyStoreFile, (char[])request.getPassword().toCharArray());
        String dName = this.getDName(request);
        if ("CN=,OU=,O=,L=,ST=,C=".equals(dName)) {
            dName = String.format(Locale.ENGLISH, "CN=%s,OU=,O=,L=,ST=,C=", aliasValue);
        }
        command.put("-alias", aliasValue);
        command.put("-keyalg", "EC");
        command.put("-sigalg", "SHA256withECDSA");
        command.put("-groupname", "secp256r1");
        command.put("-keypass", keyPassValue);
        command.put("-keystore", keyStoreFile);
        command.put("-storepass", keyStorePassword);
        command.put("-validity", String.valueOf(request.getValidity()));
        command.put("-dname", dName);
        return command;
    }

    public String getDName(@NotNull CreateCerReq request) {
        if (request == null) {
            CreateCertificateManager.$$$reportNull$$$0(5);
        }
        return "CN=" + this.escape(request.getFirstName()) + ",OU=" + this.escape(request.getOrgUnit()) + ",O=" + this.escape(request.getOrganization()) + ",L=" + this.escape(request.getCity()) + ",ST=" + this.escape(request.getProvince()) + ",C=" + this.escape(request.getCountryCode());
    }

    private String escape(String original) {
        return original.replace(",", "\\,").replace("+", "\\+").replace(";", "\\;").replace(">", "\\>").replace(" ", "\\ ").replace("<", "\\<");
    }

    public Map<String, String> getCsrCommand(@NotNull CreateCerReq request) throws CertificateException {
        if (request == null) {
            CreateCertificateManager.$$$reportNull$$$0(6);
        }
        HashMap<String, String> command = new HashMap<String, String>();
        command.put("-alias", request.getKeyAlias());
        command.put("-sigalg", "SHA256withECDSA");
        command.put("-keypass", CryptUtil.getEncryptPassword((String)request.getP12FullPath(), (char[])request.getPassword().toCharArray()));
        command.put("-keystore", request.getP12FullPath());
        command.put("-storepass", CryptUtil.getEncryptPassword((String)request.getP12FullPath(), (char[])request.getPassword().toCharArray()));
        command.put("-file", request.getCsrFullPath());
        return command;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        objectArray2[0] = "request";
        objectArray2[1] = "com/huawei/deveco/projectmgmt/hos/signature/manualsign/CreateCertificateManager";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "doImport";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "prepareGenerateKey";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[2] = "createCsr";
                break;
            }
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "createCer";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[2] = "getGenerateKeyCommand";
                break;
            }
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "getDName";
                break;
            }
            case 6: {
                objectArray = objectArray2;
                objectArray2[2] = "getCsrCommand";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


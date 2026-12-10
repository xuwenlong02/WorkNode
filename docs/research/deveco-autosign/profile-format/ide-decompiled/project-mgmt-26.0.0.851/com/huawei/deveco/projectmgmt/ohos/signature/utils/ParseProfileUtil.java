/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONReader$Feature
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosCapability
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosCapability$Config
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosMaterial
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosSigningConfig
 *  com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.text.StringUtil
 *  org.bouncycastle.asn1.ASN1Encodable
 *  org.bouncycastle.asn1.ASN1Set
 *  org.bouncycastle.asn1.cms.Attribute
 *  org.bouncycastle.asn1.pkcs.PKCSObjectIdentifiers
 *  org.bouncycastle.asn1.x500.RDN
 *  org.bouncycastle.asn1.x500.X500Name
 *  org.bouncycastle.asn1.x500.style.BCStyle
 *  org.bouncycastle.asn1.x509.Time
 *  org.bouncycastle.cert.X509CertificateHolder
 *  org.bouncycastle.cert.jcajce.JcaX509CertificateConverter
 *  org.bouncycastle.cms.CMSException
 *  org.bouncycastle.cms.CMSSignedData
 *  org.bouncycastle.cms.SignerId
 *  org.bouncycastle.cms.SignerInformation
 *  org.bouncycastle.cms.SignerInformationStore
 *  org.bouncycastle.cms.jcajce.JcaSimpleSignerInfoVerifierBuilder
 *  org.bouncycastle.jce.provider.BouncyCastleProvider
 *  org.bouncycastle.operator.OperatorCreationException
 *  org.bouncycastle.util.Selector
 *  org.bouncycastle.util.Store
 */
package com.huawei.deveco.projectmgmt.ohos.signature.utils;

import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONReader;
import com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtConfigBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.common.ParseProfileFileException;
import com.huawei.deveco.projectmgmt.ohos.signature.model.ProfileInfo;
import com.huawei.deveco.projectmgmt.ohos.signature.model.VerificationResult;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AclPermissionConfig;
import com.huawei.deveco.projectmgmt.ohos.utils.FileUtils;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosCapability;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosMaterial;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosSigningConfig;
import com.huawei.deveco.projectmodel.ohos.v2.impl.HvigorProjectModelV2;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.text.StringUtil;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.IOException;
import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.GeneralSecurityException;
import java.security.KeyStore;
import java.security.Provider;
import java.security.Security;
import java.security.cert.CertPath;
import java.security.cert.CertPathBuilder;
import java.security.cert.CertPathBuilderResult;
import java.security.cert.CertPathValidator;
import java.security.cert.CertPathValidatorResult;
import java.security.cert.CertSelector;
import java.security.cert.CertStore;
import java.security.cert.Certificate;
import java.security.cert.CertificateException;
import java.security.cert.CertificateFactory;
import java.security.cert.CollectionCertStoreParameters;
import java.security.cert.PKIXBuilderParameters;
import java.security.cert.PKIXCertPathBuilderResult;
import java.security.cert.PKIXCertPathValidatorResult;
import java.security.cert.PKIXParameters;
import java.security.cert.X509CertSelector;
import java.security.cert.X509Certificate;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Collection;
import java.util.Collections;
import java.util.Date;
import java.util.Iterator;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.stream.Collectors;
import javax.security.auth.x500.X500Principal;
import org.bouncycastle.asn1.ASN1Encodable;
import org.bouncycastle.asn1.ASN1Set;
import org.bouncycastle.asn1.cms.Attribute;
import org.bouncycastle.asn1.pkcs.PKCSObjectIdentifiers;
import org.bouncycastle.asn1.x500.RDN;
import org.bouncycastle.asn1.x500.X500Name;
import org.bouncycastle.asn1.x500.style.BCStyle;
import org.bouncycastle.asn1.x509.Time;
import org.bouncycastle.cert.X509CertificateHolder;
import org.bouncycastle.cert.jcajce.JcaX509CertificateConverter;
import org.bouncycastle.cms.CMSException;
import org.bouncycastle.cms.CMSSignedData;
import org.bouncycastle.cms.SignerId;
import org.bouncycastle.cms.SignerInformation;
import org.bouncycastle.cms.SignerInformationStore;
import org.bouncycastle.cms.jcajce.JcaSimpleSignerInfoVerifierBuilder;
import org.bouncycastle.jce.provider.BouncyCastleProvider;
import org.bouncycastle.operator.OperatorCreationException;
import org.bouncycastle.util.Selector;
import org.bouncycastle.util.Store;

public class ParseProfileUtil {
    private static final Logger LOGGER = Logger.getInstance(ParseProfileUtil.class);
    private static final String KEY_P7B_PATH = "p7bPath";
    private static final String KEY_IS_AUTO_SIGN = "isAutoSign";
    private static final String KEY_CONFIG_BUNDLE_NAME = "bundleName";
    private static final String KEY_CONFIG_NAME = "configName";
    private static final String KEY_DEVELOPMENT_CERTIFICATE = "development-certificate";
    private static final String CERTIFICATE_HEADER = "-----BEGIN CERTIFICATE-----\n";
    private static final String CERTIFICATE_TAIL = "-----END CERTIFICATE-----\n";
    private static final String COMMON_NAME_SEPARATOR = "\\";
    private static final String KEY_VALIDITY = "validity";
    private static final String KEY_NOT_BEFORE = "not-before";
    private static final String KEY_NOT_AFTER = "not-after";
    private static final String KEY_BUNDLE_INFO = "bundle-info";
    private static final String KEY_DEVELOP_ID = "developer-id";
    private static final String KEY_BUNDLE_NAME = "bundle-name";
    private static final String KEY_DEBUG_INFO = "debug-info";
    private static final String KEY_DEVICE_IDS = "device-ids";
    private static final String KEY_ACLS = "acls";
    private static final String KEY_ALLOWED_ACLS = "allowed-acls";
    private static final String ACL_PREFIX = "ohos.permission.";
    private static final String KEY_APP_SERVICES_CAPABILITIES = "app-services-capabilities";
    private static final String TYPE_X_509 = "X.509";
    private static final String PROVIDER_NAME_BC = "BC";
    private static final String CAPABILITY_CONFIG_PREFIX = "capability.";
    private static final String NOT_EXIST_CAPABILITY_PREFIX = "!";
    private static final String MAX_PROFILE_FILE_SIZE = "500 MB";

    public static ProfileInfo parseProfileInfo(HvigorProjectModelV2<?> hvigorProjectModel, JSONObject props) throws ParseProfileFileException {
        LOGGER.info("Start parsing profile info");
        Optional<String> p7bPath = ParseProfileUtil.getP7bPath(props, hvigorProjectModel);
        if (p7bPath.isEmpty()) {
            LOGGER.warn("p7b file path is empty");
            throw new ParseProfileFileException(ProjectMgmtBundle.message("parse.profile.error.file.not.exist", ""));
        }
        ParseProfileUtil.checkProfileValid(p7bPath.get());
        byte[] p7b = null;
        try {
            p7b = Files.readAllBytes(Path.of(p7bPath.get(), new String[0]));
        }
        catch (IOException e) {
            LOGGER.warn("parse profile file failed: " + e.getMessage());
            throw new ParseProfileFileException(ProjectMgmtBundle.message("parse.profile.error.file.unreadable", p7bPath.get()));
        }
        VerificationResult verificationResult = ParseProfileUtil.verify(p7b);
        if (!verificationResult.isVerifiedPassed()) {
            LOGGER.warn(verificationResult.getMessage());
            throw new ParseProfileFileException(ProjectMgmtBundle.message("parse.profile.error.file.unreadable", p7bPath.get()));
        }
        ProfileInfo profileInfo = new ProfileInfo();
        ParseProfileUtil.setProfileDateInfo(verificationResult, profileInfo);
        String bundleName = props.getString(KEY_CONFIG_BUNDLE_NAME);
        ParseProfileUtil.setProfileBundleNameInfo(verificationResult, profileInfo, bundleName);
        ParseProfileUtil.setProfileDeviceIdsInfo(verificationResult, profileInfo);
        ParseProfileUtil.setCommonName(verificationResult, profileInfo);
        ParseProfileUtil.setProfileAclInfos(verificationResult, profileInfo, hvigorProjectModel);
        ParseProfileUtil.setProfileCapabilityInfo(verificationResult, profileInfo, hvigorProjectModel);
        return profileInfo;
    }

    public static ProfileInfo parseProfileInfo(HvigorProjectModelV2<?> hvigorProjectModel, String p7bPath) throws ParseProfileFileException {
        LOGGER.info("Start parse profile info");
        if (StringUtil.isEmpty((String)p7bPath)) {
            LOGGER.warn("P7b file path is empty");
            throw new ParseProfileFileException(ProjectMgmtBundle.message("parse.profile.error.file.not.exist", ""));
        }
        ParseProfileUtil.checkProfileValid(p7bPath);
        byte[] p7b = null;
        try {
            p7b = Files.readAllBytes(Path.of(p7bPath, new String[0]));
        }
        catch (IOException e) {
            LOGGER.warn("Parse profile file failed: " + e.getMessage());
            throw new ParseProfileFileException(ProjectMgmtBundle.message("parse.profile.error.file.unreadable", p7bPath));
        }
        VerificationResult verificationResult = ParseProfileUtil.verify(p7b);
        if (!verificationResult.isVerifiedPassed()) {
            LOGGER.warn(verificationResult.getMessage());
            throw new ParseProfileFileException(ProjectMgmtBundle.message("parse.profile.error.file.unreadable", p7bPath));
        }
        ProfileInfo profileInfo = new ProfileInfo();
        ParseProfileUtil.setProfileDateInfo(verificationResult, profileInfo);
        ParseProfileUtil.setProfileBundleNameInfo(verificationResult, profileInfo, hvigorProjectModel.getBundleName());
        ParseProfileUtil.setProfileDeviceIdsInfo(verificationResult, profileInfo);
        ParseProfileUtil.setCommonName(verificationResult, profileInfo);
        ParseProfileUtil.setProfileAclInfos(verificationResult, profileInfo, hvigorProjectModel);
        ParseProfileUtil.setProfileCapabilityInfo(verificationResult, profileInfo, hvigorProjectModel);
        return profileInfo;
    }

    private static void checkProfileValid(String p7bPath) throws ParseProfileFileException {
        File file = new File(p7bPath);
        if (!file.exists() || !file.isFile()) {
            LOGGER.warn("p7b file path does not exist");
            throw new ParseProfileFileException(ProjectMgmtBundle.message("parse.profile.error.file.not.exist", p7bPath));
        }
        try {
            long fileSize = Files.size(Path.of(p7bPath, new String[0]));
            if (!FileUtils.sizeLessThan(fileSize, 500L, FileUtils.FileSizeUnit.MB)) {
                LOGGER.warn("p7b file size exceeds the 500MB limit");
                throw new ParseProfileFileException(ProjectMgmtBundle.message("parse.profile.error.file.size.invalid", p7bPath, MAX_PROFILE_FILE_SIZE));
            }
        }
        catch (IOException e) {
            LOGGER.warn("failed to get p7b file size: " + e.getMessage());
            throw new ParseProfileFileException(ProjectMgmtBundle.message("parse.profile.error.file.unreadable", p7bPath));
        }
    }

    private static void setProfileDateInfo(VerificationResult verificationResult, ProfileInfo profileInfo) {
        JSONObject validity = verificationResult.getContent().getJSONObject(KEY_VALIDITY);
        if (validity == null) {
            LOGGER.warn("failed to find validity in profile");
            return;
        }
        DateTimeFormatter formatter = DateTimeFormatter.ofPattern("yyyy/MM/dd HH:mm:ss");
        Long startTime = validity.getLong(KEY_NOT_BEFORE);
        if (startTime == null) {
            LOGGER.warn("failed to find start time in profile");
            return;
        }
        String startDate = Instant.ofEpochSecond(startTime).atZone(ZoneId.systemDefault()).toLocalDateTime().format(formatter);
        Long endTime = validity.getLong(KEY_NOT_AFTER);
        if (endTime == null) {
            LOGGER.warn("failed to find end time or end time in profile");
            return;
        }
        LocalDateTime endDate = Instant.ofEpochSecond(endTime).atZone(ZoneId.systemDefault()).toLocalDateTime();
        String formattedEndDate = endDate.format(formatter);
        profileInfo.setDateInfo(startDate, formattedEndDate, endDate.isBefore(LocalDateTime.now()));
    }

    private static void setProfileBundleNameInfo(VerificationResult verificationResult, ProfileInfo profileInfo, String localBundleName) {
        JSONObject bundleInfo = verificationResult.getContent().getJSONObject(KEY_BUNDLE_INFO);
        if (bundleInfo == null) {
            LOGGER.warn("failed to find bundle info in profile");
            profileInfo.setBundleNameInfo("", "", false);
            return;
        }
        String bundleName = bundleInfo.getString(KEY_BUNDLE_NAME);
        if (bundleName == null) {
            LOGGER.warn("failed to find bundle name in profile");
            profileInfo.setBundleNameInfo("", "", false);
            return;
        }
        String developId = bundleInfo.getString(KEY_DEVELOP_ID);
        if (developId == null) {
            LOGGER.warn("failed to find develop id in profile");
        }
        profileInfo.setBundleNameInfo(bundleName, developId, bundleName.equals(localBundleName));
    }

    private static void setProfileDeviceIdsInfo(VerificationResult verificationResult, ProfileInfo profileInfo) {
        JSONObject debugInfo = verificationResult.getContent().getJSONObject(KEY_DEBUG_INFO);
        if (debugInfo == null) {
            LOGGER.warn("failed to find debug info in profile");
            profileInfo.setDeviceIds(Collections.emptyList());
            return;
        }
        List deviceIds = debugInfo.getList(KEY_DEVICE_IDS, String.class, new JSONReader.Feature[0]);
        if (deviceIds == null) {
            LOGGER.warn("failed to find device ids in profile");
            profileInfo.setDeviceIds(Collections.emptyList());
            return;
        }
        profileInfo.setDeviceIds(deviceIds);
    }

    private static void setCommonName(VerificationResult verificationResult, ProfileInfo profileInfo) {
        JSONObject bundleInfoObject = verificationResult.getContent().getJSONObject(KEY_BUNDLE_INFO);
        if (bundleInfoObject == null) {
            LOGGER.warn("failed to find bundle info in profile when parse common name");
            profileInfo.setCommonName("");
            return;
        }
        Optional<X509Certificate> developmentCertificate = ParseProfileUtil.getDevelopmentCertificate(bundleInfoObject);
        if (developmentCertificate.isEmpty()) {
            profileInfo.setCommonName("");
            return;
        }
        X509Certificate certInProfile = developmentCertificate.get();
        Optional<String> certificateCNOptional = ParseProfileUtil.getCertificateCN(certInProfile);
        if (certificateCNOptional.isEmpty()) {
            profileInfo.setCommonName("");
            return;
        }
        profileInfo.setCommonName(certificateCNOptional.get().replace(COMMON_NAME_SEPARATOR, ""));
    }

    private static void setProfileAclInfos(VerificationResult verificationResult, ProfileInfo profileInfo, HvigorProjectModelV2<?> projectModel) {
        List<String> localAcls = ParseProfileUtil.getLocalAcls(projectModel);
        ArrayList<String> p7bAcls = new ArrayList<String>();
        JSONObject aclsObject = verificationResult.getContent().getJSONObject(KEY_ACLS);
        if (aclsObject == null) {
            LOGGER.warn("failed to find acls in profile");
            profileInfo.setAclsInfo(localAcls, p7bAcls);
            return;
        }
        JSONArray aclsArray = aclsObject.getJSONArray(KEY_ALLOWED_ACLS);
        if (aclsArray == null) {
            LOGGER.warn("failed to find allowed-acls in profile");
            profileInfo.setAclsInfo(localAcls, p7bAcls);
            return;
        }
        aclsArray.iterator().forEachRemaining(element -> {
            if (element instanceof String) {
                String acl = (String)element;
                String aclWithoutPrefix = acl.replaceFirst(ACL_PREFIX, "");
                p7bAcls.add(aclWithoutPrefix);
            }
        });
        profileInfo.setAclsInfo(localAcls, p7bAcls);
    }

    private static void setProfileCapabilityInfo(VerificationResult verificationResult, ProfileInfo profileInfo, HvigorProjectModelV2<?> projectModel) {
        List<ProfileInfo.Capability> localKits = ParseProfileUtil.getLocalCapabilities(projectModel);
        List<ProfileInfo.Capability> p7bKits = ParseProfileUtil.getP7bCapabilities(verificationResult, localKits);
        profileInfo.setKitsInfo(localKits, p7bKits);
    }

    private static List<ProfileInfo.Capability> getLocalCapabilities(HvigorProjectModelV2<?> projectModel) {
        ArrayList<ProfileInfo.Capability> localKits = new ArrayList<ProfileInfo.Capability>();
        String localBundleName = projectModel.getBundleName();
        for (OhosCapability ohosCapability : projectModel.getCapabilities()) {
            if (!ohosCapability.getBundleName().equals(localBundleName)) continue;
            ParseProfileUtil.parseCapabilityConfig(ohosCapability, localKits);
        }
        return localKits;
    }

    private static void parseCapabilityConfig(OhosCapability ohosCapability, List<ProfileInfo.Capability> localKits) {
        for (OhosCapability.Config config : ohosCapability.getConfig()) {
            String capability = config.getCapability();
            if (capability == null) continue;
            localKits.add(new ProfileInfo.Capability(capability, config.getName()));
        }
    }

    private static List<ProfileInfo.Capability> getP7bCapabilities(VerificationResult verificationResult, List<ProfileInfo.Capability> localKits) {
        JSONObject capabilitiesObject = verificationResult.getContent().getJSONObject(KEY_APP_SERVICES_CAPABILITIES);
        List<ProfileInfo.Capability> p7bKits = new ArrayList<ProfileInfo.Capability>();
        if (capabilitiesObject == null) {
            return p7bKits;
        }
        p7bKits = capabilitiesObject.keySet().stream().map(capability -> {
            String name = "";
            for (ProfileInfo.Capability curCapability : localKits) {
                if (!capability.equals(curCapability.getCapability())) continue;
                name = curCapability.getName();
                break;
            }
            if (name.isEmpty()) {
                String displayName = ProjectMgmtConfigBundle.getBundleConfig(CAPABILITY_CONFIG_PREFIX + capability, "!capability." + capability, new Object[0]);
                name = displayName.startsWith(NOT_EXIST_CAPABILITY_PREFIX) ? capability : displayName;
            }
            return new ProfileInfo.Capability((String)capability, name);
        }).collect(Collectors.toList());
        return p7bKits;
    }

    private static Optional<String> getP7bPath(JSONObject props, HvigorProjectModelV2<?> projectModel) {
        if (props.getBoolean(KEY_IS_AUTO_SIGN).booleanValue()) {
            String p7bPath = props.getString(KEY_P7B_PATH);
            if (p7bPath == null) {
                LOGGER.warn("failed to get p7bPath value");
                return Optional.empty();
            }
            return Optional.of(p7bPath);
        }
        String configName = props.getString(KEY_CONFIG_NAME);
        if (configName == null) {
            LOGGER.warn("failed to get configName value");
            return Optional.empty();
        }
        Optional<String> profilePath = ParseProfileUtil.getProfilePathByConfigName(configName, projectModel);
        if (profilePath.isEmpty()) {
            LOGGER.warn("failed to get profile path by config name " + configName);
            return Optional.empty();
        }
        return profilePath;
    }

    private static Optional<String> getProfilePathByConfigName(String configName, HvigorProjectModelV2<?> projectModel) {
        return Optional.ofNullable(projectModel.getSigningConfigMap()).filter(signingConfigMap -> !signingConfigMap.isEmpty()).map(signingConfigMap -> (OhosSigningConfig)signingConfigMap.get(configName)).map(OhosSigningConfig::getMaterial).map(OhosMaterial::getProfile);
    }

    private static List<String> getLocalAcls(ProjectModel projectModel) {
        Set<String> aclPermissionNames = AclPermissionConfig.getAclPermissionNames(projectModel);
        return projectModel.getModuleModelList().stream().flatMap(moduleModel -> moduleModel.getReqPermissions().stream()).filter(aclPermissionNames::contains).map(permission -> permission.replaceFirst(ACL_PREFIX, "")).toList();
    }

    private static VerificationResult verify(byte[] p7b) {
        VerificationResult result = new VerificationResult();
        Optional<CMSSignedData> cmsSignedDataOptional = ParseProfileUtil.verifyPkcs(p7b);
        if (cmsSignedDataOptional.isEmpty()) {
            result.setVerifiedPassed(false);
            result.setMessage("failed to verify pkcs");
            return result;
        }
        CMSSignedData cmsSignedData = cmsSignedDataOptional.get();
        List<X509Certificate> certificates = ParseProfileUtil.certStoreToCertList((Store<X509CertificateHolder>)cmsSignedData.getCertificates());
        if (certificates.isEmpty()) {
            LOGGER.warn("CERTIFICATE LIST is empty");
            result.setMessage("CERTIFICATE LIST is empty");
            result.setVerifiedPassed(false);
            return result;
        }
        ParseProfileUtil.sortCertificateChain(certificates);
        SignerInformationStore signerInfos = cmsSignedData.getSignerInfos();
        try {
            for (SignerInformation signer : signerInfos.getSigners()) {
                SignerId sid = signer.getSID();
                Date signTime = ParseProfileUtil.getSignTime(signer);
                X500Principal principal = new X500Principal(sid.getIssuer().getEncoded());
                boolean isCertChain = ParseProfileUtil.isCertChain(certificates, principal, sid.getSerialNumber(), certificates.get(certificates.size() - 1), signTime);
                if (isCertChain) continue;
                result.setMessage("failed to verify certificate chain");
                result.setVerifiedPassed(false);
                return result;
            }
        }
        catch (IOException exception) {
            LOGGER.warn("failed to get signer information: " + exception.getMessage());
            result.setMessage(exception.getMessage());
            result.setVerifiedPassed(false);
            return result;
        }
        Object content = cmsSignedData.getSignedContent().getContent();
        if (!(content instanceof byte[])) {
            result.setMessage("content is not instance of byte array");
            result.setVerifiedPassed(false);
            return result;
        }
        byte[] byteContent = (byte[])content;
        ParseProfileUtil.parseVerifyResultObject(result, byteContent);
        return result;
    }

    private static void parseVerifyResultObject(VerificationResult result, byte[] byteContent) {
        try {
            JSONObject jsonObject = JSONObject.parseObject((String)new String(byteContent, StandardCharsets.UTF_8));
            result.setContent(jsonObject);
            result.setMessage("OK");
            result.setVerifiedPassed(true);
        }
        catch (JSONException exception) {
            result.setMessage("failed to parse content as json");
            result.setVerifiedPassed(false);
        }
    }

    private static Optional<CMSSignedData> verifyPkcs(byte[] p7b) {
        try {
            CMSSignedData cmsSignedData = new CMSSignedData(p7b);
            boolean verifyResult = ParseProfileUtil.isVerifyCmsSignedDataSuccessfully(cmsSignedData);
            if (!verifyResult) {
                LOGGER.warn("verify pkcs failed");
            }
            return Optional.of(cmsSignedData);
        }
        catch (CMSException exception) {
            LOGGER.warn("catch exception when failed to verify pkcs: " + exception.getMessage());
            return Optional.empty();
        }
    }

    private static Date getSignTime(SignerInformation signer) {
        Date signTime = Date.from(LocalDateTime.now().atZone(ZoneId.systemDefault()).toInstant());
        Attribute attribute = signer.getSignedAttributes().get(PKCSObjectIdentifiers.pkcs_9_at_signingTime);
        if (attribute == null) {
            LOGGER.warn("sign information does not include signTime");
            return signTime;
        }
        ASN1Set attrValues = attribute.getAttrValues();
        if (attrValues.size() == 0) {
            LOGGER.warn("get sign time false, use local datetime verify profile cert chain");
            return signTime;
        }
        ASN1Encodable objectAt = attrValues.getObjectAt(0);
        signTime = Time.getInstance((Object)objectAt).getDate();
        return signTime;
    }

    private static boolean isVerifyCmsSignedDataSuccessfully(CMSSignedData cmsSignedData) throws CMSException {
        Store certs = cmsSignedData.getCertificates();
        return cmsSignedData.verifySignatures(sid -> {
            try {
                Collection collection = certs.getMatches((Selector)sid);
                if (collection == null || collection.size() != 1) {
                    throw new OperatorCreationException("No matched cert or more than one matched certs: " + String.valueOf(collection));
                }
                X509CertificateHolder cert = (X509CertificateHolder)collection.iterator().next();
                return new JcaSimpleSignerInfoVerifierBuilder().setProvider(PROVIDER_NAME_BC).build(cert);
            }
            catch (CertificateException e) {
                LOGGER.warn("Failed to verify BC signatures: " + e.getMessage());
                throw new OperatorCreationException("Failed to verify BC signatures: " + e.getMessage(), (Throwable)e);
            }
        });
    }

    private static List<X509Certificate> certStoreToCertList(Store<X509CertificateHolder> certificates) {
        JcaX509CertificateConverter converter = new JcaX509CertificateConverter();
        ArrayList<X509Certificate> certificateList = new ArrayList<X509Certificate>();
        Collection matches = certificates.getMatches(null);
        if (matches == null || !matches.iterator().hasNext()) {
            LOGGER.warn("matches is null");
            return certificateList;
        }
        Iterator iterator = matches.iterator();
        try {
            while (iterator.hasNext()) {
                X509CertificateHolder next = (X509CertificateHolder)iterator.next();
                certificateList.add(converter.getCertificate(next));
            }
        }
        catch (CertificateException exception) {
            LOGGER.warn(String.format("failed to convert store collection to list: %s", exception.getMessage()));
        }
        return certificateList;
    }

    private static void sortCertificateChain(List<X509Certificate> certificates) {
        X500Principal beforeIssuerX500Principal;
        if (certificates == null || certificates.isEmpty() || certificates.size() < 2) {
            return;
        }
        int size = certificates.size();
        X500Principal lastSubjectX500Principal = certificates.get(size - 1).getSubjectX500Principal();
        if (!lastSubjectX500Principal.equals(beforeIssuerX500Principal = certificates.get(size - 2).getIssuerX500Principal())) {
            Collections.reverse(certificates);
        }
    }

    private static boolean isCertChain(List<X509Certificate> certificates, X500Principal issuer, BigInteger serial, X509Certificate root, Date signTime) {
        try {
            KeyStore trustStore = KeyStore.getInstance(KeyStore.getDefaultType());
            trustStore.load(null, null);
            trustStore.setCertificateEntry("root", root);
            CertPath certPath = ParseProfileUtil.getCertPath(certificates, trustStore, issuer, serial, signTime);
            PKIXParameters params = new PKIXParameters(trustStore);
            params.setRevocationEnabled(false);
            params.setDate(signTime);
            CertStore certStore = CertStore.getInstance("Collection", new CollectionCertStoreParameters());
            params.addCertStore(certStore);
            CertPathValidator validator = CertPathValidator.getInstance("PKIX");
            CertPathValidatorResult validatorResult = validator.validate(certPath, params);
            if (!(validatorResult instanceof PKIXCertPathValidatorResult)) {
                LOGGER.warn("Validator result not target type");
                return false;
            }
            PKIXCertPathValidatorResult pkixValidatorResult = (PKIXCertPathValidatorResult)validatorResult;
            if (!params.getTrustAnchors().contains(pkixValidatorResult.getTrustAnchor())) {
                LOGGER.warn("Anchor is not trusted: " + Base64.getEncoder().encodeToString(pkixValidatorResult.getTrustAnchor().getTrustedCert().getEncoded()));
                return false;
            }
        }
        catch (IOException | GeneralSecurityException exception) {
            LOGGER.warn("Cert chain verify failed! " + exception.getMessage());
        }
        return true;
    }

    private static CertPath getCertPath(List<X509Certificate> certificates, KeyStore trustStore, X500Principal issuer, BigInteger serial, Date signTime) throws GeneralSecurityException {
        if (certificates.size() != 1 && (issuer != null || serial != null)) {
            X509CertSelector targetCertSelector = new X509CertSelector();
            targetCertSelector.setIssuer(issuer);
            targetCertSelector.setSerialNumber(serial);
            PKIXBuilderParameters params = new PKIXBuilderParameters(trustStore, (CertSelector)targetCertSelector);
            CertStore certStore = CertStore.getInstance("Collection", new CollectionCertStoreParameters(certificates));
            params.addCertStore(certStore);
            params.setDate(signTime);
            params.setRevocationEnabled(false);
            CertPathBuilder certPathBuilder = CertPathBuilder.getInstance("PKIX");
            CertPathBuilderResult certPathBuilderResult = certPathBuilder.build(params);
            if (certPathBuilderResult instanceof PKIXCertPathBuilderResult) {
                PKIXCertPathBuilderResult result = (PKIXCertPathBuilderResult)certPathBuilderResult;
                return result.getCertPath();
            }
            LOGGER.warn("get profile cert path failed!");
        }
        CertificateFactory factory = CertificateFactory.getInstance(TYPE_X_509);
        return factory.generateCertPath(certificates);
    }

    private static Optional<String> getCertificateCN(X509Certificate cert) {
        if (cert == null) {
            return Optional.empty();
        }
        String nameStr = cert.getSubjectX500Principal().getName();
        X500Name name = new X500Name(nameStr);
        RDN[] commonName = name.getRDNs(BCStyle.CN);
        if (commonName.length <= 0) {
            LOGGER.warn("subject without common name");
            return Optional.empty();
        }
        return Optional.of(commonName[0].getFirst().getValue().toString());
    }

    private static Optional<X509Certificate> getDevelopmentCertificate(JSONObject buildInfoObject) {
        String developmentCertificate = buildInfoObject.getString(KEY_DEVELOPMENT_CERTIFICATE);
        if (developmentCertificate == null) {
            return Optional.empty();
        }
        return Optional.of(ParseProfileUtil.decodeBase64ToX509Certificate(developmentCertificate));
    }

    private static X509Certificate decodeBase64ToX509Certificate(String encodeString) {
        byte[] certificateDatas = null;
        X509Certificate x509Certificate = null;
        try {
            CertificateFactory cf = CertificateFactory.getInstance(TYPE_X_509);
            certificateDatas = encodeString.startsWith(CERTIFICATE_HEADER) && encodeString.endsWith(CERTIFICATE_TAIL) ? encodeString.getBytes(StandardCharsets.UTF_8) : Base64.getUrlDecoder().decode(encodeString);
            Certificate obj = cf.generateCertificate(new ByteArrayInputStream(certificateDatas));
            if (!(obj instanceof X509Certificate)) {
                LOGGER.warn("generateCertificate is not x509");
                return x509Certificate;
            }
            x509Certificate = (X509Certificate)obj;
        }
        catch (CertificateException e) {
            LOGGER.warn("Decode Base64 certificate failed!", (Throwable)e);
        }
        return x509Certificate;
    }

    static {
        Provider bc = Security.getProvider(PROVIDER_NAME_BC);
        if (bc == null) {
            Security.addProvider((Provider)new BouncyCastleProvider());
        }
    }
}


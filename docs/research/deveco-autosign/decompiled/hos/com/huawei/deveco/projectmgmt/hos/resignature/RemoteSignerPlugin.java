/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonSyntaxException;
import com.huawei.deveco.projectmgmt.hos.resignature.RemoteSignerService;
import com.huawei.deveco.projectmgmt.hos.resignature.TokenDecryptor;
import com.ohos.hapsigntool.signer.ISigner;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.cert.X509CRL;
import java.security.cert.X509Certificate;
import java.security.spec.AlgorithmParameterSpec;
import java.util.Base64;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.Map;

public class RemoteSignerPlugin
implements ISigner {
    private static final Gson GSON = new Gson();
    private static final String RE_SIGN_ENCRYPTED_DATA_ENV = "DEVECO_RE_SIGN_ENCRYPTED_DATA";
    private static final String RE_SIGN_MATERIAL_DIR_ENV = "DEVECO_RE_SIGN_MATERIAL_DIR";
    private final RemoteSignerService remoteSignerService = RemoteSignerService.getInstance();
    private final Map<String, Object> params;
    private JsonObject decryptedJsonCache;

    public RemoteSignerPlugin(Map<String, Object> params) {
        this.params = params;
    }

    @Override
    public byte[] getSignature(byte[] data, String signAlg, AlgorithmParameterSpec parameterSpec) {
        if (data == null || data.length == 0) {
            throw new IllegalArgumentException("data cannot be empty");
        }
        if (signAlg == null || signAlg.isEmpty()) {
            throw new IllegalArgumentException("signAlg cannot be empty");
        }
        try {
            String appId = this.getAppIdFromParams();
            String teamId = this.getTeamIdFromParams();
            String oauth2Token = this.getOauth2TokenFromParams();
            String uid = this.getUidFromParams();
            String apiUrl = this.getApiUrlFromParams();
            String profileFilePath = this.getProfileFilePathFromParams();
            String localProvisionSha256 = this.calculateProfileSha256(profileFilePath);
            RemoteSignerService.SignRequestParams signRequestParams = new RemoteSignerService.SignRequestParams(appId, data, localProvisionSha256, teamId, oauth2Token, uid, apiUrl);
            RemoteSignerService.Pair<String, String> result2 = this.remoteSignerService.getSignature(signRequestParams);
            byte[] byArray = Base64.getUrlDecoder().decode(result2.getFirst());
            return byArray;
        }
        catch (IOException | InterruptedException e) {
            throw new IllegalStateException("Get remote signature failed: " + e.getMessage(), e);
        }
        catch (IllegalStateException e) {
            throw e;
        }
        catch (Exception e) {
            throw new IllegalStateException("Get remote signature failed: " + e.getMessage(), e);
        }
        finally {
            if (this.decryptedJsonCache != null) {
                this.decryptedJsonCache.entrySet().clear();
                this.decryptedJsonCache = null;
            }
        }
    }

    private String getValueFromExtParams(String key) {
        if (this.params == null) {
            return "";
        }
        try {
            Object extValue = this.params.get("ext");
            if (extValue == null) {
                return "";
            }
            if (extValue instanceof Map) {
                Map extMap = (Map)extValue;
                Object value = extMap.get(key);
                if (value != null) {
                    return value.toString();
                }
                return "";
            }
            if (extValue instanceof String) {
                String extString = (String)extValue;
                JsonObject jsonObject = GSON.fromJson(extString, JsonObject.class);
                if (jsonObject == null || !jsonObject.has(key)) {
                    return "";
                }
                return jsonObject.get(key).getAsString();
            }
            return "";
        }
        catch (JsonSyntaxException e) {
            return "";
        }
    }

    private String getAppIdFromParams() {
        if (this.decryptedJsonCache == null) {
            this.decryptJsonParams();
        }
        return this.decryptedJsonCache.get("appId").getAsString();
    }

    private String getTeamIdFromParams() {
        if (this.decryptedJsonCache == null) {
            this.decryptJsonParams();
        }
        return this.decryptedJsonCache.get("teamId").getAsString();
    }

    private void decryptJsonParams() {
        String materialDir = System.getenv(RE_SIGN_MATERIAL_DIR_ENV);
        if (materialDir == null || materialDir.isEmpty()) {
            throw new IllegalStateException("Material directory is not set in environment variable. Looking for: DEVECO_RE_SIGN_MATERIAL_DIR");
        }
        String encryptedData = this.getEncryptedData();
        if (encryptedData == null || encryptedData.isEmpty()) {
            throw new IllegalStateException("Encrypted data is empty. Looking for: DEVECO_RE_SIGN_ENCRYPTED_DATA");
        }
        TokenDecryptor decryptor = new TokenDecryptor();
        String decryptedJson = decryptor.decryptToken(encryptedData, materialDir);
        Gson gson = new Gson();
        try {
            this.decryptedJsonCache = gson.fromJson(decryptedJson, JsonObject.class);
        }
        catch (JsonSyntaxException e) {
            throw new IllegalStateException("Decrypt json params failed: " + e.getMessage(), e);
        }
    }

    private String getEncryptedData() {
        return System.getenv(RE_SIGN_ENCRYPTED_DATA_ENV);
    }

    private String getOauth2TokenFromParams() {
        if (this.decryptedJsonCache == null) {
            this.decryptJsonParams();
        }
        return this.decryptedJsonCache.get("oauth2Token").getAsString();
    }

    private String getUidFromParams() {
        if (this.decryptedJsonCache == null) {
            this.decryptJsonParams();
        }
        return this.decryptedJsonCache.get("uid").getAsString();
    }

    private String getApiUrlFromParams() {
        if (this.decryptedJsonCache == null) {
            this.decryptJsonParams();
        }
        return this.decryptedJsonCache.get("apiUrl").getAsString();
    }

    private String getProfileFilePathFromParams() {
        if (this.params == null) {
            return "";
        }
        try {
            Object profileFileValue = this.params.get("profileFile");
            return profileFileValue != null ? profileFileValue.toString() : "";
        }
        catch (NullPointerException e) {
            return "";
        }
    }

    private String calculateProfileSha256(String profileFilePath) {
        if (!this.isPathSafe(profileFilePath)) {
            return "";
        }
        File profileFile = new File(profileFilePath);
        if (!profileFile.exists()) {
            return "";
        }
        String fileDigest = this.calculateFileSha256(profileFile);
        return this.removeHead(fileDigest).toLowerCase(Locale.ENGLISH);
    }

    private boolean isPathSafe(String path) {
        if (path == null || path.isEmpty()) {
            return false;
        }
        if (!path.contains("..")) {
            return true;
        }
        Path normalized = Paths.get(path, new String[0]).normalize();
        return !normalized.toString().contains("..");
    }

    private String calculateFileSha256(File file) {
        String string;
        FileInputStream fis = new FileInputStream(file);
        try {
            int bytesRead;
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] buffer = new byte[8192];
            while ((bytesRead = fis.read(buffer)) != -1) {
                digest.update(buffer, 0, bytesRead);
            }
            byte[] hashBytes = digest.digest();
            StringBuilder sb = new StringBuilder();
            for (byte b : hashBytes) {
                sb.append(String.format(Locale.ENGLISH, "%02x", b));
            }
            string = sb.toString();
        }
        catch (Throwable throwable) {
            try {
                try {
                    fis.close();
                }
                catch (Throwable throwable2) {
                    throwable.addSuppressed(throwable2);
                }
                throw throwable;
            }
            catch (IOException | NoSuchAlgorithmException e) {
                return "";
            }
        }
        fis.close();
        return string;
    }

    private String removeHead(String sha256Digest) {
        String head = "security:";
        int index = sha256Digest.indexOf(head);
        return index >= 0 ? sha256Digest.substring(head.length()) : sha256Digest;
    }

    @Override
    public List<X509CRL> getCrls() {
        return Collections.emptyList();
    }

    @Override
    public List<X509Certificate> getCertificates() {
        return Collections.emptyList();
    }
}


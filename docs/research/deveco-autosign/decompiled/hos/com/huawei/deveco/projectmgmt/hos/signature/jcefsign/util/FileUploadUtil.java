/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.fileChooser.FileChooserDescriptor
 *  com.intellij.openapi.util.Pair
 *  com.intellij.openapi.util.io.FileUtilRt
 *  org.apache.http.HttpEntity
 *  org.apache.http.client.methods.CloseableHttpResponse
 *  org.apache.http.entity.ContentType
 *  org.apache.http.entity.FileEntity
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.util;

import com.huawei.deveco.projectmgmt.hos.signature.sign.service.RequestAdapter;
import com.huawei.deveco.projectmgmt.hos.utils.UploadProductService;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.fileChooser.FileChooserDescriptor;
import com.intellij.openapi.util.Pair;
import com.intellij.openapi.util.io.FileUtilRt;
import java.io.File;
import java.io.IOException;
import java.math.BigDecimal;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import org.apache.http.HttpEntity;
import org.apache.http.client.methods.CloseableHttpResponse;
import org.apache.http.entity.ContentType;
import org.apache.http.entity.FileEntity;

public class FileUploadUtil {
    private static final Logger LOGGER = Logger.getInstance(FileUploadUtil.class);
    public static final int MAX_CHUNK_SIZE = 0x1400000;
    public static final Set<String> SUPPORTED_ATTACHMENT_FILE_TYPES = Set.of("zip", "jpg", "jpeg", "png", "tif", "gif", "bmp", "pdf", "xls", "xlsx", "doc", "docx", "csv", "ppt", "pptx", "txt", "xml", "json", "mp4", "3gp", "avi", "wmv", "rmvb");

    public static String uploadCapabilityAttachmentAndGetObjectId(String filePath, String uid, String teamId, String appId) {
        File file = new File(filePath);
        if (!file.exists()) {
            LOGGER.warn("uploadCapabilityAttachmentAndGetObjectId: file not exists");
            return "";
        }
        try {
            if (file.length() <= 0x1400000L) {
                return FileUploadUtil.uploadSmallFile(file, uid, teamId);
            }
            return FileUploadUtil.uploadLargeFile(file, teamId, appId);
        }
        catch (IllegalArgumentException e) {
            LOGGER.warn("uploadCapabilityAttachmentAndGetObjectId arg warn: " + e.getMessage());
            return "";
        }
    }

    private static String uploadSmallFile(File file, String uid, String teamId) {
        Pair<String, UploadProductService.InitFullUploadResponse> fullUploadResult = UploadProductService.initFullUpload(file.getName(), file.getPath(), uid, teamId);
        if (fullUploadResult.first != null) {
            LOGGER.warn("uploadCapabilityAttachmentAndGetObjectId: init full upload failed: " + (String)fullUploadResult.first);
            return "";
        }
        UploadProductService.FullUploadUrlInfo urlInfo = ((UploadProductService.InitFullUploadResponse)fullUploadResult.second).getUrlInfo();
        if (urlInfo == null || urlInfo.getUrl() == null) {
            LOGGER.warn("uploadCapabilityAttachmentAndGetObjectId: get upload url failed");
            return "";
        }
        boolean uploadSuccess = FileUploadUtil.uploadToObs(urlInfo.getUrl(), urlInfo.getHeaders(), file.getPath());
        if (!uploadSuccess) {
            LOGGER.warn("uploadCapabilityAttachmentAndGetObjectId: upload to obs failed");
            return "";
        }
        return urlInfo.getObjectId();
    }

    public static String uploadLargeFile(File file, String teamId, String appId) {
        Pair<String, UploadProductService.InitUploadResponse> initResult = UploadProductService.initUpload(file.getName(), teamId);
        if (initResult.first != null) {
            LOGGER.warn("uploadCapabilityAttachmentAndGetObjectId: init upload failed: " + (String)initResult.first);
            return "";
        }
        UploadProductService.InitUploadResponse uploadParams = (UploadProductService.InitUploadResponse)initResult.second;
        int chunkSize = Math.min(uploadParams.getNspPartMaxSize(), 0x1400000);
        return FileUploadUtil.executeMultipartUpload(uploadParams, file, teamId, chunkSize, appId);
    }

    private static String executeMultipartUpload(UploadProductService.InitUploadResponse uploadParams, File file, String teamId, int chunkSize, String appId) {
        Pair<String, UploadProductService.InitMultipartUploadResponse> multipartResult = UploadProductService.initMultipartUpload(uploadParams, file.getPath(), teamId, chunkSize);
        if (multipartResult.first != null) {
            LOGGER.warn("uploadCapabilityAttachmentAndGetObjectId: init multipart upload failed: " + (String)multipartResult.first);
            return "";
        }
        Map<String, UploadProductService.ComposeAppPartInfo> composeInfoMap = FileUploadUtil.uploadPartsAndBuildComposeMap(((UploadProductService.InitMultipartUploadResponse)multipartResult.second).getUploadInfoMap(), file, chunkSize);
        if (composeInfoMap.isEmpty()) {
            return "";
        }
        return FileUploadUtil.composeParts(composeInfoMap, teamId, uploadParams, appId);
    }

    private static Map<String, UploadProductService.ComposeAppPartInfo> uploadPartsAndBuildComposeMap(Map<String, UploadProductService.UploadPartInfo> uploadInfoMap, File file, int chunkSize) {
        HashMap<String, UploadProductService.ComposeAppPartInfo> composeInfoMap = new HashMap<String, UploadProductService.ComposeAppPartInfo>();
        for (Map.Entry<String, UploadProductService.UploadPartInfo> entry : uploadInfoMap.entrySet()) {
            int partNumber;
            String partKey = entry.getKey();
            UploadProductService.UploadPartInfo partInfo = entry.getValue();
            if (partInfo == null) {
                LOGGER.warn("uploadCapabilityAttachmentAndGetObjectId: partInfo is null for key: " + partKey);
                return new HashMap<String, UploadProductService.ComposeAppPartInfo>();
            }
            try {
                partNumber = Integer.parseInt(partKey);
            }
            catch (NumberFormatException exception) {
                LOGGER.info("PartNumber format error.");
                return new HashMap<String, UploadProductService.ComposeAppPartInfo>();
            }
            Pair<String, String> uploadPartResult = UploadProductService.uploadAppPart(partInfo, file.getPath(), chunkSize, partNumber, Map.of());
            if (uploadPartResult.first != null) {
                LOGGER.warn("uploadCapabilityAttachmentAndGetObjectId: upload part " + partKey + " failed: " + (String)uploadPartResult.first);
                return new HashMap<String, UploadProductService.ComposeAppPartInfo>();
            }
            composeInfoMap.put(partKey, new UploadProductService.ComposeAppPartInfo(partInfo.getPartObjectId(), (String)uploadPartResult.second));
        }
        return composeInfoMap;
    }

    private static String composeParts(Map<String, UploadProductService.ComposeAppPartInfo> composeInfoMap, String teamId, UploadProductService.InitUploadResponse uploadParams, String appId) {
        Pair<String, Boolean> composeResult = UploadProductService.composeAppParts(composeInfoMap, appId, teamId, uploadParams.getObjectId(), uploadParams.getNspUploadId());
        if (composeResult.first != null) {
            LOGGER.warn("uploadCapabilityAttachmentAndGetObjectId: compose parts failed: " + (String)composeResult.first);
            return "";
        }
        return uploadParams.getObjectId();
    }

    private static boolean uploadToObs(String uploadUrl, Map<String, String> headers, String filePath) {
        File file = new File(filePath);
        if (!file.exists()) {
            LOGGER.warn("uploadToObs: file not exists");
            return false;
        }
        return FileUploadUtil.doUploadWithRetry(uploadUrl, headers, file);
    }

    private static boolean doUploadWithRetry(String uploadUrl, Map<String, String> headers, File file) {
        int maxAttempts = 3;
        long backoffDelay = 30000L;
        BigDecimal multiplier = new BigDecimal("1.5");
        for (int attempt = 1; attempt <= maxAttempts; ++attempt) {
            boolean success = FileUploadUtil.executeUpload(uploadUrl, headers, file);
            if (success) {
                return true;
            }
            if (attempt >= maxAttempts) continue;
            FileUploadUtil.sleepWithBackoff(backoffDelay);
            backoffDelay = new BigDecimal(backoffDelay).multiply(multiplier).longValue();
        }
        return false;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private static boolean executeUpload(String uploadUrl, Map<String, String> headers, File file) {
        CloseableHttpResponse response;
        block5: {
            block4: {
                boolean bl;
                response = null;
                try {
                    FileEntity fileEntity = new FileEntity(file, ContentType.DEFAULT_BINARY);
                    response = RequestAdapter.getInstance().doPutEntity(uploadUrl, (HttpEntity)fileEntity, headers);
                    if (response != null) break block4;
                    LOGGER.warn("uploadToObs: upload failed, response is null");
                    bl = false;
                }
                catch (Throwable throwable) {
                    FileUploadUtil.closeQuietly(response);
                    throw throwable;
                }
                FileUploadUtil.closeQuietly(response);
                return bl;
            }
            int httpResponseCode = response.getStatusLine().getStatusCode();
            if (httpResponseCode == 200) break block5;
            LOGGER.warn("uploadToObs: upload failed, response code: " + httpResponseCode);
            boolean bl = false;
            FileUploadUtil.closeQuietly(response);
            return bl;
        }
        LOGGER.info("uploadToObs: upload success");
        boolean bl = true;
        FileUploadUtil.closeQuietly(response);
        return bl;
    }

    private static void sleepWithBackoff(long backoffDelay) {
        LOGGER.info(String.format(Locale.US, "uploadToObs: retrying... after %d ms", backoffDelay));
        try {
            Thread.sleep(backoffDelay);
        }
        catch (InterruptedException ie) {
            LOGGER.error("Thread interrupted during sleep/wait", (Throwable)ie);
        }
    }

    public static void closeQuietly(CloseableHttpResponse response) {
        try {
            if (response != null) {
                response.close();
            }
        }
        catch (IOException e) {
            LOGGER.warn("close resources warn: " + e.getMessage());
        }
    }

    public static FileChooserDescriptor createAttachmentFileChooser() {
        return new FileChooserDescriptor(true, false, true, true, false, false).withFileFilter(file -> FileUploadUtil.isSupportedAttachmentType(file.getName()));
    }

    public static boolean isSupportedAttachmentType(String fileName) {
        String extension = FileUtilRt.getExtension((String)fileName);
        return !extension.isEmpty() && SUPPORTED_ATTACHMENT_FILE_TYPES.contains(extension.toLowerCase(Locale.ROOT));
    }
}


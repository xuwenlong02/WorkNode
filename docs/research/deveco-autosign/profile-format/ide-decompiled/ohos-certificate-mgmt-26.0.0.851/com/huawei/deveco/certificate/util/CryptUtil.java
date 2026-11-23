/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.security.encrypt.CryptoKit
 *  com.huawei.deveco.common.security.encrypt.CryptoKitFactory
 *  com.huawei.deveco.common.security.encrypt.KeyManager
 *  com.huawei.deveco.common.security.exception.CryptoException
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.text.StringUtil
 *  org.apache.commons.io.FileUtils
 */
package com.huawei.deveco.certificate.util;

import com.huawei.deveco.certificate.util.StringNormalizer;
import com.huawei.deveco.common.security.encrypt.CryptoKit;
import com.huawei.deveco.common.security.encrypt.CryptoKitFactory;
import com.huawei.deveco.common.security.encrypt.KeyManager;
import com.huawei.deveco.common.security.exception.CryptoException;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.text.StringUtil;
import java.io.File;
import java.io.IOException;
import org.apache.commons.io.FileUtils;

public class CryptUtil {
    private static final Logger LOGGER = Logger.getInstance(CryptUtil.class);
    private static final KeyManager KEY_MANAGER = new KeyManager();
    private static final CryptoKit CRYPTO_KIT = CryptoKitFactory.getInstance((String)"AES-GCM-128");

    public static String getEncryptPassword(String storeFile, char[] passwords) {
        byte[] encrpyKey;
        if (StringUtil.isEmpty((String)storeFile)) {
            return "";
        }
        if (passwords == null || passwords.length == 0) {
            return "";
        }
        String materialDir = new File(StringNormalizer.normalize(storeFile)).getParent();
        try {
            encrpyKey = KEY_MANAGER.readOrCreateKey(materialDir);
        }
        catch (IllegalStateException e1) {
            LOGGER.warn("getEncryptPassword exception:" + e1.getMessage());
            try {
                FileUtils.deleteDirectory((File)new File(materialDir + File.separator + "material"));
            }
            catch (IOException e2) {
                LOGGER.warn("delete materialDir failed," + e2.getMessage());
            }
            encrpyKey = KEY_MANAGER.readOrCreateKey(materialDir);
        }
        return CRYPTO_KIT.encrypt2Hex(encrpyKey, new String(passwords));
    }

    public static String getDecryptStorePassword(String storePassword, String storeFile) {
        if (StringUtil.isEmpty((String)storeFile)) {
            return "";
        }
        String materialDir = new File(storeFile).getParent();
        String decrptStorePassword = null;
        try {
            byte[] encrpyKey = KEY_MANAGER.readOrCreateKey(materialDir);
            decrptStorePassword = CRYPTO_KIT.decryptHex2Str(encrpyKey, storePassword);
            if (decrptStorePassword == null) {
                decrptStorePassword = "";
            }
        }
        catch (CryptoException e) {
            LOGGER.warn((Throwable)e);
        }
        return decrptStorePassword;
    }
}


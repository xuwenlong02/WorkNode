/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.security.encrypt.CryptoKit
 *  com.huawei.deveco.common.security.encrypt.CryptoKitFactory
 *  com.huawei.deveco.common.security.encrypt.KeyManager
 *  com.huawei.deveco.common.security.exception.CryptoException
 *  com.intellij.ide.util.PropertiesComponent
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.utils;

import com.huawei.deveco.common.security.encrypt.CryptoKit;
import com.huawei.deveco.common.security.encrypt.CryptoKitFactory;
import com.huawei.deveco.common.security.encrypt.KeyManager;
import com.huawei.deveco.common.security.exception.CryptoException;
import com.huawei.deveco.projectmgmt.hos.signature.sign.resources.SignatureMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.intellij.ide.util.PropertiesComponent;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;

public final class LocalStoreUtil {
    private static final Logger LOGGER = Logger.getInstance(LocalStoreUtil.class);
    private static final CryptoKit CRYPTO_KIT = CryptoKitFactory.getInstance((String)SignatureMgmtBundle.message("auto.sign.crypto.algorithm", new Object[0]));
    private static final KeyManager KEY_MANAGER = new KeyManager();

    private LocalStoreUtil() {
    }

    public static void store(Project project, String key, String value) {
        try {
            byte[] encrpyKey = KEY_MANAGER.readOrCreateKey(LocalStoreUtil.getSignPath());
            String encryptValue = CRYPTO_KIT.encrypt2Hex(encrpyKey, value);
            PropertiesComponent.getInstance((Project)project).setValue(key, encryptValue);
        }
        catch (CryptoException | IllegalStateException e) {
            LOGGER.warn("LocalStoreUtil store value failed.");
        }
    }

    private static String getSignPath() {
        return CommonUtil.checkAutoFilePath();
    }

    public static String get(Project project, String key) {
        String encrpyValue = PropertiesComponent.getInstance((Project)project).getValue(key);
        byte[] encrpyKey = KEY_MANAGER.readOrCreateKey(LocalStoreUtil.getSignPath());
        String value = null;
        try {
            value = CRYPTO_KIT.decryptHex2Str(encrpyKey, encrpyValue);
        }
        catch (CryptoException e) {
            LOGGER.warn("LocalStoreUtil get value failed.");
        }
        return value;
    }
}


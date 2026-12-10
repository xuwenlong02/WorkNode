/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.huawei.deveco.common.grs.util.StringUtil
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosSigningConfig
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.text.StringUtil
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.projectmgmt.ohos.signature.utils;

import com.alibaba.fastjson2.JSON;
import com.huawei.deveco.common.grs.util.StringUtil;
import com.huawei.deveco.projectmgmt.ohos.resources.ProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.ohos.signature.model.SigningConfigItem;
import com.huawei.deveco.projectmgmt.ohos.signature.model.SigningConfigsReq;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.AutoSignPathUtil;
import com.huawei.deveco.projectmgmt.ohos.signature.utils.SignConfigFuncUtil;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosSigningConfig;
import com.intellij.openapi.diagnostic.Logger;
import java.io.File;
import java.util.Locale;
import org.apache.commons.lang3.StringUtils;

public class SigningConfigsReqConvertUtil {
    private static final Logger LOG = Logger.getInstance(SigningConfigsReqConvertUtil.class);

    public static SigningConfigsReq toSigningConfigsReq(OhosSigningConfig config, String projectModelBundleName) {
        if (config == null || config.getMaterial() == null) {
            return null;
        }
        SigningConfigItem item = new SigningConfigItem(config.getMaterial().getStoreFile(), config.getMaterial().getStorePassword(), config.getMaterial().getKeyAlias(), config.getMaterial().getProfile(), config.getMaterial().getCertpath(), config.getMaterial().getKeyPassword());
        String decryptKeyPassword = SigningConfigsReqConvertUtil.getDecryptPassword(item.getStoreFile(), item.getKeyPassword());
        item.setKeyPassword(decryptKeyPassword);
        String decryptStorePassword = SigningConfigsReqConvertUtil.getDecryptPassword(item.getStoreFile(), item.getStorePassword());
        item.setStorePassword(decryptStorePassword);
        String bundleName = StringUtils.isEmpty((CharSequence)config.getBundleName()) ? projectModelBundleName : config.getBundleName();
        SigningConfigsReq signingConfigsReq = new SigningConfigsReq(config.getName(), bundleName, JSON.toJSON((Object)item), config.getType());
        if (StringUtil.isEmpty((String)decryptKeyPassword) || StringUtil.isEmpty((String)decryptStorePassword)) {
            String errorMessage = ProjectMgmtBundle.message("sign.password.decrypt.fail.tooltip", new Object[0]);
            signingConfigsReq.setErrorMessage(errorMessage);
        }
        return signingConfigsReq;
    }

    private static String getDecryptPassword(String storeFilePath, String encryptPassword) {
        if (com.intellij.openapi.util.text.StringUtil.isEmpty((String)storeFilePath)) {
            return "";
        }
        File storeFile = new File(SignConfigFuncUtil.convertAbsolutePath(storeFilePath));
        if (!storeFile.exists()) {
            LOG.warn(String.format(Locale.ENGLISH, "storeFile not exist, password will not be decrypted, projectName: %s", AutoSignPathUtil.getProjectBaseName()));
            return "";
        }
        return SignConfigFuncUtil.getDecryptStorePassword(storeFilePath, encryptPassword);
    }
}


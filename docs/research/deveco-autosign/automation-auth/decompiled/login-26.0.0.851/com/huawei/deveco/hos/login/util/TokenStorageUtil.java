/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.security.exception.CryptoException
 *  com.intellij.credentialStore.CredentialAttributes
 *  com.intellij.ide.passwordSafe.PasswordSafe
 *  com.intellij.openapi.diagnostic.Logger
 *  org.apache.commons.lang3.StringUtils
 */
package com.huawei.deveco.hos.login.util;

import com.huawei.deveco.common.security.exception.CryptoException;
import com.intellij.credentialStore.CredentialAttributes;
import com.intellij.ide.passwordSafe.PasswordSafe;
import com.intellij.openapi.diagnostic.Logger;
import org.apache.commons.lang3.StringUtils;

public class TokenStorageUtil {
    private static final Logger LOG = Logger.getInstance(TokenStorageUtil.class);
    private static final CredentialAttributes ATTRIBUTES = new CredentialAttributes("LoginPlugin", "jwtToken");

    public static void saveToken(String jwtToken) {
        if (StringUtils.isEmpty((CharSequence)jwtToken)) {
            LOG.warn("can not save jwtToken because it is empty");
            return;
        }
        try {
            PasswordSafe.getInstance().setPassword(ATTRIBUTES, jwtToken);
        }
        catch (CryptoException | IllegalStateException exception) {
            TokenStorageUtil.clearToken();
            LOG.warn("failed to save token", exception);
        }
    }

    public static String loadToken() {
        try {
            String jwtToken = PasswordSafe.getInstance().getPassword(ATTRIBUTES);
            if (StringUtils.isEmpty((CharSequence)jwtToken)) {
                LOG.warn("load jwtToken is empty");
                TokenStorageUtil.clearToken();
                return null;
            }
            return jwtToken;
        }
        catch (CryptoException | IllegalStateException exception) {
            LOG.warn("failed to loadToken", exception);
            TokenStorageUtil.clearToken();
            return null;
        }
    }

    public static void clearToken() {
        PasswordSafe.getInstance().setPassword(ATTRIBUTES, null);
    }
}


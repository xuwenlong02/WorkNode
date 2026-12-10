/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.security.util.PasswordValidator
 *  com.huawei.deveco.common.security.util.SecurityException
 */
package com.huawei.deveco.certificate.util;

import com.huawei.deveco.certificate.common.CertificateBundle;
import com.huawei.deveco.certificate.exception.CertificateException;
import com.huawei.deveco.common.security.util.PasswordValidator;
import com.huawei.deveco.common.security.util.SecurityException;
import java.util.Arrays;

public final class PasswordUtil {
    private PasswordUtil() {
    }

    public static void checkPassword(char[] password, char[] confirmPassword) throws CertificateException {
        try {
            PasswordUtil.checkPassword(password, CertificateBundle.message("certificate.please.insert.password", new Object[0]));
        }
        catch (CertificateException e) {
            Arrays.fill(password, '\u0000');
            throw new CertificateException(e.getMessage(), e.getTitle());
        }
        try {
            PasswordUtil.checkPassword(confirmPassword, CertificateBundle.message("certificate.please.insert.confirm.password", new Object[0]));
        }
        catch (CertificateException e) {
            Arrays.fill(password, '\u0000');
            throw new CertificateException(e.getMessage(), e.getTitle());
        }
        if (!Arrays.equals(password, confirmPassword)) {
            Arrays.fill(password, '\u0000');
            throw new CertificateException(CertificateBundle.message("certificate.check.samePassword", new Object[0]), CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        Arrays.fill(password, '\u0000');
    }

    public static void checkPassword(char[] password, String str) throws CertificateException {
        if (password == null || password.length == 0) {
            throw new CertificateException(str, CertificateBundle.message("certificate.check.error", new Object[0]));
        }
        try {
            PasswordValidator.checkPasswordStrength((char[])password);
        }
        catch (SecurityException e) {
            throw new CertificateException(CertificateBundle.message("singing.config.password.rule.info", new Object[0]), CertificateBundle.message("signing.config.store.password.illegal.title", new Object[0]));
        }
    }
}


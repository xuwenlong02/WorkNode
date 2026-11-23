/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.provider;

import com.ohos.hapsigntool.entity.Options;
import com.ohos.hapsigntool.error.InvalidParamsException;
import com.ohos.hapsigntool.hap.provider.SignProvider;
import java.security.cert.X509Certificate;

public class RemoteSignProvider
extends SignProvider {
    @Override
    public void checkParams(Options options) throws InvalidParamsException {
        super.checkParams(options);
    }

    @Override
    protected boolean checkInputCertMatchWithProfile(X509Certificate inputCert, X509Certificate certInProfile) {
        return inputCert != null && inputCert.equals(certInProfile);
    }
}


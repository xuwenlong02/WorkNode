/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.impl.config;

import com.huawei.deveco.common.grs.api.config.SslTrustStrategy;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;

public class EmptySslTrustStrategy
implements SslTrustStrategy {
    @Override
    public boolean isTrusted(X509Certificate[] var1, String var2) throws CertificateException {
        return false;
    }
}


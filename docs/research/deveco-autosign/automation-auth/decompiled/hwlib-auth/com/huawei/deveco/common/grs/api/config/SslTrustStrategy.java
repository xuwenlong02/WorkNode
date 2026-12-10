/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.api.config;

import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;

public interface SslTrustStrategy {
    public boolean isTrusted(X509Certificate[] var1, String var2) throws CertificateException;
}


/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.signer;

import java.security.cert.X509CRL;
import java.security.cert.X509Certificate;
import java.security.spec.AlgorithmParameterSpec;
import java.util.Date;
import java.util.List;

public interface ISigner {
    public byte[] getSignature(byte[] var1, String var2, AlgorithmParameterSpec var3);

    public List<X509CRL> getCrls();

    public List<X509Certificate> getCertificates();

    default public Date getSignTime() {
        return new Date();
    }
}


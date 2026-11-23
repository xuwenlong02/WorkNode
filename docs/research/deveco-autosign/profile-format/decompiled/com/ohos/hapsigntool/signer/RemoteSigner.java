/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.signer;

import com.ohos.hapsigntool.signer.ISigner;
import java.security.cert.X509CRL;
import java.security.cert.X509Certificate;
import java.security.spec.AlgorithmParameterSpec;
import java.util.List;
import java.util.Map;

public class RemoteSigner
implements ISigner {
    private static final String ERROR = "Not implement yet";

    public RemoteSigner(Map<String, Object> params) {
    }

    @Override
    public byte[] getSignature(byte[] data, String signAlg, AlgorithmParameterSpec parameterSpec) {
        throw new UnsupportedOperationException(ERROR);
    }

    @Override
    public List<X509CRL> getCrls() {
        throw new UnsupportedOperationException(ERROR);
    }

    @Override
    public List<X509Certificate> getCertificates() {
        throw new UnsupportedOperationException(ERROR);
    }
}


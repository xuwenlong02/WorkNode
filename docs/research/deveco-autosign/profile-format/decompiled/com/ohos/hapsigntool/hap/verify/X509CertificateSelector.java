/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.verify;

import org.bouncycastle.cert.X509CertificateHolder;
import org.bouncycastle.cms.SignerId;
import org.bouncycastle.util.Selector;

public class X509CertificateSelector
implements Selector<X509CertificateHolder> {
    private final SignerId signerId;

    public X509CertificateSelector(SignerId signerId) {
        this.signerId = signerId;
    }

    @Override
    public boolean match(X509CertificateHolder x509CertificateHolder) {
        return this.signerId.match(x509CertificateHolder);
    }

    @Override
    public Object clone() {
        if (this.signerId == null) {
            try {
                return super.clone();
            }
            catch (CloneNotSupportedException e) {
                return new Object();
            }
        }
        return new X509CertificateSelector(this.signerId);
    }
}


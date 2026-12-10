/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.sign;

import com.ohos.hapsigntool.error.SignatureException;
import com.ohos.hapsigntool.hap.config.SignerConfig;
import com.ohos.hapsigntool.hap.sign.BcPkcs7Generator;

@FunctionalInterface
public interface Pkcs7Generator {
    public static final Pkcs7Generator BC = new BcPkcs7Generator();

    public byte[] generateSignedData(byte[] var1, SignerConfig var2) throws SignatureException;
}


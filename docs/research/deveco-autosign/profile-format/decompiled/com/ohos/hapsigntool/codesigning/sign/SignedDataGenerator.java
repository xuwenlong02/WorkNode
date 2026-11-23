/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.codesigning.sign;

import com.ohos.hapsigntool.codesigning.exception.CodeSignException;
import com.ohos.hapsigntool.codesigning.sign.BcSignedDataGenerator;
import com.ohos.hapsigntool.hap.config.SignerConfig;

@FunctionalInterface
public interface SignedDataGenerator {
    public static final SignedDataGenerator BC = new BcSignedDataGenerator();

    public byte[] generateSignedData(byte[] var1, SignerConfig var2) throws CodeSignException;
}


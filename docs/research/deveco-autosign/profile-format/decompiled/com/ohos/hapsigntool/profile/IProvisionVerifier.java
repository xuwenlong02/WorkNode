/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.profile;

import com.ohos.hapsigntool.error.VerifyException;
import com.ohos.hapsigntool.profile.model.VerificationResult;

@FunctionalInterface
public interface IProvisionVerifier {
    public VerificationResult verify(byte[] var1) throws VerifyException;
}


/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.codesigning.utils;

import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

public class DigestUtils {
    public static byte[] computeDigest(byte[] inputContentArray, String algorithm) throws NoSuchAlgorithmException {
        MessageDigest md = MessageDigest.getInstance(algorithm);
        md.update(inputContentArray);
        return md.digest();
    }
}


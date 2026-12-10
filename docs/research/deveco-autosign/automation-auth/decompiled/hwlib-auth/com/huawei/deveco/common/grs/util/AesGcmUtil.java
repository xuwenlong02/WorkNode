/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.util;

import com.huawei.deveco.common.grs.util.CryptoException;
import com.huawei.deveco.common.grs.util.DRBG;
import java.security.InvalidAlgorithmParameterException;
import java.security.InvalidKeyException;
import java.security.Key;
import java.security.NoSuchAlgorithmException;
import javax.crypto.BadPaddingException;
import javax.crypto.Cipher;
import javax.crypto.IllegalBlockSizeException;
import javax.crypto.NoSuchPaddingException;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.IvParameterSpec;
import javax.crypto.spec.SecretKeySpec;

public final class AesGcmUtil {
    private static final int GCM_IV_LENGTH = 12;
    private static final int GCM_TAG_LENGTH = 16;
    private static final int EIGHT_BIT = 8;
    private static final int CONTENT_LENGTH_TAG = 4;
    private static final int MIN_ENCRYPTED_LENGTH = 32;

    public static byte[] encrypt(byte[] key, byte[] msgBytes) throws CryptoException {
        byte[] ivKey = new byte[12];
        DRBG.getSecureRandom().nextBytes(ivKey);
        try {
            Cipher cipher = AesGcmUtil.createGcmCipher(1, AesGcmUtil.createKeySpec(key), AesGcmUtil.createGcmParameterSpec(ivKey));
            byte[] content = cipher.doFinal(msgBytes);
            byte[] data = new byte[4 + ivKey.length + content.length];
            int length = content.length;
            data[0] = (byte)(length >> 24 & 0xFF);
            data[1] = (byte)(length >> 16 & 0xFF);
            data[2] = (byte)(length >> 8 & 0xFF);
            data[3] = (byte)(length & 0xFF);
            System.arraycopy(ivKey, 0, data, 4, ivKey.length);
            System.arraycopy(content, 0, data, 4 + ivKey.length, content.length);
            return data;
        }
        catch (InvalidAlgorithmParameterException | InvalidKeyException | NoSuchAlgorithmException | BadPaddingException | IllegalBlockSizeException | NoSuchPaddingException e) {
            throw new CryptoException("Encrypt failed", e);
        }
    }

    public static byte[] decrypt(byte[] key, byte[] msgBytes) throws CryptoException {
        if (msgBytes.length < 32) {
            throw new CryptoException("Illegal data");
        }
        int bodyLength = (msgBytes[0] & 0xFF) << 24 | (msgBytes[1] & 0xFF) << 16 | (msgBytes[2] & 0xFF) << 8 | msgBytes[3] & 0xFF;
        int ivLength = msgBytes.length - 4 - bodyLength;
        if (ivLength <= 0 || bodyLength <= 0) {
            throw new CryptoException("Illegal data");
        }
        try {
            byte[] ivKey = new IvParameterSpec(msgBytes, 4, ivLength).getIV();
            Cipher cipher = AesGcmUtil.createGcmCipher(2, AesGcmUtil.createKeySpec(key), AesGcmUtil.createGcmParameterSpec(ivKey));
            return cipher.doFinal(msgBytes, 4 + ivLength, bodyLength);
        }
        catch (InvalidAlgorithmParameterException | InvalidKeyException | NoSuchAlgorithmException | BadPaddingException | IllegalBlockSizeException | NoSuchPaddingException e) {
            throw new CryptoException("Decrypt failed", e);
        }
    }

    private static Cipher createGcmCipher(int mode, SecretKeySpec secretKeySpec, GCMParameterSpec gcmParameterSpec) throws NoSuchPaddingException, NoSuchAlgorithmException, InvalidAlgorithmParameterException, InvalidKeyException {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(mode, (Key)secretKeySpec, gcmParameterSpec);
        return cipher;
    }

    private static GCMParameterSpec createGcmParameterSpec(byte[] ivKey) {
        return new GCMParameterSpec(128, ivKey);
    }

    private static SecretKeySpec createKeySpec(byte[] key) {
        return new SecretKeySpec(key, "AES");
    }
}


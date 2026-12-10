/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.util;

import com.huawei.deveco.common.grs.util.HexUtil;
import java.security.NoSuchAlgorithmException;
import java.security.spec.InvalidKeySpecException;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

public final class EncryptUtil {
    private static final int ITERATE_COUNT = 10000;
    private static final int KEY_LENGTH = 256;

    public static String pBKDFEncrypt(char[] password, byte[] salt) throws NoSuchAlgorithmException, InvalidKeySpecException {
        PBEKeySpec spec = new PBEKeySpec(password, salt, 10000, 256);
        SecretKeyFactory skf = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256");
        byte[] hash = skf.generateSecret(spec).getEncoded();
        return HexUtil.byteArray2HexString(hash);
    }
}


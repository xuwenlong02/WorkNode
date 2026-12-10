/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.common.grs.net;

import com.huawei.deveco.common.grs.util.AesGcmUtil;
import com.huawei.deveco.common.grs.util.EncryptUtil;
import com.huawei.deveco.common.grs.util.HexUtil;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.security.NoSuchAlgorithmException;
import java.security.spec.InvalidKeySpecException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

class TrustStoreMaterial {
    private static final Logger LOGGER = LoggerFactory.getLogger(TrustStoreMaterial.class);
    private static final int KEY_LENGTH = 64;
    private static final String RES = "res";
    private static final String COMPONENT_ONE = "res/jk/c71";
    private static final String COMPONENT_TWO = "res/bk/be7";
    private static final String COMPONENT_THREE = "res/tg/b09";
    private static final String SALT = "res/ac/c0f";
    private static final String DATA = "res/ec/fb8";
    private static final String WORK_KEY_DATA = "res/kh/g07";

    TrustStoreMaterial() {
    }

    public char[] loadKey() {
        try {
            char[] component = this.loadComponent();
            byte[] componentSalt = HexUtil.hexString2ByteArray(this.loadString(SALT));
            String rootKey = EncryptUtil.pBKDFEncrypt(component, componentSalt);
            String workKeyMaterial = this.loadString(WORK_KEY_DATA);
            byte[] workKey = AesGcmUtil.decrypt(HexUtil.hexString2ByteArray(rootKey), HexUtil.hexString2ByteArray(workKeyMaterial));
            String trustMaterial = this.loadString(DATA);
            byte[] decrypt = AesGcmUtil.decrypt(workKey, HexUtil.hexString2ByteArray(trustMaterial));
            String trustKey = new String(decrypt, StandardCharsets.UTF_8);
            return trustKey.toCharArray();
        }
        catch (IllegalStateException | NoSuchAlgorithmException | InvalidKeySpecException e) {
            throw new IllegalStateException("Load trust material failed", e);
        }
    }

    private char[] loadComponent() {
        String certificateComponentOne = this.loadString(COMPONENT_ONE);
        String certificateComponentTwo = this.loadString(COMPONENT_TWO);
        String certificateComponentThree = this.loadString(COMPONENT_THREE);
        return this.combinedComponents(certificateComponentOne, certificateComponentTwo, certificateComponentThree);
    }

    private String loadString(String materialPath) {
        StringBuilder sb = new StringBuilder(64);
        try (InputStream ins = this.getClass().getClassLoader().getResourceAsStream(materialPath);
             InputStreamReader reader = new InputStreamReader(ins, StandardCharsets.UTF_8);
             BufferedReader bufferedReader = new BufferedReader(reader);){
            String line;
            while ((line = bufferedReader.readLine()) != null) {
                sb.append(line);
            }
        }
        catch (IOException e) {
            LOGGER.error("load string failed");
        }
        return sb.toString();
    }

    private char[] combinedComponents(String first, String second, String third) {
        byte[] c3;
        byte[] c2;
        byte[] c1 = HexUtil.hexString2ByteArray(first);
        if (!this.checkLength(c1, c2 = HexUtil.hexString2ByteArray(second), c3 = HexUtil.hexString2ByteArray(third))) {
            throw new IllegalStateException("combined component failed");
        }
        int len = c1.length;
        byte[] combined = new byte[len];
        for (int i = 0; i < len; ++i) {
            combined[i] = (byte)(c1[i] ^ c2[i] ^ c3[i]);
        }
        return new String(combined, StandardCharsets.UTF_8).toCharArray();
    }

    private boolean checkLength(byte[] bytes1, byte[] bytes2, byte[] bytes3) {
        if (bytes1.length != bytes2.length) {
            return false;
        }
        return bytes1.length == bytes3.length;
    }
}


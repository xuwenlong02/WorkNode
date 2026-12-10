/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.utils;

import com.ohos.hapsigntool.utils.LogUtils;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileNotFoundException;
import java.io.IOException;
import java.io.InputStream;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashMap;
import java.util.Map;

public class HashUtils {
    private static final LogUtils LOGGER = new LogUtils(HashUtils.class);
    private static final int HASH_LEN = 4096;
    private static final Map<String, Integer> ALG_METHOD = new HashMap<String, Integer>();

    private HashUtils() {
    }

    public static int getHashAlgsId(String algMethod) {
        if (ALG_METHOD.containsKey(algMethod)) {
            return ALG_METHOD.get(algMethod);
        }
        return 0;
    }

    private static MessageDigest getMessageDigest(String algMethod) {
        MessageDigest md = null;
        try {
            md = MessageDigest.getInstance(algMethod);
        }
        catch (NoSuchAlgorithmException e) {
            LOGGER.error("no such algorithm", e);
        }
        return md;
    }

    private static byte[] getByteDigest(byte[] str, int count, String algMethod) {
        MessageDigest md = HashUtils.getMessageDigest(algMethod);
        md.update(str, 0, count);
        return md.digest();
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    public static byte[] getFileDigest(String filePath, String algName) {
        byte[] digest = null;
        MessageDigest md = HashUtils.getMessageDigest(algName);
        try (FileInputStream input = new FileInputStream(new File(filePath));){
            byte[] dig;
            int byteCount;
            if (md == null) {
                throw new NoSuchAlgorithmException();
            }
            byte[] fileDate = new byte[4096];
            int num = 0;
            HashMap<Integer, byte[]> hashList = new HashMap<Integer, byte[]>();
            while ((byteCount = ((InputStream)input).read(fileDate)) > 0) {
                dig = HashUtils.getByteDigest(fileDate, byteCount, algName);
                hashList.put(num, dig);
                ++num;
            }
            if (hashList.isEmpty()) {
                LOGGER.error("hashList is empty");
                dig = digest;
                return dig;
            }
            for (int i = 0; i < hashList.size(); ++i) {
                md.update((byte[])hashList.get(i));
            }
            byte[] byArray = md.digest();
            return byArray;
        }
        catch (FileNotFoundException e) {
            LOGGER.error("getFileDigest File Not Found failed.");
            return digest;
        }
        catch (IOException e) {
            LOGGER.error("getFileDigest IOException failed.", e);
            return digest;
        }
        catch (NoSuchAlgorithmException e) {
            LOGGER.error("MessageDigest is null", e);
        }
        return digest;
    }

    static {
        ALG_METHOD.put("SHA-224", 5);
        ALG_METHOD.put("SHA-256", 6);
        ALG_METHOD.put("SHA-384", 7);
        ALG_METHOD.put("SHA-512", 8);
    }

    static class HashAlgs {
        public static final int USE_NONE = 0;
        public static final int USE_MD2 = 1;
        public static final int USE_MD4 = 2;
        public static final int USE_MD5 = 3;
        public static final int USE_SHA1 = 4;
        public static final int USE_SHA224 = 5;
        public static final int USE_SHA256 = 6;
        public static final int USE_SHA384 = 7;
        public static final int USE_SHA512 = 8;
        public static final int USE_RIPEMD160 = 9;

        private HashAlgs() {
        }
    }
}


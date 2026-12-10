/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import java.io.File;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.InvalidAlgorithmParameterException;
import java.security.InvalidKeyException;
import java.security.Key;
import java.security.NoSuchAlgorithmException;
import java.security.spec.InvalidKeySpecException;
import java.util.ArrayList;
import java.util.List;
import javax.crypto.BadPaddingException;
import javax.crypto.Cipher;
import javax.crypto.IllegalBlockSizeException;
import javax.crypto.NoSuchPaddingException;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

public class TokenDecryptor {
    private static final String AES_GCM_ALGORITHM = "AES/GCM/NoPadding";
    private static final int KEY_LENGTH = 16;
    private static final int GCM_TAG_LENGTH = 16;
    private static final int ITERATE_COUNT = 10000;
    private static final String PBKDF2_ALGORITHM = "PBKDF2WithHmacSHA256";
    private static final String ROOT_FOLDER = "material";
    private static final String[] COMPONENT_DIR_NAMES = new String[]{"fd", "ac", "ce"};
    private static final int COMPONENT_COUNT = 3;
    private static final byte[] COMPONENT = new byte[]{49, -13, 9, 115, -42, -81, 91, -72, -45, -66, -79, 88, 101, -125, -64, 119};

    public String decryptToken(String encryptedToken, String materialDir) {
        byte[] key = this.readKeyFromMaterialDir(materialDir);
        byte[] encryptedBytes = this.hexToBytes(encryptedToken);
        return this.aesGcmDecrypt(encryptedBytes, key);
    }

    private byte[] readKeyFromMaterialDir(String materialDir) {
        File rootDir;
        Object rootMaterial = materialDir;
        if (!materialDir.endsWith(ROOT_FOLDER)) {
            rootMaterial = materialDir + File.separator + ROOT_FOLDER;
        }
        if (!(rootDir = new File((String)rootMaterial)).exists() || !rootDir.isDirectory()) {
            throw new IllegalStateException("Material directory not found: " + materialDir);
        }
        File[] componentFiles = rootDir.listFiles();
        if (componentFiles == null || componentFiles.length == 0) {
            throw new IllegalStateException("Material directory is empty: " + materialDir);
        }
        return this.readKey(rootDir);
    }

    public byte[] readKey(File rootDir) {
        List<byte[]> components = this.readComponents(rootDir);
        byte[] salt = this.readSalt(rootDir);
        byte[] rootKey = this.deriveRootKey(components, salt);
        byte[] workMaterial = this.readWorkMaterial(rootDir);
        return this.aesGcmDecryptToBytes(workMaterial, rootKey);
    }

    private List<byte[]> readComponents(File rootDir) {
        File componentRootDir = new File(rootDir, COMPONENT_DIR_NAMES[0]);
        if (!componentRootDir.exists()) {
            throw new IllegalStateException("Material component directory not found: " + componentRootDir.getPath());
        }
        File[] componentDirs = componentRootDir.listFiles();
        if (componentDirs == null || componentDirs.length != 3) {
            throw new IllegalStateException("Material components state is illegal!");
        }
        ArrayList<byte[]> components = new ArrayList<byte[]>();
        for (File dir : componentDirs) {
            components.add(this.readBytes(dir));
        }
        return components;
    }

    private byte[] readSalt(File rootDir) {
        return this.readBytes(new File(rootDir, COMPONENT_DIR_NAMES[1]));
    }

    private byte[] readWorkMaterial(File rootDir) {
        return this.readBytes(new File(rootDir, COMPONENT_DIR_NAMES[2]));
    }

    private byte[] readBytes(File componentDir) {
        File[] component = componentDir.listFiles();
        if (component == null || component.length != 1) {
            throw new IllegalStateException("Sub component state is illegal!");
        }
        try {
            return Files.readAllBytes(component[0].toPath());
        }
        catch (IOException e) {
            throw new IllegalStateException("Read bytes failed: " + e.getMessage(), e);
        }
    }

    private byte[] deriveRootKey(List<byte[]> components, byte[] salt) {
        try {
            ArrayList<byte[]> fullComponents = new ArrayList<byte[]>(components);
            fullComponents.add(COMPONENT);
            byte[] xorResult = this.xorComponents(fullComponents);
            char[] finalComponent = this.bytesToChars(xorResult);
            PBEKeySpec spec = new PBEKeySpec(finalComponent, salt, 10000, 128);
            SecretKeyFactory skf = SecretKeyFactory.getInstance(PBKDF2_ALGORITHM);
            byte[] rootKey = skf.generateSecret(spec).getEncoded();
            return rootKey;
        }
        catch (NoSuchAlgorithmException | InvalidKeySpecException e) {
            throw new IllegalStateException("Derive root key failed: " + e.getMessage(), e);
        }
    }

    private byte[] xorComponents(List<byte[]> components) {
        if (components.size() < 2) {
            throw new IllegalStateException("Components needs at least 2");
        }
        byte[] result2 = this.xor(components.get(0), components.get(1));
        for (int i = 2; i < components.size(); ++i) {
            result2 = this.xor(result2, components.get(i));
        }
        return result2;
    }

    private byte[] xor(byte[] a, byte[] b) {
        if (a.length != b.length) {
            throw new IllegalArgumentException("Byte arrays must have same length");
        }
        byte[] result2 = new byte[a.length];
        for (int i = 0; i < a.length; ++i) {
            result2[i] = (byte)(a[i] ^ b[i]);
        }
        return result2;
    }

    private char[] bytesToChars(byte[] bytes) {
        return new String(bytes, StandardCharsets.UTF_8).toCharArray();
    }

    private byte[] aesGcmDecryptToBytes(byte[] encryptedData, byte[] key) {
        try {
            if (encryptedData.length < 4) {
                throw new IllegalStateException("Encrypted data too short");
            }
            ByteBuffer byteBuffer = ByteBuffer.wrap(encryptedData).order(ByteOrder.BIG_ENDIAN);
            int contentLength = byteBuffer.getInt();
            if (encryptedData.length < 4 + contentLength) {
                throw new IllegalStateException("Encrypted data too short");
            }
            int ivLength = encryptedData.length - 4 - contentLength;
            byte[] iv = new byte[ivLength];
            byteBuffer.get(iv);
            byte[] cipherText = new byte[contentLength];
            byteBuffer.get(cipherText);
            SecretKeySpec secretKey = new SecretKeySpec(key, "AES");
            GCMParameterSpec gcmSpec = new GCMParameterSpec(128, iv);
            Cipher cipher = Cipher.getInstance(AES_GCM_ALGORITHM);
            cipher.init(2, (Key)secretKey, gcmSpec);
            byte[] result2 = cipher.doFinal(cipherText);
            return result2;
        }
        catch (InvalidAlgorithmParameterException | InvalidKeyException | NoSuchAlgorithmException | BadPaddingException | IllegalBlockSizeException | NoSuchPaddingException e) {
            throw new IllegalStateException("AES-GCM decrypt failed: " + e.getMessage(), e);
        }
    }

    private String aesGcmDecrypt(byte[] encryptedData, byte[] key) {
        byte[] plainBytes = this.aesGcmDecryptToBytes(encryptedData, key);
        return new String(plainBytes, StandardCharsets.UTF_8);
    }

    private byte[] hexToBytes(String hex) {
        int len = hex.length();
        byte[] data = new byte[len / 2];
        for (int i = 0; i < len; i += 2) {
            data[i / 2] = (byte)((Character.digit(hex.charAt(i), 16) << 4) + Character.digit(hex.charAt(i + 1), 16));
        }
        return data;
    }
}


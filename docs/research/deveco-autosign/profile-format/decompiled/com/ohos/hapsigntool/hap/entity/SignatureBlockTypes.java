/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.entity;

public class SignatureBlockTypes {
    public static final char SIGNATURE_BLOCK = '\u0000';
    public static final char PROFILE_NOSIGNED_BLOCK = '\u0001';
    public static final char PROFILE_SIGNED_BLOCK = '\u0002';
    public static final char KEY_ROTATION_BLOCK = '\u0003';

    private SignatureBlockTypes() {
    }

    public static char getProfileBlockTypes(String isSigned) {
        if ("0".equals(isSigned)) {
            return '\u0001';
        }
        if ("1".equals(isSigned)) {
            return '\u0002';
        }
        return '\u0001';
    }
}


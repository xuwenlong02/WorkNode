/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.error;

public enum ERROR {
    SUCCESS_CODE(0),
    UNKNOWN_ERROR(100),
    COMMAND_ERROR(101),
    FILE_NOT_FOUND(102),
    WRITE_FILE_ERROR(103),
    READ_FILE_ERROR(104),
    NOT_SUPPORT_ERROR(105),
    NETWORK_ERROR(106),
    SIGN_ERROR(107),
    VERIFY_ERROR(108),
    ACCESS_ERROR(109),
    COMMAND_PARAM_ERROR(110),
    OPERATOR_CREATION_ERROR(111),
    PARAM_NOT_EXIST_ERROR(113),
    KEYSTORE_OPERATION_ERROR(114),
    CERTIFICATE_ERROR(115),
    KEY_ERROR(116),
    IO_CERT_ERROR(117),
    IO_CSR_ERROR(118),
    ZIP_ERROR(119);

    private final int errorCode;

    public int getErrorCode() {
        return this.errorCode;
    }

    private ERROR(int code) {
        this.errorCode = code;
    }
}


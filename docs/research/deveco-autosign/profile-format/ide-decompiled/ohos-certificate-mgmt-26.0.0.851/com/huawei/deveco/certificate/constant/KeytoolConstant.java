/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.certificate.constant;

public class KeytoolConstant {
    public static final String FIRST_AND_LAST_NAME = "CN";
    public static final String ORGANIZATIONAL_UNIT = "OU";
    public static final String ORGANIZATION = "O";
    public static final String CITY_OR_LOCALITY = "L";
    public static final String STATE_OR_PROVINCE = "ST";
    public static final String COUNTRY_CODE = "C";
    public static final String EMPTY_DNAME = "CN=,OU=,O=,L=,ST=,C=";
    public static final String DNAME_TEMPLATE_FOR_CN = "CN=%s,OU=,O=,L=,ST=,C=";
    public static final String COMMA = ",";
    public static final String ALIAS_PARAMETER = "-alias";
    public static final String DNAME_PARAMETER = "-dname";
    public static final String KEY_STORE_PARAMETER = "-keystore";
    public static final String STORE_PASS_PARAMETER = "-storepass";
    public static final String FILE_PARAMETER = "-file";
    public static final String KEY_PASS_PARAMETER = "-keypass";
    public static final String KEY_ALG_PARAMETER = "-keyalg";
    public static final String SIG_ALG_PARAMETER = "-sigalg";
    public static final String KEY_SIZE_PARAMETER = "-keysize";
    public static final String GROUP_NAME_PARAMETER = "-groupname";
    public static final String VALIDITY_PARAMETER = "-validity";
    public static final String KEY_ALG = "EC";
    public static final String SIG_ALG = "SHA256withECDSA";
    public static final String GROUP_NAME_ALG = "secp256r1";
    public static final String KEY_SIZE = "256";
    public static final String GENERATE_KEY = "generateKey";
    public static final String GENERATE_CSR = "generateCSR";
    public static final String CSR_PATH = "csrPath";
    public static final String CSR_FILE_NAME = "csrFileName";
    public static final String LAST_KEYSTORE_PATH = "last_keystore_path";
    public static final String LAST_CSR_PATH = "last_csr_path";
    public static final String CRYPT_ENCRYPTION = "AES-GCM-128";
    public static final String KEYTOOL_STORE_TYPE = "pkcs12";
    public static final int FILE_PATH_MAX_LENGTH = 256;
}


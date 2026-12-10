/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.entity;

public class ParamConstants {
    public static final int HAP_FORMAT_ERROR = 20001;
    public static final int HAP_PARSE_ERROR = 20002;
    public static final int HAP_SIGNATURE_ERROR = 20003;
    public static final int HAP_SIGNATURE_NOT_FOUND_ERROR = 20004;
    public static final String HAP_SIG_SCHEME_V256_DIGEST_ALGORITHM = "SHA-256";
    public static final String HAP_SIG_SCHEME_V384_DIGEST_ALGORITHM = "SHA-384";
    public static final String HAP_SIG_SCHEME_V512_DIGEST_ALGORITHM = "SHA-512";
    public static final String HAP_SIG_ALGORITHM_SHA256_ECDSA = "SHA256withECDSA";
    public static final String HAP_SIG_ALGORITHM_SHA384_ECDSA = "SHA384withECDSA";
    public static final String HAP_SIG_ALGORITHM_SHA512_ECDSA = "SHA512withECDSA";
    public static final String HAP_SIG_ALGORITHM_SHA256_RSA = "SHA256withRSA";
    public static final String HAP_SIG_ALGORITHM_SHA384_RSA = "SHA384withRSA";
    public static final String HAP_SIG_ALGORITHM_SHA256_RSA_PSS = "SHA256withRSA/PSS";
    public static final String HAP_SIG_ALGORITHM_SHA384_RSA_PSS = "SHA384withRSA/PSS";
    public static final String HAP_SIG_ALGORITHM_SHA512_RSA_PSS = "SHA512withRSA/PSS";
    public static final String HAP_SIG_ALGORITHM_SHA256_RSA_MGF1 = "SHA256withRSAANDMGF1";
    public static final String HAP_SIG_ALGORITHM_SHA384_RSA_MGF1 = "SHA384withRSAANDMGF1";
    public static final String HAP_SIG_ALGORITHM_SHA512_RSA_MGF1 = "SHA512withRSAANDMGF1";
    public static final String ALIGNMENT = "4";
    public static final String PARAM_SIGN_MODE = "mode";
    public static final String PARAM_BASIC_CRL = "crl";
    public static final String PARAM_BASIC_PROPERTY = "property";
    public static final String PARAM_BASIC_PROFILE = "profileFile";
    public static final String PARAM_PROFILE_JSON_CONTENT = "profileContent";
    public static final String PARAM_BASIC_PROOF = "proof";
    public static final String PARAM_BASIC_ALIGNMENT = "a";
    public static final String PARAM_BASIC_PRIVATE_KEY = "keyAlias";
    public static final String PARAM_BASIC_INPUT_FILE = "inFile";
    public static final String PARAM_BASIC_OUTPUT_FILE = "outFile";
    public static final String PARAM_BASIC_SIGANTURE_ALG = "signAlg";
    public static final String PARAM_BASIC_PROFILE_SIGNED = "profileSigned";
    public static final String PARAM_BASIC_COMPATIBLE_VERSION = "compatibleVersion";
    public static final String PARAM_REMOTE_SERVER = "signServer";
    public static final String PARAM_REMOTE_USERNAME = "username";
    public static final String PARAM_REMOTE_CODE = "password";
    public static final String PARAM_LOCAL_JKS_KEYSTORE = "keystoreFile";
    public static final String PARAM_LOCAL_JKS_KEYSTORE_CODE = "keystorePwd";
    public static final String PARAM_LOCAL_JKS_KEYALIAS_CODE = "keyPwd";
    public static final String PARAM_LOCAL_PUBLIC_CERT = "appCertFile";
    public static final String PARAM_VERIFY_CERTCHAIN_FILE = "outCertChain";
    public static final String PARAM_VERIFY_PROFILE_FILE = "outProfile";
    public static final String PARAM_VERIFY_PROOF_FILE = "outproof";
    public static final String PARAM_VERIFY_PROPERTY_FILE = "outproperty";
    public static final String PARAM_RESIGN_CONFIG_FILE = "resignconfig";
    public static final String PARAM_IN_FORM = "inForm";
    public static final String PARAM_SIGN_CODE = "signCode";
    public static final String PARAM_PERMISSION_SIGN = "permSign";
    public static final int FILE_NAME_MIN_LENGTH = 2;

    public static enum PermissionSigningFlag {
        DISABLE("0"),
        ENABLE("1");

        private final String val;

        private PermissionSigningFlag(String val) {
            this.val = val;
        }

        public String val() {
            return this.val;
        }
    }

    public static enum SignCodeFlag {
        DISABLE_SIGN_CODE("0"),
        ENABLE_SIGN_CODE("1");

        private String signCodeFlag;

        private SignCodeFlag(String signCodeFlag) {
            this.signCodeFlag = signCodeFlag;
        }

        public String getSignCodeFlag() {
            return this.signCodeFlag;
        }
    }

    public static enum ProfileSignFlag {
        DISABLE_SIGN_CODE("0"),
        ENABLE_SIGN_CODE("1");

        private String signFlag;

        private ProfileSignFlag(String signFlag) {
            this.signFlag = signFlag;
        }

        public String getSignFlag() {
            return this.signFlag;
        }
    }
}


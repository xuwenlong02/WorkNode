/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool;

import com.ohos.entity.ReSignEnterpriseAppParameters;
import com.ohos.entity.RetMsg;
import com.ohos.entity.SignAppParameters;
import com.ohos.entity.SignProfileParameters;
import com.ohos.entity.VerifyAppParameters;
import com.ohos.entity.VerifyProfileParameters;
import com.ohos.hapsigntool.api.ServiceApi;
import com.ohos.hapsigntool.api.SignToolServiceImpl;
import com.ohos.hapsigntool.entity.Options;
import com.ohos.hapsigntool.error.CustomException;
import com.ohos.hapsigntool.error.ERROR;
import com.ohos.hapsigntool.error.InvalidParamsException;
import com.ohos.hapsigntool.error.ParamException;
import com.ohos.hapsigntool.error.SignToolErrMsg;
import com.ohos.hapsigntool.utils.EnterPassword;
import com.ohos.hapsigntool.utils.FileUtils;
import com.ohos.hapsigntool.utils.LogUtils;
import com.ohos.hapsigntool.utils.StringUtils;
import com.ohos.hapsigntoolcmd.CmdUtil;
import com.ohos.hapsigntoolcmd.HelpDocument;
import com.ohos.hapsigntoolcmd.Params;
import java.util.ArrayList;
import java.util.List;

public final class HapSignTool {
    private static final LogUtils LOGGER = new LogUtils(HapSignTool.class);
    private static final String VERSION = "1.0.0";
    private static final String LOCAL_SIGN = "localSign";
    private static final String REMOTE_SIGN = "remoteSign";
    private static final String SIGNED = "1";
    private static final String NOT_SIGNED = "0";
    private static final String PWD_ENTER_BY_INTERACTIVE_MODE = "1";
    private static final String PWD_ENTER_BY_COMMAND_PARAMETER = "0";
    private static final String INPUT_FILE_FORMAT_ZIP = "zip";
    private static final String INPUT_FILE_FORMAT_ELF = "elf";
    private static final String INPUT_FILE_FORMAT_BIN = "bin";
    private static final List<String> informList = new ArrayList<String>();

    private HapSignTool() {
    }

    public static void main(String[] args) {
        try {
            boolean isSuccess = HapSignTool.processCmd(args);
            if (!isSuccess) {
                System.exit(1);
            }
        }
        catch (CustomException | InvalidParamsException e) {
            LOGGER.error(e.getMessage());
            System.exit(1);
        }
        catch (Exception e) {
            LOGGER.error(SignToolErrMsg.UNKNOWN_ERROR.toString(e.getMessage()));
            System.exit(1);
        }
    }

    public static boolean processCmd(String[] args) throws CustomException, InvalidParamsException {
        if (args.length == 0 || StringUtils.isEmpty(args[0])) {
            HapSignTool.help();
        } else if ("-h".equals(args[0]) || "-help".equals(args[0])) {
            HapSignTool.help();
        } else if ("-v".equals(args[0]) || "-version".equals(args[0])) {
            HapSignTool.version();
        } else {
            SignToolServiceImpl api = new SignToolServiceImpl();
            Params params = CmdUtil.convert2Params(args);
            LOGGER.debug(params.toString());
            LOGGER.info("Start {}", params.getMethod());
            HapSignTool.checkPwdInputMode(params.getOptions());
            boolean isSuccess = HapSignTool.dispatchParams(params, api);
            if (isSuccess) {
                LOGGER.info(String.format("%s %s", params.getMethod(), "success"));
            } else {
                LOGGER.info(String.format("%s %s", params.getMethod(), "failed"));
            }
            return isSuccess;
        }
        return true;
    }

    private static boolean callGenerators(Params params, ServiceApi api) {
        String method;
        boolean isSuccess = false;
        switch (method = params.getMethod()) {
            case "generate-app-cert": {
                isSuccess = HapSignTool.runAppCert(params.getOptions(), api);
                break;
            }
            case "generate-ca": {
                isSuccess = HapSignTool.runCa(params.getOptions(), api);
                break;
            }
            case "generate-cert": {
                isSuccess = HapSignTool.runCert(params.getOptions(), api);
                break;
            }
            case "generate-csr": {
                isSuccess = HapSignTool.runCsr(params.getOptions(), api);
                break;
            }
            case "generate-keypair": {
                isSuccess = HapSignTool.runKeypair(params.getOptions(), api);
                break;
            }
            case "generate-profile-cert": {
                isSuccess = HapSignTool.runProfileCert(params.getOptions(), api);
                break;
            }
            default: {
                CustomException.throwException(ERROR.COMMAND_ERROR, SignToolErrMsg.UNSUPPORTED_METHOD.toString(method));
            }
        }
        return isSuccess;
    }

    private static boolean dispatchParams(Params params, ServiceApi api) {
        boolean isSuccess;
        switch (params.getMethod()) {
            case "sign-app": {
                isSuccess = HapSignTool.runSignApp(params.getOptions(), api);
                break;
            }
            case "sign-profile": {
                isSuccess = HapSignTool.runSignProfile(params.getOptions(), api);
                break;
            }
            case "verify-app": {
                isSuccess = HapSignTool.runVerifyApp(params.getOptions(), api);
                break;
            }
            case "verify-profile": {
                isSuccess = HapSignTool.runVerifyProfile(params.getOptions(), api);
                break;
            }
            case "resign-enterprise-app": {
                isSuccess = HapSignTool.runReSignEnterpriseApp(params.getOptions(), api);
                break;
            }
            default: {
                isSuccess = HapSignTool.callGenerators(params, api);
            }
        }
        return isSuccess;
    }

    private static void checkEndCertArguments(Options params) {
        String outFile;
        params.required("keyAlias", "issuer", "issuerKeyAlias", "subject", "signAlg", "keystoreFile");
        String signAlg = params.getString("signAlg");
        CmdUtil.judgeEndSignAlgType(signAlg);
        String outForm = params.getString("outForm");
        if (!StringUtils.isEmpty(outForm)) {
            CmdUtil.verifyType(outForm, "cert,certChain");
        }
        if (StringUtils.isEmpty(outForm) || "certChain".equals(outForm)) {
            params.required("subCaCertFile", "rootCaCertFile");
            FileUtils.validFileType(params.getString("subCaCertFile"), "cer");
            FileUtils.validFileType(params.getString("rootCaCertFile"), "cer");
        }
        String keyStoreFile = params.getString("keystoreFile");
        FileUtils.validFileType(keyStoreFile, "p12", "jks");
        if (params.containsKey("issuerKeystoreFile")) {
            String issuerKeyStoreFile = params.getString("issuerKeystoreFile");
            FileUtils.validFileType(issuerKeyStoreFile, "p12", "jks");
        }
        if (!StringUtils.isEmpty(outFile = params.getString("outFile"))) {
            FileUtils.validFileType(outFile, "cer", "pem");
        }
    }

    private static boolean shouldEnterByInteractiveMode(Options params) {
        String pwdInputMode = params.getString("pwdInputMode");
        return "1".equalsIgnoreCase(pwdInputMode);
    }

    private static void checkPwdInputMode(Options params) throws InvalidParamsException {
        if (!params.containsKey("pwdInputMode")) {
            return;
        }
        String pwdInputMode = params.getString("pwdInputMode");
        if (!"1".equalsIgnoreCase(pwdInputMode) && !"0".equalsIgnoreCase(pwdInputMode)) {
            throw new InvalidParamsException(SignToolErrMsg.PARAM_CHECK_FAILED.toString("pwdInputMode", "value must be 0 or 1"));
        }
    }

    private static boolean runAppCert(Options params, ServiceApi api) {
        HapSignTool.checkEndCertArguments(params);
        if (HapSignTool.shouldEnterByInteractiveMode(params)) {
            EnterPassword.enterPassword(params);
            EnterPassword.enterPasswordOfIssuer(params);
        }
        return api.generateAppCert(params);
    }

    private static boolean runCa(Options params, ServiceApi api) {
        params.required("keyAlias", "keyAlg", "keySize", "subject", "signAlg", "keystoreFile");
        String keyAlg = params.getString("keyAlg");
        CmdUtil.judgeAlgType(keyAlg);
        String size = params.getString("keySize");
        CmdUtil.judgeSize(size, keyAlg);
        String signAlg = params.getString("signAlg");
        CmdUtil.judgeSignAlgType(signAlg);
        FileUtils.validFileType(params.getString("keystoreFile"), "p12", "jks");
        params.put("keySize", CmdUtil.convertAlgSize(size));
        if (HapSignTool.shouldEnterByInteractiveMode(params)) {
            EnterPassword.enterPassword(params);
            EnterPassword.enterPasswordOfIssuer(params);
        }
        return api.generateCA(params);
    }

    private static boolean runCert(Options params, ServiceApi api) {
        params.required("keyAlias", "issuer", "issuerKeyAlias", "subject", "keyUsage", "signAlg", "keystoreFile");
        String keyUsage = params.getString("keyUsage");
        CmdUtil.verifyType(keyUsage, "digitalSignature,nonRepudiation,keyEncipherment,dataEncipherment,keyAgreement,certificateSignature,crlSignature,encipherOnly,decipherOnly");
        String extKeyUsage = params.getString("extKeyUsage");
        CmdUtil.verifyType(extKeyUsage, "clientAuthentication,serverAuthentication,codeSignature,emailProtection,smartCardLogin,timestamp,ocspSignature");
        String signAlg = params.getString("signAlg");
        CmdUtil.judgeSignAlgType(signAlg);
        FileUtils.validFileType(params.getString("keystoreFile"), "p12", "jks");
        if (params.containsKey("issuerKeystoreFile")) {
            String issuerKeyStoreFile = params.getString("issuerKeystoreFile");
            FileUtils.validFileType(issuerKeyStoreFile, "p12", "jks");
        }
        if (HapSignTool.shouldEnterByInteractiveMode(params)) {
            EnterPassword.enterPassword(params);
            EnterPassword.enterPasswordOfIssuer(params);
        }
        return api.generateCert(params);
    }

    private static boolean runCsr(Options params, ServiceApi api) {
        params.required("keyAlias", "subject", "signAlg", "keystoreFile");
        String signAlg = params.getString("signAlg");
        CmdUtil.judgeSignAlgType(signAlg);
        FileUtils.validFileType(params.getString("keystoreFile"), "p12", "jks");
        if (!StringUtils.isEmpty(params.getString("outFile"))) {
            FileUtils.validFileType(params.getString("outFile"), "csr");
        }
        if (HapSignTool.shouldEnterByInteractiveMode(params)) {
            EnterPassword.enterPassword(params);
        }
        return api.generateCsr(params);
    }

    private static boolean runKeypair(Options params, ServiceApi api) {
        params.required("keyAlias", "keyAlg", "keySize", "keystoreFile");
        String keyAlg = params.getString("keyAlg");
        CmdUtil.judgeAlgType(keyAlg);
        String size = params.getString("keySize");
        CmdUtil.judgeSize(size, keyAlg);
        params.put("keySize", CmdUtil.convertAlgSize(size));
        FileUtils.validFileType(params.getString("keystoreFile"), "p12", "jks");
        if (HapSignTool.shouldEnterByInteractiveMode(params)) {
            EnterPassword.enterPassword(params);
        }
        return api.generateKeyStore(params);
    }

    private static boolean runProfileCert(Options params, ServiceApi api) {
        HapSignTool.checkEndCertArguments(params);
        if (HapSignTool.shouldEnterByInteractiveMode(params)) {
            EnterPassword.enterPassword(params);
            EnterPassword.enterPasswordOfIssuer(params);
        }
        return api.generateProfileCert(params);
    }

    private static boolean runSignApp(Options params, ServiceApi api) {
        params.required("mode", "inFile", "outFile", "signAlg");
        String mode = params.getString("mode");
        if (!(LOCAL_SIGN.equalsIgnoreCase(mode) || REMOTE_SIGN.equalsIgnoreCase(mode) || "remoteResign".equalsIgnoreCase(mode))) {
            CustomException.throwException(ERROR.COMMAND_ERROR, SignToolErrMsg.PARAM_CHECK_FAILED.toString("mode", "value must be localSign/remoteSign/remoteResign"));
        }
        if (LOCAL_SIGN.equalsIgnoreCase(mode)) {
            params.required("keystoreFile", "keyAlias", "appCertFile");
            FileUtils.validFileType(params.getString("keystoreFile"), "p12", "jks");
            if (HapSignTool.shouldEnterByInteractiveMode(params)) {
                EnterPassword.enterPassword(params);
            }
        }
        HapSignTool.checkProfile(params);
        String inForm = params.getString("inForm", INPUT_FILE_FORMAT_ZIP);
        if (!StringUtils.isEmpty(inForm) && !HapSignTool.containsIgnoreCase(inForm)) {
            CustomException.throwException(ERROR.COMMAND_ERROR, SignToolErrMsg.PARAM_CHECK_FAILED.toString("inForm", "value must be " + informList));
        }
        String signAlg = params.getString("signAlg");
        CmdUtil.judgeEndSignAlgType(signAlg);
        return api.signHap(params);
    }

    private static void checkProfile(Options params) {
        String inForm = params.getString("inForm");
        String profileFile = params.getString("profileFile");
        String profileSigned = params.getString("profileSigned", "1");
        if (INPUT_FILE_FORMAT_ELF.equalsIgnoreCase(inForm) && StringUtils.isEmpty(profileFile)) {
            return;
        }
        if (!"1".equals(profileSigned) && !"0".equals(profileSigned)) {
            CustomException.throwException(ERROR.COMMAND_ERROR, SignToolErrMsg.PARAM_CHECK_FAILED.toString("profileSigned", "value must be 1/0"));
        }
        if ("1".equals(profileSigned)) {
            FileUtils.validFileType(profileFile, "p7b");
        } else {
            FileUtils.validFileType(profileFile, "json");
        }
    }

    private static boolean runSignProfile(Options params, ServiceApi api) {
        params.required("mode", "signAlg", "outFile", "inFile");
        String mode = params.getString("mode");
        if (!LOCAL_SIGN.equalsIgnoreCase(mode) && !REMOTE_SIGN.equalsIgnoreCase(mode)) {
            CustomException.throwException(ERROR.COMMAND_ERROR, SignToolErrMsg.PARAM_CHECK_FAILED.toString("mode", "value must be localSign/remoteSign/remoteResign"));
        }
        if (LOCAL_SIGN.equalsIgnoreCase(mode)) {
            params.required("keystoreFile", "keyAlias", "profileCertFile");
            FileUtils.validFileType(params.getString("keystoreFile"), "p12", "jks");
            if (HapSignTool.shouldEnterByInteractiveMode(params)) {
                EnterPassword.enterPassword(params);
            }
        }
        String signAlg = params.getString("signAlg");
        CmdUtil.judgeEndSignAlgType(signAlg);
        String outFile = params.getString("outFile");
        FileUtils.validFileType(outFile, "p7b");
        return api.signProfile(params);
    }

    private static boolean runVerifyApp(Options params, ServiceApi api) {
        params.required("inFile", "outCertChain", "outProfile");
        String inForm = params.getString("inForm", INPUT_FILE_FORMAT_ZIP);
        if (!HapSignTool.containsIgnoreCase(inForm)) {
            CustomException.throwException(ERROR.COMMAND_ERROR, SignToolErrMsg.PARAM_CHECK_FAILED.toString("inForm", "value must be " + informList));
        }
        FileUtils.validFileType(params.getString("outCertChain"), "cer");
        FileUtils.validFileType(params.getString("outProfile"), "p7b");
        return api.verifyHap(params);
    }

    private static boolean runVerifyProfile(Options params, ServiceApi api) {
        params.required("inFile");
        FileUtils.validFileType(params.getString("inFile"), "p7b");
        String outFile = params.getString("outFile");
        if (!StringUtils.isEmpty(outFile)) {
            FileUtils.validFileType(outFile, "json");
        }
        return api.verifyProfile(params);
    }

    private static boolean runReSignEnterpriseApp(Options params, ServiceApi api) {
        String inForm;
        params.required("mode", "inFile", "outFile", "signAlg");
        String mode = params.getString("mode");
        if (!LOCAL_SIGN.equalsIgnoreCase(mode) && !REMOTE_SIGN.equalsIgnoreCase(mode)) {
            CustomException.throwException(ERROR.COMMAND_ERROR, SignToolErrMsg.PARAM_CHECK_FAILED.toString("mode", "value must be localSign/remoteSign"));
        }
        if (LOCAL_SIGN.equalsIgnoreCase(mode)) {
            params.required("keystoreFile", "keyAlias", "appCertFile");
            FileUtils.validFileType(params.getString("keystoreFile"), "p12", "jks");
            if (HapSignTool.shouldEnterByInteractiveMode(params)) {
                EnterPassword.enterPassword(params);
            }
        }
        if (!StringUtils.isEmpty(inForm = params.getString("inForm", INPUT_FILE_FORMAT_ZIP)) && !INPUT_FILE_FORMAT_ZIP.equalsIgnoreCase(inForm)) {
            CustomException.throwException(ERROR.COMMAND_ERROR, SignToolErrMsg.PARAM_CHECK_FAILED.toString("inForm", "value must be zip"));
        }
        String signAlg = params.getString("signAlg");
        CmdUtil.judgeEndSignAlgType(signAlg);
        return api.runReSignEnterpriseApp(params);
    }

    public static void version() {
        LOGGER.info(VERSION);
    }

    public static void help() {
        HelpDocument.printHelp(LOGGER);
    }

    private static boolean containsIgnoreCase(String inForm) {
        for (String s : informList) {
            if (!s.equalsIgnoreCase(inForm)) continue;
            return true;
        }
        return false;
    }

    public static RetMsg reSignEnterpriseApp(ReSignEnterpriseAppParameters parameters) {
        try {
            SignToolServiceImpl api;
            if (parameters == null) {
                throw new ParamException("params is null");
            }
            Options options = parameters.toOptions();
            if (HapSignTool.runReSignEnterpriseApp(options, api = new SignToolServiceImpl())) {
                return new RetMsg(ERROR.SUCCESS_CODE, "re-sign app success");
            }
            return new RetMsg(ERROR.SIGN_ERROR, "re-sign app failed");
        }
        catch (CustomException e) {
            return new RetMsg(e.getError(), e.getMessage());
        }
        catch (ParamException e) {
            return new RetMsg(ERROR.COMMAND_PARAM_ERROR, "paramException : " + e.getMessage());
        }
        catch (Exception e) {
            return new RetMsg(ERROR.UNKNOWN_ERROR, "unknownException : " + e.getMessage());
        }
    }

    public static RetMsg signApp(SignAppParameters signAppParameters) {
        try {
            SignToolServiceImpl api;
            if (signAppParameters == null) {
                throw new ParamException("params is null");
            }
            Options options = signAppParameters.toOptions();
            if (HapSignTool.runSignApp(options, api = new SignToolServiceImpl())) {
                return new RetMsg(ERROR.SUCCESS_CODE, "sign app success");
            }
            return new RetMsg(ERROR.SIGN_ERROR, "sign app failed");
        }
        catch (CustomException e) {
            return new RetMsg(e.getError(), e.getMessage());
        }
        catch (ParamException e) {
            return new RetMsg(ERROR.COMMAND_PARAM_ERROR, "paramException : " + e.getMessage());
        }
        catch (Exception e) {
            return new RetMsg(ERROR.UNKNOWN_ERROR, "unknownException : " + e.getMessage());
        }
    }

    public static RetMsg verifyApp(VerifyAppParameters verifyAppParameters) {
        try {
            SignToolServiceImpl api;
            if (verifyAppParameters == null) {
                throw new ParamException("params is null");
            }
            Options options = verifyAppParameters.toOptions();
            if (HapSignTool.runVerifyApp(options, api = new SignToolServiceImpl())) {
                return new RetMsg(ERROR.SUCCESS_CODE, "verify app success");
            }
            return new RetMsg(ERROR.VERIFY_ERROR, "verify app failed");
        }
        catch (CustomException e) {
            return new RetMsg(e.getError(), e.getMessage());
        }
        catch (ParamException e) {
            return new RetMsg(ERROR.COMMAND_PARAM_ERROR, "paramException : " + e.getMessage());
        }
        catch (Exception e) {
            return new RetMsg(ERROR.UNKNOWN_ERROR, "unknownException : " + e.getMessage());
        }
    }

    public static RetMsg signProfile(SignProfileParameters signProfileParameters) {
        try {
            SignToolServiceImpl api;
            if (signProfileParameters == null) {
                throw new ParamException("params is null");
            }
            Options options = signProfileParameters.toOptions();
            if (HapSignTool.runSignProfile(options, api = new SignToolServiceImpl())) {
                return new RetMsg(ERROR.SUCCESS_CODE, "sign profile success");
            }
            return new RetMsg(ERROR.SIGN_ERROR, "sign profile failed");
        }
        catch (CustomException e) {
            return new RetMsg(e.getError(), e.getMessage());
        }
        catch (ParamException e) {
            return new RetMsg(ERROR.COMMAND_PARAM_ERROR, "paramException : " + e.getMessage());
        }
        catch (Exception e) {
            return new RetMsg(ERROR.UNKNOWN_ERROR, "unknownException : " + e.getMessage());
        }
    }

    public static RetMsg verifyProfile(VerifyProfileParameters verifyProfileParameters) {
        try {
            SignToolServiceImpl api;
            if (verifyProfileParameters == null) {
                throw new ParamException("params is null");
            }
            Options options = verifyProfileParameters.toOptions();
            if (HapSignTool.runVerifyProfile(options, api = new SignToolServiceImpl())) {
                return new RetMsg(ERROR.SUCCESS_CODE, "verify profile success");
            }
            return new RetMsg(ERROR.VERIFY_ERROR, "verify profile failed");
        }
        catch (CustomException e) {
            return new RetMsg(e.getError(), e.getMessage());
        }
        catch (ParamException e) {
            return new RetMsg(ERROR.COMMAND_PARAM_ERROR, "paramException : " + e.getMessage());
        }
        catch (Exception e) {
            return new RetMsg(ERROR.UNKNOWN_ERROR, "unknownException : " + e.getMessage());
        }
    }

    static {
        informList.add(INPUT_FILE_FORMAT_BIN);
        informList.add(INPUT_FILE_FORMAT_ELF);
        informList.add(INPUT_FILE_FORMAT_ZIP);
    }
}


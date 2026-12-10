/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.certificate.common.CertificateBundle
 *  com.huawei.deveco.certificate.exception.CertificateException
 *  com.huawei.deveco.certificate.manager.CertificateManager
 *  com.huawei.deveco.certificate.util.PasswordUtil
 *  com.huawei.deveco.certificate.util.SecureFileUtil
 *  com.intellij.openapi.util.text.StringUtil
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.manualsign;

import com.huawei.deveco.certificate.common.CertificateBundle;
import com.huawei.deveco.certificate.exception.CertificateException;
import com.huawei.deveco.certificate.manager.CertificateManager;
import com.huawei.deveco.certificate.util.PasswordUtil;
import com.huawei.deveco.certificate.util.SecureFileUtil;
import com.huawei.deveco.projectmgmt.hos.resignature.CreateCerReq;
import com.intellij.openapi.util.text.StringUtil;
import java.nio.file.InvalidPathException;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.regex.Pattern;
import org.jetbrains.annotations.NotNull;

public class CreateCerValidator {
    private static final CreateCerValidator CREATECERVALIDATOR = new CreateCerValidator();
    private static final Pattern REG_FILE = Pattern.compile("^[a-zA-Z0-9-_.]+$");
    private static final Pattern REG_ALIAS = Pattern.compile("[a-zA-Z0-9-_.\\s]{1,64}");
    private static final Pattern REG_VALID = Pattern.compile("[^`\"\\\\]{1,64}");
    private static final Pattern FULL_WIDTH_CHAR = Pattern.compile("[\\uFF00-\\uFFEF\\u3000]");
    private static final Pattern REG_COUNTRY_CODE = Pattern.compile("[^`\"\\\\]{2}");

    public static CreateCerValidator getInstance() {
        return CREATECERVALIDATOR;
    }

    public void validateRequest(@NotNull CreateCerReq request) throws CertificateException {
        if (request == null) {
            CreateCerValidator.$$$reportNull$$$0(0);
        }
        this.validateP12FileInfo(request);
        this.validatePasswords(request);
        this.validateAliasAndForm(request);
        this.validateCsrFileInfo(request);
    }

    private void validateP12FileInfo(CreateCerReq request) throws CertificateException {
        this.validateFileBasic(request.getP12Name(), request.getP12Path(), ".p12");
        try {
            Path basePath = Path.of(request.getP12Path(), new String[0]).toAbsolutePath().normalize();
            Path targetPath = basePath.resolve(request.getP12Name()).normalize();
            if (!targetPath.startsWith(basePath)) {
                throw new CertificateException(CertificateBundle.message((String)"certificate.file.path.invalid.error", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
            }
            String keyStorePath = targetPath.toString();
            this.validateFilePathSecurity(keyStorePath);
        }
        catch (InvalidPathException exception) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.file.path.invalid.error", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
    }

    private void validateCsrFileInfo(CreateCerReq request) throws CertificateException {
        this.validateFileBasic(request.getCsrName(), request.getCsrPath(), ".csr");
        try {
            this.validateFilePathSecurity(request.getCsrFullPath());
        }
        catch (InvalidPathException exception) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.file.path.invalid.error", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
    }

    private void validatePasswords(CreateCerReq request) throws CertificateException {
        PasswordUtil.checkPassword((char[])request.getPassword().toCharArray(), (String)CertificateBundle.message((String)"certificate.please.insert.keyStorePassword", (Object[])new Object[0]));
        this.verifyP12Password(request);
    }

    private void validateAliasAndForm(CreateCerReq request) throws CertificateException {
        this.checkAlias(request);
        this.checkCertificateForm(request);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void verifyP12Password(@NotNull CreateCerReq request) throws CertificateException {
        String keyStorePath;
        if (request == null) {
            CreateCerValidator.$$$reportNull$$$0(1);
        }
        if (!SecureFileUtil.fileExist((String)(keyStorePath = Path.of(request.getP12Path(), request.getP12Name()).normalize().toString()))) {
            return;
        }
        char[] password = request.getPassword().toCharArray();
        try {
            CertificateManager.getKeyStore((String)keyStorePath, (char[])password);
        }
        finally {
            Arrays.fill(password, '\u0000');
        }
    }

    private void checkAlias(@NotNull CreateCerReq request) throws CertificateException {
        if (request == null) {
            CreateCerValidator.$$$reportNull$$$0(2);
        }
        if (StringUtil.isEmpty((String)request.getKeyAlias())) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.please.insert.alias", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
        if (!REG_ALIAS.matcher(request.getKeyAlias()).matches()) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.check.alias", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
    }

    private void checkCertificateForm(@NotNull CreateCerReq request) throws CertificateException {
        if (request == null) {
            CreateCerValidator.$$$reportNull$$$0(3);
        }
        this.checkCertificateMethod(request.getFirstName(), CertificateBundle.message((String)"certificate.check.firstAndLastName", (Object[])new Object[0]), REG_VALID);
        this.checkCertificateMethod(request.getOrgUnit(), CertificateBundle.message((String)"certificate.check.organizationalUnit", (Object[])new Object[0]), REG_VALID);
        this.checkCertificateMethod(request.getOrganization(), CertificateBundle.message((String)"certificate.check.organization", (Object[])new Object[0]), REG_VALID);
        this.checkCertificateMethod(request.getCity(), CertificateBundle.message((String)"certificate.check.cityOrLocality", (Object[])new Object[0]), REG_VALID);
        this.checkCertificateMethod(request.getProvince(), CertificateBundle.message((String)"certificate.check.stateOrProvince", (Object[])new Object[0]), REG_VALID);
        this.checkCertificateMethod(request.getCountryCode(), CertificateBundle.message((String)"certificate.check.countryCode", (Object[])new Object[0]), REG_COUNTRY_CODE);
    }

    private void checkCertificateMethod(String str, String message, Pattern reg) throws CertificateException {
        if (StringUtil.isNotEmpty((String)str) && !reg.matcher(str).matches()) {
            throw new CertificateException(message, CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
    }

    private void validateFileBasic(String name, String path, String extension) throws CertificateException {
        if (StringUtil.isEmpty((String)name)) {
            String message = ".p12".equals(extension) ? CertificateBundle.message((String)"certificate.please.insert.keyStoreName", (Object[])new Object[0]) : CertificateBundle.message((String)"certificate.please.insert.csrFileName", (Object[])new Object[0]);
            throw new CertificateException(message, CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
        if (!REG_FILE.matcher(name.trim()).matches()) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.file.name.format.error", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
        if (StringUtil.isEmpty((String)path)) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.please.insert.keyStoreDir", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
        if (FULL_WIDTH_CHAR.matcher(path).find()) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.file.path.format.error", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
    }

    private void validateFilePathSecurity(String fullPath) throws CertificateException {
        if (fullPath.length() > 256) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.check.Path", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
        if (!SecureFileUtil.parentFileExist((String)fullPath)) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.check.keyStorePath.exist", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        objectArray2[0] = "request";
        objectArray2[1] = "com/huawei/deveco/projectmgmt/hos/signature/manualsign/CreateCerValidator";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "validateRequest";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "verifyP12Password";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[2] = "checkAlias";
                break;
            }
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "checkCertificateForm";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


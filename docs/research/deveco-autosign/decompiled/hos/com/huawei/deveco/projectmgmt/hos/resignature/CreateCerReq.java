/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.certificate.common.CertificateBundle
 *  com.huawei.deveco.certificate.exception.CertificateException
 *  com.huawei.deveco.certificate.util.SecureFileUtil
 *  com.intellij.openapi.util.text.StringUtil
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

import com.huawei.deveco.certificate.common.CertificateBundle;
import com.huawei.deveco.certificate.exception.CertificateException;
import com.huawei.deveco.certificate.util.SecureFileUtil;
import com.intellij.openapi.util.text.StringUtil;
import java.nio.file.Path;

public class CreateCerReq {
    private String teamId;
    private String p12Name;
    private String p12Path;
    private String password;
    private String confirmPassword;
    private String keyAlias;
    private int validity;
    private String firstName;
    private String orgUnit;
    private String organization;
    private String city;
    private String province;
    private String countryCode;
    private String csrName;
    private String csrPath;

    public void setTeamId(String teamId) {
        this.teamId = teamId;
    }

    public String getTeamId() {
        return this.teamId;
    }

    public String getP12Name() {
        if (!this.p12Name.endsWith(".p12")) {
            this.p12Name = this.p12Name + ".p12";
        }
        return this.p12Name;
    }

    public void setP12Name(String p12Name) {
        this.p12Name = p12Name;
    }

    public String getP12Path() {
        return this.p12Path;
    }

    public String getP12FullPath() throws CertificateException {
        String fileName = this.p12Name;
        String dirPath = this.p12Path;
        if (StringUtil.isEmpty((String)fileName)) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.please.insert.keyStoreName", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
        if (StringUtil.isEmpty((String)dirPath)) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.please.insert.keyStorePath", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
        Object keyStorePathStr = Path.of(dirPath, fileName).normalize().toString();
        if (!((String)keyStorePathStr).endsWith(".p12")) {
            keyStorePathStr = (String)keyStorePathStr + ".p12";
        }
        return keyStorePathStr;
    }

    public void setP12Path(String p12Path) {
        this.p12Path = p12Path;
    }

    public String getPassword() {
        return this.password;
    }

    public void setPassword(String password) {
        this.password = password;
    }

    public String getConfirmPassword() {
        return this.confirmPassword;
    }

    public void setConfirmPassword(String confirmPassword) {
        this.confirmPassword = confirmPassword;
    }

    public String getKeyAlias() {
        return this.keyAlias;
    }

    public void setKeyAlias(String keyAlias) {
        this.keyAlias = keyAlias;
    }

    public int getValidity() {
        return this.validity;
    }

    public void setValidity(int validity) {
        this.validity = validity;
    }

    public String getFirstName() {
        return this.firstName;
    }

    public void setFirstName(String firstName) {
        this.firstName = firstName;
    }

    public String getOrgUnit() {
        return this.orgUnit;
    }

    public void setOrgUnit(String orgUnit) {
        this.orgUnit = orgUnit;
    }

    public String getOrganization() {
        return this.organization;
    }

    public void setOrganization(String organization) {
        this.organization = organization;
    }

    public String getCity() {
        return this.city;
    }

    public void setCity(String city) {
        this.city = city;
    }

    public String getProvince() {
        return this.province;
    }

    public void setProvince(String province) {
        this.province = province;
    }

    public String getCountryCode() {
        return this.countryCode;
    }

    public void setCountryCode(String countryCode) {
        this.countryCode = countryCode;
    }

    public String getCsrName() {
        return this.csrName;
    }

    public void setCsrName(String csrName) {
        this.csrName = csrName;
    }

    public String getCsrPath() {
        return this.csrPath;
    }

    public String getCsrFullPath() throws CertificateException {
        Object fileName = this.csrName;
        if (!((String)fileName).endsWith(".csr")) {
            fileName = (String)fileName + ".csr";
        }
        String dirPath = this.csrPath;
        if (StringUtil.isEmpty((String)fileName)) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.please.insert.csrFileName", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
        if (StringUtil.isEmpty((String)dirPath)) {
            throw new CertificateException(CertificateBundle.message((String)"certificate.please.insert.keyStorePath", (Object[])new Object[0]), CertificateBundle.message((String)"certificate.check.error", (Object[])new Object[0]));
        }
        SecureFileUtil.checkFileNameAndDirValid((String)fileName, (String)dirPath, (String)CertificateBundle.message((String)"certificate.please.insert.csrFileName", (Object[])new Object[0]));
        return Path.of(dirPath, new String[]{fileName}).normalize().toString();
    }

    public void setCsrPath(String csrPath) {
        this.csrPath = csrPath;
    }
}


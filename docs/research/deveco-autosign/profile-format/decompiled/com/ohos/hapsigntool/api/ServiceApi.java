/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.api;

import com.ohos.hapsigntool.entity.Options;

public interface ServiceApi {
    public boolean generateKeyStore(Options var1);

    public boolean generateCsr(Options var1);

    public boolean generateCert(Options var1);

    public boolean generateCA(Options var1);

    public boolean generateAppCert(Options var1);

    public boolean generateProfileCert(Options var1);

    public boolean signProfile(Options var1);

    public boolean verifyProfile(Options var1);

    public boolean signHap(Options var1);

    public boolean verifyHap(Options var1);

    public boolean runReSignEnterpriseApp(Options var1);
}


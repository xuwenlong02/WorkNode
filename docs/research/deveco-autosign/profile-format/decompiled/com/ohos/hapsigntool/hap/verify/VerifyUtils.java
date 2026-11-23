/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntool.hap.verify;

import com.google.gson.JsonSyntaxException;
import com.ohos.hapsigntool.entity.Pair;
import com.ohos.hapsigntool.error.ProfileException;
import com.ohos.hapsigntool.profile.model.Provision;
import com.ohos.hapsigntool.utils.FileUtils;
import com.ohos.hapsigntool.utils.LogUtils;
import java.nio.charset.StandardCharsets;
import java.security.Provider;
import java.security.Security;
import java.security.cert.CertificateException;
import java.util.Collection;
import org.bouncycastle.cert.X509CertificateHolder;
import org.bouncycastle.cms.CMSException;
import org.bouncycastle.cms.CMSSignedData;
import org.bouncycastle.cms.jcajce.JcaSimpleSignerInfoVerifierBuilder;
import org.bouncycastle.jce.provider.BouncyCastleProvider;
import org.bouncycastle.operator.OperatorCreationException;
import org.bouncycastle.util.Store;

public class VerifyUtils {
    private static final LogUtils LOGGER = new LogUtils(VerifyUtils.class);

    private VerifyUtils() {
    }

    public static boolean verifyCmsSignedData(CMSSignedData cmsSignedData) throws CMSException {
        Store<X509CertificateHolder> certs = cmsSignedData.getCertificates();
        return cmsSignedData.verifySignatures(sid -> {
            try {
                Collection collection = certs.getMatches(sid);
                if (collection == null || collection.size() != 1) {
                    throw new OperatorCreationException("No matched cert or more than one matched certs: " + collection);
                }
                X509CertificateHolder cert = (X509CertificateHolder)collection.iterator().next();
                return new JcaSimpleSignerInfoVerifierBuilder().setProvider("BC").build(cert);
            }
            catch (CertificateException e) {
                throw new OperatorCreationException("Failed to verify BC signatures: " + e.getMessage(), e);
            }
        });
    }

    public static Pair<Provision, String> parseProfile(byte[] value) throws ProfileException {
        String profiledContent = null;
        try {
            CMSSignedData cmsSignedData = new CMSSignedData(value);
            Object contentObj = cmsSignedData.getSignedContent().getContent();
            if (!(contentObj instanceof byte[])) {
                throw new ProfileException("Check profile failed, signed profile content is not byte array!");
            }
            profiledContent = new String((byte[])contentObj, StandardCharsets.UTF_8);
        }
        catch (CMSException e) {
            LOGGER.info("profile maybe is not signed");
            profiledContent = new String(value, StandardCharsets.UTF_8);
        }
        try {
            Provision provision = FileUtils.GSON.fromJson(profiledContent, Provision.class);
            if (provision == null) {
                throw new ProfileException("Profile content is empty");
            }
            return Pair.create(provision, profiledContent);
        }
        catch (JsonSyntaxException e) {
            throw new ProfileException("Profile content invalid", e);
        }
        catch (Exception e) {
            throw new ProfileException("Failed to parse profile: " + e.getMessage(), e);
        }
    }

    static {
        Provider bc = Security.getProvider("BC");
        if (bc == null) {
            Security.addProvider(new BouncyCastleProvider());
        }
    }
}


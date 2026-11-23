/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.text.StringUtil
 *  org.apache.http.conn.util.DomainType
 *  org.apache.http.conn.util.InetAddressUtils
 *  org.apache.http.conn.util.PublicSuffixMatcher
 */
package com.huawei.deveco.hos.login.http;

import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.text.StringUtil;
import java.net.InetAddress;
import java.net.UnknownHostException;
import java.security.cert.Certificate;
import java.security.cert.CertificateParsingException;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.NoSuchElementException;
import javax.naming.InvalidNameException;
import javax.naming.NamingException;
import javax.naming.directory.Attribute;
import javax.naming.directory.Attributes;
import javax.naming.ldap.LdapName;
import javax.naming.ldap.Rdn;
import javax.net.ssl.HostnameVerifier;
import javax.net.ssl.SSLException;
import javax.net.ssl.SSLPeerUnverifiedException;
import javax.net.ssl.SSLSession;
import javax.security.auth.x500.X500Principal;
import org.apache.http.conn.util.DomainType;
import org.apache.http.conn.util.InetAddressUtils;
import org.apache.http.conn.util.PublicSuffixMatcher;

public class DefaultX509HostnameVerifier
implements HostnameVerifier {
    private static final Logger LOG = Logger.getInstance(DefaultX509HostnameVerifier.class);
    private final PublicSuffixMatcher publicSuffixMatcher;

    public DefaultX509HostnameVerifier() {
        this(null);
    }

    public DefaultX509HostnameVerifier(PublicSuffixMatcher publicSuffixMatcher) {
        this.publicSuffixMatcher = publicSuffixMatcher;
    }

    private static HostNameType determineHostFormat(String host) {
        if (InetAddressUtils.isIPv4Address((String)host)) {
            return HostNameType.IPV4;
        }
        String hostName = host;
        if (hostName.startsWith("[") && hostName.endsWith("]")) {
            hostName = host.substring(1, host.length() - 1);
        }
        if (InetAddressUtils.isIPv6Address((String)hostName)) {
            return HostNameType.IPV6;
        }
        return HostNameType.DNS;
    }

    static List<SubjectName> getSubjectAltNames(X509Certificate cert) {
        try {
            Collection<List<?>> entries = cert.getSubjectAlternativeNames();
            if (entries == null) {
                return Collections.emptyList();
            }
            ArrayList<SubjectName> result = new ArrayList<SubjectName>();
            for (List<?> entry : entries) {
                Object stringObject;
                Integer type;
                Object integerObject = entry.get(0);
                if (!(integerObject instanceof Integer) || (type = entry.size() >= 2 ? (Integer)integerObject : null) == null || !((stringObject = entry.get(1)) instanceof String)) continue;
                String subjectName = (String)stringObject;
                result.add(new SubjectName(subjectName, type));
            }
            return result;
        }
        catch (CertificateParsingException ignore) {
            return Collections.emptyList();
        }
    }

    static void matchIPAddress(String host, List<SubjectName> subjectAlts) throws SSLException {
        for (int i = 0; i < subjectAlts.size(); ++i) {
            SubjectName subjectAlt = subjectAlts.get(i);
            if (subjectAlt.getType() != SubjectName.sIptype || !host.equals(subjectAlt.getValue())) continue;
            return;
        }
        throw new SSLPeerUnverifiedException("Certificate for <" + host + "> doesn't match any of the subject alternative names: " + String.valueOf(subjectAlts));
    }

    static void matchIPv6Address(String host, List<SubjectName> subjectAlts) throws SSLException {
        String normalisedHost = DefaultX509HostnameVerifier.normaliseAddress(host);
        for (int i = 0; i < subjectAlts.size(); ++i) {
            String normalizedSubjectAlt;
            SubjectName subjectAlt = subjectAlts.get(i);
            if (subjectAlt.getType() != SubjectName.sIptype || !normalisedHost.equals(normalizedSubjectAlt = DefaultX509HostnameVerifier.normaliseAddress(subjectAlt.getValue()))) continue;
            return;
        }
        throw new SSLPeerUnverifiedException("Certificate for <" + host + "> doesn't match any of the subject alternative names: " + String.valueOf(subjectAlts));
    }

    static void matchDNSName(String host, List<SubjectName> subjectAlts, PublicSuffixMatcher publicSuffixMatcher) throws SSLException {
        String normalizedHost = host.toLowerCase(Locale.ROOT);
        for (int i = 0; i < subjectAlts.size(); ++i) {
            String normalizedSubjectAlt;
            SubjectName subjectAlt = subjectAlts.get(i);
            if (subjectAlt.getType() != SubjectName.sDnstype || !DefaultX509HostnameVerifier.matchIdentityStrict(normalizedHost, normalizedSubjectAlt = subjectAlt.getValue().toLowerCase(Locale.ROOT), publicSuffixMatcher)) continue;
            return;
        }
        throw new SSLPeerUnverifiedException("Certificate for <" + host + "> doesn't match any of the subject alternative names: " + String.valueOf(subjectAlts));
    }

    static void matchCN(String host, String cn, PublicSuffixMatcher publicSuffixMatcher) throws SSLException {
        String normalizedCn;
        String normalizedHost = host.toLowerCase(Locale.ROOT);
        if (!DefaultX509HostnameVerifier.matchIdentityStrict(normalizedHost, normalizedCn = cn.toLowerCase(Locale.ROOT), publicSuffixMatcher)) {
            throw new SSLPeerUnverifiedException("Certificate for <" + host + "> doesn't match common name of the certificate subject: " + cn);
        }
    }

    static boolean matchDomainRoot(String host, String domainRoot) {
        if (domainRoot == null) {
            return false;
        }
        return host.endsWith(domainRoot) && (host.length() == domainRoot.length() || host.charAt(host.length() - domainRoot.length() - 1) == '.');
    }

    private static boolean matchIdentity(String host, String identity, PublicSuffixMatcher publicSuffixMatcher, boolean hasStrict) {
        if (publicSuffixMatcher != null && host.contains(".") && !DefaultX509HostnameVerifier.matchDomainRoot(host, publicSuffixMatcher.getDomainRoot(identity, DomainType.ICANN))) {
            return false;
        }
        int asteriskIdx = identity.indexOf(42);
        if (asteriskIdx != -1) {
            String remainder;
            String prefix = identity.substring(0, asteriskIdx);
            String suffix = identity.substring(asteriskIdx + 1);
            if (!prefix.isEmpty() && !host.startsWith(prefix)) {
                return false;
            }
            if (!suffix.isEmpty() && !host.endsWith(suffix)) {
                return false;
            }
            return !hasStrict || !(remainder = host.substring(prefix.length(), host.length() - suffix.length())).contains(".");
        }
        return host.equalsIgnoreCase(identity);
    }

    static boolean matchIdentityStrict(String host, String identity, PublicSuffixMatcher publicSuffixMatcher) {
        return DefaultX509HostnameVerifier.matchIdentity(host, identity, publicSuffixMatcher, true);
    }

    static String extractCN(String subjectPrincipal) throws SSLException {
        if (subjectPrincipal == null) {
            return "";
        }
        try {
            return DefaultX509HostnameVerifier.extractCnMethod(subjectPrincipal);
        }
        catch (InvalidNameException e) {
            throw new SSLException(subjectPrincipal + " is not a valid X500 distinguished name");
        }
    }

    private static String extractCnMethod(String subjectPrincipal) throws InvalidNameException {
        LdapName subjectDN = new LdapName(subjectPrincipal);
        List<Rdn> rdns = subjectDN.getRdns();
        for (int i = rdns.size() - 1; i >= 0; --i) {
            Rdn rds = rdns.get(i);
            Attributes attributes = rds.toAttributes();
            Attribute cn = attributes.get("cn");
            if (cn == null) continue;
            try {
                Object value = cn.get();
                if (value == null) continue;
                return value.toString();
            }
            catch (NoSuchElementException | NamingException ignore) {
                LOG.error(ignore.getMessage());
            }
        }
        return "";
    }

    static String normaliseAddress(String hostname) {
        if (hostname == null) {
            return hostname;
        }
        try {
            InetAddress inetAddress = InetAddress.getByName(hostname);
            return inetAddress.getHostAddress();
        }
        catch (UnknownHostException unexpected) {
            return hostname;
        }
    }

    @Override
    public boolean verify(String hostname, SSLSession session) {
        if (hostname == null || session == null) {
            return false;
        }
        try {
            Certificate[] certificates;
            try {
                certificates = session.getPeerCertificates();
            }
            catch (SSLPeerUnverifiedException e) {
                certificates = new Certificate[]{};
            }
            if (certificates == null || certificates.length == 0) {
                return false;
            }
            this.verifyCertificate(certificates, hostname);
        }
        catch (SSLException e) {
            return false;
        }
        return true;
    }

    private void verifyCertificate(Certificate[] certificates, String hostname) throws SSLException {
        for (Certificate certificate : certificates) {
            if (!(certificate instanceof X509Certificate)) {
                throw new IllegalArgumentException("Certificate file does not contain an X509 certificate");
            }
            Date date = new Date();
            Date notAfter = ((X509Certificate)certificate).getNotAfter();
            Date notBefore = ((X509Certificate)certificate).getNotBefore();
            if (date.after(notAfter) || date.before(notBefore)) {
                throw new IllegalArgumentException("Certificate outDated!");
            }
            this.verify(hostname, (X509Certificate)certificate);
        }
    }

    public void verify(String host, X509Certificate cert) throws SSLException {
        HostNameType hostType = DefaultX509HostnameVerifier.determineHostFormat(host);
        List<SubjectName> subjectAlts = DefaultX509HostnameVerifier.getSubjectAltNames(cert);
        if (subjectAlts != null && !subjectAlts.isEmpty()) {
            switch (hostType.ordinal()) {
                case 0: {
                    DefaultX509HostnameVerifier.matchIPAddress(host, subjectAlts);
                    break;
                }
                case 1: {
                    DefaultX509HostnameVerifier.matchIPv6Address(host, subjectAlts);
                    break;
                }
                default: {
                    DefaultX509HostnameVerifier.matchDNSName(host, subjectAlts, this.publicSuffixMatcher);
                    break;
                }
            }
        } else {
            X500Principal subjectPrincipal = cert.getSubjectX500Principal();
            String cn = DefaultX509HostnameVerifier.extractCN(subjectPrincipal.getName("RFC2253"));
            if (StringUtil.isEmpty((String)cn)) {
                throw new SSLException("Certificate subject for <" + host + "> doesn't contain a common name and does not have alternative names");
            }
            DefaultX509HostnameVerifier.matchCN(host, cn, this.publicSuffixMatcher);
        }
    }

    static enum HostNameType {
        IPV4(7),
        IPV6(7),
        DNS(2);

        final int subjectType;

        private HostNameType(int subjectType) {
            this.subjectType = subjectType;
        }
    }

    static class SubjectName {
        static int sDnstype = 2;
        static int sIptype = 7;
        private String value;
        private int type;

        public SubjectName(String value, int type) {
            this.value = value;
            this.type = type;
        }

        public int getType() {
            return this.type;
        }

        public void setType(int type) {
            this.type = type;
        }

        public String getValue() {
            return this.value;
        }

        public void setValue(String value) {
            this.value = value;
        }
    }
}


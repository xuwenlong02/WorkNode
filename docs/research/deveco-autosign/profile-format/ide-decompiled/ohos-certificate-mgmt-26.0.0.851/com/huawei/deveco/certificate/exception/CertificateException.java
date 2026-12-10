/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.certificate.exception;

public class CertificateException
extends Exception {
    private static final long serialVersionUID = 2773884433108192872L;
    private final String title;

    public CertificateException(String message, String title) {
        super(message);
        this.title = title;
    }

    public String getTitle() {
        return this.title;
    }
}


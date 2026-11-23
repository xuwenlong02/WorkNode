/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.http.client.methods.HttpEntityEnclosingRequestBase
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.service;

import java.net.URI;
import org.apache.http.client.methods.HttpEntityEnclosingRequestBase;

public class HttpDeleteEntity
extends HttpEntityEnclosingRequestBase {
    private static final String METHOD_NAME = "DELETE";

    public HttpDeleteEntity(String uri) {
        this.setURI(URI.create(uri));
    }

    public String getMethod() {
        return METHOD_NAME;
    }
}


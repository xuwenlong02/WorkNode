/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.utils;

import java.util.Set;

public enum ProjectBundleType {
    APP("app"),
    SHARED("shared"),
    APP_SERVICE("appService"),
    APP_PLUGIN("appPlugin"),
    ATOMIC_SERVICE("atomicService");

    public static final Set<String> NEW_APP_ID_APPLICATION_BUNDLE_TYPES;
    private final String bundleTypeInSDK;

    private ProjectBundleType(String bundleTypeInSDK) {
        this.bundleTypeInSDK = bundleTypeInSDK;
    }

    public String getBundleTypeInSDK() {
        return this.bundleTypeInSDK;
    }

    static {
        NEW_APP_ID_APPLICATION_BUNDLE_TYPES = Set.of(ProjectBundleType.APP.bundleTypeInSDK, ProjectBundleType.SHARED.bundleTypeInSDK, ProjectBundleType.APP_SERVICE.bundleTypeInSDK);
    }
}


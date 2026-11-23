/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.resignature;

public class ReSignCefConstant {
    public static final String EVENT_START_RESIGN = "StartResign";
    public static final String EVENT_QUERY_RESIGN_STATUS = "QueryResignStatus";
    public static final String EVENT_CANCEL_RESIGN = "CancelResign";
    public static final String SUCCESS_RESULT = "success";
    public static final String FAILED_RESULT = "failed";
    public static final int SUCCESS_STATE = 0;
    public static final int RE_SIGN_STATE = 1;
    public static final int UPLOAD_APP_STATE = 2;
    public static final int UPLOAD_SYMBOL_STATE = 3;
    public static final int TEST_ONLY = 3;
    public static final int TEST_AND_PUBLISH = 4;
    public static final String AUTO_RESIGN = "auto";
    public static final String MANUAL_RESIGN = "manual";

    private ReSignCefConstant() {
    }
}


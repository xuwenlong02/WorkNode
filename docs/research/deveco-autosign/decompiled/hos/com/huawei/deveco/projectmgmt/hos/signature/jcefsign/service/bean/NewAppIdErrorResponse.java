/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public class NewAppIdErrorResponse {
    private List<String> errorActions;
    private String errorMessage;

    public NewAppIdErrorResponse(String errorMessage, Object ... errorActions) {
        this.errorMessage = errorMessage;
        this.errorActions = new ArrayList<String>();
        Arrays.stream(errorActions).forEach(e -> this.errorActions.add(e.toString()));
    }

    public List<String> getErrorActions() {
        return this.errorActions;
    }

    public void setErrorActions(List<String> errorActions) {
        this.errorActions = errorActions;
    }

    public String getErrorMessage() {
        return this.errorMessage;
    }

    public void setErrorMessage(String errorMessage) {
        this.errorMessage = errorMessage;
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.progress.ProgressIndicator
 */
package com.huawei.deveco.screenmirroring.service.task;

import com.intellij.openapi.progress.ProgressIndicator;

public class TaskHandle {
    private volatile ProgressIndicator indicator;

    void bind(ProgressIndicator indicator) {
        this.indicator = indicator;
    }

    public void cancel() {
        if (this.indicator != null) {
            this.indicator.cancel();
        }
    }

    public boolean isCanceled() {
        return this.indicator != null && this.indicator.isCanceled();
    }
}


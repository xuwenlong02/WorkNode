/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.progress.ProgressIndicator
 */
package com.huawei.deveco.screenmirroring.service.task;

import com.intellij.openapi.progress.ProgressIndicator;

public abstract class BackgroundTask {
    public abstract void run(ProgressIndicator var1);

    public void onSuccess() {
    }

    public void onError(Throwable t) {
    }

    public void onCancel() {
    }

    public String getTitle() {
        return "Background Task";
    }

    public boolean isCancellable() {
        return true;
    }
}


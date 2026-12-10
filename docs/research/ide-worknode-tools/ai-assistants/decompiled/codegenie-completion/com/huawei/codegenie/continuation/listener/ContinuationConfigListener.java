/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.util.messages.Topic
 */
package com.huawei.codegenie.continuation.listener;

import com.intellij.util.messages.Topic;

public interface ContinuationConfigListener {
    public static final Topic<ContinuationConfigListener> TOPIC = Topic.create((String)"Topic.ContinuationConfigListener", ContinuationConfigListener.class);

    public void modelId(String var1, String var2);
}


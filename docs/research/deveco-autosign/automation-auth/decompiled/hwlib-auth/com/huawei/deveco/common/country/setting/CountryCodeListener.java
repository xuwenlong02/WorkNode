/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.util.messages.Topic
 *  com.intellij.util.messages.Topic$ProjectLevel
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.common.country.setting;

import com.intellij.util.messages.Topic;
import org.jetbrains.annotations.NotNull;

public interface CountryCodeListener {
    @Topic.ProjectLevel
    public static final Topic<CountryCodeListener> TOPIC = new Topic("CountryCodeListener", CountryCodeListener.class);

    public void countryCodeChanged(@NotNull String var1);
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.annotations.concurrency.UiThread
 *  com.intellij.util.messages.Topic
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.idea.streaming;

import com.android.annotations.concurrency.UiThread;
import com.android.tools.idea.streaming.DeviceMirroringSettings;
import com.intellij.util.messages.Topic;
import java.util.EventListener;
import org.jetbrains.annotations.NotNull;

public interface DeviceMirroringSettingsListener
extends EventListener {
    public static final Topic<DeviceMirroringSettingsListener> TOPIC = Topic.create((String)"Device mirroring settings", DeviceMirroringSettingsListener.class);

    @UiThread
    public void settingsChanged(@NotNull DeviceMirroringSettings var1);
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.codeWithMe.ClientId
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 */
package com.android.studio.ml.bot.configuration;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.bot.configuration.StudioBotAppSettings;
import com.android.studio.ml.bot.configuration.StudioBotAppSettingsKt;
import com.android.tools.idea.studiobot.configuration.ContextSharingSettingsProvider;
import com.intellij.codeWithMe.ClientId;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.project.Project;
import kotlin.Metadata;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0007\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0010\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u0007H\u0016\u00a8\u0006\b"}, d2={"Lcom/android/studio/ml/bot/configuration/ContextSharingSettingsProviderImpl;", "Lcom/android/tools/idea/studiobot/configuration/ContextSharingSettingsProvider;", "<init>", "()V", "isContextSharingAllowed", "", "project", "Lcom/intellij/openapi/project/Project;", "aiplugin.core.aicore"})
@StabilityInferred(parameters=1)
@SourceDebugExtension(value={"SMAP\nContextSharingSettingsProviderImpl.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ContextSharingSettingsProviderImpl.kt\ncom/android/studio/ml/bot/configuration/ContextSharingSettingsProviderImpl\n+ 2 service.kt\ncom/intellij/openapi/components/ServiceKt\n*L\n1#1,25:1\n42#2,3:26\n*S KotlinDebug\n*F\n+ 1 ContextSharingSettingsProviderImpl.kt\ncom/android/studio/ml/bot/configuration/ContextSharingSettingsProviderImpl\n*L\n23#1:26,3\n*E\n"})
public final class ContextSharingSettingsProviderImpl
implements ContextSharingSettingsProvider {
    public static final int $stable;

    @Override
    public boolean isContextSharingAllowed(@NotNull Project project2) {
        Intrinsics.checkNotNullParameter((Object)project2, (String)"project");
        boolean $i$f$service = false;
        Class<StudioBotAppSettings> serviceClass$iv = StudioBotAppSettings.class;
        Object object = ApplicationManager.getApplication().getService(serviceClass$iv);
        if (object == null) {
            throw new RuntimeException("Cannot find service " + serviceClass$iv.getName() + " (classloader=" + serviceClass$iv.getClassLoader() + ", client=" + ClientId.Companion.getCurrentOrNull() + ')');
        }
        return StudioBotAppSettingsKt.isContextSharingEnabled$default((StudioBotAppSettings)object, project2, null, null, null, false, 30, null);
    }
}


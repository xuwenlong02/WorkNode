/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.collections.SetsKt
 *  org.jetbrains.annotations.NotNull
 */
package com.android.studio.ml.backends.anthropic;

import com.android.tools.idea.studiobot.MimeType;
import java.util.Set;
import kotlin.Metadata;
import kotlin.collections.SetsKt;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000\u0014\n\u0000\n\u0002\u0010\"\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\b\n\u0000\"\u0017\u0010\u0000\u001a\b\u0012\u0004\u0012\u00020\u00020\u0001\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0003\u0010\u0004\"\u000e\u0010\u0005\u001a\u00020\u0006X\u0082T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0007"}, d2={"supportedImageMimeTypes", "", "Lcom/android/tools/idea/studiobot/MimeType;", "getSupportedImageMimeTypes", "()Ljava/util/Set;", "INPUT_TOKEN_LIMIT", "", "aiplugin.backends.third-party"})
public final class AnthropicChatModelProviderKt {
    @NotNull
    private static final Set<MimeType> supportedImageMimeTypes;
    private static final int INPUT_TOKEN_LIMIT = 200000;

    @NotNull
    public static final Set<MimeType> getSupportedImageMimeTypes() {
        return supportedImageMimeTypes;
    }

    static {
        Object[] objectArray = new MimeType[]{MimeType.box-impl(MimeType.Companion.getJPEG-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getPNG-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getWEBP-i_3W7CY())};
        supportedImageMimeTypes = SetsKt.setOf((Object[])objectArray);
    }
}


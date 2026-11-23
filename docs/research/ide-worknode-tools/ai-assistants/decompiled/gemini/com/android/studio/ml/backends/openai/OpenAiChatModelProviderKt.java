/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.openai.models.models.Model
 *  kotlin.Metadata
 *  kotlin.collections.SetsKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlinx.datetime.Instant
 *  kotlinx.datetime.Instant$Companion
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.backends.openai;

import com.android.tools.idea.studiobot.MimeType;
import com.openai.models.models.Model;
import java.util.Set;
import kotlin.Metadata;
import kotlin.collections.SetsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlinx.datetime.Instant;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000\u0016\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\"\n\u0002\u0018\u0002\n\u0000\u001a\u000e\u0010\u0000\u001a\u0004\u0018\u00010\u0001*\u00020\u0002H\u0000\"\u0014\u0010\u0003\u001a\b\u0012\u0004\u0012\u00020\u00050\u0004X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0006"}, d2={"getModelCreatedOrDefault", "Lkotlinx/datetime/Instant;", "Lcom/openai/models/models/Model;", "SUPPORTED_BLOB_TYPES", "", "Lcom/android/tools/idea/studiobot/MimeType;", "aiplugin.backends.third-party"})
public final class OpenAiChatModelProviderKt {
    @NotNull
    private static final Set<MimeType> SUPPORTED_BLOB_TYPES;

    @Nullable
    public static final Instant getModelCreatedOrDefault(@NotNull Model $this$getModelCreatedOrDefault) {
        Intrinsics.checkNotNullParameter((Object)$this$getModelCreatedOrDefault, (String)"<this>");
        if ($this$getModelCreatedOrDefault._created().isNull() || $this$getModelCreatedOrDefault._created().isMissing()) {
            return null;
        }
        return Instant.Companion.fromEpochSeconds$default((Instant.Companion)Instant.Companion, (long)$this$getModelCreatedOrDefault.created(), (long)0L, (int)2, null);
    }

    public static final /* synthetic */ Set access$getSUPPORTED_BLOB_TYPES$p() {
        return SUPPORTED_BLOB_TYPES;
    }

    static {
        Object[] objectArray = new MimeType[]{MimeType.box-impl(MimeType.Companion.getJPEG-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getPNG-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getWEBP-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getHEIF-i_3W7CY()), MimeType.box-impl(MimeType.Companion.getHEIC-i_3W7CY())};
        SUPPORTED_BLOB_TYPES = SetsKt.setOf((Object[])objectArray);
    }
}


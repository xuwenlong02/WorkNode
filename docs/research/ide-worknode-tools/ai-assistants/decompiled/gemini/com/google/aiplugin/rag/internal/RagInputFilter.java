/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.fileTypes.FileType
 *  com.intellij.openapi.vfs.limits.FileSizeLimit
 *  com.intellij.util.ThreeState
 *  com.intellij.util.indexing.IndexedFile
 *  com.intellij.util.indexing.hints.BaseFileTypeInputFilter
 *  com.intellij.util.indexing.hints.FileTypeSubstitutionStrategy
 *  kotlin.Metadata
 *  kotlin.Unit
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.jetbrains.annotations.TestOnly
 */
package com.google.aiplugin.rag.internal;

import com.google.aiplugin.rag.internal.RagIndexerUtilsKt;
import com.intellij.openapi.fileTypes.FileType;
import com.intellij.openapi.vfs.limits.FileSizeLimit;
import com.intellij.util.ThreeState;
import com.intellij.util.indexing.IndexedFile;
import com.intellij.util.indexing.hints.BaseFileTypeInputFilter;
import com.intellij.util.indexing.hints.FileTypeSubstitutionStrategy;
import kotlin.Metadata;
import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.jetbrains.annotations.TestOnly;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00008\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0010\u000b\n\u0002\b\u0003\n\u0002\u0010\u0000\n\u0002\b\u0005\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\u0018\u00002\u00020\u0001B\u0015\u0012\f\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003\u00a2\u0006\u0004\b\u0005\u0010\u0006J\b\u0010\r\u001a\u00020\u000eH\u0007J\u0010\u0010\u000f\u001a\u00020\u00102\u0006\u0010\u0011\u001a\u00020\u0012H\u0016J\u0010\u0010\u0013\u001a\u00020\u00042\u0006\u0010\u0014\u001a\u00020\u0015H\u0016R\u0014\u0010\u0002\u001a\b\u0012\u0004\u0012\u00020\u00040\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0007\u001a\u00020\bX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0012\u0010\t\u001a\u0004\u0018\u00010\u0004X\u0082\u000e\u00a2\u0006\u0004\n\u0002\u0010\nR\u0014\u0010\u000b\u001a\u00020\u00048BX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b\u000b\u0010\f\u00a8\u0006\u0016"}, d2={"Lcom/google/aiplugin/rag/internal/RagInputFilter;", "Lcom/intellij/util/indexing/hints/BaseFileTypeInputFilter;", "enable", "Lkotlin/Function0;", "", "<init>", "(Lkotlin/jvm/functions/Function0;)V", "lock", "", "_isEnabled", "Ljava/lang/Boolean;", "isEnabled", "()Z", "resetFilterState", "", "acceptFileType", "Lcom/intellij/util/ThreeState;", "fileType", "Lcom/intellij/openapi/fileTypes/FileType;", "slowPathIfFileTypeHintUnsure", "file", "Lcom/intellij/util/indexing/IndexedFile;", "aiplugin.rag.indexer"})
@SourceDebugExtension(value={"SMAP\nRagInputFilter.kt\nKotlin\n*S Kotlin\n*F\n+ 1 RagInputFilter.kt\ncom/google/aiplugin/rag/internal/RagInputFilter\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,70:1\n1#2:71\n*E\n"})
public final class RagInputFilter
extends BaseFileTypeInputFilter {
    @NotNull
    private final Function0<Boolean> enable;
    @NotNull
    private final Object lock;
    @Nullable
    private volatile Boolean _isEnabled;

    public RagInputFilter(@NotNull Function0<Boolean> enable) {
        Intrinsics.checkNotNullParameter(enable, (String)"enable");
        super(FileTypeSubstitutionStrategy.AFTER_SUBSTITUTION);
        this.enable = enable;
        this.lock = new Object();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * WARNING - void declaration
     */
    private final boolean isEnabled() {
        Boolean bl = this._isEnabled;
        if (bl != null) {
            boolean it = bl;
            boolean bl2 = false;
            return it;
        }
        Object object = this.lock;
        synchronized (object) {
            block5: {
                void var3_4;
                boolean bl3 = false;
                Boolean bl4 = this._isEnabled;
                if (bl4 == null) break block5;
                boolean it = bl4;
                boolean bl5 = false;
                void var7_8 = var3_4;
                return (boolean)var7_8;
            }
            boolean enabled = (Boolean)this.enable.invoke();
            this._isEnabled = enabled;
            boolean bl6 = enabled;
            return bl6;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    @TestOnly
    public final void resetFilterState() {
        Object object = this.lock;
        synchronized (object) {
            boolean bl = false;
            this._isEnabled = null;
            Unit unit = Unit.INSTANCE;
        }
    }

    @NotNull
    public ThreeState acceptFileType(@NotNull FileType fileType) {
        Intrinsics.checkNotNullParameter((Object)fileType, (String)"fileType");
        return !this.isEnabled() ? ThreeState.NO : (fileType.isBinary() ? ThreeState.NO : ThreeState.UNSURE);
    }

    public boolean slowPathIfFileTypeHintUnsure(@NotNull IndexedFile file2) {
        Intrinsics.checkNotNullParameter((Object)file2, (String)"file");
        if (file2.getFile().getLength() > (long)FileSizeLimit.Companion.getDefaultIntellisenseLimit()) {
            return false;
        }
        return RagIndexerUtilsKt.shouldBeIndexedForRag(file2);
    }
}


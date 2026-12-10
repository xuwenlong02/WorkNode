/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.enums.EnumEntries
 *  kotlin.enums.EnumEntriesKt
 *  org.jetbrains.annotations.NotNull
 */
package com.google.studiobot.agentsdk.permissions;

import kotlin.Metadata;
import kotlin.enums.EnumEntries;
import kotlin.enums.EnumEntriesKt;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0012\n\u0002\u0018\u0002\n\u0002\u0010\u0010\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0007\b\u0086\u0081\u0002\u0018\u00002\b\u0012\u0004\u0012\u00020\u00000\u0001B\u0011\b\u0002\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0006\u0010\u0007j\u0002\b\bj\u0002\b\t\u00a8\u0006\n"}, d2={"Lcom/google/studiobot/agentsdk/permissions/ExcludeFileName;", "", "fileName", "", "<init>", "(Ljava/lang/String;ILjava/lang/String;)V", "getFileName", "()Ljava/lang/String;", "AIEXCLUDE", "GITIGNORE", "aiplugin.v2.agent-runtime"})
public final class ExcludeFileName
extends Enum<ExcludeFileName> {
    @NotNull
    private final String fileName;
    public static final /* enum */ ExcludeFileName AIEXCLUDE = new ExcludeFileName(".aiexclude");
    public static final /* enum */ ExcludeFileName GITIGNORE = new ExcludeFileName(".gitignore");
    private static final /* synthetic */ ExcludeFileName[] $VALUES;
    private static final /* synthetic */ EnumEntries $ENTRIES;

    private ExcludeFileName(String fileName) {
        this.fileName = fileName;
    }

    @NotNull
    public final String getFileName() {
        return this.fileName;
    }

    public static ExcludeFileName[] values() {
        return (ExcludeFileName[])$VALUES.clone();
    }

    public static ExcludeFileName valueOf(String value) {
        return Enum.valueOf(ExcludeFileName.class, value);
    }

    @NotNull
    public static EnumEntries<ExcludeFileName> getEntries() {
        return $ENTRIES;
    }

    static {
        $VALUES = excludeFileNameArray = new ExcludeFileName[]{ExcludeFileName.AIEXCLUDE, ExcludeFileName.GITIGNORE};
        $ENTRIES = EnumEntriesKt.enumEntries((Enum[])$VALUES);
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.google.aiplugin.agents.tools.write;

import com.google.aiplugin.agents.tools.write.MatchInfo;
import com.google.aiplugin.agents.tools.write.ReplacementChunk;
import com.google.aiplugin.agents.tools.write.ReplacementErrorType;
import kotlin.Metadata;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00002\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\b\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0002\b!\n\u0002\u0010\u000e\n\u0000\b\u0086\b\u0018\u00002\u00020\u0001BA\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0005\u0012\n\b\u0002\u0010\u0007\u001a\u0004\u0018\u00010\b\u0012\b\b\u0002\u0010\t\u001a\u00020\n\u0012\n\b\u0002\u0010\u000b\u001a\u0004\u0018\u00010\f\u00a2\u0006\u0004\b\r\u0010\u000eJ\t\u0010#\u001a\u00020\u0003H\u00c6\u0003J\t\u0010$\u001a\u00020\u0005H\u00c6\u0003J\t\u0010%\u001a\u00020\u0005H\u00c6\u0003J\u000b\u0010&\u001a\u0004\u0018\u00010\bH\u00c6\u0003J\t\u0010'\u001a\u00020\nH\u00c6\u0003J\u000b\u0010(\u001a\u0004\u0018\u00010\fH\u00c6\u0003JI\u0010)\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\b\b\u0002\u0010\u0004\u001a\u00020\u00052\b\b\u0002\u0010\u0006\u001a\u00020\u00052\n\b\u0002\u0010\u0007\u001a\u0004\u0018\u00010\b2\b\b\u0002\u0010\t\u001a\u00020\n2\n\b\u0002\u0010\u000b\u001a\u0004\u0018\u00010\fH\u00c6\u0001J\u0014\u0010*\u001a\u00020\n2\b\u0010+\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010,\u001a\u00020\u0005H\u00d6\u0081\u0004J\n\u0010-\u001a\u00020.H\u00d6\u0081\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000f\u0010\u0010R\u001a\u0010\u0004\u001a\u00020\u0005X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u0011\u0010\u0012\"\u0004\b\u0013\u0010\u0014R\u001a\u0010\u0006\u001a\u00020\u0005X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u0015\u0010\u0012\"\u0004\b\u0016\u0010\u0014R\u001c\u0010\u0007\u001a\u0004\u0018\u00010\bX\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u0017\u0010\u0018\"\u0004\b\u0019\u0010\u001aR\u001a\u0010\t\u001a\u00020\nX\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u001b\u0010\u001c\"\u0004\b\u001d\u0010\u001eR\u001c\u0010\u000b\u001a\u0004\u0018\u00010\fX\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u001f\u0010 \"\u0004\b!\u0010\"\u00a8\u0006/"}, d2={"Lcom/google/aiplugin/agents/tools/write/ReplacementChunkInfo;", "", "originalChunk", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunk;", "validStartLine", "", "validEndLine", "matchInfo", "Lcom/google/aiplugin/agents/tools/write/MatchInfo;", "useGlobalMatch", "", "errorType", "Lcom/google/aiplugin/agents/tools/write/ReplacementErrorType;", "<init>", "(Lcom/google/aiplugin/agents/tools/write/ReplacementChunk;IILcom/google/aiplugin/agents/tools/write/MatchInfo;ZLcom/google/aiplugin/agents/tools/write/ReplacementErrorType;)V", "getOriginalChunk", "()Lcom/google/aiplugin/agents/tools/write/ReplacementChunk;", "getValidStartLine", "()I", "setValidStartLine", "(I)V", "getValidEndLine", "setValidEndLine", "getMatchInfo", "()Lcom/google/aiplugin/agents/tools/write/MatchInfo;", "setMatchInfo", "(Lcom/google/aiplugin/agents/tools/write/MatchInfo;)V", "getUseGlobalMatch", "()Z", "setUseGlobalMatch", "(Z)V", "getErrorType", "()Lcom/google/aiplugin/agents/tools/write/ReplacementErrorType;", "setErrorType", "(Lcom/google/aiplugin/agents/tools/write/ReplacementErrorType;)V", "component1", "component2", "component3", "component4", "component5", "component6", "copy", "equals", "other", "hashCode", "toString", "", "aiplugin.agents.agents-core"})
public final class ReplacementChunkInfo {
    @NotNull
    private final ReplacementChunk originalChunk;
    private int validStartLine;
    private int validEndLine;
    @Nullable
    private MatchInfo matchInfo;
    private boolean useGlobalMatch;
    @Nullable
    private ReplacementErrorType errorType;

    public ReplacementChunkInfo(@NotNull ReplacementChunk originalChunk, int validStartLine, int validEndLine, @Nullable MatchInfo matchInfo, boolean useGlobalMatch, @Nullable ReplacementErrorType errorType) {
        Intrinsics.checkNotNullParameter((Object)originalChunk, (String)"originalChunk");
        this.originalChunk = originalChunk;
        this.validStartLine = validStartLine;
        this.validEndLine = validEndLine;
        this.matchInfo = matchInfo;
        this.useGlobalMatch = useGlobalMatch;
        this.errorType = errorType;
    }

    public /* synthetic */ ReplacementChunkInfo(ReplacementChunk replacementChunk, int n, int n2, MatchInfo matchInfo, boolean bl, ReplacementErrorType replacementErrorType, int n3, DefaultConstructorMarker defaultConstructorMarker) {
        if ((n3 & 8) != 0) {
            matchInfo = null;
        }
        if ((n3 & 0x10) != 0) {
            bl = false;
        }
        if ((n3 & 0x20) != 0) {
            replacementErrorType = null;
        }
        this(replacementChunk, n, n2, matchInfo, bl, replacementErrorType);
    }

    @NotNull
    public final ReplacementChunk getOriginalChunk() {
        return this.originalChunk;
    }

    public final int getValidStartLine() {
        return this.validStartLine;
    }

    public final void setValidStartLine(int n) {
        this.validStartLine = n;
    }

    public final int getValidEndLine() {
        return this.validEndLine;
    }

    public final void setValidEndLine(int n) {
        this.validEndLine = n;
    }

    @Nullable
    public final MatchInfo getMatchInfo() {
        return this.matchInfo;
    }

    public final void setMatchInfo(@Nullable MatchInfo matchInfo) {
        this.matchInfo = matchInfo;
    }

    public final boolean getUseGlobalMatch() {
        return this.useGlobalMatch;
    }

    public final void setUseGlobalMatch(boolean bl) {
        this.useGlobalMatch = bl;
    }

    @Nullable
    public final ReplacementErrorType getErrorType() {
        return this.errorType;
    }

    public final void setErrorType(@Nullable ReplacementErrorType replacementErrorType) {
        this.errorType = replacementErrorType;
    }

    @NotNull
    public final ReplacementChunk component1() {
        return this.originalChunk;
    }

    public final int component2() {
        return this.validStartLine;
    }

    public final int component3() {
        return this.validEndLine;
    }

    @Nullable
    public final MatchInfo component4() {
        return this.matchInfo;
    }

    public final boolean component5() {
        return this.useGlobalMatch;
    }

    @Nullable
    public final ReplacementErrorType component6() {
        return this.errorType;
    }

    @NotNull
    public final ReplacementChunkInfo copy(@NotNull ReplacementChunk originalChunk, int validStartLine, int validEndLine, @Nullable MatchInfo matchInfo, boolean useGlobalMatch, @Nullable ReplacementErrorType errorType) {
        Intrinsics.checkNotNullParameter((Object)originalChunk, (String)"originalChunk");
        return new ReplacementChunkInfo(originalChunk, validStartLine, validEndLine, matchInfo, useGlobalMatch, errorType);
    }

    public static /* synthetic */ ReplacementChunkInfo copy$default(ReplacementChunkInfo replacementChunkInfo, ReplacementChunk replacementChunk, int n, int n2, MatchInfo matchInfo, boolean bl, ReplacementErrorType replacementErrorType, int n3, Object object) {
        if ((n3 & 1) != 0) {
            replacementChunk = replacementChunkInfo.originalChunk;
        }
        if ((n3 & 2) != 0) {
            n = replacementChunkInfo.validStartLine;
        }
        if ((n3 & 4) != 0) {
            n2 = replacementChunkInfo.validEndLine;
        }
        if ((n3 & 8) != 0) {
            matchInfo = replacementChunkInfo.matchInfo;
        }
        if ((n3 & 0x10) != 0) {
            bl = replacementChunkInfo.useGlobalMatch;
        }
        if ((n3 & 0x20) != 0) {
            replacementErrorType = replacementChunkInfo.errorType;
        }
        return replacementChunkInfo.copy(replacementChunk, n, n2, matchInfo, bl, replacementErrorType);
    }

    @NotNull
    public String toString() {
        return "ReplacementChunkInfo(originalChunk=" + this.originalChunk + ", validStartLine=" + this.validStartLine + ", validEndLine=" + this.validEndLine + ", matchInfo=" + this.matchInfo + ", useGlobalMatch=" + this.useGlobalMatch + ", errorType=" + this.errorType + ")";
    }

    public int hashCode() {
        int result2 = this.originalChunk.hashCode();
        result2 = result2 * 31 + Integer.hashCode(this.validStartLine);
        result2 = result2 * 31 + Integer.hashCode(this.validEndLine);
        result2 = result2 * 31 + (this.matchInfo == null ? 0 : this.matchInfo.hashCode());
        result2 = result2 * 31 + Boolean.hashCode(this.useGlobalMatch);
        result2 = result2 * 31 + (this.errorType == null ? 0 : this.errorType.hashCode());
        return result2;
    }

    public boolean equals(@Nullable Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof ReplacementChunkInfo)) {
            return false;
        }
        ReplacementChunkInfo replacementChunkInfo = (ReplacementChunkInfo)other;
        if (!Intrinsics.areEqual((Object)this.originalChunk, (Object)replacementChunkInfo.originalChunk)) {
            return false;
        }
        if (this.validStartLine != replacementChunkInfo.validStartLine) {
            return false;
        }
        if (this.validEndLine != replacementChunkInfo.validEndLine) {
            return false;
        }
        if (!Intrinsics.areEqual((Object)this.matchInfo, (Object)replacementChunkInfo.matchInfo)) {
            return false;
        }
        if (this.useGlobalMatch != replacementChunkInfo.useGlobalMatch) {
            return false;
        }
        return this.errorType == replacementChunkInfo.errorType;
    }
}


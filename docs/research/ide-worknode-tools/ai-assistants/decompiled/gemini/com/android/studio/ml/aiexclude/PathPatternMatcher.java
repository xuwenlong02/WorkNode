/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.openapi.diagnostic.Logger
 *  kotlin.Metadata
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.Regex
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 */
package com.android.studio.ml.aiexclude;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.studio.ml.aiexclude.ExcludePattern;
import com.intellij.openapi.diagnostic.Logger;
import kotlin.Metadata;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.Regex;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0007\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\b\u00c7\u0002\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0016\u0010\f\u001a\u00020\r2\u0006\u0010\u000e\u001a\u00020\u00052\u0006\u0010\u000f\u001a\u00020\u0010J\u0018\u0010\u0011\u001a\u00020\r2\u0006\u0010\u000e\u001a\u00020\u00052\u0006\u0010\u000f\u001a\u00020\u0010H\u0002R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0007\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\b\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\t\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\n\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u000b\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0012"}, d2={"Lcom/android/studio/ml/aiexclude/PathPatternMatcher;", "", "<init>", "()V", "PATH_SEPARATOR", "", "STAR", "STAR_REGEX_STRING", "DOUBLE_STAR_REGEX_STRING", "DOUBLE_STAR_MIDDLE_OF_PATH_REGEX_STRING", "DOUBLE_STAR_START_OF_PATH_REGEX_STRING", "DOUBLE_STAR_END_OF_PATH_REGEX_STRING", "matches", "", "absolutePath", "excludePattern", "Lcom/android/studio/ml/aiexclude/ExcludePattern;", "_matches", "aiplugin.core.aicore"})
@StabilityInferred(parameters=1)
@SourceDebugExtension(value={"SMAP\nPathPatternMatcher.kt\nKotlin\n*S Kotlin\n*F\n+ 1 PathPatternMatcher.kt\ncom/android/studio/ml/aiexclude/PathPatternMatcher\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 3 logger.kt\ncom/intellij/openapi/diagnostic/LoggerKt\n*L\n1#1,97:1\n1#2:98\n23#3:99\n*S KotlinDebug\n*F\n+ 1 PathPatternMatcher.kt\ncom/android/studio/ml/aiexclude/PathPatternMatcher\n*L\n92#1:99\n*E\n"})
public final class PathPatternMatcher {
    @NotNull
    public static final PathPatternMatcher INSTANCE = new PathPatternMatcher();
    @NotNull
    private static final String PATH_SEPARATOR = "/";
    @NotNull
    private static final String STAR = String.valueOf("REGEX_STAR".hashCode());
    @NotNull
    private static final String STAR_REGEX_STRING = "[^/]" + STAR;
    @NotNull
    private static final String DOUBLE_STAR_REGEX_STRING = "." + STAR;
    @NotNull
    private static final String DOUBLE_STAR_MIDDLE_OF_PATH_REGEX_STRING = "(/." + STAR + ")?/";
    @NotNull
    private static final String DOUBLE_STAR_START_OF_PATH_REGEX_STRING = "(." + STAR + "/)?";
    @NotNull
    private static final String DOUBLE_STAR_END_OF_PATH_REGEX_STRING = "/(." + STAR + ")?";
    public static final int $stable;

    private PathPatternMatcher() {
    }

    public final boolean matches(@NotNull String absolutePath, @NotNull ExcludePattern excludePattern) {
        Intrinsics.checkNotNullParameter((Object)absolutePath, (String)"absolutePath");
        Intrinsics.checkNotNullParameter((Object)excludePattern, (String)"excludePattern");
        return this._matches(absolutePath, excludePattern) || (!StringsKt.endsWith$default((String)excludePattern.getPattern(), (String)PATH_SEPARATOR, (boolean)false, (int)2, null) ? this._matches(absolutePath, ExcludePattern.copy$default(excludePattern, null, excludePattern.getPattern() + PATH_SEPARATOR, false, 5, null)) : false);
    }

    private final boolean _matches(String absolutePath, ExcludePattern excludePattern) {
        boolean bl;
        boolean isRelative;
        String pattern = excludePattern.getPattern();
        String directory = excludePattern.getDirectory();
        int n = StringsKt.indexOf$default((CharSequence)pattern, (String)PATH_SEPARATOR, (int)0, (boolean)false, (int)6, null);
        boolean bl2 = isRelative = n != -1 && n != pattern.length() - 1;
        if (StringsKt.startsWith$default((String)pattern, (String)PATH_SEPARATOR, (boolean)false, (int)2, null)) {
            pattern = StringsKt.drop((String)pattern, (int)1);
        }
        if (!StringsKt.startsWith$default((String)absolutePath, (String)(directory + PATH_SEPARATOR), (boolean)false, (int)2, null)) {
            return false;
        }
        String pathToMatch = StringsKt.removePrefix((String)absolutePath, (CharSequence)(directory + PATH_SEPARATOR));
        try {
            Object it = pattern;
            boolean bl3 = false;
            it = StringsKt.endsWith$default((String)it, (String)PATH_SEPARATOR, (boolean)false, (int)2, null) ? (String)it + "**" : it;
            boolean bl4 = false;
            String string = StringsKt.replace$default((String)StringsKt.replace$default((String)StringsKt.replace$default((String)StringsKt.replace$default((String)StringsKt.replace$default((String)StringsKt.replace$default((String)StringsKt.replace$default((String)(isRelative ? it : "**/" + (String)it), (String)".", (String)"\\.", (boolean)false, (int)4, null), (String)"/**/", (String)DOUBLE_STAR_MIDDLE_OF_PATH_REGEX_STRING, (boolean)false, (int)4, null), (String)"/**", (String)DOUBLE_STAR_END_OF_PATH_REGEX_STRING, (boolean)false, (int)4, null), (String)"**/", (String)DOUBLE_STAR_START_OF_PATH_REGEX_STRING, (boolean)false, (int)4, null), (String)"**", (String)DOUBLE_STAR_REGEX_STRING, (boolean)false, (int)4, null), (String)"*", (String)STAR_REGEX_STRING, (boolean)false, (int)4, null), (String)STAR, (String)"*", (boolean)false, (int)4, null);
            Regex patternRegex = new Regex(string);
            bl = patternRegex.matches((CharSequence)pathToMatch);
        }
        catch (Exception e) {
            PathPatternMatcher $this$thisLogger$iv = this;
            boolean $i$f$thisLogger = false;
            Logger logger = Logger.getInstance(PathPatternMatcher.class);
            Intrinsics.checkNotNullExpressionValue((Object)logger, (String)"getInstance(...)");
            logger.debug("Unable to apply aiexclude/gitignore pattern " + pattern + " for " + absolutePath, (Throwable)e);
            bl = false;
        }
        return bl;
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.Pair
 *  kotlin.Triple
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.IntIterator
 *  kotlin.comparisons.ComparisonsKt
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.ranges.RangesKt
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 */
package com.google.aiplugin.agents.tools.write;

import com.android.tools.idea.studiobot.DiffInfo;
import com.android.tools.idea.studiobot.LegacyDiffInfoKt;
import com.google.aiplugin.agents.tools.write.ApplyReplacementsConfig;
import com.google.aiplugin.agents.tools.write.MatchInfo;
import com.google.aiplugin.agents.tools.write.MatchRange;
import com.google.aiplugin.agents.tools.write.Replacement;
import com.google.aiplugin.agents.tools.write.ReplacementChunk;
import com.google.aiplugin.agents.tools.write.ReplacementChunkApplicationResult;
import com.google.aiplugin.agents.tools.write.ReplacementChunkInfo;
import com.google.aiplugin.agents.tools.write.ReplacementErrorType;
import com.google.aiplugin.agents.tools.write.ReplacementResult;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.Iterator;
import java.util.List;
import kotlin.Metadata;
import kotlin.Pair;
import kotlin.Triple;
import kotlin.collections.CollectionsKt;
import kotlin.collections.IntIterator;
import kotlin.comparisons.ComparisonsKt;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.ranges.RangesKt;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\f\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0004\u0018\u0000 \u00042\u00020\u0001:\u0001\u0004B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003\u00a8\u0006\u0005"}, d2={"Lcom/google/aiplugin/agents/tools/write/ReplacementChunkProcessor;", "", "<init>", "()V", "Companion", "aiplugin.agents.agents-core"})
public final class ReplacementChunkProcessor {
    @NotNull
    public static final Companion Companion = new Companion(null);

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000p\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\b\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0004\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J$\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00072\f\u0010\b\u001a\b\u0012\u0004\u0012\u00020\n0\t2\u0006\u0010\u000b\u001a\u00020\fJ&\u0010\r\u001a\u00020\u000e2\u0006\u0010\u000f\u001a\u00020\u00072\f\u0010\u0010\u001a\b\u0012\u0004\u0012\u00020\n0\t2\u0006\u0010\u000b\u001a\u00020\fH\u0002J\u001e\u0010\u0011\u001a\u00020\u00122\f\u0010\u0013\u001a\b\u0012\u0004\u0012\u00020\u00070\t2\u0006\u0010\u0014\u001a\u00020\nH\u0002J:\u0010\u0015\u001a\b\u0012\u0004\u0012\u00020\u00160\t2\f\u0010\u0013\u001a\b\u0012\u0004\u0012\u00020\u00070\t2\u0006\u0010\u000b\u001a\u00020\f2\u0006\u0010\u0017\u001a\u00020\u00122\f\u0010\u0018\u001a\b\u0012\u0004\u0012\u00020\u00190\tH\u0002J\u001e\u0010\u001a\u001a\u00020\u00072\u0006\u0010\u000f\u001a\u00020\u00072\f\u0010\u001b\u001a\b\u0012\u0004\u0012\u00020\u00190\tH\u0002J*\u0010\u001c\u001a\u0004\u0018\u00010\u001d2\u0006\u0010\u001e\u001a\u00020\u00072\u0006\u0010\u001f\u001a\u00020\u00072\u0006\u0010 \u001a\u00020!2\u0006\u0010\"\u001a\u00020!H\u0002J*\u0010#\u001a\u0014\u0012\u0004\u0012\u00020!\u0012\u0004\u0012\u00020!\u0012\u0004\u0012\u00020!0$2\u0006\u0010%\u001a\u00020\u00072\u0006\u0010&\u001a\u00020\u0007H\u0002J2\u0010'\u001a\u000e\u0012\u0004\u0012\u00020!\u0012\u0004\u0012\u00020!0(2\f\u0010\u0013\u001a\b\u0012\u0004\u0012\u00020\u00070\t2\u0006\u0010)\u001a\u00020!2\u0006\u0010*\u001a\u00020!H\u0002J\u0018\u0010+\u001a\u00020,2\u0006\u0010\u0006\u001a\u00020\u00072\u0006\u0010-\u001a\u00020\u0007H\u0002J\u0016\u0010.\u001a\u00020\u00072\f\u0010/\u001a\b\u0012\u0004\u0012\u00020\u00120\tH\u0002\u00a8\u00060"}, d2={"Lcom/google/aiplugin/agents/tools/write/ReplacementChunkProcessor$Companion;", "", "<init>", "()V", "handleReplaceFileContent", "Lcom/google/aiplugin/agents/tools/write/ReplacementResult;", "originalContent", "", "replacementChunks", "", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunk;", "config", "Lcom/google/aiplugin/agents/tools/write/ApplyReplacementsConfig;", "applyApplicableChunksToContent", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkApplicationResult;", "baseContent", "chunks", "getReplacementChunkInfo", "Lcom/google/aiplugin/agents/tools/write/ReplacementChunkInfo;", "fileLines", "chunk", "getReplacementsForChunk", "Lcom/google/aiplugin/agents/tools/write/Replacement;", "info", "previousReplacements", "Lcom/google/aiplugin/agents/tools/write/Replacement$Ok;", "applyReplacementsToContent", "replacements", "extractMatchInfo", "Lcom/google/aiplugin/agents/tools/write/MatchInfo;", "searchContent", "targetContent", "baseLine", "", "baseOffset", "minEditDistance", "Lkotlin/Triple;", "needle", "haystack", "getValidLineRange", "Lkotlin/Pair;", "startLine", "endLine", "getContentDiff", "Lcom/android/tools/idea/studiobot/DiffInfo;", "newContent", "generateDiagnosticErrorMessage", "allChunksInfo", "aiplugin.agents.agents-core"})
    @SourceDebugExtension(value={"SMAP\nReplacementChunkProcessor.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ReplacementChunkProcessor.kt\ncom/google/aiplugin/agents/tools/write/ReplacementChunkProcessor$Companion\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 3 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 4 _Strings.kt\nkotlin/text/StringsKt___StringsKt\n*L\n1#1,541:1\n1807#2,3:542\n1586#2:545\n1661#2,3:546\n1080#2:550\n1834#2,4:551\n777#2:558\n873#2,2:559\n1606#2:561\n1617#2:562\n1924#2,2:563\n1926#2:566\n1618#2:567\n1#3:549\n1#3:565\n1123#4,3:555\n*S KotlinDebug\n*F\n+ 1 ReplacementChunkProcessor.kt\ncom/google/aiplugin/agents/tools/write/ReplacementChunkProcessor$Companion\n*L\n79#1:542,3\n114#1:545\n114#1:546,3\n265#1:550\n281#1:551,4\n462#1:558\n462#1:559,2\n469#1:561\n469#1:562\n469#1:563,2\n469#1:566\n469#1:567\n469#1:565\n282#1:555,3\n*E\n"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final ReplacementResult handleReplaceFileContent(@NotNull String originalContent, @NotNull List<ReplacementChunk> replacementChunks, @NotNull ApplyReplacementsConfig config) {
            boolean hasErrors;
            List<ReplacementChunkInfo> replacementInfos;
            String contentWithStrictReplacements;
            block4: {
                Intrinsics.checkNotNullParameter((Object)originalContent, (String)"originalContent");
                Intrinsics.checkNotNullParameter(replacementChunks, (String)"replacementChunks");
                Intrinsics.checkNotNullParameter((Object)config, (String)"config");
                ReplacementChunkApplicationResult replacementChunkApplicationResult = this.applyApplicableChunksToContent(originalContent, replacementChunks, config);
                contentWithStrictReplacements = replacementChunkApplicationResult.getNewContent();
                replacementInfos = replacementChunkApplicationResult.getReplacementInfos();
                Iterable $this$any$iv = replacementInfos;
                boolean $i$f$any = false;
                if ($this$any$iv instanceof Collection && ((Collection)$this$any$iv).isEmpty()) {
                    v0 = false;
                } else {
                    for (Object element$iv : $this$any$iv) {
                        ReplacementChunkInfo it = (ReplacementChunkInfo)element$iv;
                        boolean bl = false;
                        if (!(it.getErrorType() != null)) continue;
                        v0 = true;
                        break block4;
                    }
                    v0 = hasErrors = false;
                }
            }
            if (!hasErrors) {
                return new ReplacementResult(this.getContentDiff(originalContent, contentWithStrictReplacements), replacementInfos, contentWithStrictReplacements, null, 8, null);
            }
            String errorMessage = this.generateDiagnosticErrorMessage(replacementInfos);
            return new ReplacementResult(this.getContentDiff(originalContent, contentWithStrictReplacements), replacementInfos, contentWithStrictReplacements, errorMessage);
        }

        /*
         * WARNING - void declaration
         */
        private final ReplacementChunkApplicationResult applyApplicableChunksToContent(String baseContent, List<ReplacementChunk> chunks, ApplyReplacementsConfig config) {
            Iterator $this$mapTo$iv$iv;
            List fileLines = StringsKt.lines((CharSequence)baseContent);
            Iterable $this$map$iv = chunks;
            boolean $i$f$map = false;
            Iterable iterable = $this$map$iv;
            Collection destination$iv$iv = new ArrayList(CollectionsKt.collectionSizeOrDefault((Iterable)$this$map$iv, (int)10));
            boolean $i$f$mapTo = false;
            Iterator<Object> iterator = $this$mapTo$iv$iv.iterator();
            while (iterator.hasNext()) {
                void it;
                Object item$iv$iv = iterator.next();
                ReplacementChunk replacementChunk = (ReplacementChunk)item$iv$iv;
                Collection collection = destination$iv$iv;
                boolean bl = false;
                collection.add(Companion.getReplacementChunkInfo(fileLines, (ReplacementChunk)it));
            }
            List replacementInfos = (List)destination$iv$iv;
            List validReplacements = new ArrayList();
            List updatedInfos = new ArrayList();
            for (ReplacementChunkInfo info : replacementInfos) {
                List<Replacement> replacements = this.getReplacementsForChunk(fileLines, config, info, validReplacements);
                for (Replacement replacement : replacements) {
                    if (replacement instanceof Replacement.Ok) {
                        validReplacements.add(replacement);
                        continue;
                    }
                    if (!(replacement instanceof Replacement.Error)) continue;
                    info.setErrorType(((Replacement.Error)replacement).getErrorType());
                }
                updatedInfos.add(info);
            }
            String newContent = this.applyReplacementsToContent(baseContent, validReplacements);
            return new ReplacementChunkApplicationResult(newContent, updatedInfos);
        }

        /*
         * WARNING - void declaration
         */
        private final ReplacementChunkInfo getReplacementChunkInfo(List<String> fileLines, ReplacementChunk chunk) {
            MatchInfo exactMatch;
            Object object2;
            Pair<Integer, Integer> pair = this.getValidLineRange(fileLines, chunk.getStartLine(), chunk.getEndLine());
            int startLine = ((Number)pair.component1()).intValue();
            int endLine = ((Number)pair.component2()).intValue();
            ReplacementChunkInfo chunkInfo = new ReplacementChunkInfo(chunk, startLine, endLine, null, false, null, 56, null);
            if (((CharSequence)chunk.getTargetContent()).length() == 0) {
                return chunkInfo;
            }
            List<String> searchLines = fileLines.subList(startLine - 1, endLine);
            String searchContent = CollectionsKt.joinToString$default((Iterable)searchLines, (CharSequence)"\n", null, null, (int)0, null, null, (int)62, null);
            Iterable iterable = fileLines.subList(0, startLine - 1);
            int n = 0;
            for (Object object2 : iterable) {
                void it;
                String string = (String)object2;
                int n2 = n;
                boolean bl = false;
                int n3 = it.length() + 1;
                n = n2 + n3;
            }
            int baseOffset = n;
            MatchInfo matchInfo = exactMatch = this.extractMatchInfo(searchContent, chunk.getTargetContent(), startLine, baseOffset);
            Collection collection = matchInfo != null ? matchInfo.getRanges() : null;
            if (!(collection == null || collection.isEmpty())) {
                chunkInfo.setMatchInfo(exactMatch);
                return chunkInfo;
            }
            String globalContent = CollectionsKt.joinToString$default((Iterable)fileLines, (CharSequence)"\n", null, null, (int)0, null, null, (int)62, null);
            MatchInfo globalMatch = this.extractMatchInfo(globalContent, chunk.getTargetContent(), 1, 0);
            Object object3 = globalMatch;
            boolean bl = object3 != null && (object3 = ((MatchInfo)object3).getRanges()) != null ? object3.size() == 1 : false;
            if (bl) {
                chunkInfo.setUseGlobalMatch(true);
                chunkInfo.setMatchInfo(globalMatch);
                chunkInfo.setValidStartLine(1);
                chunkInfo.setValidEndLine(fileLines.size());
                return chunkInfo;
            }
            object2 = this.minEditDistance(chunk.getTargetContent(), globalContent);
            int distance = ((Number)object2.component1()).intValue();
            int startIndex = ((Number)object2.component2()).intValue();
            int endIndex = ((Number)object2.component3()).intValue();
            float relDistance = (float)distance / (float)chunk.getTargetContent().length();
            String string = globalContent.substring(startIndex, endIndex);
            Intrinsics.checkNotNullExpressionValue((Object)string, (String)"substring(...)");
            String fuzzyPattern = string;
            MatchInfo matchInfo2 = this.extractMatchInfo(globalContent, fuzzyPattern, 1, 0);
            if (matchInfo2 == null) {
                return chunkInfo;
            }
            MatchInfo fuzzyMatch = matchInfo2;
            fuzzyMatch.setEditDistance(distance);
            fuzzyMatch.setRelEditDistance(relDistance);
            chunkInfo.setMatchInfo(fuzzyMatch);
            chunkInfo.setUseGlobalMatch(true);
            chunkInfo.setValidStartLine(1);
            chunkInfo.setValidEndLine(fileLines.size());
            return chunkInfo;
        }

        /*
         * WARNING - void declaration
         */
        private final List<Replacement> getReplacementsForChunk(List<String> fileLines, ApplyReplacementsConfig config, ReplacementChunkInfo info, List<Replacement.Ok> previousReplacements) {
            boolean isNonExact;
            ReplacementChunk chunk = info.getOriginalChunk();
            List replacements = new ArrayList();
            Pair pair = new Pair((Object)info.getValidStartLine(), (Object)info.getValidEndLine());
            int startLine = ((Number)pair.component1()).intValue();
            int endLine = ((Number)pair.component2()).intValue();
            List<String> linesBefore = fileLines.subList(0, startLine - 1);
            Iterable iterable = linesBefore;
            int n = 0;
            for (Object t : iterable) {
                void it;
                Iterator iterator = (String)t;
                int n2 = n;
                boolean bl = false;
                int n3 = it.length() + 1;
                n = n2 + n3;
            }
            int offset = n;
            String searchContent = CollectionsKt.joinToString$default((Iterable)fileLines.subList(startLine - 1, endLine), (CharSequence)"\n", null, null, (int)0, null, null, (int)62, null);
            String targetContent = chunk.getTargetContent();
            if (((CharSequence)targetContent).length() == 0 && ((CharSequence)searchContent).length() == 0) {
                replacements.add(new Replacement.Ok(chunk.getReplacementContent(), offset, 0));
                return replacements;
            }
            if (((CharSequence)targetContent).length() == 0) {
                return CollectionsKt.listOf((Object)new Replacement.Error(ReplacementErrorType.EMPTY_TARGET));
            }
            if (((CharSequence)searchContent).length() == 0) {
                return CollectionsKt.listOf((Object)new Replacement.Error(ReplacementErrorType.NON_EMPTY_TARGET_IN_EMPTY_RANGE));
            }
            MatchInfo matchInfo = info.getMatchInfo();
            if (matchInfo == null) {
                return CollectionsKt.listOf((Object)new Replacement.Error(ReplacementErrorType.STRICT_MATCH_FAILED));
            }
            MatchInfo match = matchInfo;
            boolean bl = isNonExact = match.getEditDistance() > 0;
            if (isNonExact && match.getRelEditDistance() >= config.getMaxFuzzyEditDistanceFraction()) {
                return CollectionsKt.listOf((Object)new Replacement.Error(ReplacementErrorType.FUZZY_DISTANCE_TOO_HIGH));
            }
            if (match.getRanges().size() > 1 && !chunk.getAllowMultiple()) {
                ReplacementErrorType type2 = isNonExact ? ReplacementErrorType.AMBIGUOUS_FUZZY_MATCH : ReplacementErrorType.AMBIGUOUS_MATCH;
                return CollectionsKt.listOf((Object)new Replacement.Error(type2));
            }
            for (MatchRange range : match.getRanges()) {
                replacements.add(new Replacement.Ok(chunk.getReplacementContent(), range.getStartOffset(), range.getEndOffset() - range.getStartOffset() + 1));
            }
            for (Replacement.Ok replacement : replacements) {
                for (Replacement.Ok prev : previousReplacements) {
                    if (replacement.getPosition() >= prev.getPosition() + prev.getOriginalLength() || replacement.getPosition() + replacement.getOriginalLength() <= prev.getPosition()) continue;
                    return CollectionsKt.listOf((Object)new Replacement.Error(ReplacementErrorType.OVERLAPPING_REPLACEMENT));
                }
            }
            return replacements;
        }

        private final String applyReplacementsToContent(String baseContent, List<Replacement.Ok> replacements) {
            if (replacements.isEmpty()) {
                return baseContent;
            }
            Iterable $this$sortedByDescending$iv = replacements;
            boolean $i$f$sortedByDescending = false;
            List sortedReplacements = CollectionsKt.sortedWith((Iterable)$this$sortedByDescending$iv, (Comparator)new Comparator(){

                public final int compare(T a, T b) {
                    Replacement.Ok it = (Replacement.Ok)b;
                    boolean bl = false;
                    Comparable comparable = Integer.valueOf(it.getPosition());
                    it = (Replacement.Ok)a;
                    Comparable comparable2 = comparable;
                    bl = false;
                    return ComparisonsKt.compareValues((Comparable)comparable2, (Comparable)Integer.valueOf(it.getPosition()));
                }
            });
            StringBuilder content2 = new StringBuilder(baseContent);
            for (Replacement.Ok r : sortedReplacements) {
                content2.replace(r.getPosition(), r.getPosition() + r.getOriginalLength(), r.getReplacementText());
            }
            String string = content2.toString();
            Intrinsics.checkNotNullExpressionValue((Object)string, (String)"toString(...)");
            return string;
        }

        /*
         * WARNING - void declaration
         */
        private final MatchInfo extractMatchInfo(String searchContent, String targetContent, int baseLine, int baseOffset) {
            List ranges = new ArrayList();
            if (((CharSequence)targetContent).length() == 0) {
                return null;
            }
            int index = 0;
            while ((index = StringsKt.indexOf$default((CharSequence)searchContent, (String)targetContent, (int)index, (boolean)false, (int)4, null)) != -1) {
                void $this$count$iv;
                int n;
                void $this$count$iv2;
                Iterable iterable = (Iterable)RangesKt.until((int)0, (int)index);
                int n2 = baseLine;
                boolean $i$f$count22 = false;
                if ($this$count$iv2 instanceof Collection && ((Collection)$this$count$iv2).isEmpty()) {
                    n = 0;
                } else {
                    int count$iv = 0;
                    Iterator iterator = $this$count$iv2.iterator();
                    while (iterator.hasNext()) {
                        int element$iv;
                        int it = element$iv = ((IntIterator)iterator).nextInt();
                        boolean bl = false;
                        if (!(searchContent.charAt(it) == '\n') || ++count$iv >= 0) continue;
                        CollectionsKt.throwCountOverflow();
                    }
                    n = count$iv;
                }
                int n3 = n;
                int startLine = n2 + n3;
                CharSequence $i$f$count22 = targetContent;
                n2 = startLine;
                boolean $i$f$count = false;
                int count$iv = 0;
                for (int j = 0; j < $this$count$iv.length(); ++j) {
                    char element$iv;
                    char it = element$iv = $this$count$iv.charAt(j);
                    boolean bl = false;
                    if (!(it == '\n')) continue;
                    ++count$iv;
                }
                n3 = count$iv;
                int endLine = n2 + n3;
                int startOffset = baseOffset + index;
                int endOffset = startOffset + targetContent.length() - 1;
                ranges.add(new MatchRange(startLine, endLine, startOffset, endOffset));
                index += targetContent.length();
            }
            return new MatchInfo(targetContent, ranges, 0, 0.0f, 12, null);
        }

        private final Triple<Integer, Integer, Integer> minEditDistance(String needle, String haystack) {
            int i2;
            int[] needleRunes = needle.codePoints().toArray();
            int[] haystackRunes = haystack.codePoints().toArray();
            int n = needleRunes.length;
            int m = haystackRunes.length;
            if (n == 0) {
                return new Triple((Object)0, (Object)0, (Object)0);
            }
            if (m == 0) {
                return new Triple((Object)n, (Object)0, (Object)0);
            }
            int n2 = 0;
            int[][] nArrayArray = new int[2][];
            while (n2 < 2) {
                int n3 = n2++;
                nArrayArray[n3] = new int[m + 1];
            }
            int[][] startOffset = nArrayArray;
            int n4 = 0;
            int[][] nArrayArray2 = new int[2][];
            while (n4 < 2) {
                int n5 = n4++;
                nArrayArray2[n5] = new int[m + 1];
            }
            int[][] dp = nArrayArray2;
            int j = 0;
            if (j <= m) {
                while (true) {
                    startOffset[0][j] = j;
                    dp[0][j] = 0;
                    if (j == m) break;
                    ++j;
                }
            }
            if ((i2 = 1) <= n) {
                while (true) {
                    int curr = i2 % 2;
                    int prev = (i2 - 1) % 2;
                    startOffset[curr][0] = 0;
                    dp[curr][0] = i2;
                    int j2 = 1;
                    if (j2 <= m) {
                        while (true) {
                            if (needleRunes[i2 - 1] == haystackRunes[j2 - 1]) {
                                dp[curr][j2] = dp[prev][j2 - 1];
                                startOffset[curr][j2] = startOffset[prev][j2 - 1];
                            } else {
                                int minCost;
                                int costReplace = dp[prev][j2 - 1] + 1;
                                int costDelete = dp[prev][j2] + 1;
                                int costInsert = dp[curr][j2 - 1] + 1;
                                dp[curr][j2] = minCost = Math.min(costReplace, Math.min(costDelete, costInsert));
                                int n6 = minCost;
                                startOffset[curr][j2] = n6 == costInsert ? startOffset[curr][j2 - 1] : (n6 == costDelete ? startOffset[prev][j2] : startOffset[prev][j2 - 1]);
                            }
                            if (j2 == m) break;
                            ++j2;
                        }
                    }
                    if (i2 == n) break;
                    ++i2;
                }
            }
            int minDistance = Math.max(n, m) + 1;
            int start2 = 0;
            int end = m;
            int lastRow = n % 2;
            int j3 = 0;
            if (j3 <= m) {
                while (true) {
                    if (dp[lastRow][j3] <= minDistance) {
                        minDistance = dp[lastRow][j3];
                        start2 = startOffset[lastRow][j3];
                        end = j3;
                    }
                    if (j3 == m) break;
                    ++j3;
                }
            }
            int startCharIndex = haystack.offsetByCodePoints(0, start2);
            int endCharIndex = haystack.offsetByCodePoints(0, end);
            return new Triple((Object)minDistance, (Object)startCharIndex, (Object)endCharIndex);
        }

        private final Pair<Integer, Integer> getValidLineRange(List<String> fileLines, int startLine, int endLine) {
            int validEnd;
            int validStart;
            int numLines = fileLines.size();
            int n = validStart = !(1 <= startLine ? startLine <= numLines : false) ? 1 : startLine;
            int n2 = validEnd = !(1 <= endLine ? endLine <= numLines : false) ? numLines : endLine;
            if (validStart > validEnd) {
                int temp = validStart;
                validStart = validEnd;
                validEnd = temp;
            }
            return new Pair((Object)validStart, (Object)validEnd);
        }

        private final DiffInfo getContentDiff(String originalContent, String newContent) {
            return LegacyDiffInfoKt.getDiffInfo$default(originalContent, newContent, 0, 4, null);
        }

        /*
         * WARNING - void declaration
         */
        private final String generateDiagnosticErrorMessage(List<ReplacementChunkInfo> allChunksInfo) {
            void $this$mapIndexedNotNullTo$iv$iv;
            void $this$mapIndexedNotNull$iv;
            void $this$filterTo$iv$iv;
            Iterable $this$filter$iv = allChunksInfo;
            boolean $i$f$filter22 = false;
            Iterable iterable = $this$filter$iv;
            Collection destination$iv$iv = new ArrayList();
            boolean $i$f$filterTo = false;
            for (Object element$iv$iv : $this$filterTo$iv$iv) {
                ReplacementChunkInfo it = (ReplacementChunkInfo)element$iv$iv;
                boolean bl = false;
                if (!(it.getErrorType() != null)) continue;
                destination$iv$iv.add(element$iv$iv);
            }
            List failedChunks = (List)destination$iv$iv;
            if (failedChunks.isEmpty()) {
                return "Unable to apply the edit due to a mismatch.";
            }
            Iterable $i$f$filter22 = allChunksInfo;
            boolean $i$f$mapIndexedNotNull = false;
            destination$iv$iv = $this$mapIndexedNotNull$iv;
            Collection destination$iv$iv2 = new ArrayList();
            boolean $i$f$mapIndexedNotNullTo = false;
            void $this$forEachIndexed$iv$iv$iv = $this$mapIndexedNotNullTo$iv$iv;
            boolean $i$f$forEachIndexed = false;
            int index$iv$iv$iv = 0;
            for (Object item$iv$iv$iv : $this$forEachIndexed$iv$iv$iv) {
                String string;
                void chunkInfo;
                void element$iv$iv;
                int n;
                if ((n = index$iv$iv$iv++) < 0) {
                    CollectionsKt.throwIndexOverflow();
                }
                Object t = item$iv$iv$iv;
                int index$iv$iv = n;
                boolean bl = false;
                ReplacementChunkInfo replacementChunkInfo = (ReplacementChunkInfo)element$iv$iv;
                int index = index$iv$iv;
                boolean bl2 = false;
                if (chunkInfo.getErrorType() == null) {
                    string = null;
                } else {
                    StringBuilder stringBuilder;
                    String header = "--- Failure in replacement block " + (index + 1) + " (out of " + failedChunks.size() + " failures):";
                    ReplacementChunk chunk = chunkInfo.getOriginalChunk();
                    StringBuilder $this$generateDiagnosticErrorMessage_u24lambda_u241_u240 = stringBuilder = new StringBuilder();
                    boolean bl3 = false;
                    $this$generateDiagnosticErrorMessage_u24lambda_u241_u240.append("Lines " + chunkInfo.getValidStartLine() + " - " + chunkInfo.getValidEndLine());
                    if (chunkInfo.getUseGlobalMatch()) {
                        $this$generateDiagnosticErrorMessage_u24lambda_u241_u240.append(" (Global fallback used)");
                    }
                    String scopeDesc = stringBuilder.toString();
                    StringBuilder $this$generateDiagnosticErrorMessage_u24lambda_u241_u241 = stringBuilder = new StringBuilder();
                    boolean bl4 = false;
                    $this$generateDiagnosticErrorMessage_u24lambda_u241_u241.append(header + "\nYou provided:\n```" + chunk.getTargetContent() + "```\nSearch Scope: " + scopeDesc + "\n");
                    ReplacementErrorType replacementErrorType = chunkInfo.getErrorType();
                    $this$generateDiagnosticErrorMessage_u24lambda_u241_u241.append((String)(switch (replacementErrorType == null ? -1 : WhenMappings.$EnumSwitchMapping$0[replacementErrorType.ordinal()]) {
                        case 1 -> "Result: The specified `targetContent` was not found in the file.\nYour next action: Ensure you have read the latest file content and that the `targetContent` matches byte-for-byte, including indentation.";
                        case 2 -> {
                            MatchInfo match;
                            Intrinsics.checkNotNull((Object)chunkInfo.getMatchInfo());
                            int startLine = ((MatchRange)CollectionsKt.first(match.getRanges())).getStartLine();
                            int endLine = ((MatchRange)CollectionsKt.first(match.getRanges())).getEndLine();
                            yield "Result: The exact `targetContent` was not found. However, a near-match was found between lines [" + startLine + " - " + endLine + "].\nDid you mean to replace this text?\n```" + match.getPattern() + "```\nYour next action: If yes, specify the above EXACT text as `targetContent` next attempt. If not, please read the file again to find the correct `targetContent`.";
                        }
                        case 3 -> {
                            MatchInfo match;
                            Intrinsics.checkNotNull((Object)chunkInfo.getMatchInfo());
                            String foundAt = CollectionsKt.joinToString$default((Iterable)match.getRanges(), (CharSequence)", ", null, null, (int)0, null, Companion::generateDiagnosticErrorMessage$lambda$1$1$0, (int)30, null);
                            yield "Result: Found " + match.getRanges().size() + " exact occurrences in the following ranges: " + foundAt + ", but `allowMultiple` was set to `false`.\nYour next action: Please check your `allowMultiple` setting and the `startLine`/`endLine` range. Provide a more precise range to uniquely identify the `targetContent` you wish to change.";
                        }
                        case 4 -> {
                            MatchInfo match;
                            Intrinsics.checkNotNull((Object)chunkInfo.getMatchInfo());
                            String foundAt = CollectionsKt.joinToString$default((Iterable)match.getRanges(), (CharSequence)", ", null, null, (int)0, null, Companion::generateDiagnosticErrorMessage$lambda$1$1$1, (int)30, null);
                            yield "Result: The exact text was not found. However, multiple near-matches for\n```" + match.getPattern() + "```\nwere found in the following ranges: " + foundAt + ". It cannot be safely determined which one was intended.\nYour next action: Please check your `targetContent`, `allowMultiple` setting, and `startLine`/`endLine` range. Re-read the file to find the exact character sequence if required.";
                        }
                        case 5 -> "Replacement overlaps with previous replacement\nEnsure your `ReplacementChunkSpecs` are non-overlapping and target distinct sections of the file.";
                        case 6 -> "The `targetContent` is empty. You must specify the exact text you wish to replace.";
                        case 7 -> "No content found in provided search range. Please review the inputs and ensure you provide the correct file path and search range.";
                        default -> "Unable to apply the edit due to a mismatch.";
                    }));
                    string = stringBuilder.toString();
                }
                if (string == null) continue;
                String it$iv$iv = string;
                boolean bl5 = false;
                destination$iv$iv2.add(it$iv$iv);
            }
            String errorDetails = CollectionsKt.joinToString$default((Iterable)((List)destination$iv$iv2), (CharSequence)"\n\n", null, null, (int)0, null, null, (int)62, null);
            return errorDetails;
        }

        private static final CharSequence generateDiagnosticErrorMessage$lambda$1$1$0(MatchRange it) {
            Intrinsics.checkNotNullParameter((Object)it, (String)"it");
            return "[" + it.getStartLine() + " - " + it.getEndLine() + "]";
        }

        private static final CharSequence generateDiagnosticErrorMessage$lambda$1$1$1(MatchRange it) {
            Intrinsics.checkNotNullParameter((Object)it, (String)"it");
            return "[" + it.getStartLine() + " - " + it.getEndLine() + "]";
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }

        @Metadata(mv={2, 0, 0}, k=3, xi=48)
        public static final class WhenMappings {
            public static final /* synthetic */ int[] $EnumSwitchMapping$0;

            static {
                int[] nArray = new int[ReplacementErrorType.values().length];
                try {
                    nArray[ReplacementErrorType.STRICT_MATCH_FAILED.ordinal()] = 1;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[ReplacementErrorType.FUZZY_DISTANCE_TOO_HIGH.ordinal()] = 2;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[ReplacementErrorType.AMBIGUOUS_MATCH.ordinal()] = 3;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[ReplacementErrorType.AMBIGUOUS_FUZZY_MATCH.ordinal()] = 4;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[ReplacementErrorType.OVERLAPPING_REPLACEMENT.ordinal()] = 5;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[ReplacementErrorType.EMPTY_TARGET.ordinal()] = 6;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                try {
                    nArray[ReplacementErrorType.NON_EMPTY_TARGET_IN_EMPTY_RANGE.ordinal()] = 7;
                }
                catch (NoSuchFieldError noSuchFieldError) {
                    // empty catch block
                }
                $EnumSwitchMapping$0 = nArray;
            }
        }
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.util.SystemInfo
 *  kotlin.Metadata
 *  kotlin.collections.CollectionsKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.Regex
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.jetbrains.annotations.VisibleForTesting
 */
package com.google.aiplugin.agents.tools.execute.v1;

import com.google.aiplugin.agents.tools.execute.ExitCodeInfo;
import com.google.aiplugin.agents.tools.execute.v1.RunShellStateProviderV1;
import com.google.studiobot.agentsdk.permissions.ShellCommandParser;
import com.google.studiobot.agentsdk.permissions.ShellDialect;
import com.intellij.openapi.util.SystemInfo;
import java.util.List;
import java.util.ListIterator;
import java.util.Locale;
import kotlin.Metadata;
import kotlin.collections.CollectionsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.Regex;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.jetbrains.annotations.VisibleForTesting;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u00008\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0010\b\n\u0002\b\u0004\n\u0002\u0010\f\n\u0002\b\u0002\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\t\n\u0002\b\u000f\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\u001a\u001e\u0010\u0002\u001a\u00020\u0001*\u00020\u00012\b\b\u0002\u0010\u0003\u001a\u00020\u00042\b\b\u0002\u0010\u0005\u001a\u00020\u0004\u001a\n\u0010\u0006\u001a\u00020\u0001*\u00020\u0001\u001a\n\u0010\u0007\u001a\u00020\u0001*\u00020\u0001\u001a\u000e\u0010\u0016\u001a\u00020\f2\u0006\u0010\u0017\u001a\u00020\u0001\u001a+\u0010\u0018\u001a\u0004\u0018\u00010\u00012\b\u0010\u0019\u001a\u0004\u0018\u00010\u00042\b\u0010\u001a\u001a\u0004\u0018\u00010\u00042\b\b\u0002\u0010\u001b\u001a\u00020\f\u00a2\u0006\u0002\u0010\u001c\u001a\"\u0010\u001d\u001a\u0004\u0018\u00010\u001e2\b\u0010\u001f\u001a\u0004\u0018\u00010\u00012\u0006\u0010 \u001a\u00020\u00012\u0006\u0010!\u001a\u00020\u0001\u001a\f\u0010\u001d\u001a\u0004\u0018\u00010\u001e*\u00020\"\"\u000e\u0010\u0000\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\b\u001a\u00020\tX\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\n\u001a\u00020\tX\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u000b\u001a\u00020\fX\u0086T\u00a2\u0006\u0002\n\u0000\"\u001e\u0010\r\u001a\u00020\u000e8\u0006@\u0006X\u0087\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u000f\u0010\u0010\"\u0004\b\u0011\u0010\u0012\"\u000e\u0010\u0013\u001a\u00020\fX\u0086T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0014\u001a\u00020\u0001X\u0086T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0015\u001a\u00020\u0001X\u0086T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010#\u001a\u00020\u0004X\u0086T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010$\u001a\u00020\fX\u0086T\u00a2\u0006\u0002\n\u0000\u00a8\u0006%"}, d2={"TOOL_NAME", "", "truncateMiddle", "prefixLength", "", "suffixLength", "collapseCarriageReturns", "stripAnsi", "ESC", "", "BEL", "INCLUDE_COMMAND_IN_OUTPUT", "", "defaultTimeoutMillis", "", "getDefaultTimeoutMillis", "()J", "setDefaultTimeoutMillis", "(J)V", "ALWAYS_USE_PTY", "EMPTY_OUTPUT", "CAPTURED_IN_STDOUT", "isSpecialValue", "value", "formatExitStatus", "exitCode", "signal", "isWindows", "(Ljava/lang/Integer;Ljava/lang/Integer;Z)Ljava/lang/String;", "calculateExitCodeInfo", "Lcom/google/aiplugin/agents/tools/execute/ExitCodeInfo;", "codeStr", "command", "shell", "Lcom/google/aiplugin/agents/tools/execute/v1/RunShellStateProviderV1;", "MAX_OUTPUT_SIZE", "OFFER_WITH_TIMEOUT", "aiplugin.agents.agents-core"})
@SourceDebugExtension(value={"SMAP\nRunShellCommandToolV1.kt\nKotlin\n*S Kotlin\n*F\n+ 1 RunShellCommandToolV1.kt\ncom/google/aiplugin/agents/tools/execute/v1/RunShellCommandToolV1Kt\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,1407:1\n546#2,6:1408\n*S KotlinDebug\n*F\n+ 1 RunShellCommandToolV1.kt\ncom/google/aiplugin/agents/tools/execute/v1/RunShellCommandToolV1Kt\n*L\n1184#1:1408,6\n*E\n"})
public final class RunShellCommandToolV1Kt {
    @NotNull
    private static final String TOOL_NAME = "run_shell_command";
    private static final char ESC = '\u001b';
    private static final char BEL = '\u0007';
    public static final boolean INCLUDE_COMMAND_IN_OUTPUT = false;
    @VisibleForTesting
    private static long defaultTimeoutMillis = 600000L;
    public static final boolean ALWAYS_USE_PTY = true;
    @NotNull
    public static final String EMPTY_OUTPUT = "(empty)";
    @NotNull
    public static final String CAPTURED_IN_STDOUT = "(captured in stdout)";
    public static final int MAX_OUTPUT_SIZE = 0x100000;
    public static final boolean OFFER_WITH_TIMEOUT = true;

    @NotNull
    public static final String truncateMiddle(@NotNull String $this$truncateMiddle, int prefixLength, int suffixLength) {
        Intrinsics.checkNotNullParameter((Object)$this$truncateMiddle, (String)"<this>");
        String truncationMessage = "\n... output truncated ...\n";
        if ($this$truncateMiddle.length() <= prefixLength + suffixLength + truncationMessage.length()) {
            return $this$truncateMiddle;
        }
        String string = $this$truncateMiddle.substring(0, prefixLength);
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"substring(...)");
        String prefix = string;
        String string2 = $this$truncateMiddle.substring($this$truncateMiddle.length() - suffixLength, $this$truncateMiddle.length());
        Intrinsics.checkNotNullExpressionValue((Object)string2, (String)"substring(...)");
        String suffix = string2;
        return prefix + truncationMessage + suffix;
    }

    public static /* synthetic */ String truncateMiddle$default(String string, int n, int n2, int n3, Object object) {
        if ((n3 & 1) != 0) {
            n = 10240;
        }
        if ((n3 & 2) != 0) {
            n2 = 51200;
        }
        return RunShellCommandToolV1Kt.truncateMiddle(string, n, n2);
    }

    @NotNull
    public static final String collapseCarriageReturns(@NotNull String $this$collapseCarriageReturns) {
        Intrinsics.checkNotNullParameter((Object)$this$collapseCarriageReturns, (String)"<this>");
        if (!StringsKt.contains$default((CharSequence)$this$collapseCarriageReturns, (char)'\r', (boolean)false, (int)2, null) && !StringsKt.contains$default((CharSequence)$this$collapseCarriageReturns, (char)'\b', (boolean)false, (int)2, null)) {
            return $this$collapseCarriageReturns;
        }
        char[] cArray = new char[]{'\n'};
        return CollectionsKt.joinToString$default((Iterable)StringsKt.split$default((CharSequence)$this$collapseCarriageReturns, (char[])cArray, (boolean)false, (int)0, (int)6, null), (CharSequence)"\n", null, null, (int)0, null, RunShellCommandToolV1Kt::collapseCarriageReturns$lambda$0, (int)30, null);
    }

    @NotNull
    public static final String stripAnsi(@NotNull String $this$stripAnsi) {
        Intrinsics.checkNotNullParameter((Object)$this$stripAnsi, (String)"<this>");
        if (!StringsKt.contains$default((CharSequence)$this$stripAnsi, (char)'\u001b', (boolean)false, (int)2, null)) {
            return $this$stripAnsi;
        }
        CharSequence charSequence = $this$stripAnsi;
        Regex regex = new Regex("\u001b].*?(?:\u0007|\u001b\\\\)");
        String string = "";
        String step1 = regex.replace(charSequence, string);
        charSequence = step1;
        regex = new Regex("\u001b\\[[0-9;?]*[ -/]*[@-~]");
        string = "";
        return regex.replace(charSequence, string);
    }

    public static final long getDefaultTimeoutMillis() {
        return defaultTimeoutMillis;
    }

    public static final void setDefaultTimeoutMillis(long l2) {
        defaultTimeoutMillis = l2;
    }

    public static final boolean isSpecialValue(@NotNull String value) {
        Intrinsics.checkNotNullParameter((Object)value, (String)"value");
        return Intrinsics.areEqual((Object)value, (Object)EMPTY_OUTPUT) || Intrinsics.areEqual((Object)value, (Object)CAPTURED_IN_STDOUT);
    }

    @Nullable
    public static final String formatExitStatus(@Nullable Integer exitCode2, @Nullable Integer signal, boolean isWindows) {
        if (exitCode2 != null) {
            if (isWindows && (exitCode2 < -1 || exitCode2 > 255)) {
                return switch (exitCode2) {
                    case -1073741819 -> "Access violation (0xC0000005)";
                    case -1073741510 -> "Ctrl+C (0xC000013A)";
                    case -1073741571 -> "Stack overflow (0xC00000FD)";
                    case -1073740791 -> "Stack buffer overrun (0xC0000409)";
                    case 1073807366 -> "Ctrl+C (0x40010006)";
                    default -> {
                        String v1 = Integer.toHexString(exitCode2);
                        Intrinsics.checkNotNullExpressionValue((Object)v1, (String)"toHexString(...)");
                        String v2 = v1.toUpperCase(Locale.ROOT);
                        Intrinsics.checkNotNullExpressionValue((Object)v2, (String)"toUpperCase(...)");
                        yield "0x" + v2;
                    }
                };
            }
            return String.valueOf(exitCode2);
        }
        if (signal != null) {
            return switch (signal) {
                case 1 -> "SIGHUP";
                case 2 -> "SIGINT";
                case 3 -> "SIGQUIT";
                case 4 -> "SIGILL";
                case 5 -> "SIGTRAP";
                case 6 -> "SIGABRT";
                case 8 -> "SIGFPE";
                case 9 -> "SIGKILL";
                case 11 -> "SIGSEGV";
                case 13 -> "SIGPIPE";
                case 14 -> "SIGALRM";
                case 15 -> "SIGTERM";
                default -> "Signal " + signal;
            };
        }
        return null;
    }

    public static /* synthetic */ String formatExitStatus$default(Integer n, Integer n2, boolean bl, int n3, Object object) {
        if ((n3 & 4) != 0) {
            bl = SystemInfo.isWindows;
        }
        return RunShellCommandToolV1Kt.formatExitStatus(n, n2, bl);
    }

    /*
     * Enabled aggressive block sorting
     */
    @Nullable
    public static final ExitCodeInfo calculateExitCodeInfo(@Nullable String codeStr, @NotNull String command, @NotNull String shell) {
        ExitCodeInfo exitCodeInfo;
        String binary;
        Intrinsics.checkNotNullParameter((Object)command, (String)"command");
        Intrinsics.checkNotNullParameter((Object)shell, (String)"shell");
        if (codeStr == null) {
            return null;
        }
        Integer n = StringsKt.toIntOrNull((String)codeStr);
        if (n == null) return new ExitCodeInfo(true, codeStr);
        int code = n;
        if (code == 0) {
            return new ExitCodeInfo(false, "Success");
        }
        ShellDialect shellDialect = ShellDialect.Companion.fromName(shell);
        List<String> parts = ShellCommandParser.INSTANCE.parse(command, shellDialect);
        if (parts.isEmpty()) {
            return new ExitCodeInfo(true, null, 2, null);
        }
        List<String> tokens = ShellCommandParser.INSTANCE.tokenize(parts.get(0), shellDialect);
        if (tokens.isEmpty()) {
            return new ExitCodeInfo(true, null, 2, null);
        }
        int firstIdx = ShellCommandParser.INSTANCE.skipAssignments(tokens, shellDialect);
        if (firstIdx >= tokens.size()) {
            return new ExitCodeInfo(true, null, 2, null);
        }
        String string = tokens.get(firstIdx).toLowerCase(Locale.ROOT);
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"toLowerCase(...)");
        switch (binary = StringsKt.removeSuffix((String)StringsKt.removeSuffix((String)StringsKt.removeSuffix((String)string, (CharSequence)".exe"), (CharSequence)".sh"), (CharSequence)".bat")) {
            case "which": 
            case "xgrep": 
            case "grep": 
            case "where": 
            case "pgrep": 
            case "findstr": {
                if (code == 1) {
                    exitCodeInfo = new ExitCodeInfo(false, "No matches found");
                    return exitCodeInfo;
                }
                exitCodeInfo = new ExitCodeInfo(code >= 2, null, 2, null);
                return exitCodeInfo;
            }
            case "cmp": 
            case "diff": 
            case "fc": {
                if (code == 1) {
                    exitCodeInfo = new ExitCodeInfo(false, "Differences found");
                    return exitCodeInfo;
                }
                exitCodeInfo = new ExitCodeInfo(code >= 2, null, 2, null);
                return exitCodeInfo;
            }
            case "git": {
                String subCommand;
                String string2;
                String string3 = (String)CollectionsKt.getOrNull(tokens, (int)(firstIdx + 1));
                if (string3 != null) {
                    String string4 = string3.toLowerCase(Locale.ROOT);
                    string2 = string4;
                    Intrinsics.checkNotNullExpressionValue((Object)string4, (String)"toLowerCase(...)");
                } else {
                    string2 = null;
                }
                String string5 = subCommand = string2;
                if (string5 != null) {
                    int n2 = -1;
                    switch (string5.hashCode()) {
                        case 3181270: {
                            if (!string5.equals("grep")) break;
                            n2 = 1;
                            break;
                        }
                        case -1137809594: {
                            if (!string5.equals("merge-base")) break;
                            n2 = 2;
                            break;
                        }
                        case -1215192823: {
                            if (!string5.equals("rev-parse")) break;
                            n2 = 3;
                            break;
                        }
                        case 3083269: {
                            if (!string5.equals("diff")) break;
                            n2 = 4;
                            break;
                        }
                        case -892481550: {
                            if (!string5.equals("status")) break;
                            n2 = 3;
                            break;
                        }
                    }
                    switch (n2) {
                        case 1: {
                            if (code == 1) {
                                exitCodeInfo = new ExitCodeInfo(false, "No matches found");
                                return exitCodeInfo;
                            }
                            exitCodeInfo = new ExitCodeInfo(code >= 2, null, 2, null);
                            return exitCodeInfo;
                        }
                        case 4: {
                            if (code == 1) {
                                exitCodeInfo = new ExitCodeInfo(false, "Differences found");
                                return exitCodeInfo;
                            }
                            exitCodeInfo = new ExitCodeInfo(code >= 2, null, 2, null);
                            return exitCodeInfo;
                        }
                        case 2: {
                            if (tokens.contains("--is-ancestor") && code == 1) {
                                exitCodeInfo = new ExitCodeInfo(false, "Not an ancestor");
                                return exitCodeInfo;
                            }
                            exitCodeInfo = new ExitCodeInfo(code != 0, null, 2, null);
                            return exitCodeInfo;
                        }
                        case 3: {
                            if (code == 128) {
                                exitCodeInfo = new ExitCodeInfo(false, "Not in a git repo");
                                return exitCodeInfo;
                            }
                            exitCodeInfo = new ExitCodeInfo(code != 0, null, 2, null);
                            return exitCodeInfo;
                        }
                    }
                }
                if (code == 128) {
                    exitCodeInfo = new ExitCodeInfo(false, "Fatal error / Not a repo");
                    return exitCodeInfo;
                }
                exitCodeInfo = new ExitCodeInfo(code != 0, null, 2, null);
                return exitCodeInfo;
            }
            case "jq": {
                if (code == 1) {
                    exitCodeInfo = new ExitCodeInfo(false, "Result is false or null");
                    return exitCodeInfo;
                }
                exitCodeInfo = new ExitCodeInfo(code >= 2, null, 2, null);
                return exitCodeInfo;
            }
            case "adb": {
                if (Intrinsics.areEqual((Object)CollectionsKt.getOrNull(tokens, (int)(firstIdx + 1)), (Object)"shell")) {
                    String shellCmd = (String)CollectionsKt.getOrNull(tokens, (int)(firstIdx + 2));
                    if (Intrinsics.areEqual((Object)shellCmd, (Object)"test") && code == 1) {
                        exitCodeInfo = new ExitCodeInfo(false, "Condition false");
                        return exitCodeInfo;
                    }
                    exitCodeInfo = new ExitCodeInfo(code != 0, null, 2, null);
                    return exitCodeInfo;
                }
                exitCodeInfo = new ExitCodeInfo(code != 0, null, 2, null);
                return exitCodeInfo;
            }
            case "test": 
            case "[": {
                if (code == 1) {
                    exitCodeInfo = new ExitCodeInfo(false, "Condition false");
                    return exitCodeInfo;
                }
                exitCodeInfo = new ExitCodeInfo(code >= 2, null, 2, null);
                return exitCodeInfo;
            }
        }
        exitCodeInfo = new ExitCodeInfo(code != 0, null, 2, null);
        return exitCodeInfo;
    }

    @Nullable
    public static final ExitCodeInfo calculateExitCodeInfo(@NotNull RunShellStateProviderV1 $this$calculateExitCodeInfo) {
        Intrinsics.checkNotNullParameter((Object)$this$calculateExitCodeInfo, (String)"<this>");
        return RunShellCommandToolV1Kt.calculateExitCodeInfo((String)$this$calculateExitCodeInfo.getExitCode().getValue(), $this$calculateExitCodeInfo.getCommand(), $this$calculateExitCodeInfo.getShell());
    }

    private static final CharSequence collapseCarriageReturns$lambda$0(String line) {
        CharSequence charSequence;
        List parts;
        Object object;
        Intrinsics.checkNotNullParameter((Object)line, (String)"line");
        if (!StringsKt.contains$default((CharSequence)line, (char)'\r', (boolean)false, (int)2, null) && !StringsKt.contains$default((CharSequence)line, (char)'\b', (boolean)false, (int)2, null)) {
            return line;
        }
        String current2 = line;
        if (StringsKt.contains$default((CharSequence)current2, (char)'\b', (boolean)false, (int)2, null)) {
            StringBuilder sb = new StringBuilder();
            object = current2;
            int n = object.length();
            for (int j = 0; j < n; ++j) {
                char c = object.charAt(j);
                if (c == '\b') {
                    if (!(((CharSequence)sb).length() > 0)) continue;
                    sb.setLength(sb.length() - 1);
                    continue;
                }
                sb.append(c);
            }
            String string = sb.toString();
            Intrinsics.checkNotNullExpressionValue((Object)string, (String)"toString(...)");
            current2 = string;
        }
        if ((parts = StringsKt.split$default((CharSequence)current2, (char[])(object = (Object)new char[]{'\r'}), (boolean)false, (int)0, (int)6, null)).size() > 1) {
            String string;
            Object v2;
            block8: {
                List $this$lastOrNull$iv = parts;
                boolean $i$f$lastOrNull = false;
                ListIterator iterator$iv = $this$lastOrNull$iv.listIterator($this$lastOrNull$iv.size());
                while (iterator$iv.hasPrevious()) {
                    Object element$iv = iterator$iv.previous();
                    String it = (String)element$iv;
                    boolean bl = false;
                    boolean bl2 = ((CharSequence)it).length() > 0;
                    if (!bl2) continue;
                    v2 = element$iv;
                    break block8;
                }
                v2 = null;
            }
            if ((string = (String)v2) == null) {
                string = (String)CollectionsKt.last((List)parts);
            }
            charSequence = string;
        } else {
            charSequence = current2;
        }
        return charSequence;
    }
}


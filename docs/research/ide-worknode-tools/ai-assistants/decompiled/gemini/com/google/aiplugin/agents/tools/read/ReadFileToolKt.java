/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  org.jetbrains.annotations.NotNull
 */
package com.google.aiplugin.agents.tools.read;

import kotlin.Metadata;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000\u0010\n\u0000\n\u0002\u0010\u000e\n\u0002\b\b\n\u0002\u0010\b\n\u0000\"\u000e\u0010\u0000\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0002\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0003\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0004\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0005\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0006\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\u0007\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\b\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\"\u000e\u0010\t\u001a\u00020\nX\u0082T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u000b"}, d2={"FILE_BLOCKED_BY_AIEXCLUDE", "", "FILE_BLOCKED_BY_GITIGNORE", "COULD_NOT_GET_DOCUMENT", "INVALID_LINE_RANGE", "FILE_NOT_IN_PROJECT", "FILE_NOT_FOUND", "PATH_IS_DIRECTORY", "USER_REJECTED", "DEFAULT_LINE_NUMBER", "", "aiplugin.agents.agents-core"})
public final class ReadFileToolKt {
    @NotNull
    private static final String FILE_BLOCKED_BY_AIEXCLUDE = "File blocked by aiexclude";
    @NotNull
    private static final String FILE_BLOCKED_BY_GITIGNORE = "File blocked by gitignore";
    @NotNull
    private static final String COULD_NOT_GET_DOCUMENT = "Could not get document";
    @NotNull
    private static final String INVALID_LINE_RANGE = "Line range specified is invalid";
    @NotNull
    private static final String FILE_NOT_IN_PROJECT = "File not in project";
    @NotNull
    private static final String FILE_NOT_FOUND = "File not found";
    @NotNull
    private static final String PATH_IS_DIRECTORY = "Given path is a directory, not a file";
    @NotNull
    private static final String USER_REJECTED = "User rejected the proposed file read";
    private static final int DEFAULT_LINE_NUMBER = -1;
}


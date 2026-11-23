/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.fileTypes.FileType
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.idea.profilers.capture;

import com.android.tools.idea.profilers.capture.AndroidProfilerCaptureFileType;
import com.intellij.openapi.fileTypes.FileType;
import java.util.Arrays;
import java.util.List;
import org.jetbrains.annotations.NotNull;

public class PerfettoCaptureFileType
extends AndroidProfilerCaptureFileType {
    public static final List<String> EXTENSIONS = Arrays.asList("pftrace", "perfetto-trace", "perfetto");
    private static final PerfettoCaptureFileType INSTANCE = new PerfettoCaptureFileType();

    @NotNull
    public String getName() {
        return "PerfettoCapture";
    }

    @NotNull
    public String getDescription() {
        return "Perfetto capture file";
    }

    @NotNull
    public String getDefaultExtension() {
        return EXTENSIONS.get(0);
    }

    public static FileType getInstance() {
        return INSTANCE;
    }
}


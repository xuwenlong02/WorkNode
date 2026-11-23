/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.tools.profilers.cpu.config.ProfilingConfiguration$TraceType
 *  com.intellij.openapi.vfs.VirtualFile
 *  kotlin.Lazy
 *  kotlin.Metadata
 *  kotlin.jvm.internal.Intrinsics
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.idea.profilers.capture.unified;

import com.android.tools.idea.profilers.capture.PerfettoCaptureFileType;
import com.android.tools.idea.profilers.capture.unified.SupportedFormat;
import com.android.tools.profilers.cpu.config.ProfilingConfiguration;
import com.intellij.openapi.vfs.VirtualFile;
import java.util.Locale;
import kotlin.Lazy;
import kotlin.Metadata;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\"\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\b\u00c6\u0002\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J \u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00072\u000e\u0010\b\u001a\n\u0012\u0006\u0012\u0004\u0018\u00010\n0\tH\u0016\u00a8\u0006\u000b"}, d2={"Lcom/android/tools/idea/profilers/capture/unified/PerfettoTraceFormat;", "Lcom/android/tools/idea/profilers/capture/unified/SupportedFormat;", "<init>", "()V", "isSupported", "", "file", "Lcom/intellij/openapi/vfs/VirtualFile;", "traceTypeProvider", "Lkotlin/Lazy;", "Lcom/android/tools/profilers/cpu/config/ProfilingConfiguration$TraceType;", "intellij.android.profilersAndroid"})
public final class PerfettoTraceFormat
implements SupportedFormat {
    @NotNull
    public static final PerfettoTraceFormat INSTANCE = new PerfettoTraceFormat();

    private PerfettoTraceFormat() {
    }

    @Override
    public boolean isSupported(@NotNull VirtualFile file, @NotNull Lazy<? extends ProfilingConfiguration.TraceType> traceTypeProvider) {
        String extension;
        Intrinsics.checkNotNullParameter((Object)file, (String)"file");
        Intrinsics.checkNotNullParameter(traceTypeProvider, (String)"traceTypeProvider");
        if (PerfettoCaptureFileType.EXTENSIONS.contains(file.getExtension())) {
            return true;
        }
        String string = file.getExtension();
        if (string != null) {
            String string2 = string.toLowerCase(Locale.ROOT);
            v2 = string2;
            Intrinsics.checkNotNullExpressionValue((Object)string2, (String)"toLowerCase(...)");
        } else {
            v2 = extension = null;
        }
        if (!Intrinsics.areEqual((Object)extension, (Object)"trace")) {
            return false;
        }
        ProfilingConfiguration.TraceType detectedType = (ProfilingConfiguration.TraceType)traceTypeProvider.getValue();
        return detectedType == ProfilingConfiguration.TraceType.PERFETTO || detectedType == ProfilingConfiguration.TraceType.ATRACE;
    }
}


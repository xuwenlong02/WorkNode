/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.tools.profiler.proto.Common$Device
 *  kotlin.Metadata
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.tools.profilers.tasks.taskhandlers.singleartifact.cpu;

import com.android.tools.profiler.proto.Common;
import com.android.tools.profilers.cpu.CpuCaptureSessionArtifact;
import com.android.tools.profilers.cpu.config.AtraceConfiguration;
import com.android.tools.profilers.cpu.config.PerfettoSystemTraceConfiguration;
import com.android.tools.profilers.cpu.config.ProfilingConfiguration;
import com.android.tools.profilers.sessions.SessionArtifact;
import com.android.tools.profilers.sessions.SessionsManager;
import com.android.tools.profilers.taskbased.home.selections.deviceprocesses.ProcessListModel;
import com.android.tools.profilers.tasks.taskhandlers.singleartifact.cpu.CpuTaskHandler;
import kotlin.Metadata;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00006\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\u000e\n\u0000\u0018\u00002\u00020\u0001B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\u0004\b\u0006\u0010\u0007J\n\u0010\n\u001a\u0004\u0018\u00010\u000bH\u0014J\u0016\u0010\f\u001a\u00020\u00052\f\u0010\r\u001a\b\u0012\u0002\b\u0003\u0018\u00010\u000eH\u0016J\u001a\u0010\u000f\u001a\u00020\u00052\u0006\u0010\u0010\u001a\u00020\u00112\b\u0010\u0012\u001a\u0004\u0018\u00010\u000bH\u0014J\b\u0010\u0013\u001a\u00020\u0014H\u0016R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\b\u0010\tR\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0015"}, d2={"Lcom/android/tools/profilers/tasks/taskhandlers/singleartifact/cpu/SystemTraceTaskHandler;", "Lcom/android/tools/profilers/tasks/taskhandlers/singleartifact/cpu/CpuTaskHandler;", "sessionsManager", "Lcom/android/tools/profilers/sessions/SessionsManager;", "isTraceboxEnabled", "", "<init>", "(Lcom/android/tools/profilers/sessions/SessionsManager;Z)V", "getSessionsManager", "()Lcom/android/tools/profilers/sessions/SessionsManager;", "getCpuRecordingConfig", "Lcom/android/tools/profilers/cpu/config/ProfilingConfiguration;", "supportsArtifact", "artifact", "Lcom/android/tools/profilers/sessions/SessionArtifact;", "isDeviceSupported", "device", "Lcom/android/tools/profiler/proto/Common$Device;", "config", "getTaskName", "", "intellij.android.profilers"})
@SourceDebugExtension(value={"SMAP\nSystemTraceTaskHandler.kt\nKotlin\n*S Kotlin\n*F\n+ 1 SystemTraceTaskHandler.kt\ncom/android/tools/profilers/tasks/taskhandlers/singleartifact/cpu/SystemTraceTaskHandler\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,51:1\n1#2:52\n*E\n"})
public final class SystemTraceTaskHandler
extends CpuTaskHandler {
    @NotNull
    private final SessionsManager sessionsManager;
    private final boolean isTraceboxEnabled;

    public SystemTraceTaskHandler(@NotNull SessionsManager sessionsManager, boolean isTraceboxEnabled) {
        Intrinsics.checkNotNullParameter((Object)((Object)sessionsManager), (String)"sessionsManager");
        super(sessionsManager);
        this.sessionsManager = sessionsManager;
        this.isTraceboxEnabled = isTraceboxEnabled;
    }

    @NotNull
    public final SessionsManager getSessionsManager() {
        return this.sessionsManager;
    }

    @Override
    @Nullable
    protected ProfilingConfiguration getCpuRecordingConfig() {
        ProfilingConfiguration profilingConfiguration;
        ProfilingConfiguration profilingConfiguration2;
        ProcessListModel.ProfilerDeviceSelection selectedDevice = this.sessionsManager.getStudioProfilers().getTaskHomeTabModel().getSelectedDevice();
        PerfettoSystemTraceConfiguration it = profilingConfiguration2 = new PerfettoSystemTraceConfiguration(this.getTaskName(), this.isTraceboxEnabled);
        boolean bl = false;
        PerfettoSystemTraceConfiguration perfettoSystemTraceConfiguration = selectedDevice != null && this.isDeviceSupported(selectedDevice.getDevice(), it) ? profilingConfiguration2 : null;
        if (perfettoSystemTraceConfiguration != null) {
            profilingConfiguration = perfettoSystemTraceConfiguration;
        } else {
            it = profilingConfiguration2 = new AtraceConfiguration(this.getTaskName());
            boolean bl2 = false;
            profilingConfiguration = selectedDevice != null && this.isDeviceSupported(selectedDevice.getDevice(), it) ? profilingConfiguration2 : null;
        }
        return profilingConfiguration;
    }

    @Override
    public boolean supportsArtifact(@Nullable SessionArtifact<?> artifact2) {
        return artifact2 instanceof CpuCaptureSessionArtifact && ((CpuCaptureSessionArtifact)artifact2).getArtifactProto().hasConfiguration() && (((CpuCaptureSessionArtifact)artifact2).getArtifactProto().getConfiguration().hasPerfettoOptions() || ((CpuCaptureSessionArtifact)artifact2).getArtifactProto().getConfiguration().hasAtraceOptions());
    }

    /*
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    @Override
    protected boolean isDeviceSupported(@NotNull Common.Device device, @Nullable ProfilingConfiguration config) {
        Intrinsics.checkNotNullParameter((Object)device, (String)"device");
        if (!super.isDeviceSupported(device, config)) return false;
        if (!device.getIsEmulator()) return true;
        if (!(config instanceof AtraceConfiguration)) return true;
        if (device.getFeatureLevel() != 24) {
            if (device.getFeatureLevel() != 25) return true;
        }
        String string = device.getCpuAbi();
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"getCpuAbi(...)");
        if (StringsKt.contains((CharSequence)string, (CharSequence)"arm", (boolean)true)) return false;
        return true;
    }

    @Override
    @NotNull
    public String getTaskName() {
        return "System Trace";
    }
}


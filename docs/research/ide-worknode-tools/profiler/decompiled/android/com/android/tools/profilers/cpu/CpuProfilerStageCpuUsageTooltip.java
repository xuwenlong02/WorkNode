/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.tools.adtui.model.DurationDataModel
 *  com.android.tools.adtui.model.RangeSelectionModel
 *  com.android.tools.adtui.model.TooltipModel
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.profilers.cpu;

import com.android.tools.adtui.model.DurationDataModel;
import com.android.tools.adtui.model.RangeSelectionModel;
import com.android.tools.adtui.model.TooltipModel;
import com.android.tools.profilers.cpu.CpuProfilerStage;
import com.android.tools.profilers.cpu.CpuTraceInfo;
import org.jetbrains.annotations.NotNull;

public class CpuProfilerStageCpuUsageTooltip
implements TooltipModel {
    @NotNull
    private final CpuProfilerStage.CpuStageLegends myLegends;
    @NotNull
    private final RangeSelectionModel myRangeSelectionModel;
    @NotNull
    private final DurationDataModel<CpuTraceInfo> myTraceDurations;

    public CpuProfilerStageCpuUsageTooltip(@NotNull CpuProfilerStage stage) {
        this(new CpuProfilerStage.CpuStageLegends(stage.getCpuUsage(), stage.getStudioProfilers().getTimeline().getTooltipRange()), stage.getRangeSelectionModel(), stage.getTraceDurations());
    }

    public CpuProfilerStageCpuUsageTooltip(@NotNull CpuProfilerStage.CpuStageLegends cpuStageLegends, @NotNull RangeSelectionModel rangeSelectionModel2, @NotNull DurationDataModel<CpuTraceInfo> traceDurations) {
        this.myLegends = cpuStageLegends;
        this.myRangeSelectionModel = rangeSelectionModel2;
        this.myTraceDurations = traceDurations;
    }

    @NotNull
    public CpuProfilerStage.CpuStageLegends getLegends() {
        return this.myLegends;
    }

    @NotNull
    public RangeSelectionModel getRangeSelectionModel() {
        return this.myRangeSelectionModel;
    }

    @NotNull
    public DurationDataModel<CpuTraceInfo> getTraceDurations() {
        return this.myTraceDurations;
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.tools.adtui.LegendComponent
 *  com.android.tools.adtui.LegendComponent$Builder
 *  com.android.tools.adtui.LegendComponent$Orientation
 *  com.android.tools.adtui.LegendConfig
 *  com.android.tools.adtui.LegendConfig$IconType
 *  com.android.tools.adtui.TabularLayout
 *  com.android.tools.adtui.TabularLayout$Constraint
 *  com.android.tools.adtui.TooltipView
 *  com.android.tools.adtui.model.SeriesData
 *  com.android.tools.adtui.model.legend.Legend
 *  com.android.tools.adtui.model.legend.LegendComponentModel
 *  com.intellij.util.ui.JBUI$Borders
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.profilers.cpu;

import com.android.tools.adtui.LegendComponent;
import com.android.tools.adtui.LegendConfig;
import com.android.tools.adtui.TabularLayout;
import com.android.tools.adtui.TooltipView;
import com.android.tools.adtui.model.SeriesData;
import com.android.tools.adtui.model.legend.Legend;
import com.android.tools.adtui.model.legend.LegendComponentModel;
import com.android.tools.profilers.ProfilerColors;
import com.android.tools.profilers.Stage;
import com.android.tools.profilers.StageView;
import com.android.tools.profilers.cpu.CpuProfilerStage;
import com.android.tools.profilers.cpu.CpuProfilerStageCpuUsageTooltip;
import com.android.tools.profilers.cpu.CpuTraceInfo;
import com.android.tools.profilers.cpu.ProfilingTechnology;
import com.intellij.util.ui.JBUI;
import java.awt.Component;
import java.awt.LayoutManager;
import java.util.List;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JSeparator;
import javax.swing.border.Border;
import org.jetbrains.annotations.NotNull;

class CpuProfilerStageCpuUsageTooltipView
extends TooltipView {
    @NotNull
    private final CpuProfilerStageCpuUsageTooltip myTooltip;
    @NotNull
    private final JLabel mySelectionLabel;

    CpuProfilerStageCpuUsageTooltipView(@NotNull StageView view, @NotNull CpuProfilerStageCpuUsageTooltip tooltip) {
        super(((Stage)((Object)view.getStage())).getTimeline());
        this.myTooltip = tooltip;
        this.mySelectionLabel = new JLabel();
    }

    protected void updateTooltip() {
        boolean canSelect = this.myTooltip.getRangeSelectionModel().canSelectRange(this.getTimeline().getTooltipRange());
        if (canSelect) {
            List traceSeries = this.myTooltip.getTraceDurations().getSeries().getSeriesForRange(this.getTimeline().getTooltipRange());
            if (traceSeries.isEmpty()) {
                return;
            }
            SeriesData trace = (SeriesData)traceSeries.get(0);
            String name = ProfilingTechnology.fromTraceConfiguration(((CpuTraceInfo)trace.value).getTraceInfo().getConfiguration()).getName();
            this.mySelectionLabel.setText(name);
        } else {
            this.mySelectionLabel.setText("Selection Unavailable");
        }
    }

    @NotNull
    protected JComponent createTooltip() {
        JPanel panel = new JPanel((LayoutManager)new TabularLayout("*", "*,Fit"));
        JPanel detailsPanel = new JPanel((LayoutManager)new TabularLayout("*", "Fit,Fit-"));
        CpuProfilerStage.CpuStageLegends legends2 = this.myTooltip.getLegends();
        LegendComponent legend = new LegendComponent.Builder((LegendComponentModel)legends2).setVerticalPadding(0).setOrientation(LegendComponent.Orientation.VERTICAL).build();
        legend.setForeground(ProfilerColors.TOOLTIP_TEXT);
        legend.configure((Legend)legends2.getCpuLegend(), new LegendConfig(LegendConfig.IconType.BOX, ProfilerColors.CPU_USAGE_CAPTURED));
        legend.configure((Legend)legends2.getOthersLegend(), new LegendConfig(LegendConfig.IconType.BOX, ProfilerColors.CPU_OTHER_USAGE_CAPTURED));
        legend.configure((Legend)legends2.getThreadsLegend(), new LegendConfig(LegendConfig.IconType.DASHED_LINE, ProfilerColors.THREADS_COUNT_CAPTURED));
        panel.add((Component)legend, new TabularLayout.Constraint(0, 0));
        JSeparator separator = new JSeparator(0);
        separator.setBorder((Border)JBUI.Borders.empty((int)8, (int)0));
        detailsPanel.add((Component)separator, new TabularLayout.Constraint(0, 0));
        this.mySelectionLabel.setFont(TOOLTIP_BODY_FONT);
        this.mySelectionLabel.setForeground(ProfilerColors.TOOLTIP_LOW_CONTRAST);
        detailsPanel.add((Component)this.mySelectionLabel, new TabularLayout.Constraint(1, 0));
        panel.add((Component)detailsPanel, new TabularLayout.Constraint(1, 0));
        return panel;
    }
}


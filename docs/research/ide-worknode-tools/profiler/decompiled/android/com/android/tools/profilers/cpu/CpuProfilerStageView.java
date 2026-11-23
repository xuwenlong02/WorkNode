/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.tools.adtui.RangeTooltipComponent
 *  com.android.tools.adtui.TabularLayout
 *  com.android.tools.adtui.TabularLayout$Constraint
 *  com.android.tools.adtui.common.AdtUiUtils
 *  com.android.tools.adtui.instructions.InstructionsPanel
 *  com.android.tools.adtui.instructions.InstructionsPanel$Builder
 *  com.android.tools.adtui.instructions.RenderInstruction
 *  com.android.tools.adtui.instructions.TextInstruction
 *  com.android.tools.adtui.model.Timeline
 *  com.android.tools.adtui.stdui.TimelineScrollbar
 *  com.android.tools.profiler.proto.Common$Device
 *  com.google.common.annotations.VisibleForTesting
 *  com.intellij.ui.JBSplitter
 *  com.intellij.util.ui.UIUtilities
 *  kotlin.Unit
 *  kotlin.jvm.functions.Function1
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.profilers.cpu;

import com.android.tools.adtui.RangeTooltipComponent;
import com.android.tools.adtui.TabularLayout;
import com.android.tools.adtui.common.AdtUiUtils;
import com.android.tools.adtui.instructions.InstructionsPanel;
import com.android.tools.adtui.instructions.RenderInstruction;
import com.android.tools.adtui.instructions.TextInstruction;
import com.android.tools.adtui.model.Timeline;
import com.android.tools.adtui.stdui.TimelineScrollbar;
import com.android.tools.profiler.proto.Common;
import com.android.tools.profilers.DismissibleMessage;
import com.android.tools.profilers.ProfilerFonts;
import com.android.tools.profilers.ProfilerLayout;
import com.android.tools.profilers.ProfilerTooltipMouseAdapter;
import com.android.tools.profilers.RecordingOption;
import com.android.tools.profilers.RecordingOptionsView;
import com.android.tools.profilers.Stage;
import com.android.tools.profilers.StageView;
import com.android.tools.profilers.StudioProfilersView;
import com.android.tools.profilers.SupportLevel;
import com.android.tools.profilers.cpu.CpuProfilerContextMenuInstaller;
import com.android.tools.profilers.cpu.CpuProfilerStage;
import com.android.tools.profilers.cpu.CpuProfilerStageCpuUsageTooltip;
import com.android.tools.profilers.cpu.CpuProfilerStageCpuUsageTooltipView;
import com.android.tools.profilers.cpu.CpuThreadsTooltip;
import com.android.tools.profilers.cpu.CpuThreadsTooltipView;
import com.android.tools.profilers.cpu.CpuUsageView;
import com.android.tools.profilers.cpu.DetailedCpuChart;
import com.android.tools.profilers.cpu.config.ProfilingConfiguration;
import com.android.tools.profilers.event.EventMonitor;
import com.android.tools.profilers.event.EventMonitorView;
import com.android.tools.profilers.event.LifecycleTooltip;
import com.android.tools.profilers.event.LifecycleTooltipView;
import com.android.tools.profilers.event.UserEventTooltip;
import com.android.tools.profilers.event.UserEventTooltipView;
import com.android.tools.profilers.sessions.SessionAspect;
import com.android.tools.profilers.sessions.SessionsManager;
import com.google.common.annotations.VisibleForTesting;
import com.intellij.ui.JBSplitter;
import com.intellij.util.ui.UIUtilities;
import java.awt.Component;
import java.awt.FlowLayout;
import java.awt.Font;
import java.awt.FontMetrics;
import java.util.function.Consumer;
import javax.swing.JComponent;
import javax.swing.JPanel;
import javax.swing.MutableComboBoxModel;
import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import org.jetbrains.annotations.NotNull;

public class CpuProfilerStageView
extends StageView<CpuProfilerStage> {
    private static final float SPLITTER_DEFAULT_RATIO = 0.2f;
    private static final String SHOW_PROFILEABLE_MESSAGE = "profileable.cpu.message";
    private final CpuProfilerStage myStage;
    @NotNull
    private final RecordingOptionsView myRecordingOptionsView;
    @NotNull
    private final RangeTooltipComponent myTooltipComponent;
    @NotNull
    private final DetailedCpuChart myDetailedCpuChart;

    public CpuProfilerStageView(@NotNull StudioProfilersView profilersView, @NotNull CpuProfilerStage stage) {
        super(profilersView, stage);
        this.myStage = stage;
        this.myDetailedCpuChart = new DetailedCpuChart(profilersView, this.myStage);
        this.myTooltipComponent = new RangeTooltipComponent((Timeline)((CpuProfilerStage)this.getStage()).getTimeline(), (JComponent)this.getTooltipPanel(), this.getProfilersView().getComponent(), this::shouldShowTooltipSeekComponent);
        this.getTooltipBinder().bind(CpuProfilerStageCpuUsageTooltip.class, CpuProfilerStageCpuUsageTooltipView::new);
        this.getTooltipBinder().bind(CpuThreadsTooltip.class, (stageView, tooltip) -> new CpuThreadsTooltipView(stageView.getComponent(), (CpuThreadsTooltip)((Object)tooltip)));
        this.getTooltipBinder().bind(LifecycleTooltip.class, (stageView, tooltip) -> new LifecycleTooltipView(stageView.getComponent(), (LifecycleTooltip)tooltip));
        this.getTooltipBinder().bind(UserEventTooltip.class, (stageView, tooltip) -> new UserEventTooltipView(stageView.getComponent(), (UserEventTooltip)tooltip));
        this.getTooltipPanel().setLayout(new FlowLayout(0, 0, 0));
        CpuUsageView usageView = this.myDetailedCpuChart.getUsageView();
        this.myTooltipComponent.registerListenersOn((JComponent)((Object)usageView));
        ProfilerTooltipMouseAdapter listener = new ProfilerTooltipMouseAdapter(this.myStage, () -> new CpuProfilerStageCpuUsageTooltip(this.myStage));
        usageView.addMouseListener(listener);
        JPanel details = this.myDetailedCpuChart.createCpuDetailsPanel(3, this.myTooltipComponent);
        EventMonitor eventMonitor = stage.getEventMonitor();
        if (eventMonitor != null) {
            EventMonitorView eventsView = new EventMonitorView(profilersView, eventMonitor);
            eventsView.registerTooltip(this.myTooltipComponent, (Stage)((Object)this.getStage()));
            details.add((Component)eventsView.getComponent(), new TabularLayout.Constraint(0, 0));
        }
        details.add((Component)this.buildTimeAxis(this.myStage.getStudioProfilers()), new TabularLayout.Constraint(3, 0));
        details.add((Component)new TimelineScrollbar((Timeline)this.myStage.getTimeline(), (JComponent)details), new TabularLayout.Constraint(4, 0));
        this.myRecordingOptionsView = new RecordingOptionsView(((CpuProfilerStage)this.getStage()).getRecordingModel(), (Function1<? super MutableComboBoxModel<RecordingOption>, Unit>)((Function1)this::editConfigurations));
        JBSplitter splitter = new JBSplitter(false);
        splitter.setFirstComponent((JComponent)((Object)this.myRecordingOptionsView));
        splitter.setSecondComponent((JComponent)details);
        splitter.getDivider().setBorder(AdtUiUtils.DEFAULT_VERTICAL_BORDERS);
        splitter.setProportion(0.2f);
        this.getComponent().add((Component)splitter, "Center");
        CpuProfilerContextMenuInstaller.install(this.myStage, this.getIdeComponents(), (JComponent)((Object)usageView), this.getComponent());
        this.getProfilersView().installCommonMenuItems((JComponent)((Object)usageView));
        SessionsManager sessions = ((CpuProfilerStage)this.getStage()).getStudioProfilers().getSessionsManager();
        sessions.addDependency(this).onChange((Enum)SessionAspect.SELECTED_SESSION, this::sessionChanged);
        sessions.addDependency(this).onChange((Enum)SessionAspect.PROFILING_SESSION, this::sessionChanged);
        if (!((CpuProfilerStage)this.getStage()).hasUserUsedCpuCapture()) {
            this.installProfilingInstructions((JPanel)((Object)usageView));
        }
        this.sessionChanged();
    }

    @Override
    public JPanel getToolbar() {
        return ((CpuProfilerStage)this.getStage()).getStudioProfilers().getSelectedSessionSupportLevel() == SupportLevel.PROFILEABLE ? DismissibleMessage.of(((CpuProfilerStage)this.getStage()).getStudioProfilers(), SHOW_PROFILEABLE_MESSAGE, "Some features are disabled for profileable processes.", "https://d.android.com/r/studio-ui/profiler/profileable") : new JPanel();
    }

    private void sessionChanged() {
        boolean sessionAlive = SessionsManager.isSessionAlive(((CpuProfilerStage)this.getStage()).getStudioProfilers().getSessionsManager().getSelectedSession());
        this.myRecordingOptionsView.setEnabled(sessionAlive);
    }

    private Unit editConfigurations(MutableComboBoxModel<RecordingOption> model) {
        Consumer<ProfilingConfiguration> dialogCallback = configuration -> {
            this.myStage.getProfilerConfigModel().updateProfilingConfigurations();
            this.myStage.refreshRecordingConfigurations();
        };
        Common.Device selectedDevice = this.myStage.getStudioProfilers().getDevice();
        int deviceFeatureLevel = selectedDevice != null ? selectedDevice.getFeatureLevel() : 0;
        this.getIdeComponents().openCpuProfilingConfigurationsDialog(this.myStage.getProfilerConfigModel(), deviceFeatureLevel, dialogCallback, this.getProfilersView().getStudioProfilers().getIdeServices());
        this.myStage.getStudioProfilers().getIdeServices().getFeatureTracker().trackOpenProfilingConfigDialog();
        return Unit.INSTANCE;
    }

    private void installProfilingInstructions(@NotNull JPanel parent) {
        assert (parent.getLayout().getClass() == TabularLayout.class);
        FontMetrics metrics = UIUtilities.getFontMetrics((JComponent)parent, (Font)ProfilerFonts.H2_FONT);
        InstructionsPanel panel = new InstructionsPanel.Builder(new RenderInstruction[]{new TextInstruction(metrics, "Click Record to start capturing CPU activity")}).setEaseOut(this.myStage.getInstructionsEaseOutModel(), parent::remove).setBackgroundCornerRadius(ProfilerLayout.PROFILING_INSTRUCTIONS_BACKGROUND_ARC_DIAMETER, ProfilerLayout.PROFILING_INSTRUCTIONS_BACKGROUND_ARC_DIAMETER).build();
        parent.add((Component)panel, new TabularLayout.Constraint(0, 0), 0);
    }

    @VisibleForTesting
    boolean shouldShowTooltipSeekComponent() {
        return this.myStage.getTooltip() instanceof CpuProfilerStageCpuUsageTooltip;
    }
}


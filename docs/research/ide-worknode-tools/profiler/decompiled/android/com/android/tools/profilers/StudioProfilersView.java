/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.Disposable
 *  kotlin.Metadata
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.tools.profilers;

import com.android.tools.profilers.IdeProfilerComponents;
import com.android.tools.profilers.StageView;
import com.android.tools.profilers.StageWithToolbarView;
import com.android.tools.profilers.StudioProfilers;
import com.intellij.openapi.Disposable;
import javax.swing.JComponent;
import javax.swing.JPanel;
import kotlin.Metadata;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000@\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\bf\u0018\u00002\u00020\u0001J\u0010\u0010\u001a\u001a\u00020\u001b2\u0006\u0010\n\u001a\u00020\u000bH&R\u0012\u0010\u0002\u001a\u00020\u0003X\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0004\u0010\u0005R\u0012\u0010\u0006\u001a\u00020\u0007X\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\b\u0010\tR\u0012\u0010\n\u001a\u00020\u000bX\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\f\u0010\rR\u0012\u0010\u000e\u001a\u00020\u000fX\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0010\u0010\u0011R\u0012\u0010\u0012\u001a\u00020\u0013X\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0014\u0010\u0015R\u0018\u0010\u0016\u001a\b\u0012\u0002\b\u0003\u0018\u00010\u0017X\u00a6\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0018\u0010\u0019\u00a8\u0006\u001c\u00c0\u0006\u0003"}, d2={"Lcom/android/tools/profilers/StudioProfilersView;", "Lcom/intellij/openapi/Disposable;", "studioProfilers", "Lcom/android/tools/profilers/StudioProfilers;", "getStudioProfilers", "()Lcom/android/tools/profilers/StudioProfilers;", "ideProfilerComponents", "Lcom/android/tools/profilers/IdeProfilerComponents;", "getIdeProfilerComponents", "()Lcom/android/tools/profilers/IdeProfilerComponents;", "component", "Ljavax/swing/JComponent;", "getComponent", "()Ljavax/swing/JComponent;", "stageWithToolbarView", "Lcom/android/tools/profilers/StageWithToolbarView;", "getStageWithToolbarView", "()Lcom/android/tools/profilers/StageWithToolbarView;", "stageComponent", "Ljavax/swing/JPanel;", "getStageComponent", "()Ljavax/swing/JPanel;", "stageView", "Lcom/android/tools/profilers/StageView;", "getStageView", "()Lcom/android/tools/profilers/StageView;", "installCommonMenuItems", "", "intellij.android.profilers.ui"})
public interface StudioProfilersView
extends Disposable {
    @NotNull
    public StudioProfilers getStudioProfilers();

    @NotNull
    public IdeProfilerComponents getIdeProfilerComponents();

    @NotNull
    public JComponent getComponent();

    @NotNull
    public StageWithToolbarView getStageWithToolbarView();

    @NotNull
    public JPanel getStageComponent();

    @Nullable
    public StageView<?> getStageView();

    public void installCommonMenuItems(@NotNull JComponent var1);
}


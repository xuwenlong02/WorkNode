/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  kotlin.Metadata
 *  kotlin.jvm.internal.Intrinsics
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.profilers;

import androidx.compose.runtime.internal.StabilityInferred;
import com.android.tools.profilers.IdeProfilerComponents;
import com.android.tools.profilers.taskbased.pastrecordings.PastRecordingsTabModel;
import com.android.tools.profilers.taskbased.tabs.pastrecordings.TaskPastRecordingsTabComponent;
import javax.swing.JPanel;
import kotlin.Metadata;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000 \n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\b\u0007\u0018\u00002\u00020\u0001B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\u0004\b\u0006\u0010\u0007R\u0011\u0010\b\u001a\u00020\t\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\u000b\u00a8\u0006\f"}, d2={"Lcom/android/tools/profilers/StudioProfilersPastRecordingsTabView;", "", "pastRecordingsTabModel", "Lcom/android/tools/profilers/taskbased/pastrecordings/PastRecordingsTabModel;", "ideProfilerComponents", "Lcom/android/tools/profilers/IdeProfilerComponents;", "<init>", "(Lcom/android/tools/profilers/taskbased/pastrecordings/PastRecordingsTabModel;Lcom/android/tools/profilers/IdeProfilerComponents;)V", "panel", "Ljavax/swing/JPanel;", "getPanel", "()Ljavax/swing/JPanel;", "intellij.android.profilers.ui"})
@StabilityInferred(parameters=0)
public final class StudioProfilersPastRecordingsTabView {
    @NotNull
    private final JPanel panel;
    public static final int $stable = 8;

    public StudioProfilersPastRecordingsTabView(@NotNull PastRecordingsTabModel pastRecordingsTabModel, @NotNull IdeProfilerComponents ideProfilerComponents) {
        Intrinsics.checkNotNullParameter((Object)pastRecordingsTabModel, (String)"pastRecordingsTabModel");
        Intrinsics.checkNotNullParameter((Object)ideProfilerComponents, (String)"ideProfilerComponents");
        this.panel = (JPanel)((Object)new TaskPastRecordingsTabComponent(pastRecordingsTabModel, ideProfilerComponents));
    }

    @NotNull
    public final JPanel getPanel() {
        return this.panel;
    }
}


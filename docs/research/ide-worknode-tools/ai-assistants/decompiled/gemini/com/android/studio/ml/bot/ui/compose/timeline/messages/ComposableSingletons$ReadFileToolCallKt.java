/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.foundation.layout.RowScope
 *  androidx.compose.runtime.Composable
 *  androidx.compose.runtime.ComposableTarget
 *  androidx.compose.runtime.Composer
 *  androidx.compose.runtime.ComposerKt
 *  androidx.compose.runtime.internal.ComposableLambdaKt
 *  kotlin.Metadata
 *  kotlin.Unit
 *  kotlin.jvm.functions.Function4
 *  kotlin.jvm.internal.Intrinsics
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.jewel.ui.icon.IconKey
 *  org.jetbrains.jewel.ui.icon.IntelliJIconKey
 *  org.jetbrains.jewel.ui.icons.AllIconsKeys$Actions
 */
package com.android.studio.ml.bot.ui.compose.timeline.messages;

import androidx.compose.foundation.layout.RowScope;
import androidx.compose.runtime.Composable;
import androidx.compose.runtime.ComposableTarget;
import androidx.compose.runtime.Composer;
import androidx.compose.runtime.ComposerKt;
import androidx.compose.runtime.internal.ComposableLambdaKt;
import com.android.studio.ml.SmlBundle;
import com.android.studio.ml.bot.ui.compose.components.agent.ToolIconAndTitleUiKt;
import kotlin.Metadata;
import kotlin.Unit;
import kotlin.jvm.functions.Function4;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.jewel.ui.icon.IconKey;
import org.jetbrains.jewel.ui.icon.IntelliJIconKey;
import org.jetbrains.jewel.ui.icons.AllIconsKeys;

@Metadata(mv={2, 0, 0}, k=3, xi=48)
public final class ComposableSingletons$ReadFileToolCallKt {
    @NotNull
    public static final ComposableSingletons$ReadFileToolCallKt INSTANCE = new ComposableSingletons$ReadFileToolCallKt();
    @NotNull
    private static Function4<RowScope, Boolean, Composer, Integer, Unit> lambda$844672060 = (Function4)ComposableLambdaKt.composableLambdaInstance((int)844672060, (boolean)false, ComposableSingletons$ReadFileToolCallKt::lambda_844672060$lambda$0);

    @NotNull
    public final Function4<RowScope, Boolean, Composer, Integer, Unit> getLambda$844672060$aiplugin_core_aicore() {
        return lambda$844672060;
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit lambda_844672060$lambda$0(RowScope $this$SimpleToolCallUi, boolean isCollapsed, Composer $composer, int $changed) {
        Intrinsics.checkNotNullParameter((Object)$this$SimpleToolCallUi, (String)"$this$SimpleToolCallUi");
        int $dirty = $changed;
        if (($changed & 0x30) == 0) {
            $dirty |= $composer.changed(isCollapsed) ? 32 : 16;
        }
        if ($composer.shouldExecute(($dirty & 0x91) != 144, $dirty & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)844672060, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.ui.compose.timeline.messages.ComposableSingletons$ReadFileToolCallKt.lambda$844672060.<anonymous> (ReadFileToolCall.kt:92)");
            }
            ToolIconAndTitleUiKt.ToolIconAndTitle((IconKey)AllIconsKeys.Actions.Preview, SmlBundle.message("sml.studiobot.timeline.agent.tool.readFile.verb", new Object[0]), isCollapsed, null, true, $composer, 0x6006 | IntelliJIconKey.$stable | 0x380 & $dirty << 3, 8);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }
}


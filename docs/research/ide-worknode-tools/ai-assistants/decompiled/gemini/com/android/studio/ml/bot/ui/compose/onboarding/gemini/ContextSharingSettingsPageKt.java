/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.foundation.layout.PaddingKt
 *  androidx.compose.foundation.layout.PaddingValues
 *  androidx.compose.foundation.layout.SizeKt
 *  androidx.compose.runtime.Composable
 *  androidx.compose.runtime.ComposableTarget
 *  androidx.compose.runtime.Composer
 *  androidx.compose.runtime.ComposerKt
 *  androidx.compose.runtime.MutableState
 *  androidx.compose.runtime.RecomposeScopeImplKt
 *  androidx.compose.runtime.ScopeUpdateScope
 *  androidx.compose.runtime.SnapshotStateKt
 *  androidx.compose.runtime.State
 *  androidx.compose.runtime.internal.ComposableLambdaKt
 *  androidx.compose.ui.Modifier
 *  androidx.compose.ui.unit.Dp
 *  kotlin.Metadata
 *  kotlin.Unit
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.bot.ui.compose.onboarding.gemini;

import androidx.compose.foundation.layout.PaddingKt;
import androidx.compose.foundation.layout.PaddingValues;
import androidx.compose.foundation.layout.SizeKt;
import androidx.compose.runtime.Composable;
import androidx.compose.runtime.ComposableTarget;
import androidx.compose.runtime.Composer;
import androidx.compose.runtime.ComposerKt;
import androidx.compose.runtime.MutableState;
import androidx.compose.runtime.RecomposeScopeImplKt;
import androidx.compose.runtime.ScopeUpdateScope;
import androidx.compose.runtime.SnapshotStateKt;
import androidx.compose.runtime.State;
import androidx.compose.runtime.internal.ComposableLambdaKt;
import androidx.compose.ui.Modifier;
import androidx.compose.ui.unit.Dp;
import com.android.studio.ml.bot.configuration.ContextSharingMode;
import com.android.studio.ml.bot.ui.compose.onboarding.ComposeOnboardingPageScaffoldKt;
import com.android.studio.ml.bot.ui.compose.onboarding.aida.SimplifiedOnboardingPage3Kt;
import kotlin.Metadata;
import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000*\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\u001ag\u0010\u0000\u001a\u00020\u00012\b\u0010\u0002\u001a\u0004\u0018\u00010\u00032\u0012\u0010\u0004\u001a\u000e\u0012\u0004\u0012\u00020\u0003\u0012\u0004\u0012\u00020\u00010\u00052\f\u0010\u0006\u001a\b\u0012\u0004\u0012\u00020\u00010\u00072\u0012\u0010\b\u001a\u000e\u0012\u0004\u0012\u00020\t\u0012\u0004\u0012\u00020\u00010\u00052\u000e\u0010\n\u001a\n\u0012\u0004\u0012\u00020\u0001\u0018\u00010\u00072\b\b\u0002\u0010\u000b\u001a\u00020\fH\u0007\u00a2\u0006\u0002\u0010\r\u00a8\u0006\u000e\u00b2\u0006\n\u0010\u000f\u001a\u00020\tX\u008a\u008e\u0002"}, d2={"ContextSharingSettingsPage", "", "userName", "", "onUrlClick", "Lkotlin/Function1;", "onBackClick", "Lkotlin/Function0;", "onSharingModeSelected", "Lcom/android/studio/ml/bot/configuration/ContextSharingMode;", "onCancelClick", "modifier", "Landroidx/compose/ui/Modifier;", "(Ljava/lang/String;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function0;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;II)V", "aiplugin.core.aicore", "selection"})
@SourceDebugExtension(value={"SMAP\nContextSharingSettingsPage.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ContextSharingSettingsPage.kt\ncom/android/studio/ml/bot/ui/compose/onboarding/gemini/ContextSharingSettingsPageKt\n+ 2 Composer.kt\nandroidx/compose/runtime/ComposerKt\n+ 3 Dp.kt\nandroidx/compose/ui/unit/DpKt\n+ 4 SnapshotState.kt\nandroidx/compose/runtime/SnapshotStateKt__SnapshotStateKt\n*L\n1#1,60:1\n1128#2,6:61\n1128#2,6:68\n1128#2,6:77\n122#3:67\n85#4:74\n117#4,2:75\n*S KotlinDebug\n*F\n+ 1 ContextSharingSettingsPage.kt\ncom/android/studio/ml/bot/ui/compose/onboarding/gemini/ContextSharingSettingsPageKt\n*L\n40#1:61,6\n47#1:68,6\n56#1:77,6\n49#1:67\n40#1:74\n40#1:75,2\n*E\n"})
public final class ContextSharingSettingsPageKt {
    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    public static final void ContextSharingSettingsPage(@Nullable String userName, @NotNull Function1<? super String, Unit> onUrlClick, @NotNull Function0<Unit> onBackClick, @NotNull Function1<? super ContextSharingMode, Unit> onSharingModeSelected, @Nullable Function0<Unit> onCancelClick, @Nullable Modifier modifier, @Nullable Composer $composer, int $changed, int n) {
        block17: {
            Intrinsics.checkNotNullParameter(onUrlClick, (String)"onUrlClick");
            Intrinsics.checkNotNullParameter(onBackClick, (String)"onBackClick");
            Intrinsics.checkNotNullParameter(onSharingModeSelected, (String)"onSharingModeSelected");
            $composer = $composer.startRestartGroup(-1984970318);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changed((Object)userName) ? 4 : 2;
            }
            if (($changed & 0x30) == 0) {
                $dirty |= $composer.changedInstance(onUrlClick) ? 32 : 16;
            }
            if (($changed & 0x180) == 0) {
                $dirty |= $composer.changedInstance(onBackClick) ? 256 : 128;
            }
            if (($changed & 0xC00) == 0) {
                $dirty |= $composer.changedInstance(onSharingModeSelected) ? 2048 : 1024;
            }
            if (($changed & 0x6000) == 0) {
                $dirty |= $composer.changedInstance(onCancelClick) ? 16384 : 8192;
            }
            if ((n & 0x20) != 0) {
                $dirty |= 0x30000;
            } else if (($changed & 0x30000) == 0) {
                $dirty |= $composer.changed((Object)modifier) ? 131072 : 65536;
            }
            if ($composer.shouldExecute(($dirty & 0x12493) != 74898, $dirty & 1)) {
                Object object;
                void invalid$iv;
                void $this$cache$iv;
                MutableState selection$delegate;
                Object object2;
                void $this$cache$iv2;
                if ((n & 0x20) != 0) {
                    modifier = (Modifier)Modifier.Companion;
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)-1984970318, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.ui.compose.onboarding.gemini.ContextSharingSettingsPage (ContextSharingSettingsPage.kt:38)");
                }
                Composer composer = $composer;
                boolean bl = false;
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv2.rememberedValue();
                boolean bl2 = false;
                if (it$iv == Composer.Companion.getEmpty()) {
                    boolean bl3 = false;
                    MutableState value$iv = SnapshotStateKt.mutableStateOf$default((Object)((Object)ContextSharingMode.Unknown), null, (int)2, null);
                    $this$cache$iv2.updateRememberedValue((Object)value$iv);
                    object2 = value$iv;
                } else {
                    object2 = it$iv;
                }
                boolean bl4 = ContextSharingSettingsPageKt.ContextSharingSettingsPage$lambda$1((MutableState<ContextSharingMode>)(selection$delegate = (MutableState)object2)) != ContextSharingMode.Unknown;
                int $this$dp$iv = 12;
                boolean $i$f$getDp22 = false;
                PaddingValues paddingValues = PaddingKt.PaddingValues-0680j_4((float)Dp.constructor-impl((float)$this$dp$iv));
                Modifier modifier2 = SizeKt.fillMaxWidth$default((Modifier)modifier, (float)0.0f, (int)1, null);
                boolean bl5 = true;
                boolean bl6 = bl4;
                boolean bl7 = true;
                Function0<Unit> function0 = onBackClick;
                Composer $i$f$getDp22 = $composer;
                bl2 = ($dirty & 0x1C00) == 2048;
                boolean $i$f$cache2 = false;
                Object it$iv2 = $this$cache$iv.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (invalid$iv != false || it$iv2 == Composer.Companion.getEmpty()) {
                    Function0<Unit> function02 = function0;
                    boolean bl8 = bl7;
                    boolean bl9 = bl6;
                    boolean bl10 = bl5;
                    boolean bl11 = false;
                    Function0 function03 = () -> ContextSharingSettingsPageKt.ContextSharingSettingsPage$lambda$3$0(onSharingModeSelected, selection$delegate);
                    bl5 = bl10;
                    bl6 = bl9;
                    bl7 = bl8;
                    function0 = function02;
                    Function0 value$iv = function03;
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv2;
                }
                ComposeOnboardingPageScaffoldKt.ComposeOnboardingPageScaffold(bl5, bl6, bl7, function0, (Function0<Unit>)((Function0)object), modifier2, paddingValues, onCancelClick, null, (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-850984208, (boolean)true, (arg_0, arg_1) -> ContextSharingSettingsPageKt.ContextSharingSettingsPage$lambda$4(userName, onUrlClick, selection$delegate, arg_0, arg_1), (Composer)$composer, (int)54)), $composer, 0x30180186 | 0x1C00 & $dirty << 3 | 0x1C00000 & $dirty << 9, 256);
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block17;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> ContextSharingSettingsPageKt.ContextSharingSettingsPage$lambda$5(userName, onUrlClick, onBackClick, onSharingModeSelected, onCancelClick, modifier, $changed, n, arg_0, arg_1));
        }
    }

    private static final Unit ContextSharingSettingsPage$lambda$3$0(Function1 $onSharingModeSelected, MutableState $selection$delegate) {
        $onSharingModeSelected.invoke((Object)ContextSharingSettingsPageKt.ContextSharingSettingsPage$lambda$1((MutableState<ContextSharingMode>)$selection$delegate));
        return Unit.INSTANCE;
    }

    private static final Unit ContextSharingSettingsPage$lambda$4$0$0(MutableState $selection$delegate, ContextSharingMode selected) {
        Intrinsics.checkNotNullParameter((Object)((Object)selected), (String)"selected");
        ContextSharingSettingsPageKt.ContextSharingSettingsPage$lambda$2((MutableState<ContextSharingMode>)$selection$delegate, selected);
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    private static final ContextSharingMode ContextSharingSettingsPage$lambda$1(MutableState<ContextSharingMode> $selection$delegate) {
        void $this$getValue$iv;
        State state2 = (State)$selection$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (ContextSharingMode)((Object)$this$getValue$iv.getValue());
    }

    /*
     * WARNING - void declaration
     */
    private static final void ContextSharingSettingsPage$lambda$2(MutableState<ContextSharingMode> $selection$delegate, ContextSharingMode contextSharingMode) {
        void $this$setValue$iv;
        MutableState<ContextSharingMode> mutableState = $selection$delegate;
        Object var3_3 = null;
        Object var4_4 = null;
        ContextSharingMode value$iv = contextSharingMode;
        boolean $i$f$setValue = false;
        $this$setValue$iv.setValue((Object)value$iv);
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ContextSharingSettingsPage$lambda$4(String $userName, Function1 $onUrlClick, MutableState $selection$delegate, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            Object object;
            void $this$cache$iv;
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-850984208, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.ui.compose.onboarding.gemini.ContextSharingSettingsPage.<anonymous> (ContextSharingSettingsPage.kt:51)");
            }
            String string = $userName;
            ContextSharingMode contextSharingMode = ContextSharingSettingsPageKt.ContextSharingSettingsPage$lambda$1((MutableState<ContextSharingMode>)$selection$delegate);
            Function1 function1 = $onUrlClick;
            Composer composer = $composer;
            boolean bl = false;
            boolean $i$f$cache = false;
            Object it$iv = $this$cache$iv.rememberedValue();
            boolean bl2 = false;
            if (it$iv == Composer.Companion.getEmpty()) {
                Function1 function12 = function1;
                ContextSharingMode contextSharingMode2 = contextSharingMode;
                String string2 = string;
                boolean bl3 = false;
                Function1 function13 = arg_0 -> ContextSharingSettingsPageKt.ContextSharingSettingsPage$lambda$4$0$0($selection$delegate, arg_0);
                string = string2;
                contextSharingMode = contextSharingMode2;
                function1 = function12;
                Function1 value$iv = function13;
                $this$cache$iv.updateRememberedValue((Object)value$iv);
                object = value$iv;
            } else {
                object = it$iv;
            }
            SimplifiedOnboardingPage3Kt.SimplifiedOnboardingPage3(string, contextSharingMode, (Function1<? super String, Unit>)function1, (Function1<? super ContextSharingMode, Unit>)((Function1)object), null, $composer, 3072, 16);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    private static final Unit ContextSharingSettingsPage$lambda$5(String $userName, Function1 $onUrlClick, Function0 $onBackClick, Function1 $onSharingModeSelected, Function0 $onCancelClick, Modifier $modifier, int $$changed, int $$default, Composer $composer, int $force) {
        ContextSharingSettingsPageKt.ContextSharingSettingsPage($userName, (Function1<? super String, Unit>)$onUrlClick, (Function0<Unit>)$onBackClick, (Function1<? super ContextSharingMode, Unit>)$onSharingModeSelected, (Function0<Unit>)$onCancelClick, $modifier, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)), $$default);
        return Unit.INSTANCE;
    }
}


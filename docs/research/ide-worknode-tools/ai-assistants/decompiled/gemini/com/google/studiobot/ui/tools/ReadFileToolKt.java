/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.foundation.layout.Arrangement
 *  androidx.compose.foundation.layout.Arrangement$Horizontal
 *  androidx.compose.foundation.layout.Arrangement$Vertical
 *  androidx.compose.foundation.layout.ColumnKt
 *  androidx.compose.foundation.layout.ColumnScope
 *  androidx.compose.foundation.layout.ColumnScopeInstance
 *  androidx.compose.foundation.layout.PaddingKt
 *  androidx.compose.foundation.layout.RowKt
 *  androidx.compose.foundation.layout.RowScope
 *  androidx.compose.foundation.layout.RowScopeInstance
 *  androidx.compose.foundation.layout.SizeKt
 *  androidx.compose.foundation.layout.SpacerKt
 *  androidx.compose.foundation.shape.RoundedCornerShapeKt
 *  androidx.compose.foundation.text.selection.SelectionContainerKt
 *  androidx.compose.runtime.Applier
 *  androidx.compose.runtime.Composable
 *  androidx.compose.runtime.ComposableTarget
 *  androidx.compose.runtime.ComposablesKt
 *  androidx.compose.runtime.Composer
 *  androidx.compose.runtime.ComposerKt
 *  androidx.compose.runtime.CompositionLocalMap
 *  androidx.compose.runtime.MutableState
 *  androidx.compose.runtime.RecomposeScopeImplKt
 *  androidx.compose.runtime.ScopeUpdateScope
 *  androidx.compose.runtime.SnapshotStateKt
 *  androidx.compose.runtime.State
 *  androidx.compose.runtime.Updater
 *  androidx.compose.runtime.internal.ComposableLambdaKt
 *  androidx.compose.runtime.saveable.RememberSaveableKt
 *  androidx.compose.ui.Alignment
 *  androidx.compose.ui.Alignment$Horizontal
 *  androidx.compose.ui.Alignment$Vertical
 *  androidx.compose.ui.ComposedModifierKt
 *  androidx.compose.ui.Modifier
 *  androidx.compose.ui.draw.ClipKt
 *  androidx.compose.ui.graphics.Shape
 *  androidx.compose.ui.layout.ContentScale
 *  androidx.compose.ui.layout.MeasurePolicy
 *  androidx.compose.ui.node.ComposeUiNode
 *  androidx.compose.ui.platform.TestTagKt
 *  androidx.compose.ui.text.TextStyle
 *  androidx.compose.ui.text.style.TextOverflow
 *  androidx.compose.ui.unit.Dp
 *  coil3.compose.SingletonAsyncImageKt
 *  kotlin.Metadata
 *  kotlin.Unit
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.functions.Function3
 *  kotlin.jvm.functions.Function4
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.jetbrains.jewel.foundation.theme.JewelTheme
 *  org.jetbrains.jewel.foundation.theme.JewelTheme$Companion
 *  org.jetbrains.jewel.ui.TypographyKt
 *  org.jetbrains.jewel.ui.component.LinkKt
 *  org.jetbrains.jewel.ui.component.TextKt
 *  org.jetbrains.jewel.ui.component.TooltipKt
 *  org.jetbrains.jewel.ui.component.styling.LinkStyle
 *  org.jetbrains.jewel.ui.icon.IconKey
 *  org.jetbrains.jewel.ui.icon.IntelliJIconKey
 *  org.jetbrains.jewel.ui.icons.AllIconsKeys$Actions
 */
package com.google.studiobot.ui.tools;

import androidx.compose.foundation.layout.Arrangement;
import androidx.compose.foundation.layout.ColumnKt;
import androidx.compose.foundation.layout.ColumnScope;
import androidx.compose.foundation.layout.ColumnScopeInstance;
import androidx.compose.foundation.layout.PaddingKt;
import androidx.compose.foundation.layout.RowKt;
import androidx.compose.foundation.layout.RowScope;
import androidx.compose.foundation.layout.RowScopeInstance;
import androidx.compose.foundation.layout.SizeKt;
import androidx.compose.foundation.layout.SpacerKt;
import androidx.compose.foundation.shape.RoundedCornerShapeKt;
import androidx.compose.foundation.text.selection.SelectionContainerKt;
import androidx.compose.runtime.Applier;
import androidx.compose.runtime.Composable;
import androidx.compose.runtime.ComposableTarget;
import androidx.compose.runtime.ComposablesKt;
import androidx.compose.runtime.Composer;
import androidx.compose.runtime.ComposerKt;
import androidx.compose.runtime.CompositionLocalMap;
import androidx.compose.runtime.MutableState;
import androidx.compose.runtime.RecomposeScopeImplKt;
import androidx.compose.runtime.ScopeUpdateScope;
import androidx.compose.runtime.SnapshotStateKt;
import androidx.compose.runtime.State;
import androidx.compose.runtime.Updater;
import androidx.compose.runtime.internal.ComposableLambdaKt;
import androidx.compose.runtime.saveable.RememberSaveableKt;
import androidx.compose.ui.Alignment;
import androidx.compose.ui.ComposedModifierKt;
import androidx.compose.ui.Modifier;
import androidx.compose.ui.draw.ClipKt;
import androidx.compose.ui.graphics.Shape;
import androidx.compose.ui.layout.ContentScale;
import androidx.compose.ui.layout.MeasurePolicy;
import androidx.compose.ui.node.ComposeUiNode;
import androidx.compose.ui.platform.TestTagKt;
import androidx.compose.ui.text.TextStyle;
import androidx.compose.ui.text.style.TextOverflow;
import androidx.compose.ui.unit.Dp;
import coil3.compose.SingletonAsyncImageKt;
import com.android.studio.ml.bot.ui.compose.KeyedIcon;
import com.android.studio.ml.bot.ui.compose.StudioBotComposeUi;
import com.android.studio.ml.bot.ui.compose.components.KnownIconKt;
import com.android.studio.ml.bot.ui.compose.components.agent.ToolIconAndTitleUiKt;
import com.android.studio.ml.bot.ui.compose.style.ToolLinkStyleKt;
import com.android.studio.ml.bot.ui.compose.timeline.messages.SimpleToolCallUiKt;
import com.android.studio.ml.bot.ui.compose.timeline.messages.SingleLineToolCallKt;
import com.google.studiobot.agentsdk.trajectory.StepStatus;
import com.google.studiobot.ui.CustomToolUiState;
import com.google.studiobot.ui.LayoutTags;
import com.google.studiobot.ui.V2Bundle;
import java.io.File;
import kotlin.Metadata;
import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.functions.Function3;
import kotlin.jvm.functions.Function4;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.jetbrains.jewel.foundation.theme.JewelTheme;
import org.jetbrains.jewel.ui.TypographyKt;
import org.jetbrains.jewel.ui.component.LinkKt;
import org.jetbrains.jewel.ui.component.TextKt;
import org.jetbrains.jewel.ui.component.TooltipKt;
import org.jetbrains.jewel.ui.component.styling.LinkStyle;
import org.jetbrains.jewel.ui.icon.IconKey;
import org.jetbrains.jewel.ui.icon.IntelliJIconKey;
import org.jetbrains.jewel.ui.icons.AllIconsKeys;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000<\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0010\b\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\u001a)\u0010\u0000\u001a\u00020\u00012\u0006\u0010\u0002\u001a\u00020\u00032\u0012\u0010\u0004\u001a\u000e\u0012\u0004\u0012\u00020\u0006\u0012\u0004\u0012\u00020\u00010\u0005H\u0001\u00a2\u0006\u0002\u0010\u0007\u001aS\u0010\b\u001a\u00020\u00012\u0006\u0010\t\u001a\u00020\n2\u0006\u0010\u000b\u001a\u00020\n2\u0006\u0010\f\u001a\u00020\n2\b\u0010\r\u001a\u0004\u0018\u00010\u000e2\u0006\u0010\u000f\u001a\u00020\u00062\u0006\u0010\u0010\u001a\u00020\u00062\u0012\u0010\u0004\u001a\u000e\u0012\u0004\u0012\u00020\u0006\u0012\u0004\u0012\u00020\u00010\u0005H\u0003\u00a2\u0006\u0002\u0010\u0011\u001aE\u0010\u0012\u001a\u00020\u00012\u0006\u0010\u0013\u001a\u00020\n2\u0006\u0010\f\u001a\u00020\n2\b\u0010\r\u001a\u0004\u0018\u00010\u000e2\u0006\u0010\u000f\u001a\u00020\u00062\u0006\u0010\u0010\u001a\u00020\u00062\f\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00010\u0014H\u0003\u00a2\u0006\u0002\u0010\u0015\u00a8\u0006\u0016\u00b2\u0006\n\u0010\u0017\u001a\u00020\u0018X\u008a\u008e\u0002\u00b2\u0006\n\u0010\u0019\u001a\u00020\u001aX\u008a\u0084\u0002"}, d2={"ReadFileTool", "", "uiState", "Lcom/google/studiobot/ui/CustomToolUiState$ReadFile;", "onNavigate", "Lkotlin/Function1;", "", "(Lcom/google/studiobot/ui/CustomToolUiState$ReadFile;Lkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;I)V", "ReadFileSingleLineToolCall", "title", "", "displayName", "absolutePath", "fileIcon", "Lcom/android/studio/ml/bot/ui/compose/KeyedIcon;", "startLine", "endLine", "(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Lcom/android/studio/ml/bot/ui/compose/KeyedIcon;IILkotlin/jvm/functions/Function1;Landroidx/compose/runtime/Composer;I)V", "HeaderFileInfo", "displayFileName", "Lkotlin/Function0;", "(Ljava/lang/String;Ljava/lang/String;Lcom/android/studio/ml/bot/ui/compose/KeyedIcon;IILkotlin/jvm/functions/Function0;Landroidx/compose/runtime/Composer;I)V", "aiplugin.v2.agent-ui", "collapsed", "", "linkStyle", "Lorg/jetbrains/jewel/ui/component/styling/LinkStyle;"})
@SourceDebugExtension(value={"SMAP\nReadFileTool.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ReadFileTool.kt\ncom/google/studiobot/ui/tools/ReadFileToolKt\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 3 Composer.kt\nandroidx/compose/runtime/ComposerKt\n+ 4 Dp.kt\nandroidx/compose/ui/unit/DpKt\n+ 5 Column.kt\nandroidx/compose/foundation/layout/ColumnKt\n+ 6 Layout.kt\nandroidx/compose/ui/layout/LayoutKt\n+ 7 Composables.kt\nandroidx/compose/runtime/ComposablesKt\n+ 8 Row.kt\nandroidx/compose/foundation/layout/RowKt\n+ 9 SnapshotState.kt\nandroidx/compose/runtime/SnapshotStateKt__SnapshotStateKt\n*L\n1#1,174:1\n1#2:175\n1128#3,6:176\n1128#3,6:216\n1128#3,6:304\n1128#3,6:316\n122#4:182\n122#4:226\n122#4:297\n122#4:298\n122#4:299\n122#4:310\n122#4:311\n122#4:312\n87#5:183\n83#5,10:184\n94#5:225\n87#5:227\n83#5,10:228\n94#5:263\n81#6,6:194\n88#6,6:209\n96#6:224\n81#6,6:238\n88#6,6:253\n96#6:262\n81#6,6:275\n88#6,6:290\n96#6:302\n391#7,9:200\n400#7:215\n401#7,2:222\n391#7,9:244\n400#7,3:259\n391#7,9:281\n400#7:296\n401#7,2:300\n99#8:264\n95#8,10:265\n106#8:303\n85#9:313\n117#9,2:314\n85#9:322\n*S KotlinDebug\n*F\n+ 1 ReadFileTool.kt\ncom/google/studiobot/ui/tools/ReadFileToolKt\n*L\n76#1:176,6\n89#1:216,6\n92#1:304,6\n126#1:316,6\n77#1:182\n123#1:226\n143#1:297\n144#1:298\n153#1:299\n102#1:310\n103#1:311\n105#1:312\n77#1:183\n77#1:184,10\n77#1:225\n123#1:227\n123#1:228,10\n123#1:263\n77#1:194,6\n77#1:209,6\n77#1:224\n123#1:238,6\n123#1:253,6\n123#1:262\n141#1:275,6\n141#1:290,6\n141#1:302\n77#1:200,9\n77#1:215\n77#1:222,2\n123#1:244,9\n123#1:259,3\n141#1:281,9\n141#1:296\n141#1:300,2\n141#1:264\n141#1:265,10\n141#1:303\n76#1:313\n76#1:314,2\n147#1:322\n*E\n"})
public final class ReadFileToolKt {
    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    public static final void ReadFileTool(@NotNull CustomToolUiState.ReadFile uiState2, @NotNull Function1<? super Integer, Unit> onNavigate, @Nullable Composer $composer, int $changed) {
        block16: {
            Intrinsics.checkNotNullParameter((Object)uiState2, (String)"uiState");
            Intrinsics.checkNotNullParameter(onNavigate, (String)"onNavigate");
            $composer = $composer.startRestartGroup(1366210871);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changedInstance((Object)uiState2) ? 4 : 2;
            }
            if (($changed & 0x30) == 0) {
                $dirty |= $composer.changedInstance(onNavigate) ? 32 : 16;
            }
            if ($composer.shouldExecute(($dirty & 0x13) != 18, $dirty & 1)) {
                Object object;
                void invalid$iv;
                void $this$cache$iv;
                void $composer2;
                void $changed$iv$iv$iv;
                void measurePolicy$iv$iv;
                void $composer$iv$iv$iv;
                void $changed$iv$iv;
                void modifier$iv$iv;
                void $composer$iv$iv;
                void verticalArrangement$iv;
                void $composer$iv;
                Object object2;
                void $this$cache$iv2;
                File imageFile;
                File file2;
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)1366210871, (int)$dirty, (int)-1, (String)"com.google.studiobot.ui.tools.ReadFileTool (ReadFileTool.kt:60)");
                }
                File it = file2 = uiState2.getImageFile();
                boolean bl = false;
                File file3 = imageFile = !uiState2.isError() && uiState2.getStatus() == StepStatus.DONE ? file2 : null;
                if (imageFile == null) {
                    $composer.startReplaceGroup(1678177323);
                    ReadFileToolKt.ReadFileSingleLineToolCall(uiState2.getTitle(), uiState2.getDisplayFileName(), uiState2.getAbsolutePath(), uiState2.getFileIcon(), uiState2.getStartLine(), uiState2.getEndLine(), onNavigate, $composer, 0x380000 & $dirty << 15);
                    $composer.endReplaceGroup();
                    if (ComposerKt.isTraceInProgress()) {
                        ComposerKt.traceEventEnd();
                    }
                    ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
                    if (scopeUpdateScope != null) {
                        scopeUpdateScope.updateScope((arg_0, arg_1) -> ReadFileToolKt.ReadFileTool$lambda$1(uiState2, onNavigate, $changed, arg_0, arg_1));
                    }
                    return;
                }
                $composer.startReplaceGroup(1678392587);
                $composer.endReplaceGroup();
                Object[] objectArray = new Object[]{};
                it = $composer;
                bl = false;
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv2.rememberedValue();
                boolean bl2 = false;
                if (it$iv == Composer.Companion.getEmpty()) {
                    Object[] objectArray2 = objectArray;
                    boolean bl3 = false;
                    objectArray = objectArray2;
                    Function0 value$iv = ReadFileToolKt::ReadFileTool$lambda$2$0;
                    $this$cache$iv2.updateRememberedValue((Object)value$iv);
                    object2 = value$iv;
                } else {
                    object2 = it$iv;
                }
                MutableState collapsed$delegate = (MutableState)RememberSaveableKt.rememberSaveable((Object[])objectArray, (Function0)((Function0)object2), (Composer)$composer, (int)48);
                int $this$dp$iv22 = 8;
                boolean $i$f$getDp = false;
                Arrangement.Vertical $this$dp$iv22 = (Arrangement.Vertical)Arrangement.INSTANCE.spacedBy-0680j_4(Dp.constructor-impl((float)$this$dp$iv22));
                it$iv = $composer;
                int $changed$iv = 48;
                boolean $i$f$Column = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)1341605231, (String)"CC(Column)N(modifier,verticalArrangement,horizontalAlignment,content)87@4443L61,88@4509L134:Column.kt#2w3rfo");
                Modifier modifier$iv = (Modifier)Modifier.Companion;
                Alignment.Horizontal horizontalAlignment$iv = Alignment.Companion.getStart();
                MeasurePolicy measurePolicy$iv = ColumnKt.columnMeasurePolicy((Arrangement.Vertical)verticalArrangement$iv, (Alignment.Horizontal)horizontalAlignment$iv, (Composer)$composer$iv, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
                Modifier modifier = modifier$iv;
                MeasurePolicy measurePolicy = measurePolicy$iv;
                void var16_21 = $composer$iv;
                int n = 0x70 & $changed$iv << 3;
                boolean $i$f$Layout = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
                CompositionLocalMap localMap$iv$iv = $composer$iv$iv.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
                Function0 function0 = ComposeUiNode.Companion.getConstructor();
                void var23_28 = $composer$iv$iv;
                int n2 = 6 | 0x380 & $changed$iv$iv << 6;
                boolean $i$f$ReusableComposeNode = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                if (!($composer$iv$iv$iv.getApplier() instanceof Applier)) {
                    ComposablesKt.invalidApplier();
                }
                $composer$iv$iv$iv.startReusableNode();
                if ($composer$iv$iv$iv.getInserting()) {
                    void factory$iv$iv$iv;
                    $composer$iv$iv$iv.createNode((Function0)factory$iv$iv$iv);
                } else {
                    $composer$iv$iv$iv.useNode();
                }
                Composer $this$Layout_u24lambda_u240$iv$iv = Updater.constructor-impl((Composer)$composer$iv$iv$iv);
                boolean bl4 = false;
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)measurePolicy$iv$iv, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)localMap$iv$iv, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)compositeKeyHash$iv$iv, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)materialized$iv$iv, (Function2)ComposeUiNode.Companion.getSetModifier());
                int n3 = 0xE & $changed$iv$iv$iv >> 6;
                void $composer$iv2 = $composer$iv$iv$iv;
                boolean bl5 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv2, (int)2093002350, (String)"C89@4557L9:Column.kt#2w3rfo");
                int n4 = 6 | 0x70 & $changed$iv >> 6;
                void var32_37 = $composer$iv2;
                ColumnScope $this$ReadFileTool_u24lambda_u245 = (ColumnScope)ColumnScopeInstance.INSTANCE;
                boolean bl6 = false;
                Function4 function4 = (Function4)ComposableLambdaKt.rememberComposableLambda((int)-771337732, (boolean)true, (arg_0, arg_1, arg_2, arg_3) -> ReadFileToolKt.ReadFileTool$lambda$5$0(uiState2, arg_0, arg_1, arg_2, arg_3), (Composer)$composer2, (int)54);
                boolean bl7 = ReadFileToolKt.ReadFileTool$lambda$3((MutableState<Boolean>)collapsed$delegate);
                void var35_40 = $composer2;
                boolean bl8 = $composer2.changed((Object)collapsed$delegate);
                boolean $i$f$cache2 = false;
                Object it$iv2 = $this$cache$iv.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (invalid$iv != false || it$iv2 == Composer.Companion.getEmpty()) {
                    boolean bl9 = bl7;
                    Function4 function42 = function4;
                    boolean bl10 = false;
                    Function1 function1 = arg_0 -> ReadFileToolKt.ReadFileTool$lambda$5$1$0(collapsed$delegate, arg_0);
                    function4 = function42;
                    bl7 = bl9;
                    Function1 value$iv = function1;
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv2;
                }
                SimpleToolCallUiKt.SimpleToolCallUi((Function4<? super RowScope, ? super Boolean, ? super Composer, ? super Integer, Unit>)function4, bl7, (Function1<? super Boolean, Unit>)((Function1)object), null, (Function3<? super RowScope, ? super Composer, ? super Integer, Unit>)((Function3)ComposableLambdaKt.rememberComposableLambda((int)1537579138, (boolean)true, (arg_0, arg_1, arg_2) -> ReadFileToolKt.ReadFileTool$lambda$5$2(uiState2, onNavigate, arg_0, arg_1, arg_2), (Composer)$composer2, (int)54)), null, (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-50746276, (boolean)true, (arg_0, arg_1) -> ReadFileToolKt.ReadFileTool$lambda$5$3(imageFile, arg_0, arg_1), (Composer)$composer2, (int)54)), (Composer)$composer2, 1597446, 40);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv2);
                $composer$iv$iv$iv.endNode();
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block16;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> ReadFileToolKt.ReadFileTool$lambda$6(uiState2, onNavigate, $changed, arg_0, arg_1));
        }
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final void ReadFileSingleLineToolCall(String title, String displayName, String absolutePath, KeyedIcon fileIcon, int startLine, int endLine, Function1<? super Integer, Unit> onNavigate, Composer $composer, int $changed) {
        block14: {
            $composer = $composer.startRestartGroup(831418253);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changed((Object)title) ? 4 : 2;
            }
            if (($changed & 0x30) == 0) {
                $dirty |= $composer.changed((Object)displayName) ? 32 : 16;
            }
            if (($changed & 0x180) == 0) {
                $dirty |= $composer.changed((Object)absolutePath) ? 256 : 128;
            }
            if (($changed & 0xC00) == 0) {
                $dirty |= $composer.changedInstance((Object)fileIcon) ? 2048 : 1024;
            }
            if (($changed & 0x6000) == 0) {
                $dirty |= $composer.changed(startLine) ? 16384 : 8192;
            }
            if (($changed & 0x30000) == 0) {
                $dirty |= $composer.changed(endLine) ? 131072 : 65536;
            }
            if (($changed & 0x180000) == 0) {
                $dirty |= $composer.changedInstance(onNavigate) ? 0x100000 : 524288;
            }
            if ($composer.shouldExecute(($dirty & 0x92493) != 599186, $dirty & 1)) {
                void $composer2;
                void $changed$iv$iv$iv;
                void measurePolicy$iv$iv;
                void $composer$iv$iv$iv;
                void $changed$iv$iv;
                void modifier$iv$iv;
                void $composer$iv$iv;
                void verticalArrangement$iv;
                void $composer$iv;
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)831418253, (int)$dirty, (int)-1, (String)"com.google.studiobot.ui.tools.ReadFileSingleLineToolCall (ReadFileTool.kt:121)");
                }
                int $this$dp$iv22 = 8;
                boolean $i$f$getDp = false;
                Arrangement.Vertical $this$dp$iv22 = (Arrangement.Vertical)Arrangement.INSTANCE.spacedBy-0680j_4(Dp.constructor-impl((float)$this$dp$iv22));
                Composer composer = $composer;
                int $changed$iv = 48;
                boolean $i$f$Column = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)1341605231, (String)"CC(Column)N(modifier,verticalArrangement,horizontalAlignment,content)87@4443L61,88@4509L134:Column.kt#2w3rfo");
                Modifier modifier$iv = (Modifier)Modifier.Companion;
                Alignment.Horizontal horizontalAlignment$iv = Alignment.Companion.getStart();
                MeasurePolicy measurePolicy$iv = ColumnKt.columnMeasurePolicy((Arrangement.Vertical)verticalArrangement$iv, (Alignment.Horizontal)horizontalAlignment$iv, (Composer)$composer$iv, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
                Modifier modifier = modifier$iv;
                MeasurePolicy measurePolicy = measurePolicy$iv;
                void var19_21 = $composer$iv;
                int n = 0x70 & $changed$iv << 3;
                boolean $i$f$Layout = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
                CompositionLocalMap localMap$iv$iv = $composer$iv$iv.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
                Function0 function0 = ComposeUiNode.Companion.getConstructor();
                void var26_28 = $composer$iv$iv;
                int n2 = 6 | 0x380 & $changed$iv$iv << 6;
                boolean $i$f$ReusableComposeNode = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                if (!($composer$iv$iv$iv.getApplier() instanceof Applier)) {
                    ComposablesKt.invalidApplier();
                }
                $composer$iv$iv$iv.startReusableNode();
                if ($composer$iv$iv$iv.getInserting()) {
                    void factory$iv$iv$iv;
                    $composer$iv$iv$iv.createNode((Function0)factory$iv$iv$iv);
                } else {
                    $composer$iv$iv$iv.useNode();
                }
                Composer $this$Layout_u24lambda_u240$iv$iv = Updater.constructor-impl((Composer)$composer$iv$iv$iv);
                boolean bl = false;
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)measurePolicy$iv$iv, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)localMap$iv$iv, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)compositeKeyHash$iv$iv, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)materialized$iv$iv, (Function2)ComposeUiNode.Companion.getSetModifier());
                int n3 = 0xE & $changed$iv$iv$iv >> 6;
                void $composer$iv2 = $composer$iv$iv$iv;
                boolean bl2 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv2, (int)2093002350, (String)"C89@4557L9:Column.kt#2w3rfo");
                int n4 = 6 | 0x70 & $changed$iv >> 6;
                void var35_37 = $composer$iv2;
                ColumnScope $this$ReadFileSingleLineToolCall_u24lambda_u240 = (ColumnScope)ColumnScopeInstance.INSTANCE;
                boolean bl3 = false;
                SingleLineToolCallKt.SingleLineToolCall((Modifier)Modifier.Companion, (Function3<? super RowScope, ? super Composer, ? super Integer, Unit>)((Function3)ComposableLambdaKt.rememberComposableLambda((int)371245387, (boolean)true, (arg_0, arg_1, arg_2) -> ReadFileToolKt.ReadFileSingleLineToolCall$lambda$0$0(title, displayName, absolutePath, fileIcon, startLine, endLine, onNavigate, arg_0, arg_1, arg_2), (Composer)$composer2, (int)54)), (Composer)$composer2, 54, 0);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv2);
                $composer$iv$iv$iv.endNode();
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block14;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> ReadFileToolKt.ReadFileSingleLineToolCall$lambda$1(title, displayName, absolutePath, fileIcon, startLine, endLine, onNavigate, $changed, arg_0, arg_1));
        }
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final void HeaderFileInfo(String displayFileName, String absolutePath, KeyedIcon fileIcon, int startLine, int endLine, Function0<Unit> onNavigate, Composer $composer, int $changed) {
        block21: {
            $composer = $composer.startRestartGroup(-405121618);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changed((Object)displayFileName) ? 4 : 2;
            }
            if (($changed & 0x30) == 0) {
                $dirty |= $composer.changed((Object)absolutePath) ? 32 : 16;
            }
            if (($changed & 0x180) == 0) {
                $dirty |= $composer.changedInstance((Object)fileIcon) ? 256 : 128;
            }
            if (($changed & 0xC00) == 0) {
                $dirty |= $composer.changed(startLine) ? 2048 : 1024;
            }
            if (($changed & 0x6000) == 0) {
                $dirty |= $composer.changed(endLine) ? 16384 : 8192;
            }
            if (($changed & 0x30000) == 0) {
                $dirty |= $composer.changedInstance(onNavigate) ? 131072 : 65536;
            }
            if ($composer.shouldExecute(($dirty & 0x12493) != 74898, $dirty & 1)) {
                void $composer2;
                void $changed$iv$iv$iv;
                void measurePolicy$iv$iv;
                void $composer$iv$iv$iv;
                void $changed$iv$iv;
                void modifier$iv$iv;
                void $composer$iv$iv;
                void verticalAlignment$iv;
                void $composer$iv;
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)-405121618, (int)$dirty, (int)-1, (String)"com.google.studiobot.ui.tools.HeaderFileInfo (ReadFileTool.kt:139)");
                }
                Alignment.Vertical vertical = Alignment.Companion.getCenterVertically();
                Composer composer = $composer;
                int $changed$iv = 384;
                boolean $i$f$Row = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                Modifier modifier$iv = (Modifier)Modifier.Companion;
                Arrangement.Horizontal horizontalArrangement$iv = Arrangement.INSTANCE.getStart();
                MeasurePolicy measurePolicy$iv = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv, (Alignment.Vertical)verticalAlignment$iv, (Composer)$composer$iv, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
                Modifier modifier = modifier$iv;
                MeasurePolicy measurePolicy = measurePolicy$iv;
                void var18_18 = $composer$iv;
                int n = 0x70 & $changed$iv << 3;
                boolean $i$f$Layout = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
                CompositionLocalMap localMap$iv$iv = $composer$iv$iv.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
                Function0 function0 = ComposeUiNode.Companion.getConstructor();
                void var25_25 = $composer$iv$iv;
                int n2 = 6 | 0x380 & $changed$iv$iv << 6;
                boolean $i$f$ReusableComposeNode = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                if (!($composer$iv$iv$iv.getApplier() instanceof Applier)) {
                    ComposablesKt.invalidApplier();
                }
                $composer$iv$iv$iv.startReusableNode();
                if ($composer$iv$iv$iv.getInserting()) {
                    void factory$iv$iv$iv;
                    $composer$iv$iv$iv.createNode((Function0)factory$iv$iv$iv);
                } else {
                    $composer$iv$iv$iv.useNode();
                }
                Composer $this$Layout_u24lambda_u240$iv$iv = Updater.constructor-impl((Composer)$composer$iv$iv$iv);
                boolean bl = false;
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)measurePolicy$iv$iv, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)localMap$iv$iv, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)compositeKeyHash$iv$iv, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)materialized$iv$iv, (Function2)ComposeUiNode.Companion.getSetModifier());
                int n3 = 0xE & $changed$iv$iv$iv >> 6;
                void $composer$iv2 = $composer$iv$iv$iv;
                boolean bl2 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv2, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                int n4 = 6 | 0x70 & $changed$iv >> 6;
                void var34_34 = $composer$iv2;
                RowScope $this$HeaderFileInfo_u24lambda_u240 = (RowScope)RowScopeInstance.INSTANCE;
                boolean bl3 = false;
                if (fileIcon != null) {
                    $composer2.startReplaceGroup(341576286);
                    int $this$dp$iv = 16;
                    boolean $i$f$getDp = false;
                    KnownIconKt.KnownIcon(fileIcon, SizeKt.size-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv)), null, (Composer)$composer2, 0x30 | 0xE & $dirty >> 6, 4);
                    $this$dp$iv = 4;
                    $i$f$getDp = false;
                    SpacerKt.Spacer((Modifier)SizeKt.width-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv)), (Composer)$composer2, (int)6);
                    $composer2.endReplaceGroup();
                } else {
                    $composer2.startReplaceGroup(341662776);
                    $composer2.endReplaceGroup();
                }
                State<LinkStyle> linkStyle$delegate = ToolLinkStyleKt.rememberToolLinkStyle((Composer)$composer2, 0);
                TooltipKt.Tooltip((Function2)((Function2)ComposableLambdaKt.rememberComposableLambda((int)1007309042, (boolean)true, (arg_0, arg_1) -> ReadFileToolKt.HeaderFileInfo$lambda$0$1(absolutePath, arg_0, arg_1), (Composer)$composer2, (int)54)), null, (boolean)false, null, null, (Function2)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-1041074057, (boolean)true, (arg_0, arg_1) -> ReadFileToolKt.HeaderFileInfo$lambda$0$2(displayFileName, onNavigate, linkStyle$delegate, arg_0, arg_1), (Composer)$composer2, (int)54)), (Composer)$composer2, (int)196614, (int)30);
                if (startLine != -1) {
                    String string;
                    $composer2.startReplaceGroup(341920727);
                    int $this$dp$iv = 4;
                    boolean $i$f$getDp = false;
                    SpacerKt.Spacer((Modifier)SizeKt.width-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv)), (Composer)$composer2, (int)6);
                    if (startLine != endLine) {
                        if (endLine != -1) {
                            var39_42 = new Object[]{startLine, endLine};
                            string = V2Bundle.message("sml.studiobot.v2.trajectory.readFile.lines", var39_42);
                        } else {
                            var39_42 = new Object[]{startLine};
                            string = V2Bundle.message("sml.studiobot.v2.trajectory.readFile.line.startAndOn", var39_42);
                        }
                    } else {
                        var39_42 = new Object[]{startLine};
                        string = V2Bundle.message("sml.studiobot.v2.trajectory.readFile.line", var39_42);
                    }
                    String label = string;
                    long l2 = StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getForegroundColor((Composer)$composer2, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable);
                    TextStyle textStyle = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer2, (int)6).getMedium((Composer)$composer2, 0);
                    int n5 = TextOverflow.Companion.getEllipsis-gIe3tQ8();
                    TextKt.Text-bAzTDeA((String)label, null, (long)l2, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)n5, (boolean)false, (int)1, null, (TextStyle)textStyle, (Composer)$composer2, (int)0, (int)3120, (int)22522);
                    $composer2.endReplaceGroup();
                } else {
                    $composer2.startReplaceGroup(342598232);
                    $composer2.endReplaceGroup();
                }
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv2);
                $composer$iv$iv$iv.endNode();
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block21;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> ReadFileToolKt.HeaderFileInfo$lambda$1(displayFileName, absolutePath, fileIcon, startLine, endLine, onNavigate, $changed, arg_0, arg_1));
        }
    }

    private static final MutableState ReadFileTool$lambda$2$0() {
        return SnapshotStateKt.mutableStateOf$default((Object)true, null, (int)2, null);
    }

    private static final Unit ReadFileTool$lambda$5$1$0(MutableState $collapsed$delegate, boolean it) {
        ReadFileToolKt.ReadFileTool$lambda$4((MutableState<Boolean>)$collapsed$delegate, it);
        return Unit.INSTANCE;
    }

    private static final Unit ReadFileTool$lambda$5$2$0$0$0(Function1 $onNavigate, CustomToolUiState.ReadFile $uiState) {
        $onNavigate.invoke((Object)$uiState.getStartLine());
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ReadFileTool$lambda$5$2$0(CustomToolUiState.ReadFile $uiState, Function1 $onNavigate, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            Object object;
            void $this$cache$iv;
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)1640053073, (int)$changed, (int)-1, (String)"com.google.studiobot.ui.tools.ReadFileTool.<anonymous>.<anonymous>.<anonymous> (ReadFileTool.kt:91)");
            }
            String string = $uiState.getDisplayFileName();
            String string2 = $uiState.getAbsolutePath();
            KeyedIcon keyedIcon = $uiState.getFileIcon();
            int n = $uiState.getStartLine();
            int n2 = $uiState.getEndLine();
            Composer composer = $composer;
            boolean invalid$iv = $composer.changed((Object)$onNavigate) | $composer.changedInstance((Object)$uiState);
            boolean $i$f$cache = false;
            Object it$iv = $this$cache$iv.rememberedValue();
            boolean bl = false;
            if (invalid$iv || it$iv == Composer.Companion.getEmpty()) {
                int n3 = n2;
                int n4 = n;
                KeyedIcon keyedIcon2 = keyedIcon;
                String string3 = string2;
                String string4 = string;
                boolean bl2 = false;
                Function0 function0 = () -> ReadFileToolKt.ReadFileTool$lambda$5$2$0$0$0($onNavigate, $uiState);
                string = string4;
                string2 = string3;
                keyedIcon = keyedIcon2;
                n = n4;
                n2 = n3;
                Function0 value$iv = function0;
                $this$cache$iv.updateRememberedValue((Object)value$iv);
                object = value$iv;
            } else {
                object = it$iv;
            }
            ReadFileToolKt.HeaderFileInfo(string, string2, keyedIcon, n, n2, (Function0<Unit>)((Function0)object), $composer, 0);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ReadFileTool$lambda$5$0(CustomToolUiState.ReadFile $uiState, RowScope $this$SimpleToolCallUi, boolean isCollapsed, Composer $composer, int $changed) {
        Intrinsics.checkNotNullParameter((Object)$this$SimpleToolCallUi, (String)"$this$SimpleToolCallUi");
        int $dirty = $changed;
        if (($changed & 6) == 0) {
            $dirty |= $composer.changed((Object)$this$SimpleToolCallUi) ? 4 : 2;
        }
        if (($changed & 0x30) == 0) {
            $dirty |= $composer.changed(isCollapsed) ? 32 : 16;
        }
        if ($composer.shouldExecute(($dirty & 0x93) != 146, $dirty & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-771337732, (int)$dirty, (int)-1, (String)"com.google.studiobot.ui.tools.ReadFileTool.<anonymous>.<anonymous> (ReadFileTool.kt:79)");
            }
            IntelliJIconKey intelliJIconKey = AllIconsKeys.Actions.Preview;
            String string = $uiState.getTitle();
            Modifier modifier = $this$SimpleToolCallUi.weight((Modifier)Modifier.Companion, 1.0f, false);
            ToolIconAndTitleUiKt.ToolIconAndTitle((IconKey)intelliJIconKey, string, isCollapsed, modifier, true, $composer, 0x6006 | IntelliJIconKey.$stable | 0x380 & $dirty << 3, 0);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ReadFileTool$lambda$5$2(CustomToolUiState.ReadFile $uiState, Function1 $onNavigate, RowScope $this$SimpleToolCallUi, Composer $composer, int $changed) {
        Intrinsics.checkNotNullParameter((Object)$this$SimpleToolCallUi, (String)"$this$SimpleToolCallUi");
        if ($composer.shouldExecute(($changed & 0x11) != 16, $changed & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)1537579138, (int)$changed, (int)-1, (String)"com.google.studiobot.ui.tools.ReadFileTool.<anonymous>.<anonymous> (ReadFileTool.kt:90)");
            }
            SelectionContainerKt.DisableSelection((Function2)((Function2)ComposableLambdaKt.rememberComposableLambda((int)1640053073, (boolean)true, (arg_0, arg_1) -> ReadFileToolKt.ReadFileTool$lambda$5$2$0($uiState, $onNavigate, arg_0, arg_1), (Composer)$composer, (int)54)), (Composer)$composer, (int)6);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ReadFileTool$lambda$5$3(File $imageFile, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-50746276, (int)$changed, (int)-1, (String)"com.google.studiobot.ui.tools.ReadFileTool.<anonymous>.<anonymous> (ReadFileTool.kt:97)");
            }
            int $this$dp$iv = 8;
            boolean $i$f$getDp = false;
            Modifier modifier = PaddingKt.padding-VpY3zN4$default((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv), (float)0.0f, (int)2, null);
            $this$dp$iv = 240;
            $i$f$getDp = false;
            Modifier modifier2 = TestTagKt.testTag((Modifier)SizeKt.heightIn-VpY3zN4$default((Modifier)modifier, (float)0.0f, (float)Dp.constructor-impl((float)$this$dp$iv), (int)1, null), (String)LayoutTags.Timeline.Content.History.INSTANCE.imageAttachment($imageFile.getPath().hashCode()));
            $this$dp$iv = 12;
            $i$f$getDp = false;
            SingletonAsyncImageKt.AsyncImage-10Xjiaw((Object)$imageFile, null, (Modifier)ClipKt.clip((Modifier)modifier2, (Shape)((Shape)RoundedCornerShapeKt.RoundedCornerShape-0680j_4((float)Dp.constructor-impl((float)$this$dp$iv)))), null, null, null, (ContentScale)ContentScale.Companion.getFit(), (float)0.0f, null, (int)0, (boolean)false, (Composer)$composer, (int)1572912, (int)0, (int)1976);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    private static final Unit ReadFileTool$lambda$1(CustomToolUiState.ReadFile $uiState, Function1 $onNavigate, int $$changed, Composer $composer, int $force) {
        ReadFileToolKt.ReadFileTool($uiState, (Function1<? super Integer, Unit>)$onNavigate, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)));
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    private static final boolean ReadFileTool$lambda$3(MutableState<Boolean> $collapsed$delegate) {
        void $this$getValue$iv;
        State state2 = (State)$collapsed$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (Boolean)$this$getValue$iv.getValue();
    }

    /*
     * WARNING - void declaration
     */
    private static final void ReadFileTool$lambda$4(MutableState<Boolean> $collapsed$delegate, boolean bl) {
        void $this$setValue$iv;
        MutableState<Boolean> mutableState = $collapsed$delegate;
        Object var3_3 = null;
        Object var4_4 = null;
        Boolean value$iv = bl;
        boolean $i$f$setValue = false;
        $this$setValue$iv.setValue((Object)value$iv);
    }

    private static final Unit ReadFileTool$lambda$6(CustomToolUiState.ReadFile $uiState, Function1 $onNavigate, int $$changed, Composer $composer, int $force) {
        ReadFileToolKt.ReadFileTool($uiState, (Function1<? super Integer, Unit>)$onNavigate, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)));
        return Unit.INSTANCE;
    }

    private static final Unit ReadFileSingleLineToolCall$lambda$0$0$0$0$0(Function1 $onNavigate, int $startLine) {
        $onNavigate.invoke((Object)$startLine);
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ReadFileSingleLineToolCall$lambda$0$0$0(String $displayName, String $absolutePath, KeyedIcon $fileIcon, int $startLine, int $endLine, Function1 $onNavigate, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            Object object;
            void $this$cache$iv;
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-89567270, (int)$changed, (int)-1, (String)"com.google.studiobot.ui.tools.ReadFileSingleLineToolCall.<anonymous>.<anonymous>.<anonymous> (ReadFileTool.kt:125)");
            }
            String string = $displayName;
            String string2 = $absolutePath;
            KeyedIcon keyedIcon = $fileIcon;
            int n = $startLine;
            int n2 = $endLine;
            Composer composer = $composer;
            boolean invalid$iv = $composer.changed((Object)$onNavigate) | $composer.changed($startLine);
            boolean $i$f$cache = false;
            Object it$iv = $this$cache$iv.rememberedValue();
            boolean bl = false;
            if (invalid$iv || it$iv == Composer.Companion.getEmpty()) {
                int n3 = n2;
                int n4 = n;
                KeyedIcon keyedIcon2 = keyedIcon;
                String string3 = string2;
                String string4 = string;
                boolean bl2 = false;
                Function0 function0 = () -> ReadFileToolKt.ReadFileSingleLineToolCall$lambda$0$0$0$0$0($onNavigate, $startLine);
                string = string4;
                string2 = string3;
                keyedIcon = keyedIcon2;
                n = n4;
                n2 = n3;
                Function0 value$iv = function0;
                $this$cache$iv.updateRememberedValue((Object)value$iv);
                object = value$iv;
            } else {
                object = it$iv;
            }
            ReadFileToolKt.HeaderFileInfo(string, string2, keyedIcon, n, n2, (Function0<Unit>)((Function0)object), $composer, 0);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ReadFileSingleLineToolCall$lambda$0$0(String $title, String $displayName, String $absolutePath, KeyedIcon $fileIcon, int $startLine, int $endLine, Function1 $onNavigate, RowScope $this$SingleLineToolCall, Composer $composer, int $changed) {
        Intrinsics.checkNotNullParameter((Object)$this$SingleLineToolCall, (String)"$this$SingleLineToolCall");
        if ($composer.shouldExecute(($changed & 0x11) != 16, $changed & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)371245387, (int)$changed, (int)-1, (String)"com.google.studiobot.ui.tools.ReadFileSingleLineToolCall.<anonymous>.<anonymous> (ReadFileTool.kt:124)");
            }
            ToolIconAndTitleUiKt.ToolIconAndTitle((IconKey)AllIconsKeys.Actions.Preview, $title, true, null, true, $composer, 0x6186 | IntelliJIconKey.$stable, 8);
            SelectionContainerKt.DisableSelection((Function2)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-89567270, (boolean)true, (arg_0, arg_1) -> ReadFileToolKt.ReadFileSingleLineToolCall$lambda$0$0$0($displayName, $absolutePath, $fileIcon, $startLine, $endLine, $onNavigate, arg_0, arg_1), (Composer)$composer, (int)54)), (Composer)$composer, (int)6);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    private static final Unit ReadFileSingleLineToolCall$lambda$1(String $title, String $displayName, String $absolutePath, KeyedIcon $fileIcon, int $startLine, int $endLine, Function1 $onNavigate, int $$changed, Composer $composer, int $force) {
        ReadFileToolKt.ReadFileSingleLineToolCall($title, $displayName, $absolutePath, $fileIcon, $startLine, $endLine, (Function1<? super Integer, Unit>)$onNavigate, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)));
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    private static final LinkStyle HeaderFileInfo$lambda$0$0(State<LinkStyle> $linkStyle$delegate) {
        void $this$getValue$iv;
        State<LinkStyle> state2 = $linkStyle$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (LinkStyle)$this$getValue$iv.getValue();
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit HeaderFileInfo$lambda$0$1(String $absolutePath, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)1007309042, (int)$changed, (int)-1, (String)"com.google.studiobot.ui.tools.HeaderFileInfo.<anonymous>.<anonymous> (ReadFileTool.kt:147)");
            }
            TextKt.Text-bAzTDeA((String)$absolutePath, null, (long)0L, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)0, (boolean)false, (int)0, null, null, (Composer)$composer, (int)0, (int)0, (int)65534);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit HeaderFileInfo$lambda$0$2(String $displayFileName, Function0 $onNavigate, State $linkStyle$delegate, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-1041074057, (int)$changed, (int)-1, (String)"com.google.studiobot.ui.tools.HeaderFileInfo.<anonymous>.<anonymous> (ReadFileTool.kt:148)");
            }
            LinkKt.Link-kye4rC8((String)$displayFileName, (Function0)$onNavigate, null, (boolean)false, (TextStyle)TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer, (int)6).getMedium($composer, 0), (int)0, null, (LinkStyle)ReadFileToolKt.HeaderFileInfo$lambda$0$0((State<LinkStyle>)$linkStyle$delegate), (Composer)$composer, (int)0, (int)108);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    private static final Unit HeaderFileInfo$lambda$1(String $displayFileName, String $absolutePath, KeyedIcon $fileIcon, int $startLine, int $endLine, Function0 $onNavigate, int $$changed, Composer $composer, int $force) {
        ReadFileToolKt.HeaderFileInfo($displayFileName, $absolutePath, $fileIcon, $startLine, $endLine, (Function0<Unit>)$onNavigate, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)));
        return Unit.INSTANCE;
    }
}


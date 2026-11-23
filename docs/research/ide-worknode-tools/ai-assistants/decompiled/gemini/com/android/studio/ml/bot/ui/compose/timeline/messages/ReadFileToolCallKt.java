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
 *  androidx.compose.ui.Alignment
 *  androidx.compose.ui.Alignment$Horizontal
 *  androidx.compose.ui.Alignment$Vertical
 *  androidx.compose.ui.ComposedModifierKt
 *  androidx.compose.ui.Modifier
 *  androidx.compose.ui.graphics.ImageBitmapKt
 *  androidx.compose.ui.graphics.painter.BitmapPainter
 *  androidx.compose.ui.graphics.painter.Painter
 *  androidx.compose.ui.layout.MeasurePolicy
 *  androidx.compose.ui.node.ComposeUiNode
 *  androidx.compose.ui.text.TextStyle
 *  androidx.compose.ui.unit.Dp
 *  kotlin.Metadata
 *  kotlin.Unit
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.functions.Function3
 *  kotlin.jvm.functions.Function4
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlinx.coroutines.flow.StateFlow
 *  kotlinx.coroutines.flow.StateFlowKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.jetbrains.jewel.foundation.theme.JewelTheme
 *  org.jetbrains.jewel.foundation.theme.JewelTheme$Companion
 *  org.jetbrains.jewel.ui.TypographyKt
 *  org.jetbrains.jewel.ui.component.LinkKt
 *  org.jetbrains.jewel.ui.component.TextKt
 *  org.jetbrains.jewel.ui.component.styling.LinkStyle
 *  org.jetbrains.jewel.ui.icon.IconKey
 *  org.jetbrains.jewel.ui.icon.IntelliJIconKey
 *  org.jetbrains.jewel.ui.icons.AllIconsKeys$Actions
 */
package com.android.studio.ml.bot.ui.compose.timeline.messages;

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
import androidx.compose.ui.Alignment;
import androidx.compose.ui.ComposedModifierKt;
import androidx.compose.ui.Modifier;
import androidx.compose.ui.graphics.ImageBitmapKt;
import androidx.compose.ui.graphics.painter.BitmapPainter;
import androidx.compose.ui.graphics.painter.Painter;
import androidx.compose.ui.layout.MeasurePolicy;
import androidx.compose.ui.node.ComposeUiNode;
import androidx.compose.ui.text.TextStyle;
import androidx.compose.ui.unit.Dp;
import com.android.studio.ml.SmlBundle;
import com.android.studio.ml.bot.ui.compose.KeyedIcon;
import com.android.studio.ml.bot.ui.compose.LoadablePainter;
import com.android.studio.ml.bot.ui.compose.StudioBotComposeUi;
import com.android.studio.ml.bot.ui.compose.components.KnownIconKt;
import com.android.studio.ml.bot.ui.compose.components.agent.ToolIconAndTitleUiKt;
import com.android.studio.ml.bot.ui.compose.style.ToolLinkStyleKt;
import com.android.studio.ml.bot.ui.compose.timeline.Attachment;
import com.android.studio.ml.bot.ui.compose.timeline.messages.ComposableSingletons$ReadFileToolCallKt;
import com.android.studio.ml.bot.ui.compose.timeline.messages.DefaultToolCallKt;
import com.android.studio.ml.bot.ui.compose.timeline.messages.PermissionApprovalPanelKt;
import com.android.studio.ml.bot.ui.compose.timeline.messages.PermissionStatusLabelKt;
import com.android.studio.ml.bot.ui.compose.timeline.messages.SimpleToolCallUiKt;
import com.android.studio.ml.bot.ui.compose.timeline.messages.SingleLineToolCallKt;
import com.android.tools.idea.studiobot.Blob;
import com.android.tools.idea.studiobot.ToolFileInfo;
import com.google.aiplugin.agents.Response;
import com.google.aiplugin.agents.ToolStateWithApproval;
import com.google.aiplugin.agents.tools.read.ReadFileHandlerState;
import com.google.aiplugin.agents.tools.read.ReadFileToolHandlerV1;
import java.io.File;
import java.nio.file.Path;
import java.nio.file.Paths;
import kotlin.Metadata;
import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.functions.Function3;
import kotlin.jvm.functions.Function4;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlinx.coroutines.flow.StateFlow;
import kotlinx.coroutines.flow.StateFlowKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.jetbrains.jewel.foundation.theme.JewelTheme;
import org.jetbrains.jewel.ui.TypographyKt;
import org.jetbrains.jewel.ui.component.LinkKt;
import org.jetbrains.jewel.ui.component.TextKt;
import org.jetbrains.jewel.ui.component.styling.LinkStyle;
import org.jetbrains.jewel.ui.icon.IconKey;
import org.jetbrains.jewel.ui.icon.IntelliJIconKey;
import org.jetbrains.jewel.ui.icons.AllIconsKeys;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u00004\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\u001a\u001f\u0010\u0000\u001a\u00020\u00012\u0006\u0010\u0002\u001a\u00020\u00032\b\b\u0002\u0010\u0004\u001a\u00020\u0005H\u0001\u00a2\u0006\u0002\u0010\u0006\u001a'\u0010\u0007\u001a\u00020\u00012\u0006\u0010\b\u001a\u00020\t2\u0006\u0010\u0002\u001a\u00020\u00032\b\u0010\n\u001a\u0004\u0018\u00010\u000bH\u0003\u00a2\u0006\u0002\u0010\f\u00a8\u0006\r\u00b2\u0006\n\u0010\u000e\u001a\u00020\u000fX\u008a\u0084\u0002\u00b2\u0006\n\u0010\u0010\u001a\u00020\u0011X\u008a\u008e\u0002\u00b2\u0006\n\u0010\u0012\u001a\u00020\u0013X\u008a\u0084\u0002"}, d2={"ReadFileTool", "", "toolHandler", "Lcom/google/aiplugin/agents/tools/read/ReadFileToolHandlerV1;", "modifier", "Landroidx/compose/ui/Modifier;", "(Lcom/google/aiplugin/agents/tools/read/ReadFileToolHandlerV1;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;II)V", "HeaderFileInfo", "filePath", "", "fileInfo", "Lcom/android/tools/idea/studiobot/ToolFileInfo;", "(Ljava/lang/String;Lcom/google/aiplugin/agents/tools/read/ReadFileToolHandlerV1;Lcom/android/tools/idea/studiobot/ToolFileInfo;Landroidx/compose/runtime/Composer;I)V", "aiplugin.core.aicore", "state", "Lcom/google/aiplugin/agents/ToolStateWithApproval;", "collapsed", "", "linkStyle", "Lorg/jetbrains/jewel/ui/component/styling/LinkStyle;"})
@SourceDebugExtension(value={"SMAP\nReadFileToolCall.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ReadFileToolCall.kt\ncom/android/studio/ml/bot/ui/compose/timeline/messages/ReadFileToolCallKt\n+ 2 Composer.kt\nandroidx/compose/runtime/ComposerKt\n+ 3 Dp.kt\nandroidx/compose/ui/unit/DpKt\n+ 4 Column.kt\nandroidx/compose/foundation/layout/ColumnKt\n+ 5 Layout.kt\nandroidx/compose/ui/layout/LayoutKt\n+ 6 Composables.kt\nandroidx/compose/runtime/ComposablesKt\n+ 7 Row.kt\nandroidx/compose/foundation/layout/RowKt\n+ 8 SnapshotState.kt\nandroidx/compose/runtime/SnapshotStateKt__SnapshotStateKt\n*L\n1#1,171:1\n1128#2,6:172\n1128#2,6:250\n122#3:178\n122#3:216\n122#3:293\n122#3:298\n87#4:179\n83#4,10:180\n94#4:215\n87#4:217\n83#4,10:218\n94#4:259\n81#5,6:190\n88#5,6:205\n96#5:214\n81#5,6:228\n88#5,6:243\n96#5:258\n81#5,6:271\n88#5,6:286\n96#5:296\n391#6,9:196\n400#6,3:211\n391#6,9:234\n400#6:249\n401#6,2:256\n391#6,9:277\n400#6:292\n401#6,2:294\n99#7:260\n95#7,10:261\n106#7:297\n85#8:299\n85#8:300\n117#8,2:301\n85#8:303\n*S KotlinDebug\n*F\n+ 1 ReadFileToolCall.kt\ncom/android/studio/ml/bot/ui/compose/timeline/messages/ReadFileToolCallKt\n*L\n63#1:172,6\n101#1:250,6\n66#1:178\n90#1:216\n137#1:293\n121#1:298\n66#1:179\n66#1:180,10\n66#1:215\n90#1:217\n90#1:218,10\n90#1:259\n66#1:190,6\n66#1:205,6\n66#1:214\n90#1:228,6\n90#1:243,6\n90#1:258\n133#1:271,6\n133#1:286,6\n133#1:296\n66#1:196,9\n66#1:211,3\n90#1:234,9\n90#1:249\n90#1:256,2\n133#1:277,9\n133#1:292\n133#1:294,2\n133#1:260\n133#1:261,10\n133#1:297\n60#1:299\n63#1:300\n63#1:301,2\n140#1:303\n*E\n"})
public final class ReadFileToolCallKt {
    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    public static final void ReadFileTool(@NotNull ReadFileToolHandlerV1 toolHandler, @Nullable Modifier modifier, @Nullable Composer $composer, int $changed, int n) {
        block21: {
            Intrinsics.checkNotNullParameter((Object)toolHandler, (String)"toolHandler");
            $composer = $composer.startRestartGroup(1427869061);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changedInstance((Object)toolHandler) ? 4 : 2;
            }
            if ((n & 2) != 0) {
                $dirty |= 0x30;
            } else if (($changed & 0x30) == 0) {
                $dirty |= $composer.changed((Object)modifier) ? 32 : 16;
            }
            if ($composer.shouldExecute(($dirty & 0x13) != 18, $dirty & 1)) {
                Object object;
                void $this$cache$iv;
                if ((n & 2) != 0) {
                    modifier = (Modifier)Modifier.Companion;
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)1427869061, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.ui.compose.timeline.messages.ReadFileTool (ReadFileToolCall.kt:57)");
                }
                String filePath = toolHandler.getArgs().getAbsolutePath();
                State state$delegate = SnapshotStateKt.collectAsState(toolHandler.getState(), null, (Composer)$composer, (int)0, (int)1);
                ToolStateWithApproval currentState = ReadFileToolCallKt.ReadFileTool$lambda$0((State<? extends ToolStateWithApproval>)state$delegate);
                boolean hasImageBlob = currentState instanceof ReadFileHandlerState.Read && ((ReadFileHandlerState.Read)currentState).getBlob() != null;
                Composer composer = $composer;
                boolean bl = false;
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv.rememberedValue();
                boolean bl2 = false;
                if (it$iv == Composer.Companion.getEmpty()) {
                    boolean bl3 = false;
                    MutableState value$iv = SnapshotStateKt.mutableStateOf$default((Object)(!hasImageBlob ? 1 : 0), null, (int)2, null);
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv;
                }
                MutableState collapsed$delegate = (MutableState)object;
                if (!hasImageBlob) {
                    void $composer2;
                    void $changed$iv$iv$iv;
                    void measurePolicy$iv$iv;
                    void $composer$iv$iv$iv;
                    void $changed$iv$iv;
                    void modifier$iv$iv;
                    void $composer$iv$iv;
                    void verticalArrangement$iv;
                    $composer.startReplaceGroup(291509620);
                    $this$dp$iv2 = 8;
                    $i$f$getDp = false;
                    Arrangement.Vertical $this$dp$iv2 = (Arrangement.Vertical)Arrangement.INSTANCE.spacedBy-0680j_4(Dp.constructor-impl((float)$this$dp$iv2));
                    it$iv = $composer;
                    $changed$iv = 48;
                    $i$f$Column = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)1341605231, (String)"CC(Column)N(modifier,verticalArrangement,horizontalAlignment,content)87@4443L61,88@4509L134:Column.kt#2w3rfo");
                    modifier$iv = (Modifier)Modifier.Companion;
                    Alignment.Horizontal horizontalAlignment$iv = Alignment.Companion.getStart();
                    measurePolicy$iv = ColumnKt.columnMeasurePolicy((Arrangement.Vertical)verticalArrangement$iv, (Alignment.Horizontal)horizontalAlignment$iv, (Composer)$composer$iv, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
                    Modifier modifier2 = modifier$iv;
                    MeasurePolicy measurePolicy = measurePolicy$iv;
                    Composer composer2 = $composer$iv;
                    int n2 = 0x70 & $changed$iv << 3;
                    boolean $i$f$Layout = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                    int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
                    CompositionLocalMap localMap$iv$iv = $composer$iv$iv.getCurrentCompositionLocalMap();
                    Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
                    Function0 function0 = ComposeUiNode.Companion.getConstructor();
                    void var27_40 = $composer$iv$iv;
                    int n3 = 6 | 0x380 & $changed$iv$iv << 6;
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
                    int n4 = 0xE & $changed$iv$iv$iv >> 6;
                    void $composer$iv = $composer$iv$iv$iv;
                    boolean bl5 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)2093002350, (String)"C89@4557L9:Column.kt#2w3rfo");
                    int n5 = 6 | 0x70 & $changed$iv >> 6;
                    void var36_58 = $composer$iv;
                    ColumnScope $this$ReadFileTool_u24lambda_u244 = (ColumnScope)ColumnScopeInstance.INSTANCE;
                    boolean bl6 = false;
                    SingleLineToolCallKt.SingleLineToolCall(modifier, (Function3<? super RowScope, ? super Composer, ? super Integer, Unit>)((Function3)ComposableLambdaKt.rememberComposableLambda((int)-2002649652, (boolean)true, (arg_0, arg_1, arg_2) -> ReadFileToolCallKt.ReadFileTool$lambda$4$0(currentState, filePath, toolHandler, state$delegate, arg_0, arg_1, arg_2), (Composer)$composer2, (int)54)), (Composer)$composer2, 0x30 | 0xE & $dirty >> 3, 0);
                    PermissionApprovalPanelKt.PermissionApprovalPanel(toolHandler, (Composer)$composer2, 0xE & $dirty);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
                    $composer$iv$iv$iv.endNode();
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
                    $composer.endReplaceGroup();
                } else {
                    Object object2;
                    void $this$cache$iv2;
                    void verticalArrangement$iv;
                    $composer.startReplaceGroup(292427778);
                    $this$dp$iv2 = 8;
                    $i$f$getDp = false;
                    Arrangement.Vertical $this$dp$iv = (Arrangement.Vertical)Arrangement.INSTANCE.spacedBy-0680j_4(Dp.constructor-impl((float)$this$dp$iv2));
                    $composer$iv = $composer;
                    $changed$iv = 48;
                    $i$f$Column = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)1341605231, (String)"CC(Column)N(modifier,verticalArrangement,horizontalAlignment,content)87@4443L61,88@4509L134:Column.kt#2w3rfo");
                    modifier$iv = (Modifier)Modifier.Companion;
                    Alignment.Horizontal horizontalAlignment$iv = Alignment.Companion.getStart();
                    measurePolicy$iv = ColumnKt.columnMeasurePolicy((Arrangement.Vertical)verticalArrangement$iv, (Alignment.Horizontal)horizontalAlignment$iv, (Composer)$composer$iv, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
                    Modifier modifier$iv$iv = modifier$iv;
                    MeasurePolicy measurePolicy$iv$iv = measurePolicy$iv;
                    Composer $composer$iv$iv = $composer$iv;
                    int $changed$iv$iv = 0x70 & $changed$iv << 3;
                    boolean $i$f$Layout = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                    int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
                    CompositionLocalMap localMap$iv$iv = $composer$iv$iv.getCurrentCompositionLocalMap();
                    Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
                    Function0 factory$iv$iv$iv = ComposeUiNode.Companion.getConstructor();
                    Composer $composer$iv$iv$iv = $composer$iv$iv;
                    int $changed$iv$iv$iv = 6 | 0x380 & $changed$iv$iv << 6;
                    boolean $i$f$ReusableComposeNode = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                    if (!($composer$iv$iv$iv.getApplier() instanceof Applier)) {
                        ComposablesKt.invalidApplier();
                    }
                    $composer$iv$iv$iv.startReusableNode();
                    if ($composer$iv$iv$iv.getInserting()) {
                        $composer$iv$iv$iv.createNode(factory$iv$iv$iv);
                    } else {
                        $composer$iv$iv$iv.useNode();
                    }
                    Composer $this$Layout_u24lambda_u240$iv$iv = Updater.constructor-impl((Composer)$composer$iv$iv$iv);
                    boolean bl7 = false;
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)measurePolicy$iv$iv, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)localMap$iv$iv, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                    Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)compositeKeyHash$iv$iv, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                    Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)materialized$iv$iv, (Function2)ComposeUiNode.Companion.getSetModifier());
                    int $changed$iv = 0xE & $changed$iv$iv$iv >> 6;
                    Composer $composer$iv = $composer$iv$iv$iv;
                    boolean bl8 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)2093002350, (String)"C89@4557L9:Column.kt#2w3rfo");
                    int $changed2 = 6 | 0x70 & $changed$iv >> 6;
                    Composer $composer2 = $composer$iv;
                    ColumnScope $this$ReadFileTool_u24lambda_u245 = (ColumnScope)ColumnScopeInstance.INSTANCE;
                    boolean bl9 = false;
                    Function4<RowScope, Boolean, Composer, Integer, Unit> function4 = ComposableSingletons$ReadFileToolCallKt.INSTANCE.getLambda$844672060$aiplugin_core_aicore();
                    boolean bl10 = ReadFileToolCallKt.ReadFileTool$lambda$2((MutableState<Boolean>)collapsed$delegate);
                    Composer composer3 = $composer2;
                    boolean bl11 = false;
                    boolean $i$f$cache2 = false;
                    Object it$iv2 = $this$cache$iv2.rememberedValue();
                    $i$a$-let-ComposerKt$cache$1$iv = false;
                    if (it$iv2 == Composer.Companion.getEmpty()) {
                        boolean bl12 = bl10;
                        Function4<RowScope, Boolean, Composer, Integer, Unit> function42 = function4;
                        boolean bl13 = false;
                        Function1 function1 = arg_0 -> ReadFileToolCallKt.ReadFileTool$lambda$5$0$0(collapsed$delegate, arg_0);
                        function4 = function42;
                        bl10 = bl12;
                        Function1 value$iv = function1;
                        $this$cache$iv2.updateRememberedValue((Object)value$iv);
                        object2 = value$iv;
                    } else {
                        object2 = it$iv2;
                    }
                    SimpleToolCallUiKt.SimpleToolCallUi(function4, bl10, (Function1<? super Boolean, Unit>)((Function1)object2), modifier, (Function3<? super RowScope, ? super Composer, ? super Integer, Unit>)((Function3)ComposableLambdaKt.rememberComposableLambda((int)-657253770, (boolean)true, (arg_0, arg_1, arg_2) -> ReadFileToolCallKt.ReadFileTool$lambda$5$1(filePath, toolHandler, state$delegate, arg_0, arg_1, arg_2), (Composer)$composer2, (int)54)), null, (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)1003150812, (boolean)true, (arg_0, arg_1) -> ReadFileToolCallKt.ReadFileTool$lambda$5$2(currentState, filePath, arg_0, arg_1), (Composer)$composer2, (int)54)), $composer2, 0x186186 | 0x1C00 & $dirty << 6, 32);
                    PermissionApprovalPanelKt.PermissionApprovalPanel(toolHandler, $composer2, 0xE & $dirty);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
                    $composer$iv$iv$iv.endNode();
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
                    $composer.endReplaceGroup();
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block21;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> ReadFileToolCallKt.ReadFileTool$lambda$6(toolHandler, modifier, $changed, n, arg_0, arg_1));
        }
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final void HeaderFileInfo(String filePath, ReadFileToolHandlerV1 toolHandler, ToolFileInfo fileInfo, Composer $composer, int $changed) {
        block15: {
            $composer = $composer.startRestartGroup(1012957362);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changed((Object)filePath) ? 4 : 2;
            }
            if (($changed & 0x30) == 0) {
                $dirty |= $composer.changedInstance((Object)toolHandler) ? 32 : 16;
            }
            if (($changed & 0x180) == 0) {
                $dirty |= $composer.changedInstance((Object)fileInfo) ? 256 : 128;
            }
            if ($composer.shouldExecute(($dirty & 0x93) != 146, $dirty & 1)) {
                void $composer2;
                KeyedIcon fileIcon;
                void $changed$iv$iv$iv;
                void measurePolicy$iv$iv;
                void $composer$iv$iv$iv;
                void $changed$iv$iv;
                void modifier$iv$iv;
                void $composer$iv$iv;
                void verticalAlignment$iv;
                void $composer$iv;
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)1012957362, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.ui.compose.timeline.messages.HeaderFileInfo (ReadFileToolCall.kt:131)");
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
                void var15_15 = $composer$iv;
                int n = 0x70 & $changed$iv << 3;
                boolean $i$f$Layout = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
                CompositionLocalMap localMap$iv$iv = $composer$iv$iv.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
                Function0 function0 = ComposeUiNode.Companion.getConstructor();
                void var22_22 = $composer$iv$iv;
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
                void var31_31 = $composer$iv2;
                RowScope $this$HeaderFileInfo_u24lambda_u240 = (RowScope)RowScopeInstance.INSTANCE;
                boolean bl3 = false;
                ToolFileInfo toolFileInfo = fileInfo;
                KeyedIcon keyedIcon = fileIcon = toolFileInfo != null ? toolFileInfo.getIcon() : null;
                if (fileIcon != null) {
                    $composer2.startReplaceGroup(-2054431320);
                    KnownIconKt.KnownIcon(fileIcon, null, null, (Composer)$composer2, 0, 6);
                    int $this$dp$iv = 4;
                    boolean $i$f$getDp = false;
                    SpacerKt.Spacer((Modifier)SizeKt.width-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv)), (Composer)$composer2, (int)6);
                    $composer2.endReplaceGroup();
                } else {
                    $composer2.startReplaceGroup(-2054365972);
                    $composer2.endReplaceGroup();
                }
                State<LinkStyle> linkStyle$delegate = ToolLinkStyleKt.rememberToolLinkStyle((Composer)$composer2, 0);
                Object object = fileInfo;
                if (object == null || (object = ((ToolFileInfo)object).getDisplayName()) == null) {
                    object = new File(filePath).getName();
                }
                Object $i$f$getDp = object;
                Intrinsics.checkNotNull((Object)$i$f$getDp);
                LinkKt.Link-kye4rC8((String)$i$f$getDp, toolHandler.getOnFileClick(), null, (boolean)false, (TextStyle)TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer2, (int)6).getMedium((Composer)$composer2, 0), (int)0, null, (LinkStyle)ReadFileToolCallKt.HeaderFileInfo$lambda$0$0(linkStyle$delegate), (Composer)$composer2, (int)0, (int)108);
                int startLine = toolHandler.getArgs().getStartLine();
                if (startLine != -1) {
                    $composer2.startReplaceGroup(-2054051353);
                    int endLine = toolHandler.getArgs().getEndLine();
                    String label = startLine != endLine ? (endLine != -1 ? " lines " + startLine + "-" + endLine : " line " + startLine + " and on") : " line " + startLine;
                    TextKt.Text-bAzTDeA((String)label, null, (long)StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getForegroundColor((Composer)$composer2, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable), (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)0, (boolean)false, (int)0, null, (TextStyle)TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer2, (int)6).getMedium((Composer)$composer2, 0), (Composer)$composer2, (int)0, (int)0, (int)32762);
                    $composer2.endReplaceGroup();
                } else {
                    $composer2.startReplaceGroup(-2053585268);
                    $composer2.endReplaceGroup();
                }
                PermissionStatusLabelKt.PermissionStatusLabel(toolHandler, (Composer)$composer2, 0xE & $dirty >> 3);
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
            if (scopeUpdateScope == null) break block15;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> ReadFileToolCallKt.HeaderFileInfo$lambda$1(filePath, toolHandler, fileInfo, $changed, arg_0, arg_1));
        }
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ReadFileTool$lambda$4$0$0(String $filePath, ReadFileToolHandlerV1 $toolHandler, State $state$delegate, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            ToolStateWithApproval toolStateWithApproval;
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-389693347, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.ui.compose.timeline.messages.ReadFileTool.<anonymous>.<anonymous>.<anonymous> (ReadFileToolCall.kt:82)");
            }
            ReadFileHandlerState.MaybeWithFileInfo maybeWithFileInfo = (toolStateWithApproval = ReadFileToolCallKt.ReadFileTool$lambda$0((State<? extends ToolStateWithApproval>)$state$delegate)) instanceof ReadFileHandlerState.MaybeWithFileInfo ? (ReadFileHandlerState.MaybeWithFileInfo)((Object)toolStateWithApproval) : null;
            ToolFileInfo fileInfo = maybeWithFileInfo != null ? maybeWithFileInfo.getFileInfo() : null;
            ReadFileToolCallKt.HeaderFileInfo($filePath, $toolHandler, fileInfo, $composer, 0);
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
    private static final Unit ReadFileTool$lambda$4$0(ToolStateWithApproval $currentState, String $filePath, ReadFileToolHandlerV1 $toolHandler, State $state$delegate, RowScope $this$SingleLineToolCall, Composer $composer, int $changed) {
        Intrinsics.checkNotNullParameter((Object)$this$SingleLineToolCall, (String)"$this$SingleLineToolCall");
        if ($composer.shouldExecute(($changed & 0x11) != 16, $changed & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-2002649652, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.ui.compose.timeline.messages.ReadFileTool.<anonymous>.<anonymous> (ReadFileToolCall.kt:67)");
            }
            boolean isFailure = $currentState instanceof ReadFileHandlerState.Error || $currentState instanceof ReadFileHandlerState.Restored && ((ReadFileHandlerState.Restored)$currentState).getStatus() != Response.ToolExecutionStatus.OK;
            ToolIconAndTitleUiKt.ToolIconAndTitle((IconKey)AllIconsKeys.Actions.Preview, isFailure ? SmlBundle.message("sml.studiobot.timeline.agent.tool.readFile.verb.failed", new Object[0]) : SmlBundle.message("sml.studiobot.timeline.agent.tool.readFile.verb", new Object[0]), true, null, true, $composer, 0x6186 | IntelliJIconKey.$stable, 8);
            SelectionContainerKt.DisableSelection((Function2)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-389693347, (boolean)true, (arg_0, arg_1) -> ReadFileToolCallKt.ReadFileTool$lambda$4$0$0($filePath, $toolHandler, $state$delegate, arg_0, arg_1), (Composer)$composer, (int)54)), (Composer)$composer, (int)6);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    private static final Unit ReadFileTool$lambda$5$0$0(MutableState $collapsed$delegate, boolean it) {
        ReadFileToolCallKt.ReadFileTool$lambda$3((MutableState<Boolean>)$collapsed$delegate, it);
        return Unit.INSTANCE;
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ReadFileTool$lambda$5$1$0(String $filePath, ReadFileToolHandlerV1 $toolHandler, State $state$delegate, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            ToolStateWithApproval toolStateWithApproval;
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-2011640441, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.ui.compose.timeline.messages.ReadFileTool.<anonymous>.<anonymous>.<anonymous> (ReadFileToolCall.kt:104)");
            }
            ReadFileHandlerState.MaybeWithFileInfo maybeWithFileInfo = (toolStateWithApproval = ReadFileToolCallKt.ReadFileTool$lambda$0((State<? extends ToolStateWithApproval>)$state$delegate)) instanceof ReadFileHandlerState.MaybeWithFileInfo ? (ReadFileHandlerState.MaybeWithFileInfo)((Object)toolStateWithApproval) : null;
            ToolFileInfo fileInfo = maybeWithFileInfo != null ? maybeWithFileInfo.getFileInfo() : null;
            ReadFileToolCallKt.HeaderFileInfo($filePath, $toolHandler, fileInfo, $composer, 0);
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
    private static final Unit ReadFileTool$lambda$5$1(String $filePath, ReadFileToolHandlerV1 $toolHandler, State $state$delegate, RowScope $this$SimpleToolCallUi, Composer $composer, int $changed) {
        Intrinsics.checkNotNullParameter((Object)$this$SimpleToolCallUi, (String)"$this$SimpleToolCallUi");
        if ($composer.shouldExecute(($changed & 0x11) != 16, $changed & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-657253770, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.ui.compose.timeline.messages.ReadFileTool.<anonymous>.<anonymous> (ReadFileToolCall.kt:103)");
            }
            SelectionContainerKt.DisableSelection((Function2)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-2011640441, (boolean)true, (arg_0, arg_1) -> ReadFileToolCallKt.ReadFileTool$lambda$5$1$0($filePath, $toolHandler, $state$delegate, arg_0, arg_1), (Composer)$composer, (int)54)), (Composer)$composer, (int)6);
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
    private static final Unit ReadFileTool$lambda$5$2(ToolStateWithApproval $currentState, String $filePath, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)1003150812, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.ui.compose.timeline.messages.ReadFileTool.<anonymous>.<anonymous> (ReadFileToolCall.kt:109)");
            }
            if ($currentState instanceof ReadFileHandlerState.Read) {
                $composer.startReplaceGroup(1955259342);
                Blob blob = ((ReadFileHandlerState.Read)$currentState).getBlob();
                if (blob == null) {
                    $composer.startReplaceGroup(483497459);
                    $composer.endReplaceGroup();
                } else {
                    LoadablePainter.Loaded loaded2;
                    $composer.startReplaceGroup(483497460);
                    Blob it = blob;
                    boolean bl = false;
                    try {
                        loaded2 = new LoadablePainter.Loaded((Painter)new BitmapPainter(ImageBitmapKt.decodeToImageBitmap((byte[])it.getData()), 0L, 0L, 6, null), it.getData());
                    }
                    catch (Throwable throwable) {
                        loaded2 = null;
                    }
                    LoadablePainter.Loaded painter2 = loaded2;
                    if (painter2 != null) {
                        $composer.startReplaceGroup(-1529942071);
                        Path path2 = Paths.get($filePath, new String[0]);
                        Intrinsics.checkNotNullExpressionValue((Object)path2, (String)"get(...)");
                        Attachment.Image localImage = new Attachment.Image(path2, (StateFlow<? extends LoadablePainter>)((StateFlow)StateFlowKt.MutableStateFlow((Object)painter2)));
                        int $this$dp$iv = 8;
                        boolean $i$f$getDp = false;
                        DefaultToolCallKt.ImagePreview(localImage, PaddingKt.padding-VpY3zN4$default((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv), (float)0.0f, (int)2, null), $composer, 48, 0);
                        $composer.endReplaceGroup();
                    } else {
                        $composer.startReplaceGroup(-1529751793);
                        $composer.endReplaceGroup();
                    }
                    $composer.endReplaceGroup();
                }
                $composer.endReplaceGroup();
            } else {
                $composer.startReplaceGroup(483985958);
                $composer.endReplaceGroup();
            }
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    private static final ToolStateWithApproval ReadFileTool$lambda$0(State<? extends ToolStateWithApproval> $state$delegate) {
        void $this$getValue$iv;
        State<? extends ToolStateWithApproval> state2 = $state$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (ToolStateWithApproval)$this$getValue$iv.getValue();
    }

    /*
     * WARNING - void declaration
     */
    private static final boolean ReadFileTool$lambda$2(MutableState<Boolean> $collapsed$delegate) {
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
    private static final void ReadFileTool$lambda$3(MutableState<Boolean> $collapsed$delegate, boolean bl) {
        void $this$setValue$iv;
        MutableState<Boolean> mutableState = $collapsed$delegate;
        Object var3_3 = null;
        Object var4_4 = null;
        Boolean value$iv = bl;
        boolean $i$f$setValue = false;
        $this$setValue$iv.setValue((Object)value$iv);
    }

    private static final Unit ReadFileTool$lambda$6(ReadFileToolHandlerV1 $toolHandler, Modifier $modifier, int $$changed, int $$default, Composer $composer, int $force) {
        ReadFileToolCallKt.ReadFileTool($toolHandler, $modifier, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)), $$default);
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

    private static final Unit HeaderFileInfo$lambda$1(String $filePath, ReadFileToolHandlerV1 $toolHandler, ToolFileInfo $fileInfo, int $$changed, Composer $composer, int $force) {
        ReadFileToolCallKt.HeaderFileInfo($filePath, $toolHandler, $fileInfo, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)));
        return Unit.INSTANCE;
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.foundation.layout.Arrangement
 *  androidx.compose.foundation.layout.Arrangement$Horizontal
 *  androidx.compose.foundation.layout.Arrangement$HorizontalOrVertical
 *  androidx.compose.foundation.layout.Arrangement$Vertical
 *  androidx.compose.foundation.layout.BoxKt
 *  androidx.compose.foundation.layout.BoxScope
 *  androidx.compose.foundation.layout.BoxScopeInstance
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
 *  androidx.compose.runtime.CompositionLocal
 *  androidx.compose.runtime.CompositionLocalMap
 *  androidx.compose.runtime.DisposableEffectResult
 *  androidx.compose.runtime.DisposableEffectScope
 *  androidx.compose.runtime.EffectsKt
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
 *  androidx.compose.ui.layout.MeasurePolicy
 *  androidx.compose.ui.node.ComposeUiNode
 *  androidx.compose.ui.text.AnnotatedString
 *  androidx.compose.ui.text.AnnotatedString$Builder
 *  androidx.compose.ui.text.SpanStyle
 *  androidx.compose.ui.text.TextStyle
 *  androidx.compose.ui.text.style.TextDecoration
 *  androidx.compose.ui.text.style.TextOverflow
 *  androidx.compose.ui.unit.Dp
 *  androidx.compose.ui.unit.IntOffset
 *  androidx.compose.ui.window.PopupProperties
 *  androidx.compose.ui.window.Popup_skikoKt
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.ide.CopyPasteManager
 *  com.intellij.openapi.util.Disposer
 *  com.jediterm.terminal.TtyConnector
 *  kotlin.Metadata
 *  kotlin.NoWhenBranchMatchedException
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.DelayKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.jetbrains.jewel.foundation.theme.JewelTheme
 *  org.jetbrains.jewel.foundation.theme.JewelTheme$Companion
 *  org.jetbrains.jewel.markdown.MarkdownKt
 *  org.jetbrains.jewel.ui.Orientation
 *  org.jetbrains.jewel.ui.TypographyKt
 *  org.jetbrains.jewel.ui.component.CircularProgressIndicatorKt
 *  org.jetbrains.jewel.ui.component.DividerKt
 *  org.jetbrains.jewel.ui.component.IconButtonKt
 *  org.jetbrains.jewel.ui.component.IconKt
 *  org.jetbrains.jewel.ui.component.LinkKt
 *  org.jetbrains.jewel.ui.component.TextKt
 *  org.jetbrains.jewel.ui.component.styling.IconButtonStyle
 *  org.jetbrains.jewel.ui.component.styling.LinkColors
 *  org.jetbrains.jewel.ui.component.styling.LinkStyle
 *  org.jetbrains.jewel.ui.icon.IconKey
 *  org.jetbrains.jewel.ui.icon.IntelliJIconKey
 *  org.jetbrains.jewel.ui.painter.PainterHint
 *  org.jetbrains.jewel.ui.theme.JewelThemeKt
 */
package com.android.studio.ml.bot.agents.tools.execute.v1;

import androidx.compose.foundation.layout.Arrangement;
import androidx.compose.foundation.layout.BoxKt;
import androidx.compose.foundation.layout.BoxScope;
import androidx.compose.foundation.layout.BoxScopeInstance;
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
import androidx.compose.runtime.CompositionLocal;
import androidx.compose.runtime.CompositionLocalMap;
import androidx.compose.runtime.DisposableEffectResult;
import androidx.compose.runtime.DisposableEffectScope;
import androidx.compose.runtime.EffectsKt;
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
import androidx.compose.ui.layout.MeasurePolicy;
import androidx.compose.ui.node.ComposeUiNode;
import androidx.compose.ui.text.AnnotatedString;
import androidx.compose.ui.text.SpanStyle;
import androidx.compose.ui.text.TextStyle;
import androidx.compose.ui.text.style.TextDecoration;
import androidx.compose.ui.text.style.TextOverflow;
import androidx.compose.ui.unit.Dp;
import androidx.compose.ui.unit.IntOffset;
import androidx.compose.ui.window.PopupProperties;
import androidx.compose.ui.window.Popup_skikoKt;
import com.android.studio.ml.bot.agents.tools.execute.v1.ComposableSingletons$RunShellCommandToolCallV1Kt;
import com.android.studio.ml.bot.agents.tools.execute.v1.ComposeTerminalWidgetKt;
import com.android.studio.ml.bot.agents.tools.execute.v1.RestoredTtyConnector;
import com.android.studio.ml.bot.agents.tools.execute.v1.TerminalState;
import com.android.studio.ml.bot.ui.compose.KeyedIcon;
import com.android.studio.ml.bot.ui.compose.LayoutTags;
import com.android.studio.ml.bot.ui.compose.StudioBotComposeUi;
import com.android.studio.ml.bot.ui.compose.components.agent.ToolIconAndTitleUiKt;
import com.android.studio.ml.bot.ui.compose.timeline.ComposeTimelineController;
import com.android.studio.ml.bot.ui.compose.timeline.ComposeTimelineControllerKt;
import com.android.studio.ml.bot.ui.compose.timeline.messages.OutlinedToolCallKt;
import com.android.studio.ml.bot.ui.compose.timeline.messages.PermissionApprovalPanelKt;
import com.android.studio.ml.bot.ui.compose.timeline.querybox.TooltipContainerKt;
import com.google.aiplugin.agents.BasicToolIcon;
import com.google.aiplugin.agents.ToolStateWithApproval;
import com.google.aiplugin.agents.icons.AgentCoreIconsCompose;
import com.google.aiplugin.agents.tools.SettableApprovalProvider;
import com.google.aiplugin.agents.tools.UserApprovalProvider;
import com.google.aiplugin.agents.tools.execute.ExitCodeInfo;
import com.google.aiplugin.agents.tools.execute.v1.RunShellStateProviderV1;
import com.google.aiplugin.agents.tools.execute.v1.Status;
import com.google.studiobot.agentsdk.permissions.ExecutePermission;
import com.google.studiobot.agentsdk.permissions.PermissionDecision;
import com.google.studiobot.agentsdk.permissions.PermissionRequest;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.ide.CopyPasteManager;
import com.intellij.openapi.util.Disposer;
import com.jediterm.terminal.TtyConnector;
import icons.SmlIconsCompose;
import java.awt.datatransfer.StringSelection;
import java.awt.datatransfer.Transferable;
import java.io.File;
import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import kotlin.Metadata;
import kotlin.NoWhenBranchMatchedException;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.DelayKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.jetbrains.jewel.foundation.theme.JewelTheme;
import org.jetbrains.jewel.markdown.MarkdownKt;
import org.jetbrains.jewel.ui.Orientation;
import org.jetbrains.jewel.ui.TypographyKt;
import org.jetbrains.jewel.ui.component.CircularProgressIndicatorKt;
import org.jetbrains.jewel.ui.component.DividerKt;
import org.jetbrains.jewel.ui.component.IconButtonKt;
import org.jetbrains.jewel.ui.component.IconKt;
import org.jetbrains.jewel.ui.component.LinkKt;
import org.jetbrains.jewel.ui.component.TextKt;
import org.jetbrains.jewel.ui.component.styling.IconButtonStyle;
import org.jetbrains.jewel.ui.component.styling.LinkColors;
import org.jetbrains.jewel.ui.component.styling.LinkStyle;
import org.jetbrains.jewel.ui.icon.IconKey;
import org.jetbrains.jewel.ui.icon.IntelliJIconKey;
import org.jetbrains.jewel.ui.painter.PainterHint;
import org.jetbrains.jewel.ui.theme.JewelThemeKt;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000t\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\n\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\u001a\f\u0010\u0002\u001a\u00020\u0003*\u00020\u0004H\u0000\u001a'\u0010\u0005\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\b2\u0006\u0010\t\u001a\u00020\u00042\b\b\u0002\u0010\n\u001a\u00020\u000bH\u0001\u00a2\u0006\u0002\u0010\f\u001a\u0015\u0010\r\u001a\u00020\u00032\u0006\u0010\t\u001a\u00020\u0004H\u0003\u00a2\u0006\u0002\u0010\u000e\u001a'\u0010\u000f\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\b2\u0006\u0010\t\u001a\u00020\u00102\b\b\u0002\u0010\n\u001a\u00020\u000bH\u0003\u00a2\u0006\u0002\u0010\u0011\u001a'\u0010\u0012\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\b2\u0006\u0010\t\u001a\u00020\u00132\b\b\u0002\u0010\n\u001a\u00020\u000bH\u0003\u00a2\u0006\u0002\u0010\u0014\u001a\u0015\u0010\u0015\u001a\u00020\u00062\u0006\u0010\t\u001a\u00020\u0004H\u0003\u00a2\u0006\u0002\u0010\u0016\u001a\r\u0010\u0017\u001a\u00020\u0018H\u0003\u00a2\u0006\u0002\u0010\u0019\u001a)\u0010\u001a\u001a\u00020\u00062\u0006\u0010\t\u001a\u00020\u00042\b\u0010\u001b\u001a\u0004\u0018\u00010\u001c2\b\u0010\u001d\u001a\u0004\u0018\u00010\u0001H\u0003\u00a2\u0006\u0002\u0010\u001e\u001a%\u0010\u001f\u001a\u00020\u00062\u0006\u0010 \u001a\u00020\u00012\u0006\u0010!\u001a\u00020\u00012\u0006\u0010\"\u001a\u00020\u0003H\u0003\u00a2\u0006\u0002\u0010#\u001a \u0010$\u001a\u00020\u00012\u0006\u0010 \u001a\u00020\u00012\u0006\u0010!\u001a\u00020\u00012\u0006\u0010\"\u001a\u00020\u0003H\u0000\"\u000e\u0010\u0000\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\u00a8\u0006%\u00b2\u0006\n\u0010&\u001a\u00020'X\u008a\u0084\u0002\u00b2\u0006\n\u0010(\u001a\u00020)X\u008a\u0084\u0002\u00b2\u0006\f\u0010*\u001a\u0004\u0018\u00010\u0001X\u008a\u008e\u0002\u00b2\u0006\n\u0010+\u001a\u00020,X\u008a\u008e\u0002\u00b2\u0006\n\u0010-\u001a\u00020,X\u008a\u008e\u0002\u00b2\u0006\f\u0010.\u001a\u0004\u0018\u00010/X\u008a\u0084\u0002\u00b2\u0006\n\u0010+\u001a\u00020,X\u008a\u008e\u0002\u00b2\u0006\n\u00100\u001a\u00020'X\u008a\u0084\u0002\u00b2\u0006\n\u0010(\u001a\u00020)X\u008a\u0084\u0002\u00b2\u0006\f\u00101\u001a\u0004\u0018\u00010\u0001X\u008a\u0084\u0002\u00b2\u0006\f\u00102\u001a\u0004\u0018\u000103X\u008a\u0084\u0002\u00b2\u0006\u0012\u00104\u001a\n 6*\u0004\u0018\u00010505X\u008a\u008e\u0002\u00b2\u0006\n\u00107\u001a\u00020,X\u008a\u008e\u0002"}, d2={"TERMINAL_STATE_KEY", "", "getOrCreateTerminalState", "Lcom/android/studio/ml/bot/agents/tools/execute/v1/TerminalState;", "Lcom/google/aiplugin/agents/tools/execute/v1/RunShellStateProviderV1;", "RunShellCommandToolCallV1", "", "chunkTag", "Lcom/android/studio/ml/bot/ui/compose/LayoutTags$Timeline$Content$History$Message$ChunkWithIndex;", "toolHandler", "modifier", "Landroidx/compose/ui/Modifier;", "(Lcom/android/studio/ml/bot/ui/compose/LayoutTags$Timeline$Content$History$Message$ChunkWithIndex;Lcom/google/aiplugin/agents/tools/execute/v1/RunShellStateProviderV1;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;II)V", "rememberTerminalState", "(Lcom/google/aiplugin/agents/tools/execute/v1/RunShellStateProviderV1;Landroidx/compose/runtime/Composer;I)Lcom/android/studio/ml/bot/agents/tools/execute/v1/TerminalState;", "ActiveRunShellCommandToolCallV1", "Lcom/google/aiplugin/agents/tools/execute/v1/RunShellStateProviderV1$Active;", "(Lcom/android/studio/ml/bot/ui/compose/LayoutTags$Timeline$Content$History$Message$ChunkWithIndex;Lcom/google/aiplugin/agents/tools/execute/v1/RunShellStateProviderV1$Active;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;II)V", "RestoredRunShellCommandToolCallV1", "Lcom/google/aiplugin/agents/tools/execute/v1/RunShellStateProviderV1$Restored;", "(Lcom/android/studio/ml/bot/ui/compose/LayoutTags$Timeline$Content$History$Message$ChunkWithIndex;Lcom/google/aiplugin/agents/tools/execute/v1/RunShellStateProviderV1$Restored;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;II)V", "ShellCommandTitle", "(Lcom/google/aiplugin/agents/tools/execute/v1/RunShellStateProviderV1;Landroidx/compose/runtime/Composer;I)V", "rememberShellToolLinkStyle", "Lorg/jetbrains/jewel/ui/component/styling/LinkStyle;", "(Landroidx/compose/runtime/Composer;I)Lorg/jetbrains/jewel/ui/component/styling/LinkStyle;", "ShellCommandBottomBar", "startTime", "Ljava/time/Instant;", "approvalRationale", "(Lcom/google/aiplugin/agents/tools/execute/v1/RunShellStateProviderV1;Ljava/time/Instant;Ljava/lang/String;Landroidx/compose/runtime/Composer;I)V", "CopyCommandAction", "command", "directory", "terminalState", "(Ljava/lang/String;Ljava/lang/String;Lcom/android/studio/ml/bot/agents/tools/execute/v1/TerminalState;Landroidx/compose/runtime/Composer;I)V", "generateCopyText", "aiplugin.core.aicore", "currentStatus", "Lcom/google/aiplugin/agents/tools/execute/v1/Status;", "handlerState", "Lcom/google/aiplugin/agents/ToolStateWithApproval;", "statusMessage", "isBodyCollapsed", "", "hasUserControlledCollapsedState", "ttyConnector", "Lcom/jediterm/terminal/TtyConnector;", "status", "exitCode", "exitCodeInfo", "Lcom/google/aiplugin/agents/tools/execute/ExitCodeInfo;", "elapsedTime", "Ljava/time/Duration;", "kotlin.jvm.PlatformType", "expanded"})
@SourceDebugExtension(value={"SMAP\nRunShellCommandToolCallV1.kt\nKotlin\n*S Kotlin\n*F\n+ 1 RunShellCommandToolCallV1.kt\ncom/android/studio/ml/bot/agents/tools/execute/v1/RunShellCommandToolCallV1Kt\n+ 2 CompositionLocal.kt\nandroidx/compose/runtime/CompositionLocal\n+ 3 Composer.kt\nandroidx/compose/runtime/ComposerKt\n+ 4 Dp.kt\nandroidx/compose/ui/unit/DpKt\n+ 5 Row.kt\nandroidx/compose/foundation/layout/RowKt\n+ 6 Layout.kt\nandroidx/compose/ui/layout/LayoutKt\n+ 7 Composables.kt\nandroidx/compose/runtime/ComposablesKt\n+ 8 AnnotatedString.kt\nandroidx/compose/ui/text/AnnotatedStringKt\n+ 9 Box.kt\nandroidx/compose/foundation/layout/BoxKt\n+ 10 IntOffset.kt\nandroidx/compose/ui/unit/IntOffsetKt\n+ 11 InlineClassHelper.kt\nandroidx/compose/ui/util/InlineClassHelperKt\n+ 12 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 13 Effects.kt\nandroidx/compose/runtime/DisposableEffectScope\n+ 14 SnapshotState.kt\nandroidx/compose/runtime/SnapshotStateKt__SnapshotStateKt\n+ 15 Column.kt\nandroidx/compose/foundation/layout/ColumnKt\n*L\n1#1,581:1\n75#2:582\n1128#3,6:583\n1128#3,6:589\n1128#3,6:595\n1128#3,6:601\n1128#3,6:607\n1128#3,6:650\n1128#3,6:656\n1128#3,6:662\n1128#3,6:668\n1128#3,6:674\n1128#3,6:687\n1128#3,6:693\n1128#3,6:699\n1128#3,6:795\n1128#3,6:834\n1128#3,6:842\n1128#3,6:904\n1128#3,6:965\n1128#3,6:1041\n122#4:613\n122#4:705\n122#4:734\n122#4:893\n122#4:894\n122#4:903\n122#4:961\n122#4:962\n122#4:963\n122#4:964\n122#4:1008\n122#4:1091\n122#4:1129\n122#4:1170\n99#5:614\n96#5,9:615\n106#5:649\n99#5,6:706\n99#5,6:735\n99#5:763\n96#5,9:764\n106#5:855\n106#5:859\n99#5:860\n95#5,10:861\n106#5:898\n106#5:902\n99#5:928\n95#5,10:929\n106#5:974\n99#5:1058\n95#5,10:1059\n106#5:1095\n81#6,6:624\n88#6,6:639\n96#6:648\n81#6,6:712\n88#6,6:727\n81#6,6:741\n88#6,6:756\n81#6,6:773\n88#6,6:788\n81#6,6:812\n88#6,6:827\n96#6:850\n96#6:854\n96#6:858\n81#6,6:871\n88#6,6:886\n96#6:897\n96#6:901\n81#6,6:939\n88#6,6:954\n96#6:973\n81#6,6:986\n88#6,6:1001\n81#6,6:1019\n88#6,6:1034\n96#6:1049\n96#6:1053\n81#6,6:1069\n88#6,6:1084\n96#6:1094\n81#6,6:1107\n88#6,6:1122\n81#6,6:1140\n88#6,6:1155\n96#6:1164\n96#6:1168\n81#6,6:1181\n88#6,6:1196\n96#6:1205\n391#7,9:630\n400#7,3:645\n391#7,9:718\n400#7:733\n391#7,9:747\n400#7:762\n391#7,9:779\n400#7:794\n391#7,9:818\n400#7:833\n401#7,2:848\n401#7,2:852\n401#7,2:856\n391#7,9:877\n400#7:892\n401#7,2:895\n401#7,2:899\n391#7,9:945\n400#7:960\n401#7,2:971\n391#7,9:992\n400#7:1007\n391#7,9:1025\n400#7:1040\n401#7,2:1047\n401#7,2:1051\n391#7,9:1075\n400#7:1090\n401#7,2:1092\n391#7,9:1113\n400#7:1128\n391#7,9:1146\n400#7,3:1161\n401#7,2:1166\n391#7,9:1187\n400#7,3:1202\n1580#8:680\n1398#8,6:681\n70#9:801\n66#9,10:802\n77#9:851\n70#9:1009\n67#9,9:1010\n77#9:1050\n70#9:1130\n67#9,9:1131\n77#9:1165\n32#10:840\n80#11:841\n1#12:910\n66#13,5:911\n85#14:916\n85#14:917\n85#14:918\n117#14,2:919\n85#14:921\n117#14,2:922\n85#14:924\n117#14,2:925\n85#14:927\n85#14:1055\n117#14,2:1056\n85#14:1207\n117#14,2:1208\n85#14:1210\n85#14:1211\n85#14:1212\n85#14:1213\n85#14:1214\n117#14,2:1215\n87#15:975\n83#15,10:976\n94#15:1054\n87#15:1096\n83#15,10:1097\n94#15:1169\n87#15:1171\n84#15,9:1172\n94#15:1206\n*S KotlinDebug\n*F\n+ 1 RunShellCommandToolCallV1.kt\ncom/android/studio/ml/bot/agents/tools/execute/v1/RunShellCommandToolCallV1Kt\n*L\n138#1:582\n139#1:583,6\n167#1:589,6\n170#1:595,6\n171#1:601,6\n173#1:607,6\n199#1:650,6\n234#1:656,6\n280#1:662,6\n339#1:668,6\n356#1:674,6\n408#1:687,6\n433#1:693,6\n436#1:699,6\n476#1:795,6\n489#1:834,6\n495#1:842,6\n560#1:904,6\n226#1:965,6\n242#1:1041,6\n192#1:613\n445#1:705\n452#1:734\n548#1:893\n550#1:894\n565#1:903\n213#1:961\n217#1:962\n221#1:963\n225#1:964\n240#1:1008\n350#1:1091\n359#1:1129\n500#1:1170\n192#1:614\n192#1:615,9\n192#1:649\n444#1:706,6\n449#1:735,6\n475#1:763\n475#1:764,9\n475#1:855\n449#1:859\n514#1:860\n514#1:861,10\n514#1:898\n444#1:902\n211#1:928\n211#1:929,10\n211#1:974\n348#1:1058\n348#1:1059,10\n348#1:1095\n192#1:624,6\n192#1:639,6\n192#1:648\n444#1:712,6\n444#1:727,6\n449#1:741,6\n449#1:756,6\n475#1:773,6\n475#1:788,6\n485#1:812,6\n485#1:827,6\n485#1:850\n475#1:854\n449#1:858\n514#1:871,6\n514#1:886,6\n514#1:897\n444#1:901\n211#1:939,6\n211#1:954,6\n211#1:973\n239#1:986,6\n239#1:1001,6\n240#1:1019,6\n240#1:1034,6\n240#1:1049\n239#1:1053\n348#1:1069,6\n348#1:1084,6\n348#1:1094\n358#1:1107,6\n358#1:1122,6\n359#1:1140,6\n359#1:1155,6\n359#1:1164\n358#1:1168\n500#1:1181,6\n500#1:1196,6\n500#1:1205\n192#1:630,9\n192#1:645,3\n444#1:718,9\n444#1:733\n449#1:747,9\n449#1:762\n475#1:779,9\n475#1:794\n485#1:818,9\n485#1:833\n485#1:848,2\n475#1:852,2\n449#1:856,2\n514#1:877,9\n514#1:892\n514#1:895,2\n444#1:899,2\n211#1:945,9\n211#1:960\n211#1:971,2\n239#1:992,9\n239#1:1007\n240#1:1025,9\n240#1:1040\n240#1:1047,2\n239#1:1051,2\n348#1:1075,9\n348#1:1090\n348#1:1092,2\n358#1:1113,9\n358#1:1128\n359#1:1146,9\n359#1:1161,3\n358#1:1166,2\n500#1:1187,9\n500#1:1202,3\n393#1:680\n395#1:681,6\n485#1:801\n485#1:802,10\n485#1:851\n240#1:1009\n240#1:1010,9\n240#1:1050\n359#1:1130\n359#1:1131,9\n359#1:1165\n496#1:840\n496#1:841\n202#1:911,5\n164#1:916\n165#1:917\n167#1:918\n167#1:919,2\n170#1:921\n170#1:922,2\n171#1:924\n171#1:925,2\n196#1:927\n339#1:1055\n339#1:1056,2\n476#1:1207\n476#1:1208,2\n428#1:1210\n429#1:1211\n431#1:1212\n432#1:1213\n433#1:1214\n433#1:1215,2\n239#1:975\n239#1:976,10\n239#1:1054\n358#1:1096\n358#1:1097,10\n358#1:1169\n500#1:1171\n500#1:1172,9\n500#1:1206\n*E\n"})
public final class RunShellCommandToolCallV1Kt {
    @NotNull
    private static final String TERMINAL_STATE_KEY = "com.android.studio.ml.terminalState";

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    @NotNull
    public static final TerminalState getOrCreateTerminalState(@NotNull RunShellStateProviderV1 $this$getOrCreateTerminalState) {
        Intrinsics.checkNotNullParameter((Object)$this$getOrCreateTerminalState, (String)"<this>");
        Map<String, Object> map2 = $this$getOrCreateTerminalState.getUiState();
        synchronized (map2) {
            Object object;
            block5: {
                TerminalState existing;
                boolean bl = false;
                object = $this$getOrCreateTerminalState.getUiState().get(TERMINAL_STATE_KEY);
                TerminalState terminalState = existing = object instanceof TerminalState ? (TerminalState)object : null;
                boolean bl2 = terminalState != null ? !terminalState.isClosed() : false;
                if (!bl2) break block5;
                TerminalState terminalState2 = existing;
                return terminalState2;
            }
            TerminalState state2 = new TerminalState(150, 24);
            $this$getOrCreateTerminalState.getUiState().put(TERMINAL_STATE_KEY, state2);
            if ($this$getOrCreateTerminalState instanceof RunShellStateProviderV1.Restored && ((CharSequence)((RunShellStateProviderV1.Restored)$this$getOrCreateTerminalState).getOutput()).length() > 0) {
                state2.connect(new RestoredTtyConnector(((RunShellStateProviderV1.Restored)$this$getOrCreateTerminalState).getOutput()));
            }
            Object object2 = object;
            return object2;
        }
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    public static final void RunShellCommandToolCallV1(@NotNull LayoutTags.Timeline.Content.History.Message.ChunkWithIndex chunkTag, @NotNull RunShellStateProviderV1 toolHandler, @Nullable Modifier modifier, @Nullable Composer $composer, int $changed, int n) {
        block14: {
            Intrinsics.checkNotNullParameter((Object)chunkTag, (String)"chunkTag");
            Intrinsics.checkNotNullParameter((Object)toolHandler, (String)"toolHandler");
            $composer = $composer.startRestartGroup(162463299);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changedInstance((Object)chunkTag) ? 4 : 2;
            }
            if (($changed & 0x30) == 0) {
                $dirty |= $composer.changedInstance((Object)toolHandler) ? 32 : 16;
            }
            if ((n & 4) != 0) {
                $dirty |= 0x180;
            } else if (($changed & 0x180) == 0) {
                $dirty |= $composer.changed((Object)modifier) ? 256 : 128;
            }
            if ($composer.shouldExecute(($dirty & 0x93) != 146, $dirty & 1)) {
                RunShellStateProviderV1 runShellStateProviderV1;
                if ((n & 4) != 0) {
                    modifier = (Modifier)Modifier.Companion;
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)162463299, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.RunShellCommandToolCallV1 (RunShellCommandToolCallV1.kt:125)");
                }
                if ((runShellStateProviderV1 = toolHandler) instanceof RunShellStateProviderV1.Active) {
                    $composer.startReplaceGroup(1508414087);
                    RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1(chunkTag, (RunShellStateProviderV1.Active)toolHandler, modifier, $composer, 0xE & $dirty | 0x70 & $dirty | 0x380 & $dirty, 0);
                    $composer.endReplaceGroup();
                } else if (runShellStateProviderV1 instanceof RunShellStateProviderV1.Restored) {
                    $composer.startReplaceGroup(1508418889);
                    RunShellCommandToolCallV1Kt.RestoredRunShellCommandToolCallV1(chunkTag, (RunShellStateProviderV1.Restored)toolHandler, modifier, $composer, 0xE & $dirty | 0x70 & $dirty | 0x380 & $dirty, 0);
                    $composer.endReplaceGroup();
                } else {
                    $composer.startReplaceGroup(1508412135);
                    $composer.endReplaceGroup();
                    throw new NoWhenBranchMatchedException();
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block14;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallV1Kt.RunShellCommandToolCallV1$lambda$0(chunkTag, toolHandler, modifier, $changed, n, arg_0, arg_1));
        }
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    private static final TerminalState rememberTerminalState(RunShellStateProviderV1 toolHandler, Composer $composer, int $changed) {
        Object object;
        void $this$cache$iv;
        void this_$iv;
        Composer $composer$iv;
        if (ComposerKt.isTraceInProgress()) {
            ComposerKt.traceEventStart((int)-1174251579, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.rememberTerminalState (RunShellCommandToolCallV1.kt:135)");
        }
        Object object2 = (CompositionLocal)ComposeTimelineControllerKt.getLocalComposeTimelineController();
        Composer composer = $composer;
        int $changed$iv = 6;
        boolean $i$f$getCurrent = false;
        ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)2023513938, (String)"CC(<get-current>):CompositionLocal.kt#9igjgp");
        Object object3 = $composer$iv.consume((CompositionLocal)this_$iv);
        ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
        ComposeTimelineController controller2 = (ComposeTimelineController)object3;
        $composer$iv = $composer;
        boolean invalid$iv = $composer.changed((Object)toolHandler);
        boolean $i$f$cache = false;
        Object it$iv = $this$cache$iv.rememberedValue();
        boolean bl = false;
        if (invalid$iv || it$iv == Composer.Companion.getEmpty()) {
            Disposable parent;
            TerminalState terminalState;
            boolean bl2 = false;
            TerminalState state2 = terminalState = RunShellCommandToolCallV1Kt.getOrCreateTerminalState(toolHandler);
            boolean bl3 = false;
            ComposeTimelineController composeTimelineController = controller2;
            Object object4 = parent = composeTimelineController != null ? composeTimelineController.getHistoryDisposable() : null;
            if (parent != null) {
                Disposer.register((Disposable)parent, (Disposable)state2);
            }
            TerminalState value$iv = terminalState;
            $this$cache$iv.updateRememberedValue((Object)value$iv);
            object = value$iv;
        } else {
            object = it$iv;
        }
        object2 = (TerminalState)object;
        if (ComposerKt.isTraceInProgress()) {
            ComposerKt.traceEventEnd();
        }
        return object2;
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final void ActiveRunShellCommandToolCallV1(LayoutTags.Timeline.Content.History.Message.ChunkWithIndex chunkTag, RunShellStateProviderV1.Active toolHandler, Modifier modifier, Composer $composer, int $changed, int n) {
        block38: {
            $composer = $composer.startRestartGroup(475006439);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changedInstance((Object)chunkTag) ? 4 : 2;
            }
            if (($changed & 0x30) == 0) {
                $dirty |= $composer.changedInstance((Object)toolHandler) ? 32 : 16;
            }
            if ((n & 4) != 0) {
                $dirty |= 0x180;
            } else if (($changed & 0x180) == 0) {
                $dirty |= $composer.changed((Object)modifier) ? 256 : 128;
            }
            if ($composer.shouldExecute(($dirty & 0x93) != 146, $dirty & 1)) {
                Object object;
                void invalid$iv;
                void $this$cache$iv7;
                Object object2;
                KeyedIcon $this$cache$iv2;
                Composer $composer$iv;
                Object object3;
                Object object4;
                Object object5;
                Object object6;
                Composer $this$cache$iv3;
                Object object7;
                Object object8;
                void $this$cache$iv4;
                Object object9;
                void $this$cache$iv5;
                if ((n & 4) != 0) {
                    modifier = (Modifier)Modifier.Companion;
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)475006439, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.ActiveRunShellCommandToolCallV1 (RunShellCommandToolCallV1.kt:162)");
                }
                State currentStatus$delegate = SnapshotStateKt.collectAsState(toolHandler.getStatus(), null, (Composer)$composer, (int)0, (int)1);
                State handlerState$delegate = SnapshotStateKt.collectAsState(toolHandler.getState(), null, (Composer)$composer, (int)0, (int)1);
                UserApprovalProvider.ApprovalStatus approval = RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$1((State<? extends ToolStateWithApproval>)handlerState$delegate).getApprovalStatus();
                Composer composer = $composer;
                boolean bl = false;
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv5.rememberedValue();
                boolean bl2 = false;
                if (it$iv == Composer.Companion.getEmpty()) {
                    boolean bl3 = false;
                    MutableState value$iv = SnapshotStateKt.mutableStateOf$default(null, null, (int)2, null);
                    $this$cache$iv5.updateRememberedValue((Object)value$iv);
                    object9 = value$iv;
                } else {
                    object9 = it$iv;
                }
                MutableState statusMessage$delegate = (MutableState)object9;
                Object[] objectArray = new Object[]{};
                Composer invalid$iv2 = $composer;
                $i$f$cache = false;
                boolean $i$f$cache2 = false;
                Object it$iv2 = $this$cache$iv4.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (it$iv2 == Composer.Companion.getEmpty()) {
                    object8 = objectArray;
                    boolean bl4 = false;
                    objectArray = object8;
                    Function0 value$iv = RunShellCommandToolCallV1Kt::ActiveRunShellCommandToolCallV1$lambda$5$0;
                    $this$cache$iv4.updateRememberedValue((Object)value$iv);
                    object7 = value$iv;
                } else {
                    object7 = it$iv2;
                }
                MutableState isBodyCollapsed$delegate = (MutableState)RememberSaveableKt.rememberSaveable((Object[])objectArray, (Function0)((Function0)object7), (Composer)$composer, (int)48);
                Object[] objectArray2 = new Object[]{};
                Composer invalid$iv3 = $composer;
                $i$f$cache2 = false;
                boolean $i$f$cache3 = false;
                Object it$iv3 = $this$cache$iv3.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (it$iv3 == Composer.Companion.getEmpty()) {
                    object8 = objectArray2;
                    boolean bl5 = false;
                    objectArray2 = object8;
                    Function0 value$iv = RunShellCommandToolCallV1Kt::ActiveRunShellCommandToolCallV1$lambda$8$0;
                    $this$cache$iv3.updateRememberedValue((Object)value$iv);
                    object6 = value$iv;
                } else {
                    object6 = it$iv3;
                }
                MutableState hasUserControlledCollapsedState$delegate = (MutableState)RememberSaveableKt.rememberSaveable((Object[])objectArray2, (Function0)((Function0)object6), (Composer)$composer, (int)48);
                Object object10 = RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$0((State<? extends Status>)currentStatus$delegate);
                UserApprovalProvider.ApprovalStatus approvalStatus = approval;
                $this$cache$iv3 = $composer;
                boolean invalid$iv4 = $composer.changedInstance((Object)approval) | $composer.changed((Object)currentStatus$delegate) | $composer.changed((Object)hasUserControlledCollapsedState$delegate) | $composer.changed((Object)isBodyCollapsed$delegate);
                $i$f$cache3 = false;
                it$iv3 = $this$cache$iv3.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (invalid$iv4 || it$iv3 == Composer.Companion.getEmpty()) {
                    object5 = approvalStatus;
                    object8 = object10;
                    boolean bl6 = false;
                    object4 = (Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(approval, (State<? extends Status>)currentStatus$delegate, (MutableState<Boolean>)hasUserControlledCollapsedState$delegate, (MutableState<Boolean>)isBodyCollapsed$delegate, null){
                        int label;
                        final /* synthetic */ UserApprovalProvider.ApprovalStatus $approval;
                        final /* synthetic */ State<Status> $currentStatus$delegate;
                        final /* synthetic */ MutableState<Boolean> $hasUserControlledCollapsedState$delegate;
                        final /* synthetic */ MutableState<Boolean> $isBodyCollapsed$delegate;
                        {
                            this.$approval = $approval;
                            this.$currentStatus$delegate = $currentStatus$delegate;
                            this.$hasUserControlledCollapsedState$delegate = $hasUserControlledCollapsedState$delegate;
                            this.$isBodyCollapsed$delegate = $isBodyCollapsed$delegate;
                            super(2, $completion);
                        }

                        /*
                         * Unable to fully structure code
                         */
                        public final Object invokeSuspend(Object var1_1) {
                            var3_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                            switch (this.label) {
                                case 0: {
                                    ResultKt.throwOnFailure((Object)var1_1);
                                    v0 = isApproved = this.$approval == null || Intrinsics.areEqual((Object)this.$approval, (Object)UserApprovalProvider.ApprovalStatus.ManuallyApproved.INSTANCE) != false || Intrinsics.areEqual((Object)this.$approval, (Object)UserApprovalProvider.ApprovalStatus.AutoApproved.INSTANCE) != false;
                                    if (!isApproved || RunShellCommandToolCallV1Kt.access$ActiveRunShellCommandToolCallV1$lambda$0(this.$currentStatus$delegate) == Status.Unknown) ** GOTO lbl18
                                    if (RunShellCommandToolCallV1Kt.access$ActiveRunShellCommandToolCallV1$lambda$0(this.$currentStatus$delegate) == Status.Waiting) {
                                        this.label = 1;
                                        v1 = DelayKt.delay((long)500L, (Continuation)((Continuation)this));
                                        if (v1 == var3_2) {
                                            return var3_2;
                                        }
                                    }
                                    ** GOTO lbl16
                                }
                                case 1: {
                                    ResultKt.throwOnFailure((Object)$result);
                                    v1 = $result;
lbl16:
                                    // 2 sources

                                    if (!RunShellCommandToolCallV1Kt.access$ActiveRunShellCommandToolCallV1$lambda$9(this.$hasUserControlledCollapsedState$delegate)) {
                                        RunShellCommandToolCallV1Kt.access$ActiveRunShellCommandToolCallV1$lambda$7(this.$isBodyCollapsed$delegate, false);
                                    }
lbl18:
                                    // 4 sources

                                    return Unit.INSTANCE;
                                }
                            }
                            throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                        }

                        public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                            return (Continuation)new /* invalid duplicate definition of identical inner class */;
                        }

                        public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                            return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                        }
                    };
                    object10 = object8;
                    approvalStatus = object5;
                    Function2 value$iv = object4;
                    $this$cache$iv3.updateRememberedValue((Object)value$iv);
                    object3 = value$iv;
                } else {
                    object3 = it$iv3;
                }
                EffectsKt.LaunchedEffect((Object)object10, (Object)approvalStatus, (Function2)((Function2)object3), (Composer)$composer, (int)0);
                if (!StringsKt.isBlank((CharSequence)toolHandler.getDescription())) {
                    void $composer2;
                    void $changed$iv$iv$iv;
                    void measurePolicy$iv$iv;
                    void $composer$iv$iv$iv;
                    void $changed$iv$iv;
                    void modifier$iv$iv;
                    void $composer$iv$iv;
                    void modifier$iv;
                    $composer.startReplaceGroup(-998975933);
                    int $this$dp$iv22 = 6;
                    boolean $i$f$getDp = false;
                    Modifier $this$dp$iv22 = PaddingKt.padding-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv22));
                    it$iv3 = $composer;
                    int $changed$iv = 6;
                    boolean $i$f$Row = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                    Arrangement.Horizontal horizontalArrangement$iv = Arrangement.INSTANCE.getStart();
                    Alignment.Vertical verticalAlignment$iv = Alignment.Companion.getTop();
                    MeasurePolicy measurePolicy$iv = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv, (Alignment.Vertical)verticalAlignment$iv, (Composer)$composer$iv, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
                    void var20_46 = modifier$iv;
                    MeasurePolicy measurePolicy = measurePolicy$iv;
                    Composer composer2 = $composer$iv;
                    int n2 = 0x70 & $changed$iv << 3;
                    boolean $i$f$Layout = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                    int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
                    CompositionLocalMap localMap$iv$iv = $composer$iv$iv.getCurrentCompositionLocalMap();
                    Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
                    Function0 function0 = ComposeUiNode.Companion.getConstructor();
                    void var29_63 = $composer$iv$iv;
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
                    boolean bl7 = false;
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)measurePolicy$iv$iv, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)localMap$iv$iv, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                    Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)compositeKeyHash$iv$iv, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                    Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)materialized$iv$iv, (Function2)ComposeUiNode.Companion.getSetModifier());
                    int n4 = 0xE & $changed$iv$iv$iv >> 6;
                    void $composer$iv2 = $composer$iv$iv$iv;
                    boolean bl8 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv2, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                    int n5 = 6 | 0x70 & $changed$iv >> 6;
                    void var38_72 = $composer$iv2;
                    RowScope $this$ActiveRunShellCommandToolCallV1_u24lambda_u2412 = (RowScope)RowScopeInstance.INSTANCE;
                    boolean bl9 = false;
                    TextKt.Text-bAzTDeA((String)toolHandler.getDescription(), null, (long)0L, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)0, (boolean)false, (int)0, null, (TextStyle)TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer2, (int)6).getMedium((Composer)$composer2, 0), (Composer)$composer2, (int)0, (int)0, (int)32766);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv2);
                    $composer$iv$iv$iv.endNode();
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
                    $composer.endReplaceGroup();
                } else {
                    $composer.startReplaceGroup(-998860613);
                    $composer.endReplaceGroup();
                }
                LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCallTag = new LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall(chunkTag);
                State ttyConnector$delegate = SnapshotStateKt.collectAsState(toolHandler.getTtyConnector(), null, (Composer)$composer, (int)0, (int)1);
                TerminalState terminalState = RunShellCommandToolCallV1Kt.rememberTerminalState(toolHandler, $composer, 0xE & $dirty >> 3);
                Object object11 = terminalState;
                Object object12 = RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$13((State<? extends TtyConnector>)ttyConnector$delegate);
                $composer$iv = $composer;
                boolean invalid$iv52 = $composer.changed((Object)ttyConnector$delegate) | $composer.changed((Object)terminalState);
                boolean $i$f$cache222 = false;
                Object it$iv222 = $this$cache$iv2.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (invalid$iv52 || it$iv222 == Composer.Companion.getEmpty()) {
                    object5 = object12;
                    object8 = object11;
                    boolean bl10 = false;
                    object4 = arg_0 -> RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$14$0(ttyConnector$delegate, terminalState, arg_0);
                    object11 = object8;
                    object12 = object5;
                    Function2 value$iv = object4;
                    $this$cache$iv2.updateRememberedValue(value$iv);
                    object2 = value$iv;
                } else {
                    object2 = it$iv222;
                }
                EffectsKt.DisposableEffect((Object)object11, (Object)object12, (Function1)((Function1)object2), (Composer)$composer, (int)0);
                $this$cache$iv2 = BasicToolIcon.SHELL.getIcon();
                invalid$iv52 = RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$6((MutableState<Boolean>)isBodyCollapsed$delegate);
                Object object13 = $this$cache$iv2;
                Object object14 = "";
                LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCall = toolCallTag;
                Modifier modifier2 = modifier;
                boolean bl11 = invalid$iv52;
                Composer $i$f$cache222 = $composer;
                boolean it$iv222 = $composer.changed((Object)hasUserControlledCollapsedState$delegate) | $composer.changed((Object)isBodyCollapsed$delegate);
                boolean $i$f$cache4 = false;
                Object it$iv4 = $this$cache$iv7.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (invalid$iv != false || it$iv4 == Composer.Companion.getEmpty()) {
                    boolean bl12 = bl11;
                    Modifier modifier3 = modifier2;
                    object4 = toolCall;
                    object5 = object14;
                    object8 = object13;
                    boolean bl13 = false;
                    Function1 function1 = arg_0 -> RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$15$0(hasUserControlledCollapsedState$delegate, isBodyCollapsed$delegate, arg_0);
                    object13 = object8;
                    object14 = object5;
                    toolCall = object4;
                    modifier2 = modifier3;
                    bl11 = bl12;
                    Function1 value$iv = function1;
                    $this$cache$iv7.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv4;
                }
                OutlinedToolCallKt.OutlinedToolCall((KeyedIcon)object13, (String)object14, toolCall, modifier2, bl11, (Function1<? super Boolean, Unit>)((Function1)object), (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-1300705390, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$16(toolHandler, arg_0, arg_1), (Composer)$composer, (int)54)), (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-721939245, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$17(toolHandler, terminalState, statusMessage$delegate, currentStatus$delegate, arg_0, arg_1), (Composer)$composer, (int)54)), (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-143173100, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$18(toolHandler, terminalState, ttyConnector$delegate, statusMessage$delegate, currentStatus$delegate, arg_0, arg_1), (Composer)$composer, (int)54)), $composer, 0x6D80030 | 0x1C00 & $dirty << 3, 0);
                if (approval == null || Intrinsics.areEqual((Object)approval, (Object)UserApprovalProvider.ApprovalStatus.ManuallyApproved.INSTANCE) || Intrinsics.areEqual((Object)approval, (Object)UserApprovalProvider.ApprovalStatus.AutoApproved.INSTANCE)) {
                    $composer.startReplaceGroup(-996108309);
                    $composer.endReplaceGroup();
                    if (ComposerKt.isTraceInProgress()) {
                        ComposerKt.traceEventEnd();
                    }
                    ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
                    if (scopeUpdateScope != null) {
                        scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$19(chunkTag, toolHandler, modifier, $changed, n, arg_0, arg_1));
                    }
                    return;
                }
                if (Intrinsics.areEqual((Object)approval, (Object)UserApprovalProvider.ApprovalStatus.Rejected.INSTANCE)) {
                    $composer.startReplaceGroup(-996056043);
                    KeyedIcon icon = new KeyedIcon((IconKey)AgentCoreIconsCompose.ToolCalls.INSTANCE.getGeneric(), null, 2, null);
                    ToolIconAndTitleUiKt.ToolIconAndTitle(icon, "User rejected running command", true, modifier, true, $composer, 0x61B0 | 0x1C00 & $dirty << 3, 0);
                    $composer.endReplaceGroup();
                } else {
                    $composer.startReplaceGroup(-995864339);
                    if (approval instanceof UserApprovalProvider.ApprovalStatus.AskForPermission) {
                        $composer.startReplaceGroup(-995811608);
                        List<PermissionRequest.ApprovalOptions> missingPermissions = ((UserApprovalProvider.ApprovalStatus.AskForPermission)approval).getMissingPermissions();
                        if (missingPermissions == null) {
                            $composer.startReplaceGroup(-995557377);
                            $composer.endReplaceGroup();
                            v18 = RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$onApproval(toolHandler);
                        } else {
                            Object object15;
                            void invalid$iv6;
                            void $this$cache$iv6;
                            $composer.startReplaceGroup(-995361085);
                            Object object16 = (UserApprovalProvider.ApprovalStatus.AskForPermission)approval;
                            Composer invalid$iv52 = $composer;
                            boolean $this$cache$iv7 = $composer.changedInstance((Object)toolHandler);
                            boolean $i$f$cache5 = false;
                            Object it$iv5 = $this$cache$iv6.rememberedValue();
                            $i$a$-let-ComposerKt$cache$1$iv = false;
                            if (invalid$iv6 != false || it$iv5 == Composer.Companion.getEmpty()) {
                                object8 = object16;
                                boolean bl14 = false;
                                object16 = object8;
                                Function1 value$iv = arg_0 -> RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$20$0(toolHandler, arg_0);
                                $this$cache$iv6.updateRememberedValue((Object)value$iv);
                                object15 = value$iv;
                            } else {
                                object15 = it$iv5;
                            }
                            PermissionApprovalPanelKt.PermissionApprovalPanel((UserApprovalProvider.ApprovalStatus.AskForPermission)object16, (Function1<? super PermissionDecision, Unit>)((Function1)object15), null, $composer, 0, 4);
                            $composer.endReplaceGroup();
                            v18 = Unit.INSTANCE;
                        }
                        $composer.endReplaceGroup();
                    } else {
                        $composer.startReplaceGroup(-995055301);
                        $composer.endReplaceGroup();
                    }
                    $composer.endReplaceGroup();
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block38;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$21(chunkTag, toolHandler, modifier, $changed, n, arg_0, arg_1));
        }
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final void RestoredRunShellCommandToolCallV1(LayoutTags.Timeline.Content.History.Message.ChunkWithIndex chunkTag, RunShellStateProviderV1.Restored toolHandler, Modifier modifier, Composer $composer, int $changed, int n) {
        block14: {
            $composer = $composer.startRestartGroup(-29783705);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changedInstance((Object)chunkTag) ? 4 : 2;
            }
            if (($changed & 0x30) == 0) {
                $dirty |= $composer.changedInstance((Object)toolHandler) ? 32 : 16;
            }
            if ((n & 4) != 0) {
                $dirty |= 0x180;
            } else if (($changed & 0x180) == 0) {
                $dirty |= $composer.changed((Object)modifier) ? 256 : 128;
            }
            if ($composer.shouldExecute(($dirty & 0x93) != 146, $dirty & 1)) {
                Object object;
                void invalid$iv;
                void $this$cache$iv;
                Object object2;
                Object object3;
                void $this$cache$iv2;
                if ((n & 4) != 0) {
                    modifier = (Modifier)Modifier.Companion;
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)-29783705, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.RestoredRunShellCommandToolCallV1 (RunShellCommandToolCallV1.kt:335)");
                }
                LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCallTag = new LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall(chunkTag);
                TerminalState terminalState = RunShellCommandToolCallV1Kt.rememberTerminalState(toolHandler, $composer, 0xE & $dirty >> 3);
                Object object4 = new Object[]{};
                Object object5 = $composer;
                boolean bl = false;
                boolean $i$f$cache22 = false;
                Object it$iv22 = $this$cache$iv2.rememberedValue();
                boolean bl2 = false;
                if (it$iv22 == Composer.Companion.getEmpty()) {
                    object3 = object4;
                    boolean bl3 = false;
                    object4 = object3;
                    Function0 value$iv = RunShellCommandToolCallV1Kt::RestoredRunShellCommandToolCallV1$lambda$0$0;
                    $this$cache$iv2.updateRememberedValue((Object)value$iv);
                    object2 = value$iv;
                } else {
                    object2 = it$iv22;
                }
                MutableState isBodyCollapsed$delegate = (MutableState)RememberSaveableKt.rememberSaveable((Object[])object4, (Function0)((Function0)object2), (Composer)$composer, (int)48);
                object5 = BasicToolIcon.SHELL.getIcon();
                bl = RunShellCommandToolCallV1Kt.RestoredRunShellCommandToolCallV1$lambda$1((MutableState<Boolean>)isBodyCollapsed$delegate);
                Object object6 = object5;
                String string = "";
                LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCall = toolCallTag;
                Modifier modifier2 = modifier;
                boolean bl4 = bl;
                Composer $i$f$cache22 = $composer;
                boolean it$iv22 = $composer.changed((Object)isBodyCollapsed$delegate);
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (invalid$iv != false || it$iv == Composer.Companion.getEmpty()) {
                    boolean bl5 = bl4;
                    Modifier modifier3 = modifier2;
                    LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCall2 = toolCall;
                    String string2 = string;
                    object3 = object6;
                    boolean bl6 = false;
                    Function1 function1 = arg_0 -> RunShellCommandToolCallV1Kt.RestoredRunShellCommandToolCallV1$lambda$3$0(isBodyCollapsed$delegate, arg_0);
                    object6 = object3;
                    string = string2;
                    toolCall = toolCall2;
                    modifier2 = modifier3;
                    bl4 = bl5;
                    Function1 value$iv = function1;
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv;
                }
                OutlinedToolCallKt.OutlinedToolCall((KeyedIcon)object6, string, toolCall, modifier2, bl4, (Function1<? super Boolean, Unit>)((Function1)object), (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)1514112402, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallV1Kt.RestoredRunShellCommandToolCallV1$lambda$4(toolHandler, arg_0, arg_1), (Composer)$composer, (int)54)), (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-181910957, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallV1Kt.RestoredRunShellCommandToolCallV1$lambda$5(toolHandler, terminalState, arg_0, arg_1), (Composer)$composer, (int)54)), (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-1877934316, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallV1Kt.RestoredRunShellCommandToolCallV1$lambda$6(toolHandler, terminalState, arg_0, arg_1), (Composer)$composer, (int)54)), $composer, 0x6D80030 | 0x1C00 & $dirty << 3, 0);
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block14;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallV1Kt.RestoredRunShellCommandToolCallV1$lambda$7(chunkTag, toolHandler, modifier, $changed, n, arg_0, arg_1));
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final void ShellCommandTitle(RunShellStateProviderV1 toolHandler, Composer $composer, int $changed) {
        block17: {
            $composer = $composer.startRestartGroup(-75378371);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changedInstance((Object)toolHandler) ? 4 : 2;
            }
            if ($composer.shouldExecute(($dirty & 3) != 2, $dirty & 1)) {
                AnnotatedString.Builder builder;
                Object object;
                String dir;
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)-75378371, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.ShellCommandTitle (RunShellCommandToolCallV1.kt:378)");
                }
                if (!StringsKt.isBlank((CharSequence)(dir = toolHandler.getEffectiveDirectory())) && !Intrinsics.areEqual((Object)dir, (Object)"(unknown)")) {
                    String home = System.getProperty("user.home");
                    if (Intrinsics.areEqual((Object)dir, (Object)home)) {
                        object = "~";
                    } else if (StringsKt.startsWith$default((String)dir, (String)(home + File.separator), (boolean)false, (int)2, null)) {
                        String string = dir.substring(home.length());
                        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"substring(...)");
                        object = "~" + string;
                    } else {
                        object = dir;
                    }
                } else {
                    object = null;
                }
                String displayDir = object;
                $composer.startReplaceGroup(575843078);
                boolean $i$f$buildAnnotatedString = false;
                AnnotatedString.Builder $this$ShellCommandTitle_u24lambda_u240 = builder = new AnnotatedString.Builder(0, 1, null);
                boolean bl = false;
                if (displayDir != null) {
                    void $this$withStyle$iv;
                    $composer.startReplaceGroup(-891193659);
                    AnnotatedString.Builder builder2 = $this$ShellCommandTitle_u24lambda_u240;
                    SpanStyle style$iv = new SpanStyle(JewelTheme.Companion.getGlobalColors($composer, 6).getText().getInfo-0d7_KjU(), 0L, null, null, null, null, null, 0L, null, null, null, 0L, null, null, null, null, 65534, null);
                    boolean $i$f$withStyle = false;
                    int index$iv = $this$withStyle$iv.pushStyle(style$iv);
                    try {
                        void $this$ShellCommandTitle_u24lambda_u240_u240 = $this$withStyle$iv;
                        boolean bl2 = false;
                        $this$ShellCommandTitle_u24lambda_u240_u240.append(displayDir + " $ ");
                        Unit unit = Unit.INSTANCE;
                    }
                    finally {
                        $this$withStyle$iv.pop(index$iv);
                    }
                    $composer.endReplaceGroup();
                } else {
                    $composer.startReplaceGroup(-891084105);
                    $composer.endReplaceGroup();
                }
                $this$ShellCommandTitle_u24lambda_u240.append(toolHandler.getCommand());
                AnnotatedString annotatedString = builder.toAnnotatedString();
                $composer.endReplaceGroup();
                AnnotatedString title = annotatedString;
                annotatedString = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer, (int)6).getMedium($composer, 0);
                long l2 = JewelTheme.Companion.getGlobalColors($composer, 6).getText().getNormal-0d7_KjU();
                TextKt.Text-F-Jr8PA((AnnotatedString)title, null, (long)l2, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)0, (boolean)false, (int)0, null, null, (TextStyle)annotatedString, (Composer)$composer, (int)0, (int)0, (int)65530);
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block17;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallV1Kt.ShellCommandTitle$lambda$1(toolHandler, $changed, arg_0, arg_1));
        }
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    private static final LinkStyle rememberShellToolLinkStyle(Composer $composer, int $changed) {
        Object object;
        void $this$cache$iv;
        if (ComposerKt.isTraceInProgress()) {
            ComposerKt.traceEventStart((int)-167812005, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.rememberShellToolLinkStyle (RunShellCommandToolCallV1.kt:403)");
        }
        LinkStyle baseStyle = JewelThemeKt.getLinkStyle((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer, (int)6);
        long contentColor = StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getForegroundColor($composer, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable);
        Composer composer = $composer;
        boolean invalid$iv = $composer.changed((Object)baseStyle) | $composer.changed(contentColor);
        boolean $i$f$cache = false;
        Object it$iv = $this$cache$iv.rememberedValue();
        boolean bl = false;
        if (invalid$iv || it$iv == Composer.Companion.getEmpty()) {
            boolean bl2 = false;
            LinkStyle value$iv = new LinkStyle(new LinkColors(contentColor, contentColor, contentColor, baseStyle.getColors().getContentPressed-0d7_KjU(), baseStyle.getColors().getContentHovered-0d7_KjU(), contentColor, null), baseStyle.getMetrics(), baseStyle.getIcons(), baseStyle.getUnderlineBehavior());
            $this$cache$iv.updateRememberedValue((Object)value$iv);
            object = value$iv;
        } else {
            object = it$iv;
        }
        LinkStyle linkStyle = (LinkStyle)object;
        if (ComposerKt.isTraceInProgress()) {
            ComposerKt.traceEventEnd();
        }
        return linkStyle;
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final void ShellCommandBottomBar(RunShellStateProviderV1 toolHandler, Instant startTime, String approvalRationale, Composer $composer, int $changed) {
        block67: {
            $composer = $composer.startRestartGroup(-152300349);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changedInstance((Object)toolHandler) ? 4 : 2;
            }
            if (($changed & 0x30) == 0) {
                $dirty |= $composer.changedInstance((Object)startTime) ? 32 : 16;
            }
            if (($changed & 0x180) == 0) {
                $dirty |= $composer.changed((Object)approvalRationale) ? 256 : 128;
            }
            if ($composer.shouldExecute(($dirty & 0x93) != 146, $dirty & 1)) {
                void $changed$iv$iv$iv;
                void measurePolicy$iv$iv;
                void $composer$iv$iv$iv;
                void $changed$iv$iv;
                void modifier$iv$iv;
                void $composer$iv$iv;
                void verticalAlignment$iv;
                void $composer$iv;
                void $composer2;
                void $changed$iv$iv$iv2;
                void measurePolicy$iv$iv2;
                void $composer$iv$iv$iv2;
                void $changed$iv$iv2;
                void modifier$iv$iv22;
                void $composer$iv$iv2;
                void modifier$iv;
                void $changed$iv22;
                void verticalAlignment$iv2;
                void horizontalArrangement$iv;
                void $composer$iv2;
                void $composer3;
                void $changed$iv$iv$iv3;
                void measurePolicy$iv$iv3;
                void $composer$iv$iv$iv3;
                void $changed$iv$iv3;
                void modifier$iv$iv3;
                void $composer$iv$iv3;
                void modifier$iv2;
                void $changed$iv;
                void verticalAlignment$iv3;
                void horizontalArrangement$iv2;
                void $composer$iv3;
                Object object;
                Composer $this$cache$iv;
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)-152300349, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.ShellCommandBottomBar (RunShellCommandToolCallV1.kt:426)");
                }
                State status$delegate = SnapshotStateKt.collectAsState(toolHandler.getStatus(), null, (Composer)$composer, (int)0, (int)1);
                State handlerState$delegate = SnapshotStateKt.collectAsState(toolHandler.getState(), null, (Composer)$composer, (int)0, (int)1);
                UserApprovalProvider.ApprovalStatus approval = RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$1((State<? extends ToolStateWithApproval>)handlerState$delegate).getApprovalStatus();
                State exitCode$delegate = SnapshotStateKt.collectAsState(toolHandler.getExitCode(), null, (Composer)$composer, (int)0, (int)1);
                State exitCodeInfo$delegate = SnapshotStateKt.collectAsState(toolHandler.getExitCodeInfo(), null, (Composer)$composer, (int)0, (int)1);
                Composer composer = $composer;
                boolean bl = false;
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv.rememberedValue();
                int n = 0;
                if (it$iv == Composer.Companion.getEmpty()) {
                    boolean bl2 = false;
                    MutableState value$iv = SnapshotStateKt.mutableStateOf$default((Object)Duration.ZERO, null, (int)2, null);
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv;
                }
                MutableState elapsedTime$delegate = (MutableState)object;
                if (startTime != null && RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$0((State<? extends Status>)status$delegate) == Status.Waiting) {
                    Object object2;
                    $composer.startReplaceGroup(-1693724825);
                    Unit unit = Unit.INSTANCE;
                    $this$cache$iv = $composer;
                    boolean invalid$iv = $composer.changedInstance((Object)startTime);
                    $i$f$cache = false;
                    it$iv = $this$cache$iv.rememberedValue();
                    n = 0;
                    if (invalid$iv || it$iv == Composer.Companion.getEmpty()) {
                        Unit unit2 = unit;
                        boolean bl3 = false;
                        unit = unit2;
                        Function2 value$iv = (Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(startTime, (MutableState<Duration>)elapsedTime$delegate, null){
                            int label;
                            final /* synthetic */ Instant $startTime;
                            final /* synthetic */ MutableState<Duration> $elapsedTime$delegate;
                            {
                                this.$startTime = $startTime;
                                this.$elapsedTime$delegate = $elapsedTime$delegate;
                                super(2, $completion);
                            }

                            /*
                             * Unable to fully structure code
                             */
                            public final Object invokeSuspend(Object var1_1) {
                                var2_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                                switch (this.label) {
                                    case 0: {
                                        ResultKt.throwOnFailure((Object)var1_1);
lbl6:
                                        // 2 sources

                                        while (true) {
                                            RunShellCommandToolCallV1Kt.access$ShellCommandBottomBar$lambda$6(this.$elapsedTime$delegate, Duration.between(this.$startTime, Instant.now()));
                                            this.label = 1;
                                            v0 = DelayKt.delay((long)1000L, (Continuation)((Continuation)this));
                                            if (v0 != var2_2) continue;
                                            return var2_2;
                                        }
                                    }
                                    case 1: {
                                        ResultKt.throwOnFailure((Object)$result);
                                        v0 = $result;
                                        ** continue;
                                    }
                                }
                                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                            }

                            public final Continuation<Unit> create(Object value, Continuation<?> $completion) {
                                return (Continuation)new /* invalid duplicate definition of identical inner class */;
                            }

                            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                            }
                        };
                        $this$cache$iv.updateRememberedValue((Object)value$iv);
                        object2 = value$iv;
                    } else {
                        object2 = it$iv;
                    }
                    EffectsKt.LaunchedEffect((Object)unit, (Function2)((Function2)object2), (Composer)$composer, (int)6);
                    $composer.endReplaceGroup();
                } else {
                    $composer.startReplaceGroup(-1693578753);
                    $composer.endReplaceGroup();
                }
                int $this$dp$iv = 8;
                boolean $i$f$getDp = false;
                float f = Dp.constructor-impl((float)$this$dp$iv);
                $this$dp$iv = 4;
                $i$f$getDp = false;
                Modifier $this$dp$iv2 = PaddingKt.padding-VpY3zN4((Modifier)SizeKt.fillMaxWidth$default((Modifier)((Modifier)Modifier.Companion), (float)0.0f, (int)1, null), (float)f, (float)Dp.constructor-impl((float)$this$dp$iv));
                Arrangement.Horizontal $i$f$getDp2 = (Arrangement.Horizontal)Arrangement.INSTANCE.getSpaceBetween();
                Alignment.Vertical $i$f$cache2 = Alignment.Companion.getCenterVertically();
                it$iv = $composer;
                n = 438;
                boolean $i$f$Row = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv3, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                MeasurePolicy measurePolicy$iv = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv2, (Alignment.Vertical)verticalAlignment$iv3, (Composer)$composer$iv3, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
                void var19_27 = modifier$iv2;
                MeasurePolicy measurePolicy = measurePolicy$iv;
                void var21_29 = $composer$iv3;
                int n2 = 0x70 & $changed$iv << 3;
                boolean $i$f$Layout = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv3, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv3, (int)0));
                CompositionLocalMap localMap$iv$iv = $composer$iv$iv3.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv3, (Modifier)modifier$iv$iv3);
                Function0 function0 = ComposeUiNode.Companion.getConstructor();
                void var28_36 = $composer$iv$iv3;
                int n3 = 6 | 0x380 & $changed$iv$iv3 << 6;
                boolean $i$f$ReusableComposeNode = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv3, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                if (!($composer$iv$iv$iv3.getApplier() instanceof Applier)) {
                    ComposablesKt.invalidApplier();
                }
                $composer$iv$iv$iv3.startReusableNode();
                if ($composer$iv$iv$iv3.getInserting()) {
                    void factory$iv$iv$iv;
                    $composer$iv$iv$iv3.createNode((Function0)factory$iv$iv$iv);
                } else {
                    $composer$iv$iv$iv3.useNode();
                }
                Composer $this$Layout_u24lambda_u240$iv$iv = Updater.constructor-impl((Composer)$composer$iv$iv$iv3);
                boolean bl4 = false;
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)measurePolicy$iv$iv3, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)localMap$iv$iv, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)compositeKeyHash$iv$iv, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)materialized$iv$iv, (Function2)ComposeUiNode.Companion.getSetModifier());
                int n4 = 0xE & $changed$iv$iv$iv3 >> 6;
                void $composer$iv4 = $composer$iv$iv$iv3;
                boolean bl5 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv4, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                int n5 = 6 | 0x70 & $changed$iv >> 6;
                void var37_45 = $composer$iv4;
                RowScope $this$ShellCommandBottomBar_u24lambda_u248 = (RowScope)RowScopeInstance.INSTANCE;
                boolean bl6 = false;
                Modifier modifier = RowScope.weight$default((RowScope)$this$ShellCommandBottomBar_u24lambda_u248, (Modifier)((Modifier)Modifier.Companion), (float)1.0f, (boolean)false, (int)2, null);
                Alignment.Vertical vertical = Alignment.Companion.getCenterVertically();
                int $this$dp$iv32 = 4;
                boolean $i$f$getDp32 = false;
                Arrangement.HorizontalOrVertical horizontalOrVertical = Arrangement.INSTANCE.spacedBy-0680j_4(Dp.constructor-impl((float)$this$dp$iv32));
                Modifier $this$dp$iv32 = modifier;
                Arrangement.Horizontal $i$f$getDp32 = (Arrangement.Horizontal)horizontalOrVertical;
                Alignment.Vertical vertical2 = vertical;
                void var46_58 = $composer3;
                int n6 = 432;
                boolean $i$f$Row22 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv2, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                MeasurePolicy measurePolicy$iv2 = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv, (Alignment.Vertical)verticalAlignment$iv2, (Composer)$composer$iv2, (int)(0xE & $changed$iv22 >> 3 | 0x70 & $changed$iv22 >> 3));
                void var50_64 = modifier$iv;
                MeasurePolicy measurePolicy2 = measurePolicy$iv2;
                void var52_68 = $composer$iv2;
                int n7 = 0x70 & $changed$iv22 << 3;
                boolean $i$f$Layout2 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv2, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv22 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv2, (int)0));
                CompositionLocalMap localMap$iv$iv2 = $composer$iv$iv2.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv22 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv2, (Modifier)modifier$iv$iv22);
                Function0 function02 = ComposeUiNode.Companion.getConstructor();
                void var59_81 = $composer$iv$iv2;
                int n8 = 6 | 0x380 & $changed$iv$iv2 << 6;
                int $i$f$ReusableComposeNode2 = 0;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv2, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                if (!($composer$iv$iv$iv2.getApplier() instanceof Applier)) {
                    ComposablesKt.invalidApplier();
                }
                $composer$iv$iv$iv2.startReusableNode();
                if ($composer$iv$iv$iv2.getInserting()) {
                    void factory$iv$iv$iv;
                    $composer$iv$iv$iv2.createNode((Function0)factory$iv$iv$iv);
                } else {
                    $composer$iv$iv$iv2.useNode();
                }
                Composer $this$Layout_u24lambda_u240$iv$iv2 = Updater.constructor-impl((Composer)$composer$iv$iv$iv2);
                $i$a$-ReusableComposeNode-LayoutKt$Layout$1$iv$iv = false;
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)measurePolicy$iv$iv2, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)localMap$iv$iv2, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)compositeKeyHash$iv$iv22, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)materialized$iv$iv22, (Function2)ComposeUiNode.Companion.getSetModifier());
                int n9 = 0xE & $changed$iv$iv$iv2 >> 6;
                void $composer$iv5 = $composer$iv$iv$iv2;
                $i$a$-Layout-RowKt$Row$1$iv = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv5, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                int n10 = 6 | 0x70 & $changed$iv22 >> 6;
                void var68_91 = $composer$iv5;
                RowScope $this$ShellCommandBottomBar_u24lambda_u248_u240 = (RowScope)RowScopeInstance.INSTANCE;
                boolean bl72 = false;
                String statusText = switch (WhenMappings.$EnumSwitchMapping$0[RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$0((State<? extends Status>)status$delegate).ordinal()]) {
                    case 1 -> "Terminal command running" + (toolHandler.getRanInSandbox() ? " in sandbox" : "") + "...";
                    case 2 -> {
                        if (Intrinsics.areEqual((Object)RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$2((State<String>)exitCode$delegate), (Object)"0")) {
                            yield "Command finished successfully.";
                        }
                        if (toolHandler.getRanInSandbox()) {
                            yield "Ran command in sandbox (may be related to failure).";
                        }
                        ExitCodeInfo v5 = RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$3((State<ExitCodeInfo>)exitCodeInfo$delegate);
                        boolean v6 = v5 != null ? !v5.isError() : false;
                        if (v6) {
                            yield "Command finished with non-standard result.";
                        }
                        yield "Ran terminal command.";
                    }
                    case 3 -> {
                        if (toolHandler.getRanInSandbox()) {
                            yield "Command failed (may be due to sandbox).";
                        }
                        yield "Command failed.";
                    }
                    case 4 -> "Command interrupted.";
                    case 5 -> {
                        if (approval instanceof UserApprovalProvider.ApprovalStatus.AskForPermission) {
                            yield "Waiting for permission...";
                        }
                        yield "Unknown status.";
                    }
                    default -> throw new NoWhenBranchMatchedException();
                };
                TextStyle textStyle = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer2, (int)6).getSmall((Composer)$composer2, 0);
                long l2 = JewelTheme.Companion.getGlobalColors((Composer)$composer2, 6).getText().getInfo-0d7_KjU();
                int n11 = TextOverflow.Companion.getEllipsis-gIe3tQ8();
                Modifier modifier2 = $this$ShellCommandBottomBar_u24lambda_u248_u240.weight((Modifier)Modifier.Companion, 1.0f, false);
                TextKt.Text-bAzTDeA((String)statusText, (Modifier)modifier2, (long)l2, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)n11, (boolean)false, (int)1, null, (TextStyle)textStyle, (Composer)$composer2, (int)0, (int)3120, (int)22520);
                if (approvalRationale != null) {
                    Object object3;
                    boolean bl8;
                    String string;
                    void $this$cache$iv2;
                    void $composer4;
                    void $changed$iv$iv$iv4;
                    void measurePolicy$iv$iv4;
                    void $composer$iv$iv$iv4;
                    void $changed$iv$iv4;
                    void modifier$iv$iv4;
                    void $composer$iv$iv4;
                    void $changed$iv3;
                    void $composer$iv6;
                    Object object4;
                    MutableState value$iv;
                    String $this$cache$iv3;
                    void $composer5;
                    void $changed$iv$iv$iv5;
                    void measurePolicy$iv$iv5;
                    void $composer$iv$iv$iv5;
                    void $changed$iv$iv5;
                    void modifier$iv$iv5;
                    void $composer$iv$iv5;
                    void modifier$iv3;
                    void verticalAlignment$iv4;
                    void $composer$iv7;
                    $composer2.startReplaceGroup(-2023062762);
                    textStyle = $this$ShellCommandBottomBar_u24lambda_u248_u240.weight((Modifier)Modifier.Companion, 1.0f, false);
                    Alignment.Vertical vertical3 = Alignment.Companion.getCenterVertically();
                    void var75_104 = $composer2;
                    int $changed$iv4 = 384;
                    boolean $i$f$Row3 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv7, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                    Arrangement.Horizontal horizontalArrangement$iv3 = Arrangement.INSTANCE.getStart();
                    MeasurePolicy measurePolicy$iv3 = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv3, (Alignment.Vertical)verticalAlignment$iv4, (Composer)$composer$iv7, (int)(0xE & $changed$iv4 >> 3 | 0x70 & $changed$iv4 >> 3));
                    void var81_115 = modifier$iv3;
                    MeasurePolicy measurePolicy3 = measurePolicy$iv3;
                    void var83_117 = $composer$iv7;
                    int n12 = 0x70 & $changed$iv4 << 3;
                    boolean $i$f$Layout3 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv5, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                    int compositeKeyHash$iv$iv3 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv5, (int)0));
                    CompositionLocalMap localMap$iv$iv3 = $composer$iv$iv5.getCurrentCompositionLocalMap();
                    Modifier materialized$iv$iv3 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv5, (Modifier)modifier$iv$iv5);
                    Function0 function03 = ComposeUiNode.Companion.getConstructor();
                    void var90_124 = $composer$iv$iv5;
                    int n13 = 6 | 0x380 & $changed$iv$iv5 << 6;
                    boolean $i$f$ReusableComposeNode3 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv5, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                    if (!($composer$iv$iv$iv5.getApplier() instanceof Applier)) {
                        ComposablesKt.invalidApplier();
                    }
                    $composer$iv$iv$iv5.startReusableNode();
                    if ($composer$iv$iv$iv5.getInserting()) {
                        void factory$iv$iv$iv;
                        $composer$iv$iv$iv5.createNode((Function0)factory$iv$iv$iv);
                    } else {
                        $composer$iv$iv$iv5.useNode();
                    }
                    Composer $this$Layout_u24lambda_u240$iv$iv3 = Updater.constructor-impl((Composer)$composer$iv$iv$iv5);
                    $i$a$-ReusableComposeNode-LayoutKt$Layout$1$iv$iv = false;
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv3, (Object)measurePolicy$iv$iv5, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv3, (Object)localMap$iv$iv3, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                    Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv3, (Object)compositeKeyHash$iv$iv3, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                    Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv3, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv3, (Object)materialized$iv$iv3, (Function2)ComposeUiNode.Companion.getSetModifier());
                    int n14 = 0xE & $changed$iv$iv$iv5 >> 6;
                    void $composer$iv8 = $composer$iv$iv$iv5;
                    $i$a$-Layout-RowKt$Row$1$iv = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv8, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                    int n15 = 6 | 0x70 & $changed$iv4 >> 6;
                    void var99_133 = $composer$iv8;
                    RowScope $this$ShellCommandBottomBar_u24lambda_u248_u240_u240 = (RowScope)RowScopeInstance.INSTANCE;
                    boolean bl9 = false;
                    TextStyle textStyle2 = $composer5;
                    boolean bl10 = false;
                    boolean $i$f$cache3 = false;
                    Object it$iv2 = $this$cache$iv3.rememberedValue();
                    $i$a$-let-ComposerKt$cache$1$iv = 0;
                    if (it$iv2 == Composer.Companion.getEmpty()) {
                        boolean bl11 = false;
                        value$iv = SnapshotStateKt.mutableStateOf$default((Object)false, null, (int)2, null);
                        $this$cache$iv3.updateRememberedValue((Object)value$iv);
                        object4 = value$iv;
                    } else {
                        object4 = it$iv2;
                    }
                    MutableState expanded$delegate = (MutableState)object4;
                    $this$cache$iv3 = ExecutePermission.Companion.isAlreadyApprovedCommandMessage(approvalRationale) ? "Previously approved (" : "Auto approved (";
                    TextStyle invalid$iv = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer5, (int)6).getSmall((Composer)$composer5, 0);
                    long l3 = StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getForegroundColor((Composer)$composer5, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable);
                    $i$a$-let-ComposerKt$cache$1$iv = TextOverflow.Companion.getEllipsis-gIe3tQ8();
                    value$iv = $this$ShellCommandBottomBar_u24lambda_u248_u240_u240.weight((Modifier)Modifier.Companion, 1.0f, false);
                    TextKt.Text-bAzTDeA((String)$this$cache$iv3, (Modifier)value$iv, (long)l3, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)$i$a$-let-ComposerKt$cache$1$iv, (boolean)false, (int)1, null, (TextStyle)invalid$iv, (Composer)$composer5, (int)0, (int)3120, (int)22520);
                    it$iv2 = $composer5;
                    $i$a$-let-ComposerKt$cache$1$iv = 0;
                    boolean $i$f$Box = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv6, (int)1042775818, (String)"CC(Box)N(modifier,contentAlignment,propagateMinConstraints,content)71@3424L131:Box.kt#2w3rfo");
                    Modifier modifier$iv4 = (Modifier)Modifier.Companion;
                    Alignment contentAlignment$iv = Alignment.Companion.getTopStart();
                    boolean propagateMinConstraints$iv = false;
                    MeasurePolicy measurePolicy$iv4 = BoxKt.maybeCachedBoxMeasurePolicy((Alignment)contentAlignment$iv, (boolean)propagateMinConstraints$iv);
                    Modifier modifier3 = modifier$iv4;
                    MeasurePolicy measurePolicy4 = measurePolicy$iv4;
                    void var114_150 = $composer$iv6;
                    int n16 = 0x70 & $changed$iv3 << 3;
                    boolean $i$f$Layout4 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv4, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                    int compositeKeyHash$iv$iv4 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv4, (int)0));
                    CompositionLocalMap localMap$iv$iv4 = $composer$iv$iv4.getCurrentCompositionLocalMap();
                    Modifier materialized$iv$iv4 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv4, (Modifier)modifier$iv$iv4);
                    Function0 function04 = ComposeUiNode.Companion.getConstructor();
                    void var121_157 = $composer$iv$iv4;
                    int n17 = 6 | 0x380 & $changed$iv$iv4 << 6;
                    boolean $i$f$ReusableComposeNode4 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv4, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                    if (!($composer$iv$iv$iv4.getApplier() instanceof Applier)) {
                        ComposablesKt.invalidApplier();
                    }
                    $composer$iv$iv$iv4.startReusableNode();
                    if ($composer$iv$iv$iv4.getInserting()) {
                        void factory$iv$iv$iv;
                        $composer$iv$iv$iv4.createNode((Function0)factory$iv$iv$iv);
                    } else {
                        $composer$iv$iv$iv4.useNode();
                    }
                    Composer $this$Layout_u24lambda_u240$iv$iv4 = Updater.constructor-impl((Composer)$composer$iv$iv$iv4);
                    $i$a$-ReusableComposeNode-LayoutKt$Layout$1$iv$iv = false;
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv4, (Object)measurePolicy$iv$iv4, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv4, (Object)localMap$iv$iv4, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                    Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv4, (Object)compositeKeyHash$iv$iv4, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                    Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv4, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv4, (Object)materialized$iv$iv4, (Function2)ComposeUiNode.Companion.getSetModifier());
                    int n18 = 0xE & $changed$iv$iv$iv4 >> 6;
                    void $composer$iv9 = $composer$iv$iv$iv4;
                    boolean bl12 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv9, (int)1833054614, (String)"C72@3469L9:Box.kt#2w3rfo");
                    int n19 = 6 | 0x70 & $changed$iv3 >> 6;
                    void var130_166 = $composer$iv9;
                    BoxScope $this$ShellCommandBottomBar_u24lambda_u248_u240_u240_u243 = (BoxScope)BoxScopeInstance.INSTANCE;
                    boolean bl13 = false;
                    LinkStyle linkStyle = RunShellCommandToolCallV1Kt.rememberShellToolLinkStyle((Composer)$composer4, 0);
                    String string2 = "see details";
                    void var134_170 = $composer4;
                    boolean bl14 = false;
                    boolean $i$f$cache4 = false;
                    Object it$iv3 = $this$cache$iv2.rememberedValue();
                    boolean bl15 = false;
                    if (it$iv3 == Composer.Companion.getEmpty()) {
                        string = string2;
                        bl8 = false;
                        string2 = string;
                        Function0 value$iv2 = () -> RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$8$0$0$3$0$0(expanded$delegate);
                        $this$cache$iv2.updateRememberedValue((Object)value$iv2);
                        object3 = value$iv2;
                    } else {
                        object3 = it$iv3;
                    }
                    LinkKt.Link-kye4rC8((String)string2, (Function0)((Function0)object3), null, (boolean)false, (TextStyle)TextStyle.copy-p1EtxEg$default((TextStyle)TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer4, (int)6).getSmall((Composer)$composer4, 0), (long)0L, (long)0L, null, null, null, null, null, (long)0L, null, null, null, (long)0L, (TextDecoration)TextDecoration.Companion.getUnderline(), null, null, (int)0, (int)0, (long)0L, null, null, null, (int)0, (int)0, null, (int)0xFFEFFF, null), (int)0, null, (LinkStyle)linkStyle, (Composer)$composer4, (int)54, (int)108);
                    if (RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$8$0$0$1((MutableState<Boolean>)expanded$delegate)) {
                        Object object5;
                        void $this$cache$iv4;
                        boolean val1$iv$iv;
                        void x$iv;
                        $composer4.startReplaceGroup(-1868215699);
                        $i$f$cache4 = false;
                        int y$iv = -10;
                        boolean $i$f$IntOffset22 = false;
                        bl8 = x$iv;
                        int val2$iv$iv = y$iv;
                        boolean $i$f$packInts = false;
                        long l4 = IntOffset.constructor-impl((long)((long)val1$iv$iv << 32 | (long)val2$iv$iv & 0xFFFFFFFFL));
                        Alignment alignment = Alignment.Companion.getTopCenter();
                        PopupProperties popupProperties = new PopupProperties(true, false, false, false, 14, null);
                        Object object6 = alignment;
                        long l5 = l4;
                        void $i$f$IntOffset22 = $composer4;
                        val1$iv$iv = false;
                        boolean $i$f$cache5 = false;
                        Object it$iv4 = $this$cache$iv4.rememberedValue();
                        $i$a$-let-ComposerKt$cache$1$iv = false;
                        if (it$iv4 == Composer.Companion.getEmpty()) {
                            long l6 = l5;
                            string = object6;
                            boolean bl16 = false;
                            Function0 function05 = () -> RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$8$0$0$3$1$0(expanded$delegate);
                            object6 = string;
                            l5 = l6;
                            Function0 value$iv3 = function05;
                            $this$cache$iv4.updateRememberedValue((Object)value$iv3);
                            object5 = value$iv3;
                        } else {
                            object5 = it$iv4;
                        }
                        Popup_skikoKt.Popup-K5zGePQ((Alignment)object6, (long)l5, (Function0)((Function0)object5), (PopupProperties)popupProperties, (Function2)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-1349832152, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$8$0$0$3$2(approvalRationale, arg_0, arg_1), (Composer)$composer4, (int)54)), (Composer)$composer4, (int)28086, (int)0);
                        $composer4.endReplaceGroup();
                    } else {
                        $composer4.startReplaceGroup(-1867827982);
                        $composer4.endReplaceGroup();
                    }
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv9);
                    $composer$iv$iv$iv4.endNode();
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv4);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv4);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv6);
                    textStyle2 = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer5, (int)6).getSmall((Composer)$composer5, 0);
                    long l7 = StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getForegroundColor((Composer)$composer5, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable);
                    TextKt.Text-bAzTDeA((String)").", null, (long)l7, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)0, (boolean)false, (int)1, null, (TextStyle)textStyle2, (Composer)$composer5, (int)6, (int)3072, (int)24570);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv8);
                    $composer$iv$iv$iv5.endNode();
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv5);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv5);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv7);
                    $composer2.endReplaceGroup();
                } else {
                    $composer2.startReplaceGroup(-2021524201);
                    $composer2.endReplaceGroup();
                }
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv5);
                $composer$iv$iv$iv2.endNode();
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv2);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv2);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv2);
                horizontalOrVertical = Alignment.Companion.getCenterVertically();
                modifier$iv = $composer3;
                int $changed$iv5 = 384;
                boolean $i$f$Row4 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                Modifier modifier$iv5 = (Modifier)Modifier.Companion;
                Arrangement.Horizontal horizontalArrangement$iv4 = Arrangement.INSTANCE.getStart();
                MeasurePolicy measurePolicy$iv5 = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv4, (Alignment.Vertical)verticalAlignment$iv, (Composer)$composer$iv, (int)(0xE & $changed$iv5 >> 3 | 0x70 & $changed$iv5 >> 3));
                Modifier $changed$iv22 = modifier$iv5;
                MeasurePolicy $i$f$Row22 = measurePolicy$iv5;
                measurePolicy$iv2 = $composer$iv;
                int modifier$iv$iv22 = 0x70 & $changed$iv5 << 3;
                boolean $i$f$Layout5 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv5 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
                CompositionLocalMap localMap$iv$iv5 = $composer$iv$iv.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv5 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
                Function0 compositeKeyHash$iv$iv22 = ComposeUiNode.Companion.getConstructor();
                localMap$iv$iv2 = $composer$iv$iv;
                int materialized$iv$iv22 = 6 | 0x380 & $changed$iv$iv << 6;
                boolean $i$f$ReusableComposeNode5 = false;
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
                Composer $this$Layout_u24lambda_u240$iv$iv5 = Updater.constructor-impl((Composer)$composer$iv$iv$iv);
                $i$a$-ReusableComposeNode-LayoutKt$Layout$1$iv$iv = false;
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv5, (Object)measurePolicy$iv$iv, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv5, (Object)localMap$iv$iv5, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv5, (Object)compositeKeyHash$iv$iv5, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv5, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv5, (Object)materialized$iv$iv5, (Function2)ComposeUiNode.Companion.getSetModifier());
                $i$f$ReusableComposeNode2 = 0xE & $changed$iv$iv$iv >> 6;
                void $composer$iv10 = $composer$iv$iv$iv;
                $i$a$-Layout-RowKt$Row$1$iv = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv10, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                int $changed$iv6 = 6 | 0x70 & $changed$iv5 >> 6;
                $composer$iv5 = $composer$iv10;
                RowScope $this$ShellCommandBottomBar_u24lambda_u248_u241 = (RowScope)RowScopeInstance.INSTANCE;
                boolean bl17 = false;
                if (RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$0((State<? extends Status>)status$delegate) == Status.Waiting && startTime != null) {
                    $composer.startReplaceGroup(-891659933);
                    long seconds = RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$5((MutableState<Duration>)elapsedTime$delegate).getSeconds();
                    String bl72 = "Running for " + seconds + " seconds";
                    statusText = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer, (int)6).getSmall((Composer)$composer, 0);
                    long l8 = JewelTheme.Companion.getGlobalColors((Composer)$composer, 6).getText().getInfo-0d7_KjU();
                    int n20 = TextOverflow.Companion.getEllipsis-gIe3tQ8();
                    TextKt.Text-bAzTDeA((String)bl72, null, (long)l8, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)n20, (boolean)false, (int)1, null, (TextStyle)statusText, (Composer)$composer, (int)0, (int)3120, (int)22522);
                    $composer.endReplaceGroup();
                } else {
                    IntelliJIconKey icon;
                    $composer.startReplaceGroup(-891340695);
                    String exitCodeValue = RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$2((State<String>)exitCode$delegate);
                    if (exitCodeValue != null) {
                        $composer.startReplaceGroup(-891265830);
                        Object object7 = RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$3((State<ExitCodeInfo>)exitCodeInfo$delegate);
                        if (object7 == null || (object7 = ((ExitCodeInfo)object7).getSummary()) == null) {
                            object7 = StringsKt.toIntOrNull((String)exitCodeValue) != null ? "Exit code " + exitCodeValue : exitCodeValue;
                        }
                        Object label = object7;
                        TextStyle bl72 = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer, (int)6).getSmall((Composer)$composer, 0);
                        long l9 = JewelTheme.Companion.getGlobalColors((Composer)$composer, 6).getText().getInfo-0d7_KjU();
                        int n21 = TextOverflow.Companion.getEllipsis-gIe3tQ8();
                        TextKt.Text-bAzTDeA((String)label, null, (long)l9, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)n21, (boolean)false, (int)1, null, (TextStyle)bl72, (Composer)$composer, (int)0, (int)3120, (int)22522);
                        $composer.endReplaceGroup();
                    } else {
                        $composer.startReplaceGroup(-890891040);
                        $composer.endReplaceGroup();
                    }
                    switch (WhenMappings.$EnumSwitchMapping$0[RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$0((State<? extends Status>)status$delegate).ordinal()]) {
                        case 2: {
                            IntelliJIconKey intelliJIconKey;
                            ExitCodeInfo exitCodeInfo = RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$3((State<ExitCodeInfo>)exitCodeInfo$delegate);
                            boolean bl18 = exitCodeInfo != null ? !exitCodeInfo.isError() : false;
                            if (bl18) {
                                intelliJIconKey = null;
                                break;
                            }
                            intelliJIconKey = SmlIconsCompose.INSTANCE.getError();
                            break;
                        }
                        case 3: {
                            IntelliJIconKey intelliJIconKey = SmlIconsCompose.INSTANCE.getError();
                            break;
                        }
                        case 4: {
                            IntelliJIconKey intelliJIconKey = SmlIconsCompose.INSTANCE.getWarning();
                            break;
                        }
                        case 5: {
                            IntelliJIconKey intelliJIconKey;
                            if (approval instanceof UserApprovalProvider.ApprovalStatus.AskForPermission) {
                                intelliJIconKey = null;
                                break;
                            }
                            intelliJIconKey = SmlIconsCompose.INSTANCE.getWarning();
                            break;
                        }
                        default: {
                            IntelliJIconKey intelliJIconKey = icon = null;
                        }
                    }
                    if (icon != null) {
                        $composer.startReplaceGroup(-890309790);
                        if (exitCodeValue != null) {
                            $composer.startReplaceGroup(-890275318);
                            int $this$dp$iv4 = 4;
                            boolean $i$f$getDp4 = false;
                            SpacerKt.Spacer((Modifier)SizeKt.width-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv4)), (Composer)$composer, (int)6);
                            $composer.endReplaceGroup();
                        } else {
                            $composer.startReplaceGroup(-890223424);
                            $composer.endReplaceGroup();
                        }
                        int $this$dp$iv5 = 14;
                        boolean $i$f$getDp5 = false;
                        IconKt.Icon-FHprtrg((IconKey)((IconKey)icon), null, (Modifier)SizeKt.size-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv5)), null, (long)0L, (PainterHint[])new PainterHint[0], (Composer)$composer, (int)(0x1B0 | IntelliJIconKey.$stable), (int)24);
                        $composer.endReplaceGroup();
                    } else {
                        $composer.startReplaceGroup(-890127200);
                        $composer.endReplaceGroup();
                    }
                    $composer.endReplaceGroup();
                }
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv10);
                $composer$iv$iv$iv.endNode();
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv4);
                $composer$iv$iv$iv3.endNode();
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv3);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv3);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv3);
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block67;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$9(toolHandler, startTime, approvalRationale, $changed, arg_0, arg_1));
        }
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final void CopyCommandAction(String command, String directory, TerminalState terminalState, Composer $composer, int $changed) {
        block9: {
            $composer = $composer.startRestartGroup(-365849679);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changed((Object)command) ? 4 : 2;
            }
            if (($changed & 0x30) == 0) {
                $dirty |= $composer.changed((Object)directory) ? 32 : 16;
            }
            if (($changed & 0x180) == 0) {
                $dirty |= $composer.changed((Object)terminalState) ? 256 : 128;
            }
            if ($composer.shouldExecute(($dirty & 0x93) != 146, $dirty & 1)) {
                Object object;
                void invalid$iv;
                void $this$cache$iv;
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)-365849679, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.CopyCommandAction (RunShellCommandToolCallV1.kt:557)");
                }
                IconButtonStyle iconButtonStyle = JewelThemeKt.getIconButtonStyle((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer, (int)6);
                int $this$dp$iv22 = 24;
                boolean $i$f$getDp = false;
                Modifier modifier = SizeKt.size-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv22));
                Composer $this$dp$iv22 = $composer;
                $i$f$getDp = ($dirty & 0xE) == 4 | ($dirty & 0x70) == 32 | ($dirty & 0x380) == 256;
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv.rememberedValue();
                boolean bl = false;
                if (invalid$iv != false || it$iv == Composer.Companion.getEmpty()) {
                    boolean bl2 = false;
                    Function0 value$iv = () -> RunShellCommandToolCallV1Kt.CopyCommandAction$lambda$0$0(command, directory, terminalState);
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv;
                }
                IconButtonKt.IconButton((Function0)((Function0)object), (Modifier)modifier, (boolean)false, (boolean)false, (IconButtonStyle)iconButtonStyle, null, ComposableSingletons$RunShellCommandToolCallV1Kt.INSTANCE.getLambda$-1229431046$aiplugin_core_aicore(), (Composer)$composer, (int)1572912, (int)44);
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block9;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallV1Kt.CopyCommandAction$lambda$1(command, directory, terminalState, $changed, arg_0, arg_1));
        }
    }

    @NotNull
    public static final String generateCopyText(@NotNull String command, @NotNull String directory, @NotNull TerminalState terminalState) {
        StringBuilder stringBuilder;
        Intrinsics.checkNotNullParameter((Object)command, (String)"command");
        Intrinsics.checkNotNullParameter((Object)directory, (String)"directory");
        Intrinsics.checkNotNullParameter((Object)terminalState, (String)"terminalState");
        StringBuilder $this$generateCopyText_u24lambda_u240 = stringBuilder = new StringBuilder();
        boolean bl = false;
        if (!StringsKt.isBlank((CharSequence)directory) && !Intrinsics.areEqual((Object)directory, (Object)"(root)") && !Intrinsics.areEqual((Object)directory, (Object)"(unknown)")) {
            $this$generateCopyText_u24lambda_u240.append("# In " + directory + ":\n");
        }
        $this$generateCopyText_u24lambda_u240.append(command);
        $this$generateCopyText_u24lambda_u240.append("\n\n");
        $this$generateCopyText_u24lambda_u240.append(((Object)StringsKt.trim((CharSequence)terminalState.getAllText())).toString());
        return stringBuilder.toString();
    }

    private static final Unit RunShellCommandToolCallV1$lambda$0(LayoutTags.Timeline.Content.History.Message.ChunkWithIndex $chunkTag, RunShellStateProviderV1 $toolHandler, Modifier $modifier, int $$changed, int $$default, Composer $composer, int $force) {
        RunShellCommandToolCallV1Kt.RunShellCommandToolCallV1($chunkTag, $toolHandler, $modifier, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)), $$default);
        return Unit.INSTANCE;
    }

    private static final MutableState ActiveRunShellCommandToolCallV1$lambda$5$0() {
        return SnapshotStateKt.mutableStateOf$default((Object)true, null, (int)2, null);
    }

    private static final MutableState ActiveRunShellCommandToolCallV1$lambda$8$0() {
        return SnapshotStateKt.mutableStateOf$default((Object)false, null, (int)2, null);
    }

    private static final DisposableEffectResult ActiveRunShellCommandToolCallV1$lambda$14$0(State $ttyConnector$delegate, TerminalState $terminalState, DisposableEffectScope $this$DisposableEffect) {
        Intrinsics.checkNotNullParameter((Object)$this$DisposableEffect, (String)"$this$DisposableEffect");
        TtyConnector ttyConnector = RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$13((State<? extends TtyConnector>)$ttyConnector$delegate);
        if (ttyConnector != null) {
            TtyConnector connector = ttyConnector;
            boolean bl = false;
            $terminalState.connect(connector);
        }
        DisposableEffectScope this_$iv = $this$DisposableEffect;
        boolean $i$f$onDispose = false;
        return new DisposableEffectResult(){

            public void dispose() {
                boolean bl = false;
            }
        };
    }

    private static final Unit ActiveRunShellCommandToolCallV1$lambda$15$0(MutableState $hasUserControlledCollapsedState$delegate, MutableState $isBodyCollapsed$delegate, boolean collapsed) {
        RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$10((MutableState<Boolean>)$hasUserControlledCollapsedState$delegate, true);
        RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$7((MutableState<Boolean>)$isBodyCollapsed$delegate, collapsed);
        return Unit.INSTANCE;
    }

    private static final Unit ActiveRunShellCommandToolCallV1$lambda$17$0$0$0(RunShellStateProviderV1.Active $toolHandler) {
        $toolHandler.cancel();
        return Unit.INSTANCE;
    }

    private static final Unit ActiveRunShellCommandToolCallV1$lambda$18$0$0$0$0(MutableState $statusMessage$delegate, String it) {
        RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$4((MutableState<String>)$statusMessage$delegate, it);
        return Unit.INSTANCE;
    }

    private static final Unit ActiveRunShellCommandToolCallV1$lambda$20$0(RunShellStateProviderV1.Active $toolHandler, PermissionDecision decision) {
        Intrinsics.checkNotNullParameter((Object)decision, (String)"decision");
        if (decision instanceof PermissionDecision.Approved) {
            RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$onApproval($toolHandler);
        } else if (decision instanceof PermissionDecision.Denied) {
            RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$onRejection($toolHandler);
        }
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    private static final Status ActiveRunShellCommandToolCallV1$lambda$0(State<? extends Status> $currentStatus$delegate) {
        void $this$getValue$iv;
        State<? extends Status> state2 = $currentStatus$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (Status)((Object)$this$getValue$iv.getValue());
    }

    /*
     * WARNING - void declaration
     */
    private static final ToolStateWithApproval ActiveRunShellCommandToolCallV1$lambda$1(State<? extends ToolStateWithApproval> $handlerState$delegate) {
        void $this$getValue$iv;
        State<? extends ToolStateWithApproval> state2 = $handlerState$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (ToolStateWithApproval)$this$getValue$iv.getValue();
    }

    /*
     * WARNING - void declaration
     */
    private static final String ActiveRunShellCommandToolCallV1$lambda$3(MutableState<String> $statusMessage$delegate) {
        void $this$getValue$iv;
        State state2 = (State)$statusMessage$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (String)$this$getValue$iv.getValue();
    }

    /*
     * WARNING - void declaration
     */
    private static final void ActiveRunShellCommandToolCallV1$lambda$4(MutableState<String> $statusMessage$delegate, String string) {
        void $this$setValue$iv;
        MutableState<String> mutableState = $statusMessage$delegate;
        Object var3_3 = null;
        Object var4_4 = null;
        String value$iv = string;
        boolean $i$f$setValue = false;
        $this$setValue$iv.setValue((Object)value$iv);
    }

    /*
     * WARNING - void declaration
     */
    private static final boolean ActiveRunShellCommandToolCallV1$lambda$6(MutableState<Boolean> $isBodyCollapsed$delegate) {
        void $this$getValue$iv;
        State state2 = (State)$isBodyCollapsed$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (Boolean)$this$getValue$iv.getValue();
    }

    /*
     * WARNING - void declaration
     */
    private static final void ActiveRunShellCommandToolCallV1$lambda$7(MutableState<Boolean> $isBodyCollapsed$delegate, boolean bl) {
        void $this$setValue$iv;
        MutableState<Boolean> mutableState = $isBodyCollapsed$delegate;
        Object var3_3 = null;
        Object var4_4 = null;
        Boolean value$iv = bl;
        boolean $i$f$setValue = false;
        $this$setValue$iv.setValue((Object)value$iv);
    }

    /*
     * WARNING - void declaration
     */
    private static final boolean ActiveRunShellCommandToolCallV1$lambda$9(MutableState<Boolean> $hasUserControlledCollapsedState$delegate) {
        void $this$getValue$iv;
        State state2 = (State)$hasUserControlledCollapsedState$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (Boolean)$this$getValue$iv.getValue();
    }

    /*
     * WARNING - void declaration
     */
    private static final void ActiveRunShellCommandToolCallV1$lambda$10(MutableState<Boolean> $hasUserControlledCollapsedState$delegate, boolean bl) {
        void $this$setValue$iv;
        MutableState<Boolean> mutableState = $hasUserControlledCollapsedState$delegate;
        Object var3_3 = null;
        Object var4_4 = null;
        Boolean value$iv = bl;
        boolean $i$f$setValue = false;
        $this$setValue$iv.setValue((Object)value$iv);
    }

    /*
     * WARNING - void declaration
     */
    private static final TtyConnector ActiveRunShellCommandToolCallV1$lambda$13(State<? extends TtyConnector> $ttyConnector$delegate) {
        void $this$getValue$iv;
        State<? extends TtyConnector> state2 = $ttyConnector$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (TtyConnector)$this$getValue$iv.getValue();
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ActiveRunShellCommandToolCallV1$lambda$16(RunShellStateProviderV1.Active $toolHandler, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-1300705390, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.ActiveRunShellCommandToolCallV1.<anonymous> (RunShellCommandToolCallV1.kt:207)");
            }
            RunShellCommandToolCallV1Kt.ShellCommandTitle($toolHandler, $composer, 0);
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
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ActiveRunShellCommandToolCallV1$lambda$17(RunShellStateProviderV1.Active $toolHandler, TerminalState $terminalState, MutableState $statusMessage$delegate, State $currentStatus$delegate, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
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
                ComposerKt.traceEventStart((int)-721939245, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.ActiveRunShellCommandToolCallV1.<anonymous> (RunShellCommandToolCallV1.kt:210)");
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
            RowScope $this$ActiveRunShellCommandToolCallV1_u24lambda_u2417_u240 = (RowScope)RowScopeInstance.INSTANCE;
            boolean bl3 = false;
            RunShellCommandToolCallV1Kt.CopyCommandAction($toolHandler.getCommand(), $toolHandler.getEffectiveDirectory(), $terminalState, (Composer)$composer2, 0);
            int $this$dp$iv = 4;
            boolean $i$f$getDp2 = false;
            SpacerKt.Spacer((Modifier)SizeKt.requiredWidth-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv)), (Composer)$composer2, (int)6);
            String currentStatusMessage = RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$3((MutableState<String>)$statusMessage$delegate);
            if (currentStatusMessage != null) {
                $composer2.startReplaceGroup(-1293376933);
                String $i$f$getDp2 = currentStatusMessage;
                TextStyle textStyle = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer2, (int)6).getMedium((Composer)$composer2, 0);
                int $this$dp$iv2 = 8;
                boolean $i$f$getDp3 = false;
                TextKt.Text-bAzTDeA((String)$i$f$getDp2, (Modifier)PaddingKt.padding-qDBjuR0$default((Modifier)((Modifier)Modifier.Companion), (float)0.0f, (float)0.0f, (float)Dp.constructor-impl((float)$this$dp$iv2), (float)0.0f, (int)11, null), (long)0L, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)0, (boolean)false, (int)0, null, (TextStyle)textStyle, (Composer)$composer2, (int)48, (int)0, (int)32764);
                $composer2.endReplaceGroup();
            } else {
                $composer2.startReplaceGroup(-1293245834);
                if (RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$0((State<? extends Status>)$currentStatus$delegate) == Status.Waiting) {
                    $composer2.startReplaceGroup(-1293101033);
                    int $this$dp$iv3 = 16;
                    boolean $i$f$getDp4 = false;
                    CircularProgressIndicatorKt.CircularProgressIndicator((Modifier)SizeKt.size-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv3)), null, null, (Composer)$composer2, (int)6, (int)6);
                    $composer2.endReplaceGroup();
                } else {
                    $composer2.startReplaceGroup(-1293020309);
                    $composer2.endReplaceGroup();
                }
                $composer2.endReplaceGroup();
            }
            if (RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$0((State<? extends Status>)$currentStatus$delegate) == Status.Waiting) {
                Object object;
                void invalid$iv;
                void $this$cache$iv;
                $composer2.startReplaceGroup(-1292956077);
                int $this$dp$iv22 = 8;
                boolean $i$f$getDp5 = false;
                SpacerKt.Spacer((Modifier)SizeKt.requiredWidth-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv22)), (Composer)$composer2, (int)6);
                void $this$dp$iv22 = $composer2;
                $i$f$getDp5 = $composer2.changedInstance((Object)$toolHandler);
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv.rememberedValue();
                boolean bl4 = false;
                if (invalid$iv != false || it$iv == Composer.Companion.getEmpty()) {
                    boolean bl5 = false;
                    Function0 value$iv = () -> RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$17$0$0$0($toolHandler);
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv;
                }
                IconButtonKt.IconButton((Function0)((Function0)object), null, (boolean)false, (boolean)false, (IconButtonStyle)JewelThemeKt.getIconButtonStyle((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer2, (int)6), null, ComposableSingletons$RunShellCommandToolCallV1Kt.INSTANCE.getLambda$-766553632$aiplugin_core_aicore(), (Composer)$composer2, (int)0x180000, (int)46);
                $composer2.endReplaceGroup();
            } else {
                $composer2.startReplaceGroup(-1292686997);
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
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ActiveRunShellCommandToolCallV1$lambda$18(RunShellStateProviderV1.Active $toolHandler, TerminalState $terminalState, State $ttyConnector$delegate, MutableState $statusMessage$delegate, State $currentStatus$delegate, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            void $changed$iv$iv$iv;
            void measurePolicy$iv$iv;
            void $composer$iv$iv$iv;
            void $changed$iv$iv;
            void modifier$iv$iv;
            void $composer$iv$iv;
            void modifier$iv;
            void $composer$iv;
            void $composer2;
            void $changed$iv$iv$iv2;
            void measurePolicy$iv$iv2;
            void $composer$iv$iv$iv2;
            void $changed$iv$iv2;
            void modifier$iv$iv2;
            void $composer$iv$iv2;
            void $changed$iv;
            void $composer$iv2;
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-143173100, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.ActiveRunShellCommandToolCallV1.<anonymous> (RunShellCommandToolCallV1.kt:238)");
            }
            Composer composer = $composer;
            boolean bl = false;
            boolean $i$f$Column = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv2, (int)1341605231, (String)"CC(Column)N(modifier,verticalArrangement,horizontalAlignment,content)87@4443L61,88@4509L134:Column.kt#2w3rfo");
            Modifier modifier$iv2 = (Modifier)Modifier.Companion;
            Arrangement.Vertical verticalArrangement$iv = Arrangement.INSTANCE.getTop();
            Alignment.Horizontal horizontalAlignment$iv = Alignment.Companion.getStart();
            MeasurePolicy measurePolicy$iv = ColumnKt.columnMeasurePolicy((Arrangement.Vertical)verticalArrangement$iv, (Alignment.Horizontal)horizontalAlignment$iv, (Composer)$composer$iv2, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
            Modifier modifier = modifier$iv2;
            MeasurePolicy measurePolicy = measurePolicy$iv;
            void var16_16 = $composer$iv2;
            int n = 0x70 & $changed$iv << 3;
            boolean $i$f$Layout = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv2, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
            int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv2, (int)0));
            CompositionLocalMap localMap$iv$iv = $composer$iv$iv2.getCurrentCompositionLocalMap();
            Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv2, (Modifier)modifier$iv$iv2);
            Function0 function0 = ComposeUiNode.Companion.getConstructor();
            void var23_23 = $composer$iv$iv2;
            int n2 = 6 | 0x380 & $changed$iv$iv2 << 6;
            boolean $i$f$ReusableComposeNode = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv2, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
            if (!($composer$iv$iv$iv2.getApplier() instanceof Applier)) {
                ComposablesKt.invalidApplier();
            }
            $composer$iv$iv$iv2.startReusableNode();
            if ($composer$iv$iv$iv2.getInserting()) {
                void factory$iv$iv$iv;
                $composer$iv$iv$iv2.createNode((Function0)factory$iv$iv$iv);
            } else {
                $composer$iv$iv$iv2.useNode();
            }
            Composer $this$Layout_u24lambda_u240$iv$iv = Updater.constructor-impl((Composer)$composer$iv$iv$iv2);
            boolean bl2 = false;
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)measurePolicy$iv$iv2, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)localMap$iv$iv, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
            Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)compositeKeyHash$iv$iv, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
            Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)materialized$iv$iv, (Function2)ComposeUiNode.Companion.getSetModifier());
            int n3 = 0xE & $changed$iv$iv$iv2 >> 6;
            void $composer$iv3 = $composer$iv$iv$iv2;
            boolean bl3 = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv3, (int)2093002350, (String)"C89@4557L9:Column.kt#2w3rfo");
            int n4 = 6 | 0x70 & $changed$iv >> 6;
            void var32_32 = $composer$iv3;
            ColumnScope $this$ActiveRunShellCommandToolCallV1_u24lambda_u2418_u240 = (ColumnScope)ColumnScopeInstance.INSTANCE;
            boolean bl4 = false;
            int $this$dp$iv22 = 250;
            boolean $i$f$getDp = false;
            Modifier $this$dp$iv22 = SizeKt.fillMaxWidth$default((Modifier)SizeKt.heightIn-VpY3zN4$default((Modifier)SizeKt.wrapContentHeight$default((Modifier)((Modifier)Modifier.Companion), null, (boolean)false, (int)3, null), (float)0.0f, (float)Dp.constructor-impl((float)$this$dp$iv22), (int)1, null), (float)0.0f, (int)1, null);
            void var37_39 = $composer2;
            int $changed$iv2 = 6;
            boolean $i$f$Box = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)1042775818, (String)"CC(Box)N(modifier,contentAlignment,propagateMinConstraints,content)71@3424L131:Box.kt#2w3rfo");
            Alignment contentAlignment$iv = Alignment.Companion.getTopStart();
            boolean propagateMinConstraints$iv = false;
            MeasurePolicy measurePolicy$iv2 = BoxKt.maybeCachedBoxMeasurePolicy((Alignment)contentAlignment$iv, (boolean)propagateMinConstraints$iv);
            void var42_44 = modifier$iv;
            MeasurePolicy measurePolicy2 = measurePolicy$iv2;
            void var44_46 = $composer$iv;
            int n5 = 0x70 & $changed$iv2 << 3;
            boolean $i$f$Layout2 = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
            int compositeKeyHash$iv$iv2 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
            CompositionLocalMap localMap$iv$iv2 = $composer$iv$iv.getCurrentCompositionLocalMap();
            Modifier materialized$iv$iv2 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
            Function0 function02 = ComposeUiNode.Companion.getConstructor();
            void var51_53 = $composer$iv$iv;
            int n6 = 6 | 0x380 & $changed$iv$iv << 6;
            boolean $i$f$ReusableComposeNode2 = false;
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
            Composer $this$Layout_u24lambda_u240$iv$iv2 = Updater.constructor-impl((Composer)$composer$iv$iv$iv);
            $i$a$-ReusableComposeNode-LayoutKt$Layout$1$iv$iv = false;
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)measurePolicy$iv$iv, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)localMap$iv$iv2, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
            Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)compositeKeyHash$iv$iv2, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
            Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)materialized$iv$iv2, (Function2)ComposeUiNode.Companion.getSetModifier());
            int n7 = 0xE & $changed$iv$iv$iv >> 6;
            void $composer$iv4 = $composer$iv$iv$iv;
            boolean bl5 = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv4, (int)1833054614, (String)"C72@3469L9:Box.kt#2w3rfo");
            int n8 = 6 | 0x70 & $changed$iv2 >> 6;
            void var60_62 = $composer$iv4;
            BoxScope $this$ActiveRunShellCommandToolCallV1_u24lambda_u2418_u240_u240 = (BoxScope)BoxScopeInstance.INSTANCE;
            boolean bl6 = false;
            if (RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$13((State<? extends TtyConnector>)$ttyConnector$delegate) != null) {
                Object object;
                void $this$cache$iv;
                $composer.startReplaceGroup(489131075);
                void var63_65 = $composer;
                boolean bl7 = false;
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv.rememberedValue();
                boolean bl8 = false;
                if (it$iv == Composer.Companion.getEmpty()) {
                    boolean bl9 = false;
                    Function1 value$iv = arg_0 -> RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$18$0$0$0$0($statusMessage$delegate, arg_0);
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv;
                }
                Function1 onUpdateStatusMessage = (Function1)object;
                TtyConnector ttyConnector = RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$13((State<? extends TtyConnector>)$ttyConnector$delegate);
                Intrinsics.checkNotNull((Object)ttyConnector);
                ComposeTerminalWidgetKt.ComposeTerminalWidget($terminalState, ttyConnector, null, RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$0((State<? extends Status>)$currentStatus$delegate) == Status.Waiting, $toolHandler.getInteractive(), false, false, (Function1<? super String, Unit>)onUpdateStatusMessage, (Composer)$composer, 0xC00000, 100);
                $composer.endReplaceGroup();
            } else {
                $composer.startReplaceGroup(489514514);
                $composer.endReplaceGroup();
            }
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv4);
            $composer$iv$iv$iv.endNode();
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
            DividerKt.Divider-RLL6an4((Orientation)Orientation.Horizontal, (Modifier)SizeKt.fillMaxWidth$default((Modifier)((Modifier)Modifier.Companion), (float)0.0f, (int)1, null), (long)StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getBorderColor((Composer)$composer2, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable), (float)0.0f, (float)0.0f, null, (Composer)$composer2, (int)54, (int)56);
            RunShellCommandToolCallV1Kt.ShellCommandBottomBar($toolHandler, $toolHandler.getStartTime(), $toolHandler.getApprovalRationale(), (Composer)$composer2, 0);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv3);
            $composer$iv$iv$iv2.endNode();
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv2);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv2);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv2);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    private static final Unit ActiveRunShellCommandToolCallV1$lambda$19(LayoutTags.Timeline.Content.History.Message.ChunkWithIndex $chunkTag, RunShellStateProviderV1.Active $toolHandler, Modifier $modifier, int $$changed, int $$default, Composer $composer, int $force) {
        RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1($chunkTag, $toolHandler, $modifier, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)), $$default);
        return Unit.INSTANCE;
    }

    private static final Unit ActiveRunShellCommandToolCallV1$onApproval(RunShellStateProviderV1.Active $toolHandler) {
        Unit unit;
        SettableApprovalProvider settableApprovalProvider = $toolHandler.getApprovalProvider();
        if (settableApprovalProvider != null) {
            settableApprovalProvider.setApprovalStatus(UserApprovalProvider.ApprovalStatus.ManuallyApproved.INSTANCE);
            unit = Unit.INSTANCE;
        } else {
            unit = null;
        }
        return unit;
    }

    private static final Unit ActiveRunShellCommandToolCallV1$onRejection(RunShellStateProviderV1.Active $toolHandler) {
        Unit unit;
        SettableApprovalProvider settableApprovalProvider = $toolHandler.getApprovalProvider();
        if (settableApprovalProvider != null) {
            settableApprovalProvider.setApprovalStatus(UserApprovalProvider.ApprovalStatus.Rejected.INSTANCE);
            unit = Unit.INSTANCE;
        } else {
            unit = null;
        }
        return unit;
    }

    private static final Unit ActiveRunShellCommandToolCallV1$lambda$21(LayoutTags.Timeline.Content.History.Message.ChunkWithIndex $chunkTag, RunShellStateProviderV1.Active $toolHandler, Modifier $modifier, int $$changed, int $$default, Composer $composer, int $force) {
        RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1($chunkTag, $toolHandler, $modifier, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)), $$default);
        return Unit.INSTANCE;
    }

    private static final MutableState RestoredRunShellCommandToolCallV1$lambda$0$0() {
        return SnapshotStateKt.mutableStateOf$default((Object)true, null, (int)2, null);
    }

    private static final Unit RestoredRunShellCommandToolCallV1$lambda$3$0(MutableState $isBodyCollapsed$delegate, boolean it) {
        RunShellCommandToolCallV1Kt.RestoredRunShellCommandToolCallV1$lambda$2((MutableState<Boolean>)$isBodyCollapsed$delegate, it);
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    private static final boolean RestoredRunShellCommandToolCallV1$lambda$1(MutableState<Boolean> $isBodyCollapsed$delegate) {
        void $this$getValue$iv;
        State state2 = (State)$isBodyCollapsed$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (Boolean)$this$getValue$iv.getValue();
    }

    /*
     * WARNING - void declaration
     */
    private static final void RestoredRunShellCommandToolCallV1$lambda$2(MutableState<Boolean> $isBodyCollapsed$delegate, boolean bl) {
        void $this$setValue$iv;
        MutableState<Boolean> mutableState = $isBodyCollapsed$delegate;
        Object var3_3 = null;
        Object var4_4 = null;
        Boolean value$iv = bl;
        boolean $i$f$setValue = false;
        $this$setValue$iv.setValue((Object)value$iv);
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit RestoredRunShellCommandToolCallV1$lambda$4(RunShellStateProviderV1.Restored $toolHandler, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)1514112402, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.RestoredRunShellCommandToolCallV1.<anonymous> (RunShellCommandToolCallV1.kt:344)");
            }
            RunShellCommandToolCallV1Kt.ShellCommandTitle($toolHandler, $composer, 0);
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
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit RestoredRunShellCommandToolCallV1$lambda$5(RunShellStateProviderV1.Restored $toolHandler, TerminalState $terminalState, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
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
                ComposerKt.traceEventStart((int)-181910957, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.RestoredRunShellCommandToolCallV1.<anonymous> (RunShellCommandToolCallV1.kt:347)");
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
            void var13_13 = $composer$iv;
            int n = 0x70 & $changed$iv << 3;
            boolean $i$f$Layout = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
            int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
            CompositionLocalMap localMap$iv$iv = $composer$iv$iv.getCurrentCompositionLocalMap();
            Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
            Function0 function0 = ComposeUiNode.Companion.getConstructor();
            void var20_20 = $composer$iv$iv;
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
            void var29_29 = $composer$iv2;
            RowScope $this$RestoredRunShellCommandToolCallV1_u24lambda_u245_u240 = (RowScope)RowScopeInstance.INSTANCE;
            boolean bl3 = false;
            RunShellCommandToolCallV1Kt.CopyCommandAction($toolHandler.getCommand(), $toolHandler.getEffectiveDirectory(), $terminalState, (Composer)$composer2, 0);
            int $this$dp$iv = 4;
            boolean $i$f$getDp = false;
            SpacerKt.Spacer((Modifier)SizeKt.requiredWidth-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv)), (Composer)$composer2, (int)6);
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
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit RestoredRunShellCommandToolCallV1$lambda$6(RunShellStateProviderV1.Restored $toolHandler, TerminalState $terminalState, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            void $composer2;
            void $changed$iv$iv$iv;
            void measurePolicy$iv$iv;
            void $composer$iv$iv$iv;
            void $changed$iv$iv;
            void modifier$iv$iv;
            void $composer$iv$iv;
            void modifier$iv;
            void $composer$iv;
            void $composer3;
            void $changed$iv$iv$iv2;
            void measurePolicy$iv$iv2;
            void $composer$iv$iv$iv2;
            void $changed$iv$iv2;
            void modifier$iv$iv2;
            void $composer$iv$iv2;
            void $changed$iv;
            void $composer$iv2;
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-1877934316, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.RestoredRunShellCommandToolCallV1.<anonymous> (RunShellCommandToolCallV1.kt:357)");
            }
            Composer composer = $composer;
            boolean bl = false;
            boolean $i$f$Column = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv2, (int)1341605231, (String)"CC(Column)N(modifier,verticalArrangement,horizontalAlignment,content)87@4443L61,88@4509L134:Column.kt#2w3rfo");
            Modifier modifier$iv2 = (Modifier)Modifier.Companion;
            Arrangement.Vertical verticalArrangement$iv = Arrangement.INSTANCE.getTop();
            Alignment.Horizontal horizontalAlignment$iv = Alignment.Companion.getStart();
            MeasurePolicy measurePolicy$iv = ColumnKt.columnMeasurePolicy((Arrangement.Vertical)verticalArrangement$iv, (Alignment.Horizontal)horizontalAlignment$iv, (Composer)$composer$iv2, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
            Modifier modifier = modifier$iv2;
            MeasurePolicy measurePolicy = measurePolicy$iv;
            void var13_13 = $composer$iv2;
            int n = 0x70 & $changed$iv << 3;
            boolean $i$f$Layout = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv2, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
            int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv2, (int)0));
            CompositionLocalMap localMap$iv$iv = $composer$iv$iv2.getCurrentCompositionLocalMap();
            Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv2, (Modifier)modifier$iv$iv2);
            Function0 function0 = ComposeUiNode.Companion.getConstructor();
            void var20_20 = $composer$iv$iv2;
            int n2 = 6 | 0x380 & $changed$iv$iv2 << 6;
            boolean $i$f$ReusableComposeNode = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv2, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
            if (!($composer$iv$iv$iv2.getApplier() instanceof Applier)) {
                ComposablesKt.invalidApplier();
            }
            $composer$iv$iv$iv2.startReusableNode();
            if ($composer$iv$iv$iv2.getInserting()) {
                void factory$iv$iv$iv;
                $composer$iv$iv$iv2.createNode((Function0)factory$iv$iv$iv);
            } else {
                $composer$iv$iv$iv2.useNode();
            }
            Composer $this$Layout_u24lambda_u240$iv$iv = Updater.constructor-impl((Composer)$composer$iv$iv$iv2);
            boolean bl2 = false;
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)measurePolicy$iv$iv2, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)localMap$iv$iv, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
            Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)compositeKeyHash$iv$iv, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
            Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)materialized$iv$iv, (Function2)ComposeUiNode.Companion.getSetModifier());
            int n3 = 0xE & $changed$iv$iv$iv2 >> 6;
            void $composer$iv3 = $composer$iv$iv$iv2;
            boolean bl3 = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv3, (int)2093002350, (String)"C89@4557L9:Column.kt#2w3rfo");
            int n4 = 6 | 0x70 & $changed$iv >> 6;
            void var29_29 = $composer$iv3;
            ColumnScope $this$RestoredRunShellCommandToolCallV1_u24lambda_u246_u240 = (ColumnScope)ColumnScopeInstance.INSTANCE;
            boolean bl4 = false;
            int $this$dp$iv22 = 250;
            boolean $i$f$getDp = false;
            Modifier $this$dp$iv22 = SizeKt.fillMaxWidth$default((Modifier)SizeKt.heightIn-VpY3zN4$default((Modifier)SizeKt.wrapContentHeight$default((Modifier)((Modifier)Modifier.Companion), null, (boolean)false, (int)3, null), (float)0.0f, (float)Dp.constructor-impl((float)$this$dp$iv22), (int)1, null), (float)0.0f, (int)1, null);
            void var34_36 = $composer3;
            int $changed$iv2 = 6;
            boolean $i$f$Box = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)1042775818, (String)"CC(Box)N(modifier,contentAlignment,propagateMinConstraints,content)71@3424L131:Box.kt#2w3rfo");
            Alignment contentAlignment$iv = Alignment.Companion.getTopStart();
            boolean propagateMinConstraints$iv = false;
            MeasurePolicy measurePolicy$iv2 = BoxKt.maybeCachedBoxMeasurePolicy((Alignment)contentAlignment$iv, (boolean)propagateMinConstraints$iv);
            void var39_41 = modifier$iv;
            MeasurePolicy measurePolicy2 = measurePolicy$iv2;
            void var41_43 = $composer$iv;
            int n5 = 0x70 & $changed$iv2 << 3;
            boolean $i$f$Layout2 = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
            int compositeKeyHash$iv$iv2 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
            CompositionLocalMap localMap$iv$iv2 = $composer$iv$iv.getCurrentCompositionLocalMap();
            Modifier materialized$iv$iv2 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
            Function0 function02 = ComposeUiNode.Companion.getConstructor();
            void var48_50 = $composer$iv$iv;
            int n6 = 6 | 0x380 & $changed$iv$iv << 6;
            boolean $i$f$ReusableComposeNode2 = false;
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
            Composer $this$Layout_u24lambda_u240$iv$iv2 = Updater.constructor-impl((Composer)$composer$iv$iv$iv);
            $i$a$-ReusableComposeNode-LayoutKt$Layout$1$iv$iv = false;
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)measurePolicy$iv$iv, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)localMap$iv$iv2, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
            Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)compositeKeyHash$iv$iv2, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
            Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)materialized$iv$iv2, (Function2)ComposeUiNode.Companion.getSetModifier());
            int n7 = 0xE & $changed$iv$iv$iv >> 6;
            void $composer$iv4 = $composer$iv$iv$iv;
            boolean bl5 = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv4, (int)1833054614, (String)"C72@3469L9:Box.kt#2w3rfo");
            int n8 = 6 | 0x70 & $changed$iv2 >> 6;
            void var57_59 = $composer$iv4;
            BoxScope $this$RestoredRunShellCommandToolCallV1_u24lambda_u246_u240_u240 = (BoxScope)BoxScopeInstance.INSTANCE;
            boolean bl6 = false;
            ComposeTerminalWidgetKt.ComposeTerminalWidget($terminalState, new RestoredTtyConnector(""), null, false, false, false, false, null, (Composer)$composer2, 27648, 228);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv4);
            $composer$iv$iv$iv.endNode();
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
            DividerKt.Divider-RLL6an4((Orientation)Orientation.Horizontal, (Modifier)SizeKt.fillMaxWidth$default((Modifier)((Modifier)Modifier.Companion), (float)0.0f, (int)1, null), (long)StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getBorderColor((Composer)$composer3, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable), (float)0.0f, (float)0.0f, null, (Composer)$composer3, (int)54, (int)56);
            RunShellCommandToolCallV1Kt.ShellCommandBottomBar($toolHandler, null, null, (Composer)$composer3, 432);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv3);
            $composer$iv$iv$iv2.endNode();
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv2);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv2);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv2);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    private static final Unit RestoredRunShellCommandToolCallV1$lambda$7(LayoutTags.Timeline.Content.History.Message.ChunkWithIndex $chunkTag, RunShellStateProviderV1.Restored $toolHandler, Modifier $modifier, int $$changed, int $$default, Composer $composer, int $force) {
        RunShellCommandToolCallV1Kt.RestoredRunShellCommandToolCallV1($chunkTag, $toolHandler, $modifier, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)), $$default);
        return Unit.INSTANCE;
    }

    private static final Unit ShellCommandTitle$lambda$1(RunShellStateProviderV1 $toolHandler, int $$changed, Composer $composer, int $force) {
        RunShellCommandToolCallV1Kt.ShellCommandTitle($toolHandler, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)));
        return Unit.INSTANCE;
    }

    private static final Unit ShellCommandBottomBar$lambda$8$0$0$3$0$0(MutableState $expanded$delegate) {
        RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$8$0$0$2((MutableState<Boolean>)$expanded$delegate, true);
        return Unit.INSTANCE;
    }

    private static final Unit ShellCommandBottomBar$lambda$8$0$0$3$1$0(MutableState $expanded$delegate) {
        RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$8$0$0$2((MutableState<Boolean>)$expanded$delegate, false);
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ShellCommandBottomBar$lambda$8$0$0$3$2$0$0(String $approvalRationale, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            void $composer2;
            void $changed$iv$iv$iv;
            void measurePolicy$iv$iv;
            void $composer$iv$iv$iv;
            void $changed$iv$iv;
            void modifier$iv$iv;
            void $composer$iv$iv;
            void modifier$iv;
            void $composer$iv;
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)1491278410, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.ShellCommandBottomBar.<anonymous>.<anonymous>.<anonymous>.<anonymous>.<anonymous>.<anonymous>.<anonymous> (RunShellCommandToolCallV1.kt:499)");
            }
            int $this$dp$iv = 8;
            boolean $i$f$getDp = false;
            Modifier modifier = PaddingKt.padding-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv));
            $this$dp$iv = 300;
            $i$f$getDp = false;
            Modifier $this$dp$iv2 = SizeKt.width-3ABfNKs((Modifier)modifier, (float)Dp.constructor-impl((float)$this$dp$iv));
            Composer composer = $composer;
            int $changed$iv = 6;
            boolean $i$f$Column = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)1341605231, (String)"CC(Column)N(modifier,verticalArrangement,horizontalAlignment,content)87@4443L61,88@4509L134:Column.kt#2w3rfo");
            Arrangement.Vertical verticalArrangement$iv = Arrangement.INSTANCE.getTop();
            Alignment.Horizontal horizontalAlignment$iv = Alignment.Companion.getStart();
            MeasurePolicy measurePolicy$iv = ColumnKt.columnMeasurePolicy((Arrangement.Vertical)verticalArrangement$iv, (Alignment.Horizontal)horizontalAlignment$iv, (Composer)$composer$iv, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
            void var10_12 = modifier$iv;
            MeasurePolicy measurePolicy = measurePolicy$iv;
            void var12_14 = $composer$iv;
            int n = 0x70 & $changed$iv << 3;
            boolean $i$f$Layout = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
            int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
            CompositionLocalMap localMap$iv$iv = $composer$iv$iv.getCurrentCompositionLocalMap();
            Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
            Function0 function0 = ComposeUiNode.Companion.getConstructor();
            void var19_21 = $composer$iv$iv;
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
            void var28_30 = $composer$iv2;
            ColumnScope $this$ShellCommandBottomBar_u24lambda_u248_u240_u240_u243_u242_u240_u240_u240 = (ColumnScope)ColumnScopeInstance.INSTANCE;
            boolean bl3 = false;
            MarkdownKt.Markdown((String)$approvalRationale, null, (boolean)false, (boolean)false, null, null, null, null, null, (Composer)$composer2, (int)0, (int)510);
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
        return Unit.INSTANCE;
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ShellCommandBottomBar$lambda$8$0$0$3$2$0(String $approvalRationale, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-573443273, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.ShellCommandBottomBar.<anonymous>.<anonymous>.<anonymous>.<anonymous>.<anonymous>.<anonymous> (RunShellCommandToolCallV1.kt:499)");
            }
            TooltipContainerKt.TooltipContainer(null, null, (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)1491278410, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$8$0$0$3$2$0$0($approvalRationale, arg_0, arg_1), (Composer)$composer, (int)54)), $composer, 384, 3);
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
    private static final Unit ShellCommandBottomBar$lambda$8$0$0$3$2(String $approvalRationale, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-1349832152, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.v1.ShellCommandBottomBar.<anonymous>.<anonymous>.<anonymous>.<anonymous>.<anonymous> (RunShellCommandToolCallV1.kt:499)");
            }
            SelectionContainerKt.DisableSelection((Function2)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-573443273, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$8$0$0$3$2$0($approvalRationale, arg_0, arg_1), (Composer)$composer, (int)54)), (Composer)$composer, (int)6);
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
    private static final boolean ShellCommandBottomBar$lambda$8$0$0$1(MutableState<Boolean> $expanded$delegate) {
        void $this$getValue$iv;
        State state2 = (State)$expanded$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (Boolean)$this$getValue$iv.getValue();
    }

    /*
     * WARNING - void declaration
     */
    private static final void ShellCommandBottomBar$lambda$8$0$0$2(MutableState<Boolean> $expanded$delegate, boolean bl) {
        void $this$setValue$iv;
        MutableState<Boolean> mutableState = $expanded$delegate;
        Object var3_3 = null;
        Object var4_4 = null;
        Boolean value$iv = bl;
        boolean $i$f$setValue = false;
        $this$setValue$iv.setValue((Object)value$iv);
    }

    /*
     * WARNING - void declaration
     */
    private static final Status ShellCommandBottomBar$lambda$0(State<? extends Status> $status$delegate) {
        void $this$getValue$iv;
        State<? extends Status> state2 = $status$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (Status)((Object)$this$getValue$iv.getValue());
    }

    /*
     * WARNING - void declaration
     */
    private static final ToolStateWithApproval ShellCommandBottomBar$lambda$1(State<? extends ToolStateWithApproval> $handlerState$delegate) {
        void $this$getValue$iv;
        State<? extends ToolStateWithApproval> state2 = $handlerState$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (ToolStateWithApproval)$this$getValue$iv.getValue();
    }

    /*
     * WARNING - void declaration
     */
    private static final String ShellCommandBottomBar$lambda$2(State<String> $exitCode$delegate) {
        void $this$getValue$iv;
        State<String> state2 = $exitCode$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (String)$this$getValue$iv.getValue();
    }

    /*
     * WARNING - void declaration
     */
    private static final ExitCodeInfo ShellCommandBottomBar$lambda$3(State<ExitCodeInfo> $exitCodeInfo$delegate) {
        void $this$getValue$iv;
        State<ExitCodeInfo> state2 = $exitCodeInfo$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (ExitCodeInfo)$this$getValue$iv.getValue();
    }

    /*
     * WARNING - void declaration
     */
    private static final Duration ShellCommandBottomBar$lambda$5(MutableState<Duration> $elapsedTime$delegate) {
        void $this$getValue$iv;
        State state2 = (State)$elapsedTime$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (Duration)$this$getValue$iv.getValue();
    }

    /*
     * WARNING - void declaration
     */
    private static final void ShellCommandBottomBar$lambda$6(MutableState<Duration> $elapsedTime$delegate, Duration duration) {
        void $this$setValue$iv;
        MutableState<Duration> mutableState = $elapsedTime$delegate;
        Object var3_3 = null;
        Object var4_4 = null;
        Duration value$iv = duration;
        boolean $i$f$setValue = false;
        $this$setValue$iv.setValue((Object)value$iv);
    }

    private static final Unit ShellCommandBottomBar$lambda$9(RunShellStateProviderV1 $toolHandler, Instant $startTime, String $approvalRationale, int $$changed, Composer $composer, int $force) {
        RunShellCommandToolCallV1Kt.ShellCommandBottomBar($toolHandler, $startTime, $approvalRationale, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)));
        return Unit.INSTANCE;
    }

    private static final Unit CopyCommandAction$lambda$0$0(String $command, String $directory, TerminalState $terminalState) {
        String text = RunShellCommandToolCallV1Kt.generateCopyText($command, $directory, $terminalState);
        CopyPasteManager.getInstance().setContents((Transferable)new StringSelection(text));
        return Unit.INSTANCE;
    }

    private static final Unit CopyCommandAction$lambda$1(String $command, String $directory, TerminalState $terminalState, int $$changed, Composer $composer, int $force) {
        RunShellCommandToolCallV1Kt.CopyCommandAction($command, $directory, $terminalState, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)));
        return Unit.INSTANCE;
    }

    public static final /* synthetic */ Status access$ActiveRunShellCommandToolCallV1$lambda$0(State $currentStatus$delegate) {
        return RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$0((State<? extends Status>)$currentStatus$delegate);
    }

    public static final /* synthetic */ boolean access$ActiveRunShellCommandToolCallV1$lambda$9(MutableState $hasUserControlledCollapsedState$delegate) {
        return RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$9((MutableState<Boolean>)$hasUserControlledCollapsedState$delegate);
    }

    public static final /* synthetic */ void access$ActiveRunShellCommandToolCallV1$lambda$7(MutableState $isBodyCollapsed$delegate, boolean bl) {
        RunShellCommandToolCallV1Kt.ActiveRunShellCommandToolCallV1$lambda$7((MutableState<Boolean>)$isBodyCollapsed$delegate, bl);
    }

    public static final /* synthetic */ void access$ShellCommandBottomBar$lambda$6(MutableState $elapsedTime$delegate, Duration duration) {
        RunShellCommandToolCallV1Kt.ShellCommandBottomBar$lambda$6((MutableState<Duration>)$elapsedTime$delegate, duration);
    }

    @Metadata(mv={2, 0, 0}, k=3, xi=48)
    public static final class WhenMappings {
        public static final /* synthetic */ int[] $EnumSwitchMapping$0;

        static {
            int[] nArray = new int[Status.values().length];
            try {
                nArray[Status.Waiting.ordinal()] = 1;
            }
            catch (NoSuchFieldError noSuchFieldError) {
                // empty catch block
            }
            try {
                nArray[Status.Finished.ordinal()] = 2;
            }
            catch (NoSuchFieldError noSuchFieldError) {
                // empty catch block
            }
            try {
                nArray[Status.Failed.ordinal()] = 3;
            }
            catch (NoSuchFieldError noSuchFieldError) {
                // empty catch block
            }
            try {
                nArray[Status.Interrupted.ordinal()] = 4;
            }
            catch (NoSuchFieldError noSuchFieldError) {
                // empty catch block
            }
            try {
                nArray[Status.Unknown.ordinal()] = 5;
            }
            catch (NoSuchFieldError noSuchFieldError) {
                // empty catch block
            }
            $EnumSwitchMapping$0 = nArray;
        }
    }
}


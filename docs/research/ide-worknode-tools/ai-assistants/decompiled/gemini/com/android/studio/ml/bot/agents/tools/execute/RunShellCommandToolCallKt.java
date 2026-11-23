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
 *  androidx.compose.foundation.shape.RoundedCornerShapeKt
 *  androidx.compose.foundation.text.selection.SelectionContainerKt
 *  androidx.compose.runtime.Applier
 *  androidx.compose.runtime.Composable
 *  androidx.compose.runtime.ComposableInferredTarget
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
 *  androidx.compose.ui.draw.AlphaKt
 *  androidx.compose.ui.graphics.Shape
 *  androidx.compose.ui.input.pointer.PointerIcon
 *  androidx.compose.ui.input.pointer.PointerIconKt
 *  androidx.compose.ui.layout.MeasurePolicy
 *  androidx.compose.ui.node.ComposeUiNode
 *  androidx.compose.ui.platform.ClipEntry
 *  androidx.compose.ui.platform.Clipboard
 *  androidx.compose.ui.platform.CompositionLocalsKt
 *  androidx.compose.ui.platform.TestTagKt
 *  androidx.compose.ui.text.TextStyle
 *  androidx.compose.ui.text.font.FontWeight
 *  androidx.compose.ui.text.style.TextDecoration
 *  androidx.compose.ui.text.style.TextOverflow
 *  androidx.compose.ui.unit.Dp
 *  androidx.compose.ui.unit.IntOffset
 *  androidx.compose.ui.unit.TextUnit
 *  androidx.compose.ui.window.PopupProperties
 *  androidx.compose.ui.window.Popup_skikoKt
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.util.Disposer
 *  com.jediterm.terminal.TtyConnector
 *  kotlin.Metadata
 *  kotlin.NoWhenBranchMatchedException
 *  kotlin.ResultKt
 *  kotlin.Unit
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.CoroutineContext
 *  kotlin.coroutines.EmptyCoroutineContext
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.functions.Function4
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.text.StringsKt
 *  kotlin.time.DurationKt
 *  kotlin.time.DurationUnit
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.DelayKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.jetbrains.jewel.foundation.theme.JewelTheme
 *  org.jetbrains.jewel.foundation.theme.JewelTheme$Companion
 *  org.jetbrains.jewel.markdown.MarkdownKt
 *  org.jetbrains.jewel.ui.Orientation
 *  org.jetbrains.jewel.ui.OutlineKt
 *  org.jetbrains.jewel.ui.TypographyKt
 *  org.jetbrains.jewel.ui.component.CircularProgressIndicatorKt
 *  org.jetbrains.jewel.ui.component.DividerKt
 *  org.jetbrains.jewel.ui.component.IconButtonKt
 *  org.jetbrains.jewel.ui.component.IconKt
 *  org.jetbrains.jewel.ui.component.InfoTextKt
 *  org.jetbrains.jewel.ui.component.LinkKt
 *  org.jetbrains.jewel.ui.component.TextKt
 *  org.jetbrains.jewel.ui.component.styling.IconButtonStyle
 *  org.jetbrains.jewel.ui.component.styling.LinkColors
 *  org.jetbrains.jewel.ui.component.styling.LinkStyle
 *  org.jetbrains.jewel.ui.icon.IconKey
 *  org.jetbrains.jewel.ui.icon.IntelliJIconKey
 *  org.jetbrains.jewel.ui.icons.AllIconsKeys$Status
 *  org.jetbrains.jewel.ui.painter.PainterHint
 *  org.jetbrains.jewel.ui.theme.JewelThemeKt
 */
package com.android.studio.ml.bot.agents.tools.execute;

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
import androidx.compose.foundation.shape.RoundedCornerShapeKt;
import androidx.compose.foundation.text.selection.SelectionContainerKt;
import androidx.compose.runtime.Applier;
import androidx.compose.runtime.Composable;
import androidx.compose.runtime.ComposableInferredTarget;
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
import androidx.compose.ui.draw.AlphaKt;
import androidx.compose.ui.graphics.Shape;
import androidx.compose.ui.input.pointer.PointerIcon;
import androidx.compose.ui.input.pointer.PointerIconKt;
import androidx.compose.ui.layout.MeasurePolicy;
import androidx.compose.ui.node.ComposeUiNode;
import androidx.compose.ui.platform.ClipEntry;
import androidx.compose.ui.platform.Clipboard;
import androidx.compose.ui.platform.CompositionLocalsKt;
import androidx.compose.ui.platform.TestTagKt;
import androidx.compose.ui.text.TextStyle;
import androidx.compose.ui.text.font.FontWeight;
import androidx.compose.ui.text.style.TextDecoration;
import androidx.compose.ui.text.style.TextOverflow;
import androidx.compose.ui.unit.Dp;
import androidx.compose.ui.unit.IntOffset;
import androidx.compose.ui.unit.TextUnit;
import androidx.compose.ui.window.PopupProperties;
import androidx.compose.ui.window.Popup_skikoKt;
import com.android.studio.ml.SmlBundle;
import com.android.studio.ml.bot.agents.tools.execute.ComposableSingletons$RunShellCommandToolCallKt;
import com.android.studio.ml.bot.agents.tools.execute.ComposeTerminalWidgetKt;
import com.android.studio.ml.bot.agents.tools.execute.RestoredTtyConnector;
import com.android.studio.ml.bot.agents.tools.execute.ShellCommandSummarizerKt;
import com.android.studio.ml.bot.agents.tools.execute.TerminalState;
import com.android.studio.ml.bot.ui.compose.LayoutTags;
import com.android.studio.ml.bot.ui.compose.StudioBotComposeUi;
import com.android.studio.ml.bot.ui.compose.components.KnownIconKt;
import com.android.studio.ml.bot.ui.compose.components.agent.ToolIconAndTitleUiKt;
import com.android.studio.ml.bot.ui.compose.timeline.messages.OutlinedToolCallUiKt;
import com.android.studio.ml.bot.ui.compose.timeline.querybox.TooltipContainerKt;
import com.google.aiplugin.agents.BasicToolIcon;
import com.google.aiplugin.agents.ToolStateWithApproval;
import com.google.aiplugin.agents.tools.UserApprovalProvider;
import com.google.aiplugin.agents.tools.execute.ExitCodeInfo;
import com.google.aiplugin.agents.tools.execute.RunShellStateProvider;
import com.google.aiplugin.agents.tools.execute.Status;
import com.google.studiobot.agentsdk.permissions.ExecutePermission;
import com.google.studiobot.ui.trajectory.TrajectoryUiKt;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.util.Disposer;
import com.jediterm.terminal.TtyConnector;
import icons.SmlIconsCompose;
import java.awt.datatransfer.StringSelection;
import java.time.Duration;
import java.time.Instant;
import java.util.Map;
import kotlin.Metadata;
import kotlin.NoWhenBranchMatchedException;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;
import kotlin.coroutines.EmptyCoroutineContext;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.functions.Function4;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.text.StringsKt;
import kotlin.time.DurationKt;
import kotlin.time.DurationUnit;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.DelayKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.jetbrains.jewel.foundation.theme.JewelTheme;
import org.jetbrains.jewel.markdown.MarkdownKt;
import org.jetbrains.jewel.ui.Orientation;
import org.jetbrains.jewel.ui.OutlineKt;
import org.jetbrains.jewel.ui.TypographyKt;
import org.jetbrains.jewel.ui.component.CircularProgressIndicatorKt;
import org.jetbrains.jewel.ui.component.DividerKt;
import org.jetbrains.jewel.ui.component.IconButtonKt;
import org.jetbrains.jewel.ui.component.IconKt;
import org.jetbrains.jewel.ui.component.InfoTextKt;
import org.jetbrains.jewel.ui.component.LinkKt;
import org.jetbrains.jewel.ui.component.TextKt;
import org.jetbrains.jewel.ui.component.styling.IconButtonStyle;
import org.jetbrains.jewel.ui.component.styling.LinkColors;
import org.jetbrains.jewel.ui.component.styling.LinkStyle;
import org.jetbrains.jewel.ui.icon.IconKey;
import org.jetbrains.jewel.ui.icon.IntelliJIconKey;
import org.jetbrains.jewel.ui.icons.AllIconsKeys;
import org.jetbrains.jewel.ui.painter.PainterHint;
import org.jetbrains.jewel.ui.theme.JewelThemeKt;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000\u008c\u0001\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\b\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0007\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\u001a\f\u0010\u0002\u001a\u00020\u0003*\u00020\u0004H\u0000\u001a+\u0010\u0005\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\u00042\b\b\u0002\u0010\b\u001a\u00020\t2\n\b\u0002\u0010\n\u001a\u0004\u0018\u00010\u000bH\u0001\u00a2\u0006\u0002\u0010\f\u001a\u0015\u0010\r\u001a\u00020\u00032\u0006\u0010\u0007\u001a\u00020\u0004H\u0003\u00a2\u0006\u0002\u0010\u000e\u001a)\u0010\u000f\u001a\u00020\u00062\b\u0010\n\u001a\u0004\u0018\u00010\u000b2\u0006\u0010\u0007\u001a\u00020\u00102\b\b\u0002\u0010\b\u001a\u00020\tH\u0003\u00a2\u0006\u0002\u0010\u0011\u001a)\u0010\u0012\u001a\u00020\u00062\b\u0010\n\u001a\u0004\u0018\u00010\u000b2\u0006\u0010\u0007\u001a\u00020\u00132\b\b\u0002\u0010\b\u001a\u00020\tH\u0003\u00a2\u0006\u0002\u0010\u0014\u001ao\u0010\u0015\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\u00042\b\u0010\u0016\u001a\u0004\u0018\u00010\u00172\u0006\u0010\u0018\u001a\u00020\u00192\b\b\u0002\u0010\b\u001a\u00020\t2\u0012\u0010\u001a\u001a\u000e\u0012\u0004\u0012\u00020\u0019\u0012\u0004\u0012\u00020\u00060\u001b2\u0015\b\u0002\u0010\u001c\u001a\u000f\u0012\u0004\u0012\u00020\u0006\u0018\u00010\u001d\u00a2\u0006\u0002\b\u001e2\u0011\u0010\u001f\u001a\r\u0012\u0004\u0012\u00020\u00060\u001d\u00a2\u0006\u0002\b\u001eH\u0003\u00a2\u0006\u0002\u0010 \u001a'\u0010!\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\u00042\u0006\u0010\u0018\u001a\u00020\u00192\b\b\u0002\u0010\b\u001a\u00020\tH\u0003\u00a2\u0006\u0002\u0010\"\u001a\u0015\u0010#\u001a\u00020\u00062\u0006\u0010$\u001a\u00020\u0001H\u0003\u00a2\u0006\u0002\u0010%\u001a\r\u0010&\u001a\u00020'H\u0003\u00a2\u0006\u0002\u0010(\u001a1\u0010)\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\u00042\b\u0010*\u001a\u0004\u0018\u00010+2\b\u0010,\u001a\u0004\u0018\u00010\u00012\u0006\u0010-\u001a\u00020\u0003H\u0003\u00a2\u0006\u0002\u0010.\u001a \u0010/\u001a\u00020\u00012\u0006\u0010$\u001a\u00020\u00012\u0006\u00100\u001a\u00020\u00012\u0006\u0010-\u001a\u00020\u0003H\u0000\"\u000e\u0010\u0000\u001a\u00020\u0001X\u0082T\u00a2\u0006\u0002\n\u0000\u00a8\u00061\u00b2\u0006\n\u00102\u001a\u000203X\u008a\u0084\u0002\u00b2\u0006\n\u00104\u001a\u000203X\u008a\u0084\u0002\u00b2\u0006\n\u00105\u001a\u000206X\u008a\u0084\u0002\u00b2\u0006\f\u00107\u001a\u0004\u0018\u00010\u0001X\u008a\u008e\u0002\u00b2\u0006\n\u00108\u001a\u00020\u0019X\u008a\u008e\u0002\u00b2\u0006\n\u00109\u001a\u00020\u0019X\u008a\u008e\u0002\u00b2\u0006\f\u0010:\u001a\u0004\u0018\u00010;X\u008a\u0084\u0002\u00b2\u0006\n\u00108\u001a\u00020\u0019X\u008a\u008e\u0002\u00b2\u0006\n\u00102\u001a\u000203X\u008a\u0084\u0002\u00b2\u0006\n\u00105\u001a\u000206X\u008a\u0084\u0002\u00b2\u0006\f\u0010<\u001a\u0004\u0018\u00010\u0001X\u008a\u0084\u0002\u00b2\u0006\f\u0010=\u001a\u0004\u0018\u00010>X\u008a\u0084\u0002\u00b2\u0006\u0012\u0010?\u001a\n A*\u0004\u0018\u00010@0@X\u008a\u008e\u0002\u00b2\u0006\n\u0010B\u001a\u00020\u0019X\u008a\u008e\u0002"}, d2={"TERMINAL_STATE_KEY", "", "getOrCreateTerminalState", "Lcom/android/studio/ml/bot/agents/tools/execute/TerminalState;", "Lcom/google/aiplugin/agents/tools/execute/RunShellStateProvider;", "RunShellCommandToolCall", "", "toolHandler", "modifier", "Landroidx/compose/ui/Modifier;", "chunkTag", "Lcom/android/studio/ml/bot/ui/compose/LayoutTags$Timeline$Content$History$Message$ChunkWithIndex;", "(Lcom/google/aiplugin/agents/tools/execute/RunShellStateProvider;Landroidx/compose/ui/Modifier;Lcom/android/studio/ml/bot/ui/compose/LayoutTags$Timeline$Content$History$Message$ChunkWithIndex;Landroidx/compose/runtime/Composer;II)V", "rememberTerminalState", "(Lcom/google/aiplugin/agents/tools/execute/RunShellStateProvider;Landroidx/compose/runtime/Composer;I)Lcom/android/studio/ml/bot/agents/tools/execute/TerminalState;", "ActiveRunShellCommandToolCall", "Lcom/google/aiplugin/agents/tools/execute/RunShellStateProvider$Active;", "(Lcom/android/studio/ml/bot/ui/compose/LayoutTags$Timeline$Content$History$Message$ChunkWithIndex;Lcom/google/aiplugin/agents/tools/execute/RunShellStateProvider$Active;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;II)V", "RestoredRunShellCommandToolCall", "Lcom/google/aiplugin/agents/tools/execute/RunShellStateProvider$Restored;", "(Lcom/android/studio/ml/bot/ui/compose/LayoutTags$Timeline$Content$History$Message$ChunkWithIndex;Lcom/google/aiplugin/agents/tools/execute/RunShellStateProvider$Restored;Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;II)V", "ShellCommandOutlinedToolCall", "toolCallTag", "Lcom/android/studio/ml/bot/ui/compose/LayoutTags$Timeline$Content$History$Message$ChunkWithIndex$ToolCall;", "isCollapsed", "", "onCollapsedChange", "Lkotlin/Function1;", "extraAction", "Lkotlin/Function0;", "Landroidx/compose/runtime/Composable;", "toolContent", "(Lcom/google/aiplugin/agents/tools/execute/RunShellStateProvider;Lcom/android/studio/ml/bot/ui/compose/LayoutTags$Timeline$Content$History$Message$ChunkWithIndex$ToolCall;ZLandroidx/compose/ui/Modifier;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function2;Lkotlin/jvm/functions/Function2;Landroidx/compose/runtime/Composer;II)V", "ShellCommandHeader", "(Lcom/google/aiplugin/agents/tools/execute/RunShellStateProvider;ZLandroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;II)V", "ExpandedShellCommandText", "command", "(Ljava/lang/String;Landroidx/compose/runtime/Composer;I)V", "rememberShellToolLinkStyle", "Lorg/jetbrains/jewel/ui/component/styling/LinkStyle;", "(Landroidx/compose/runtime/Composer;I)Lorg/jetbrains/jewel/ui/component/styling/LinkStyle;", "ShellCommandBottomBar", "startTime", "Ljava/time/Instant;", "approvalRationale", "terminalState", "(Lcom/google/aiplugin/agents/tools/execute/RunShellStateProvider;Ljava/time/Instant;Ljava/lang/String;Lcom/android/studio/ml/bot/agents/tools/execute/TerminalState;Landroidx/compose/runtime/Composer;I)V", "generateCopyText", "directory", "aiplugin.core.aicore", "status", "Lcom/google/aiplugin/agents/tools/execute/Status;", "currentStatus", "handlerState", "Lcom/google/aiplugin/agents/ToolStateWithApproval;", "statusMessage", "isBodyCollapsed", "hasUserControlledCollapsedState", "ttyConnector", "Lcom/jediterm/terminal/TtyConnector;", "exitCode", "exitCodeInfo", "Lcom/google/aiplugin/agents/tools/execute/ExitCodeInfo;", "elapsedTime", "Ljava/time/Duration;", "kotlin.jvm.PlatformType", "expanded"})
@SourceDebugExtension(value={"SMAP\nRunShellCommandToolCall.kt\nKotlin\n*S Kotlin\n*F\n+ 1 RunShellCommandToolCall.kt\ncom/android/studio/ml/bot/agents/tools/execute/RunShellCommandToolCallKt\n+ 2 CompositionLocal.kt\nandroidx/compose/runtime/CompositionLocal\n+ 3 Composer.kt\nandroidx/compose/runtime/ComposerKt\n+ 4 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 5 Dp.kt\nandroidx/compose/ui/unit/DpKt\n+ 6 Column.kt\nandroidx/compose/foundation/layout/ColumnKt\n+ 7 Layout.kt\nandroidx/compose/ui/layout/LayoutKt\n+ 8 Composables.kt\nandroidx/compose/runtime/ComposablesKt\n+ 9 ModifierExtensions.kt\norg/jetbrains/jewel/foundation/modifier/ModifierExtensionsKt\n+ 10 Row.kt\nandroidx/compose/foundation/layout/RowKt\n+ 11 Effects.kt\nandroidx/compose/runtime/EffectsKt\n+ 12 Effects.kt\nandroidx/compose/runtime/EffectsKt$rememberCoroutineScope$1\n+ 13 Box.kt\nandroidx/compose/foundation/layout/BoxKt\n+ 14 IntOffset.kt\nandroidx/compose/ui/unit/IntOffsetKt\n+ 15 InlineClassHelper.kt\nandroidx/compose/ui/util/InlineClassHelperKt\n+ 16 SnapshotState.kt\nandroidx/compose/runtime/SnapshotStateKt__SnapshotStateKt\n+ 17 Effects.kt\nandroidx/compose/runtime/DisposableEffectScope\n*L\n1#1,668:1\n75#2:669\n75#2:872\n1128#3,6:670\n1128#3,6:676\n1128#3,6:682\n1128#3,6:688\n1128#3,6:694\n1128#3,6:701\n1128#3,6:739\n1128#3,6:750\n1128#3,6:756\n1128#3,6:762\n1128#3,6:769\n1128#3,6:839\n1128#3,6:853\n1128#3,6:860\n1128#3,6:866\n1128#3,3:880\n1131#3,3:884\n1128#3,6:887\n1128#3,6:983\n1128#3,6:1022\n1128#3,6:1030\n1128#3,6:1082\n1128#3,6:1177\n1128#3,6:1253\n1128#3,6:1398\n1#4:700\n122#5:707\n122#5:745\n122#5:775\n122#5:804\n122#5:805\n122#5:859\n122#5:893\n122#5:922\n122#5:1048\n122#5:1088\n122#5:1122\n122#5:1174\n122#5:1175\n122#5:1176\n122#5:1220\n122#5:1263\n122#5:1316\n122#5:1357\n122#5:1358\n87#6:708\n85#6,8:709\n94#6:749\n87#6:1187\n83#6,10:1188\n94#6:1267\n87#6:1283\n83#6,10:1284\n94#6:1356\n87#6:1359\n84#6,9:1360\n94#6:1394\n81#7,6:717\n88#7,6:732\n96#7:748\n81#7,6:782\n88#7,6:797\n81#7,6:817\n88#7,6:832\n96#7:847\n96#7:851\n81#7,6:900\n88#7,6:915\n81#7,6:929\n88#7,6:944\n81#7,6:961\n88#7,6:976\n81#7,6:1000\n88#7,6:1015\n96#7:1038\n96#7:1042\n96#7:1046\n81#7,6:1060\n88#7,6:1075\n81#7,6:1100\n88#7,6:1115\n96#7:1125\n96#7:1129\n96#7:1133\n81#7,6:1152\n88#7,6:1167\n96#7:1185\n81#7,6:1198\n88#7,6:1213\n81#7,6:1231\n88#7,6:1246\n96#7:1261\n96#7:1266\n81#7,6:1294\n88#7,6:1309\n81#7,6:1327\n88#7,6:1342\n96#7:1351\n96#7:1355\n81#7,6:1369\n88#7,6:1384\n96#7:1393\n391#8,9:723\n400#8:738\n401#8,2:746\n391#8,9:788\n400#8:803\n391#8,9:823\n400#8:838\n401#8,2:845\n401#8,2:849\n391#8,9:906\n400#8:921\n391#8,9:935\n400#8:950\n391#8,9:967\n400#8:982\n391#8,9:1006\n400#8:1021\n401#8,2:1036\n401#8,2:1040\n401#8,2:1044\n391#8,9:1066\n400#8:1081\n391#8,9:1106\n400#8:1121\n401#8,2:1123\n401#8,2:1127\n401#8,2:1131\n391#8,9:1158\n400#8:1173\n401#8,2:1183\n391#8,9:1204\n400#8:1219\n391#8,9:1237\n400#8:1252\n401#8,2:1259\n401#8,2:1264\n391#8,9:1300\n400#8:1315\n391#8,9:1333\n400#8,3:1348\n401#8,2:1353\n391#8,9:1375\n400#8,3:1390\n10#9:768\n99#10,6:776\n99#10:806\n95#10,10:807\n106#10:848\n106#10:852\n99#10,6:894\n99#10,6:923\n99#10:951\n96#10,9:952\n106#10:1043\n106#10:1047\n99#10:1049\n95#10,10:1050\n99#10:1089\n95#10,10:1090\n106#10:1126\n106#10:1130\n106#10:1134\n99#10:1141\n95#10,10:1142\n106#10:1186\n599#11:873\n596#11,6:874\n597#12:883\n70#13:989\n66#13,10:990\n77#13:1039\n70#13:1221\n67#13,9:1222\n77#13:1262\n70#13:1317\n67#13,9:1318\n77#13:1352\n32#14:1028\n80#15:1029\n85#16:1135\n85#16:1268\n85#16:1269\n85#16:1270\n117#16,2:1271\n85#16:1273\n117#16,2:1274\n85#16:1276\n117#16,2:1277\n85#16:1279\n85#16:1280\n117#16,2:1281\n85#16:1395\n117#16,2:1396\n85#16:1404\n85#16:1405\n85#16:1406\n85#16:1407\n85#16:1408\n117#16,2:1409\n66#17,5:1136\n*S KotlinDebug\n*F\n+ 1 RunShellCommandToolCall.kt\ncom/android/studio/ml/bot/agents/tools/execute/RunShellCommandToolCallKt\n*L\n172#1:669\n488#1:872\n173#1:670,6\n198#1:676,6\n199#1:682,6\n200#1:688,6\n202#1:694,6\n216#1:701,6\n250#1:739,6\n341#1:750,6\n344#1:756,6\n358#1:762,6\n404#1:769,6\n427#1:839,6\n441#1:853,6\n457#1:860,6\n487#1:866,6\n489#1:880,3\n489#1:884,3\n492#1:887,6\n538#1:983,6\n551#1:1022,6\n557#1:1030,6\n593#1:1082,6\n242#1:1177,6\n259#1:1253,6\n577#1:1398,6\n224#1:707\n289#1:745\n413#1:775\n414#1:804\n415#1:805\n448#1:859\n501#1:893\n508#1:922\n571#1:1048\n599#1:1088\n611#1:1122\n233#1:1174\n237#1:1175\n241#1:1176\n258#1:1220\n270#1:1263\n362#1:1316\n390#1:1357\n562#1:1358\n224#1:708\n224#1:709,8\n224#1:749\n255#1:1187\n255#1:1188,10\n255#1:1267\n360#1:1283\n360#1:1284,10\n360#1:1356\n562#1:1359\n562#1:1360,9\n562#1:1394\n224#1:717,6\n224#1:732,6\n224#1:748\n413#1:782,6\n413#1:797,6\n415#1:817,6\n415#1:832,6\n415#1:847\n413#1:851\n500#1:900,6\n500#1:915,6\n505#1:929,6\n505#1:944,6\n537#1:961,6\n537#1:976,6\n547#1:1000,6\n547#1:1015,6\n547#1:1038\n537#1:1042\n505#1:1046\n571#1:1060,6\n571#1:1075,6\n599#1:1100,6\n599#1:1115,6\n599#1:1125\n571#1:1129\n500#1:1133\n230#1:1152,6\n230#1:1167,6\n230#1:1185\n255#1:1198,6\n255#1:1213,6\n258#1:1231,6\n258#1:1246,6\n258#1:1261\n255#1:1266\n360#1:1294,6\n360#1:1309,6\n362#1:1327,6\n362#1:1342,6\n362#1:1351\n360#1:1355\n562#1:1369,6\n562#1:1384,6\n562#1:1393\n224#1:723,9\n224#1:738\n224#1:746,2\n413#1:788,9\n413#1:803\n415#1:823,9\n415#1:838\n415#1:845,2\n413#1:849,2\n500#1:906,9\n500#1:921\n505#1:935,9\n505#1:950\n537#1:967,9\n537#1:982\n547#1:1006,9\n547#1:1021\n547#1:1036,2\n537#1:1040,2\n505#1:1044,2\n571#1:1066,9\n571#1:1081\n599#1:1106,9\n599#1:1121\n599#1:1123,2\n571#1:1127,2\n500#1:1131,2\n230#1:1158,9\n230#1:1173\n230#1:1183,2\n255#1:1204,9\n255#1:1219\n258#1:1237,9\n258#1:1252\n258#1:1259,2\n255#1:1264,2\n360#1:1300,9\n360#1:1315\n362#1:1333,9\n362#1:1348,3\n360#1:1353,2\n562#1:1375,9\n562#1:1390,3\n394#1:768\n413#1:776,6\n415#1:806\n415#1:807,10\n415#1:848\n413#1:852\n500#1:894,6\n505#1:923,6\n537#1:951\n537#1:952,9\n537#1:1043\n505#1:1047\n571#1:1049\n571#1:1050,10\n599#1:1089\n599#1:1090,10\n599#1:1126\n571#1:1130\n500#1:1134\n230#1:1141\n230#1:1142,10\n230#1:1186\n489#1:873\n489#1:874,6\n489#1:883\n547#1:989\n547#1:990,10\n547#1:1039\n258#1:1221\n258#1:1222,9\n258#1:1262\n362#1:1317\n362#1:1318,9\n362#1:1352\n558#1:1028\n558#1:1029\n154#1:1135\n195#1:1268\n196#1:1269\n198#1:1270\n198#1:1271,2\n199#1:1273\n199#1:1274,2\n200#1:1276\n200#1:1277,2\n213#1:1279\n341#1:1280\n341#1:1281,2\n538#1:1395\n538#1:1396,2\n482#1:1404\n483#1:1405\n485#1:1406\n486#1:1407\n487#1:1408\n487#1:1409,2\n219#1:1136,5\n*E\n"})
public final class RunShellCommandToolCallKt {
    @NotNull
    private static final String TERMINAL_STATE_KEY = "com.android.studio.ml.terminalState.v2";

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    @NotNull
    public static final TerminalState getOrCreateTerminalState(@NotNull RunShellStateProvider $this$getOrCreateTerminalState) {
        Intrinsics.checkNotNullParameter((Object)$this$getOrCreateTerminalState, (String)"<this>");
        Map<String, Object> map2 = $this$getOrCreateTerminalState.getUiState();
        synchronized (map2) {
            Object object;
            block6: {
                TerminalState state2;
                boolean bl = false;
                object = $this$getOrCreateTerminalState.getUiState().get(TERMINAL_STATE_KEY);
                TerminalState terminalState = state2 = object instanceof TerminalState ? (TerminalState)object : null;
                if (state2 == null || state2.isClosed()) break block6;
                if ($this$getOrCreateTerminalState instanceof RunShellStateProvider.Restored && ((CharSequence)((RunShellStateProvider.Restored)$this$getOrCreateTerminalState).getOutput()).length() > 0 && !state2.isConnected()) {
                    state2.connect(new RestoredTtyConnector(((RunShellStateProvider.Restored)$this$getOrCreateTerminalState).getOutput()));
                }
                TerminalState terminalState2 = state2;
                return terminalState2;
            }
            TerminalState newState = new TerminalState(150, 24);
            $this$getOrCreateTerminalState.getUiState().put(TERMINAL_STATE_KEY, newState);
            if ($this$getOrCreateTerminalState instanceof RunShellStateProvider.Restored && ((CharSequence)((RunShellStateProvider.Restored)$this$getOrCreateTerminalState).getOutput()).length() > 0) {
                newState.connect(new RestoredTtyConnector(((RunShellStateProvider.Restored)$this$getOrCreateTerminalState).getOutput()));
            }
            Object object2 = object;
            return object2;
        }
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    public static final void RunShellCommandToolCall(@NotNull RunShellStateProvider toolHandler, @Nullable Modifier modifier, @Nullable LayoutTags.Timeline.Content.History.Message.ChunkWithIndex chunkTag, @Nullable Composer $composer, int $changed, int n) {
        block15: {
            Intrinsics.checkNotNullParameter((Object)toolHandler, (String)"toolHandler");
            $composer = $composer.startRestartGroup(2013030999);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changedInstance((Object)toolHandler) ? 4 : 2;
            }
            if ((n & 2) != 0) {
                $dirty |= 0x30;
            } else if (($changed & 0x30) == 0) {
                $dirty |= $composer.changed((Object)modifier) ? 32 : 16;
            }
            if ((n & 4) != 0) {
                $dirty |= 0x180;
            } else if (($changed & 0x180) == 0) {
                $dirty |= $composer.changedInstance((Object)chunkTag) ? 256 : 128;
            }
            if ($composer.shouldExecute(($dirty & 0x93) != 146, $dirty & 1)) {
                if ((n & 2) != 0) {
                    modifier = (Modifier)Modifier.Companion;
                }
                if ((n & 4) != 0) {
                    chunkTag = null;
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)2013030999, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.RunShellCommandToolCall (RunShellCommandToolCall.kt:152)");
                }
                State status$delegate = SnapshotStateKt.collectAsState(toolHandler.getStatus(), null, (Composer)$composer, (int)0, (int)1);
                if (toolHandler.isRestored() && RunShellCommandToolCallKt.RunShellCommandToolCall$lambda$0((State<? extends Status>)status$delegate) != Status.Waiting && RunShellCommandToolCallKt.RunShellCommandToolCall$lambda$0((State<? extends Status>)status$delegate) != Status.Unknown) {
                    $composer.startReplaceGroup(1787529405);
                    RunShellCommandToolCallKt.RestoredRunShellCommandToolCall(chunkTag, (RunShellStateProvider.Restored)toolHandler, modifier, $composer, 0xE & $dirty >> 6 | 0x70 & $dirty << 3 | 0x380 & $dirty << 3, 0);
                    $composer.endReplaceGroup();
                } else {
                    $composer.startReplaceGroup(1787534297);
                    RunShellCommandToolCallKt.ActiveRunShellCommandToolCall(chunkTag, (RunShellStateProvider.Active)toolHandler, modifier, $composer, 0xE & $dirty >> 6 | 0x70 & $dirty << 3 | 0x380 & $dirty << 3, 0);
                    $composer.endReplaceGroup();
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block15;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallKt.RunShellCommandToolCall$lambda$1(toolHandler, modifier, chunkTag, $changed, n, arg_0, arg_1));
        }
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    private static final TerminalState rememberTerminalState(RunShellStateProvider toolHandler, Composer $composer, int $changed) {
        Object object;
        void $this$cache$iv;
        void this_$iv;
        Composer $composer$iv;
        if (ComposerKt.isTraceInProgress()) {
            ComposerKt.traceEventStart((int)2143189726, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.rememberTerminalState (RunShellCommandToolCall.kt:169)");
        }
        Object object2 = (CompositionLocal)TrajectoryUiKt.getLocalHistoryDisposable();
        Composer composer = $composer;
        boolean $changed$iv = false;
        boolean $i$f$getCurrent = false;
        ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)2023513938, (String)"CC(<get-current>):CompositionLocal.kt#9igjgp");
        Object object3 = $composer$iv.consume((CompositionLocal)this_$iv);
        ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
        Disposable historyDisposable = (Disposable)object3;
        $composer$iv = $composer;
        boolean invalid$iv = $composer.changed((Object)toolHandler);
        boolean $i$f$cache = false;
        Object it$iv = $this$cache$iv.rememberedValue();
        boolean bl = false;
        if (invalid$iv || it$iv == Composer.Companion.getEmpty()) {
            TerminalState terminalState;
            boolean bl2 = false;
            TerminalState state2 = terminalState = RunShellCommandToolCallKt.getOrCreateTerminalState(toolHandler);
            boolean bl3 = false;
            Disposer.register((Disposable)historyDisposable, (Disposable)state2);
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
    private static final void ActiveRunShellCommandToolCall(LayoutTags.Timeline.Content.History.Message.ChunkWithIndex chunkTag, RunShellStateProvider.Active toolHandler, Modifier modifier, Composer $composer, int $changed, int n) {
        block29: {
            $composer = $composer.startRestartGroup(1070825212);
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
                void $composer2;
                void $changed$iv$iv$iv;
                void measurePolicy$iv$iv;
                void $composer$iv$iv$iv;
                void $changed$iv$iv;
                void modifier$iv$iv;
                void $composer$iv$iv;
                void modifier$iv;
                void verticalArrangement$iv;
                void $composer$iv;
                Object object2;
                void $this$cache$iv2;
                LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCall;
                Object object3;
                Function2 function2;
                UserApprovalProvider.ApprovalStatus approvalStatus;
                Object object4;
                Composer $this$cache$iv3;
                Object object5;
                Object object6;
                void $this$cache$iv4;
                Object object7;
                void $this$cache$iv5;
                if ((n & 4) != 0) {
                    modifier = (Modifier)Modifier.Companion;
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)1070825212, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.ActiveRunShellCommandToolCall (RunShellCommandToolCall.kt:193)");
                }
                State currentStatus$delegate = SnapshotStateKt.collectAsState(toolHandler.getStatus(), null, (Composer)$composer, (int)0, (int)1);
                State handlerState$delegate = SnapshotStateKt.collectAsState(toolHandler.getState(), null, (Composer)$composer, (int)0, (int)1);
                UserApprovalProvider.ApprovalStatus approval = RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$1((State<? extends ToolStateWithApproval>)handlerState$delegate).getApprovalStatus();
                Composer composer = $composer;
                boolean bl = false;
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv5.rememberedValue();
                boolean bl2 = false;
                if (it$iv == Composer.Companion.getEmpty()) {
                    boolean bl3 = false;
                    MutableState value$iv = SnapshotStateKt.mutableStateOf$default(null, null, (int)2, null);
                    $this$cache$iv5.updateRememberedValue((Object)value$iv);
                    object7 = value$iv;
                } else {
                    object7 = it$iv;
                }
                MutableState statusMessage$delegate = (MutableState)object7;
                Object[] objectArray = new Object[]{};
                Composer invalid$iv2 = $composer;
                $i$f$cache = false;
                boolean $i$f$cache2 = false;
                Object it$iv2 = $this$cache$iv4.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (it$iv2 == Composer.Companion.getEmpty()) {
                    object6 = objectArray;
                    boolean bl4 = false;
                    objectArray = object6;
                    Function0 value$iv = RunShellCommandToolCallKt::ActiveRunShellCommandToolCall$lambda$5$0;
                    $this$cache$iv4.updateRememberedValue((Object)value$iv);
                    object5 = value$iv;
                } else {
                    object5 = it$iv2;
                }
                MutableState isBodyCollapsed$delegate = (MutableState)RememberSaveableKt.rememberSaveable((Object[])objectArray, (Function0)((Function0)object5), (Composer)$composer, (int)48);
                Object[] objectArray2 = new Object[]{};
                Composer invalid$iv3 = $composer;
                $i$f$cache2 = false;
                boolean $i$f$cache3 = false;
                Object it$iv3 = $this$cache$iv3.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (it$iv3 == Composer.Companion.getEmpty()) {
                    object6 = objectArray2;
                    boolean bl5 = false;
                    objectArray2 = object6;
                    Function0 value$iv = RunShellCommandToolCallKt::ActiveRunShellCommandToolCall$lambda$8$0;
                    $this$cache$iv3.updateRememberedValue((Object)value$iv);
                    object4 = value$iv;
                } else {
                    object4 = it$iv3;
                }
                MutableState hasUserControlledCollapsedState$delegate = (MutableState)RememberSaveableKt.rememberSaveable((Object[])objectArray2, (Function0)((Function0)object4), (Composer)$composer, (int)48);
                Object object8 = RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$0((State<? extends Status>)currentStatus$delegate);
                UserApprovalProvider.ApprovalStatus approvalStatus2 = approval;
                $this$cache$iv3 = $composer;
                boolean invalid$iv4 = $composer.changedInstance((Object)approval) | $composer.changed((Object)currentStatus$delegate) | $composer.changed((Object)hasUserControlledCollapsedState$delegate) | $composer.changed((Object)isBodyCollapsed$delegate);
                $i$f$cache3 = false;
                it$iv3 = $this$cache$iv3.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (invalid$iv4 || it$iv3 == Composer.Companion.getEmpty()) {
                    approvalStatus = approvalStatus2;
                    object6 = object8;
                    boolean bl6 = false;
                    function2 = (Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(approval, (State<? extends Status>)currentStatus$delegate, (MutableState<Boolean>)hasUserControlledCollapsedState$delegate, (MutableState<Boolean>)isBodyCollapsed$delegate, null){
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
                                    if (!isApproved || RunShellCommandToolCallKt.access$ActiveRunShellCommandToolCall$lambda$0(this.$currentStatus$delegate) != Status.Waiting) ** GOTO lbl18
                                    this.label = 1;
                                    v1 = DelayKt.delay-VtjQ1oo((long)DurationKt.toDuration((int)5, (DurationUnit)DurationUnit.SECONDS), (Continuation)((Continuation)this));
                                    if (v1 == var3_2) {
                                        return var3_2;
                                    }
                                    ** GOTO lbl16
                                }
                                case 1: {
                                    ResultKt.throwOnFailure((Object)$result);
                                    v1 = $result;
lbl16:
                                    // 2 sources

                                    if (!RunShellCommandToolCallKt.access$ActiveRunShellCommandToolCall$lambda$9(this.$hasUserControlledCollapsedState$delegate)) {
                                        RunShellCommandToolCallKt.access$ActiveRunShellCommandToolCall$lambda$7(this.$isBodyCollapsed$delegate, false);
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
                    object8 = object6;
                    approvalStatus2 = approvalStatus;
                    Function2 value$iv = function2;
                    $this$cache$iv3.updateRememberedValue((Object)value$iv);
                    object3 = value$iv;
                } else {
                    object3 = it$iv3;
                }
                EffectsKt.LaunchedEffect((Object)object8, (Object)approvalStatus2, (Function2)((Function2)object3), (Composer)$composer, (int)0);
                LayoutTags.Timeline.Content.History.Message.ChunkWithIndex chunkWithIndex = chunkTag;
                if (chunkWithIndex != null) {
                    LayoutTags.Timeline.Content.History.Message.ChunkWithIndex it = chunkWithIndex;
                    boolean bl7 = false;
                    toolCall = new LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall(it);
                } else {
                    toolCall = null;
                }
                LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCallTag = toolCall;
                State ttyConnector$delegate = SnapshotStateKt.collectAsState(toolHandler.getTtyConnector(), null, (Composer)$composer, (int)0, (int)1);
                TerminalState terminalState = RunShellCommandToolCallKt.rememberTerminalState(toolHandler, $composer, 0xE & $dirty >> 3);
                Object object9 = terminalState;
                Object object10 = RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$13((State<? extends TtyConnector>)ttyConnector$delegate);
                Composer bl7 = $composer;
                boolean invalid$iv5 = $composer.changed((Object)ttyConnector$delegate) | $composer.changed((Object)terminalState);
                boolean $i$f$cache4 = false;
                Object it$iv4 = $this$cache$iv2.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (invalid$iv5 || it$iv4 == Composer.Companion.getEmpty()) {
                    approvalStatus = object10;
                    object6 = object9;
                    boolean bl8 = false;
                    function2 = arg_0 -> RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$14$0(ttyConnector$delegate, terminalState, arg_0);
                    object9 = object6;
                    object10 = approvalStatus;
                    Function2 value$iv = function2;
                    $this$cache$iv2.updateRememberedValue((Object)value$iv);
                    object2 = value$iv;
                } else {
                    object2 = it$iv4;
                }
                EffectsKt.DisposableEffect((Object)object9, (Object)object10, (Function1)((Function1)object2), (Composer)$composer, (int)0);
                float toolCornerSize = StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getCornerSize($composer, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable);
                int $this$dp$iv22 = 8;
                boolean $i$f$getDp22 = false;
                Arrangement.HorizontalOrVertical horizontalOrVertical = Arrangement.INSTANCE.spacedBy-0680j_4(Dp.constructor-impl((float)$this$dp$iv22));
                Modifier $this$dp$iv22 = modifier;
                Arrangement.Vertical $i$f$getDp22 = (Arrangement.Vertical)horizontalOrVertical;
                Composer bl8 = $composer;
                int $changed$iv = 0x30 | 0xE & $dirty >> 6;
                boolean $i$f$Column = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)1341605231, (String)"CC(Column)N(modifier,verticalArrangement,horizontalAlignment,content)87@4443L61,88@4509L134:Column.kt#2w3rfo");
                Alignment.Horizontal horizontalAlignment$iv = Alignment.Companion.getStart();
                MeasurePolicy measurePolicy$iv = ColumnKt.columnMeasurePolicy((Arrangement.Vertical)verticalArrangement$iv, (Alignment.Horizontal)horizontalAlignment$iv, (Composer)$composer$iv, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
                void var25_54 = modifier$iv;
                MeasurePolicy measurePolicy = measurePolicy$iv;
                void var27_56 = $composer$iv;
                int n2 = 0x70 & $changed$iv << 3;
                boolean $i$f$Layout = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
                CompositionLocalMap localMap$iv$iv = $composer$iv$iv.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
                Function0 function0 = ComposeUiNode.Companion.getConstructor();
                void var34_63 = $composer$iv$iv;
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
                boolean bl9 = false;
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)measurePolicy$iv$iv, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)localMap$iv$iv, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)compositeKeyHash$iv$iv, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)materialized$iv$iv, (Function2)ComposeUiNode.Companion.getSetModifier());
                int n4 = 0xE & $changed$iv$iv$iv >> 6;
                void $composer$iv2 = $composer$iv$iv$iv;
                boolean bl10 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv2, (int)2093002350, (String)"C89@4557L9:Column.kt#2w3rfo");
                int n5 = 6 | 0x70 & $changed$iv >> 6;
                void var43_72 = $composer$iv2;
                ColumnScope $this$ActiveRunShellCommandToolCall_u24lambda_u2415 = (ColumnScope)ColumnScopeInstance.INSTANCE;
                boolean bl11 = false;
                Modifier modifier2 = OutlineKt.focusOutline-AGcomas((Modifier)((Modifier)Modifier.Companion), (boolean)terminalState.getDisplay().isWindowFocused(), (Shape)((Shape)RoundedCornerShapeKt.RoundedCornerShape-0680j_4((float)toolCornerSize)), null, (float)0.0f, (float)0.0f, (Composer)$composer2, (int)6, (int)28);
                boolean bl12 = RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$6((MutableState<Boolean>)isBodyCollapsed$delegate);
                RunShellStateProvider runShellStateProvider = toolHandler;
                LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCall2 = toolCallTag;
                boolean bl13 = bl12;
                Modifier modifier3 = modifier2;
                void var48_78 = $composer2;
                boolean bl14 = $composer2.changed((Object)hasUserControlledCollapsedState$delegate) | $composer2.changed((Object)isBodyCollapsed$delegate);
                boolean $i$f$cache5 = false;
                Object it$iv5 = $this$cache$iv.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (invalid$iv != false || it$iv5 == Composer.Companion.getEmpty()) {
                    Modifier modifier4 = modifier3;
                    boolean bl15 = bl13;
                    LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCall3 = toolCall2;
                    RunShellStateProvider runShellStateProvider2 = runShellStateProvider;
                    boolean bl16 = false;
                    Function1 function1 = arg_0 -> RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$15$0$0(hasUserControlledCollapsedState$delegate, isBodyCollapsed$delegate, arg_0);
                    runShellStateProvider = runShellStateProvider2;
                    toolCall2 = toolCall3;
                    bl13 = bl15;
                    modifier3 = modifier4;
                    Function1 value$iv = function1;
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv5;
                }
                RunShellCommandToolCallKt.ShellCommandOutlinedToolCall(runShellStateProvider, toolCall2, bl13, modifier3, (Function1<? super Boolean, Unit>)((Function1)object), (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-1532112159, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$15$1(toolHandler, statusMessage$delegate, currentStatus$delegate, arg_0, arg_1), (Composer)$composer2, (int)54)), (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-360903488, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$15$2(toolHandler, terminalState, ttyConnector$delegate, statusMessage$delegate, currentStatus$delegate, arg_0, arg_1), (Composer)$composer2, (int)54)), (Composer)$composer2, 0x1B0000 | 0xE & $dirty >> 3, 0);
                if (Intrinsics.areEqual((Object)approval, (Object)UserApprovalProvider.ApprovalStatus.Rejected.INSTANCE)) {
                    $composer2.startReplaceGroup(-1287453835);
                    modifier2 = AllIconsKeys.Status.FailedInProgress;
                    int $this$dp$iv = 8;
                    boolean $i$f$getDp = false;
                    Modifier modifier5 = PaddingKt.padding-qDBjuR0$default((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv), (float)0.0f, (float)0.0f, (float)0.0f, (int)14, null);
                    ToolIconAndTitleUiKt.ToolIconAndTitle((IconKey)modifier2, "User rejected running command", true, modifier5, true, (Composer)$composer2, 0x6DB6 | IntelliJIconKey.$stable, 0);
                    $composer2.endReplaceGroup();
                } else {
                    $composer2.startReplaceGroup(-1287225892);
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
            if (scopeUpdateScope == null) break block29;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$16(chunkTag, toolHandler, modifier, $changed, n, arg_0, arg_1));
        }
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final void RestoredRunShellCommandToolCall(LayoutTags.Timeline.Content.History.Message.ChunkWithIndex chunkTag, RunShellStateProvider.Restored toolHandler, Modifier modifier, Composer $composer, int $changed, int n) {
        block18: {
            $composer = $composer.startRestartGroup(-623903556);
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
                Object object4;
                Composer $this$cache$iv2;
                LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCall;
                if ((n & 4) != 0) {
                    modifier = (Modifier)Modifier.Companion;
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)-623903556, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.RestoredRunShellCommandToolCall (RunShellCommandToolCall.kt:337)");
                }
                LayoutTags.Timeline.Content.History.Message.ChunkWithIndex chunkWithIndex = chunkTag;
                if (chunkWithIndex != null) {
                    LayoutTags.Timeline.Content.History.Message.ChunkWithIndex it = chunkWithIndex;
                    boolean bl = false;
                    toolCall = new LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall(it);
                } else {
                    toolCall = null;
                }
                LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCallTag = toolCall;
                TerminalState terminalState = RunShellCommandToolCallKt.rememberTerminalState(toolHandler, $composer, 0xE & $dirty >> 3);
                Object[] objectArray = new Object[]{};
                Composer bl = $composer;
                boolean bl2 = false;
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv2.rememberedValue();
                boolean bl3 = false;
                if (it$iv == Composer.Companion.getEmpty()) {
                    object4 = objectArray;
                    boolean bl4 = false;
                    objectArray = object4;
                    Function0 value$iv = RunShellCommandToolCallKt::RestoredRunShellCommandToolCall$lambda$1$0;
                    $this$cache$iv2.updateRememberedValue((Object)value$iv);
                    object3 = value$iv;
                } else {
                    object3 = it$iv;
                }
                MutableState isBodyCollapsed$delegate = (MutableState)RememberSaveableKt.rememberSaveable((Object[])objectArray, (Function0)((Function0)object3), (Composer)$composer, (int)48);
                Object object5 = toolHandler.getOutput();
                $this$cache$iv2 = $composer;
                boolean invalid$iv2 = $composer.changedInstance((Object)toolHandler) | $composer.changed((Object)terminalState);
                $i$f$cache = false;
                it$iv = $this$cache$iv2.rememberedValue();
                bl3 = false;
                if (invalid$iv2 || it$iv == Composer.Companion.getEmpty()) {
                    object4 = object5;
                    boolean bl5 = false;
                    object5 = object4;
                    Function2 value$iv = (Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(toolHandler, terminalState, null){
                        int label;
                        final /* synthetic */ RunShellStateProvider.Restored $toolHandler;
                        final /* synthetic */ TerminalState $terminalState;
                        {
                            this.$toolHandler = $toolHandler;
                            this.$terminalState = $terminalState;
                            super(2, $completion);
                        }

                        public final Object invokeSuspend(Object object) {
                            IntrinsicsKt.getCOROUTINE_SUSPENDED();
                            switch (this.label) {
                                case 0: {
                                    ResultKt.throwOnFailure((Object)object);
                                    if (((CharSequence)this.$toolHandler.getOutput()).length() > 0 && !this.$terminalState.isConnected()) {
                                        this.$terminalState.connect(new RestoredTtyConnector(this.$toolHandler.getOutput()));
                                    }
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
                    $this$cache$iv2.updateRememberedValue((Object)value$iv);
                    object2 = value$iv;
                } else {
                    object2 = it$iv;
                }
                EffectsKt.LaunchedEffect((Object)object5, (Function2)((Function2)object2), (Composer)$composer, (int)0);
                float toolCornerSize = StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getCornerSize($composer, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable);
                Modifier modifier2 = OutlineKt.focusOutline-AGcomas((Modifier)modifier, (boolean)terminalState.getDisplay().isWindowFocused(), (Shape)((Shape)RoundedCornerShapeKt.RoundedCornerShape-0680j_4((float)toolCornerSize)), null, (float)0.0f, (float)0.0f, (Composer)$composer, (int)(0xE & $dirty >> 6), (int)28);
                boolean bl6 = RunShellCommandToolCallKt.RestoredRunShellCommandToolCall$lambda$2((MutableState<Boolean>)isBodyCollapsed$delegate);
                Object object6 = toolHandler;
                LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCall2 = toolCallTag;
                boolean bl7 = bl6;
                Modifier modifier3 = modifier2;
                it$iv = $composer;
                bl3 = $composer.changed((Object)isBodyCollapsed$delegate);
                boolean $i$f$cache2 = false;
                Object it$iv2 = $this$cache$iv.rememberedValue();
                $i$a$-let-ComposerKt$cache$1$iv = false;
                if (invalid$iv != false || it$iv2 == Composer.Companion.getEmpty()) {
                    Modifier modifier4 = modifier3;
                    boolean bl8 = bl7;
                    LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCall3 = toolCall2;
                    object4 = object6;
                    boolean bl9 = false;
                    Function1 function1 = arg_0 -> RunShellCommandToolCallKt.RestoredRunShellCommandToolCall$lambda$5$0(isBodyCollapsed$delegate, arg_0);
                    object6 = object4;
                    toolCall2 = toolCall3;
                    bl7 = bl8;
                    modifier3 = modifier4;
                    Function1 value$iv = function1;
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv2;
                }
                RunShellCommandToolCallKt.ShellCommandOutlinedToolCall((RunShellStateProvider)object6, toolCall2, bl7, modifier3, (Function1<? super Boolean, Unit>)((Function1)object), null, (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-210630986, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallKt.RestoredRunShellCommandToolCall$lambda$6(toolHandler, terminalState, arg_0, arg_1), (Composer)$composer, (int)54)), $composer, 0x1B0000 | 0xE & $dirty >> 3, 0);
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block18;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallKt.RestoredRunShellCommandToolCall$lambda$7(chunkTag, toolHandler, modifier, $changed, n, arg_0, arg_1));
        }
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableInferredTarget(scheme="[androidx.compose.ui.UiComposable[androidx.compose.ui.UiComposable][androidx.compose.ui.UiComposable]]")
    private static final void ShellCommandOutlinedToolCall(RunShellStateProvider toolHandler, LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCallTag, boolean isCollapsed, Modifier modifier, Function1<? super Boolean, Unit> onCollapsedChange, Function2<? super Composer, ? super Integer, Unit> extraAction, Function2<? super Composer, ? super Integer, Unit> toolContent, Composer $composer, int $changed, int n) {
        block19: {
            $composer = $composer.startRestartGroup(-1600363278);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changedInstance((Object)toolHandler) ? 4 : 2;
            }
            if (($changed & 0x30) == 0) {
                $dirty |= $composer.changedInstance((Object)toolCallTag) ? 32 : 16;
            }
            if (($changed & 0x180) == 0) {
                $dirty |= $composer.changed(isCollapsed) ? 256 : 128;
            }
            if ((n & 8) != 0) {
                $dirty |= 0xC00;
            } else if (($changed & 0xC00) == 0) {
                $dirty |= $composer.changed((Object)modifier) ? 2048 : 1024;
            }
            if (($changed & 0x6000) == 0) {
                $dirty |= $composer.changedInstance(onCollapsedChange) ? 16384 : 8192;
            }
            if ((n & 0x20) != 0) {
                $dirty |= 0x30000;
            } else if (($changed & 0x30000) == 0) {
                $dirty |= $composer.changedInstance(extraAction) ? 131072 : 65536;
            }
            if (($changed & 0x180000) == 0) {
                $dirty |= $composer.changedInstance(toolContent) ? 0x100000 : 524288;
            }
            if ($composer.shouldExecute(($dirty & 0x92493) != 599186, $dirty & 1)) {
                Modifier modifier2;
                if ((n & 8) != 0) {
                    modifier = (Modifier)Modifier.Companion;
                }
                if ((n & 0x20) != 0) {
                    extraAction = null;
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)-1600363278, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.ShellCommandOutlinedToolCall (RunShellCommandToolCall.kt:386)");
                }
                Function4 function4 = (Function4)ComposableLambdaKt.rememberComposableLambda((int)615013907, (boolean)true, (arg_0, arg_1, arg_2, arg_3) -> RunShellCommandToolCallKt.ShellCommandOutlinedToolCall$lambda$0(toolHandler, arg_0, arg_1, arg_2, arg_3), (Composer)$composer, (int)54);
                String string = SmlBundle.message("sml.studiobot.timeline.agent.tool.expand", new Object[0]);
                String string2 = SmlBundle.message("sml.studiobot.timeline.agent.tool.collapse", new Object[0]);
                Modifier modifier3 = modifier;
                boolean precondition$iv = toolCallTag != null;
                boolean $i$f$thenIf = false;
                if (precondition$iv) {
                    void $this$ShellCommandOutlinedToolCall_u24lambda_u241;
                    void var14_14 = $this$thenIf$iv;
                    String string3 = string2;
                    String string4 = string;
                    Function4 function42 = function4;
                    boolean bl = false;
                    LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall toolCall = toolCallTag;
                    Intrinsics.checkNotNull((Object)toolCall);
                    Modifier modifier4 = TestTagKt.testTag((Modifier)$this$ShellCommandOutlinedToolCall_u24lambda_u241, (String)toolCall.getRoot());
                    function4 = function42;
                    string = string4;
                    string2 = string3;
                    modifier2 = modifier4;
                } else {
                    modifier2 = $this$thenIf$iv;
                }
                OutlinedToolCallUiKt.OutlinedToolCallUi((Function4<? super RowScope, ? super Boolean, ? super Composer, ? super Integer, Unit>)function4, string, string2, modifier2, isCollapsed, onCollapsedChange, null, extraAction, false, null, toolContent, $composer, 6 | 0xE000 & $dirty << 6 | 0x70000 & $dirty << 3 | 0x1C00000 & $dirty << 6, 0xE & $dirty >> 18, 832);
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block19;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallKt.ShellCommandOutlinedToolCall$lambda$2(toolHandler, toolCallTag, isCollapsed, modifier, onCollapsedChange, extraAction, toolContent, $changed, n, arg_0, arg_1));
        }
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final void ShellCommandHeader(RunShellStateProvider toolHandler, boolean isCollapsed, Modifier modifier, Composer $composer, int $changed, int n) {
        block26: {
            $composer = $composer.startRestartGroup(1310397448);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changedInstance((Object)toolHandler) ? 4 : 2;
            }
            if (($changed & 0x30) == 0) {
                $dirty |= $composer.changed(isCollapsed) ? 32 : 16;
            }
            if ((n & 4) != 0) {
                $dirty |= 0x180;
            } else if (($changed & 0x180) == 0) {
                $dirty |= $composer.changed((Object)modifier) ? 256 : 128;
            }
            if ($composer.shouldExecute(($dirty & 0x93) != 146, $dirty & 1)) {
                void $composer2;
                CharSequence charSequence;
                void $changed$iv$iv$iv;
                void measurePolicy$iv$iv;
                void $composer$iv$iv$iv;
                void $changed$iv$iv;
                void modifier$iv$iv;
                void $composer$iv$iv;
                void horizontalArrangement$iv;
                void $composer$iv;
                void $composer3;
                void $changed$iv$iv$iv2;
                void measurePolicy$iv$iv2;
                void $composer$iv$iv$iv2;
                void $changed$iv$iv2;
                void modifier$iv$iv2;
                void $composer$iv$iv2;
                void modifier$iv;
                void verticalAlignment$iv;
                void horizontalArrangement$iv2;
                void $composer$iv2;
                long l2;
                Object object;
                String value$iv;
                void $this$cache$iv;
                if ((n & 4) != 0) {
                    modifier = (Modifier)Modifier.Companion;
                }
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)1310397448, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.ShellCommandHeader (RunShellCommandToolCall.kt:402)");
                }
                String string = toolHandler.getCommand();
                String string2 = toolHandler.getShell();
                Composer composer = $composer;
                boolean invalid$iv = $composer.changed((Object)string) | $composer.changed((Object)string2);
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv.rememberedValue();
                boolean bl = false;
                if (invalid$iv || it$iv == Composer.Companion.getEmpty()) {
                    boolean bl2 = false;
                    value$iv = ShellCommandSummarizerKt.getMainShellCommandNames(toolHandler.getCommand(), toolHandler.getShell());
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv;
                }
                String commandNames = (String)object;
                if (isCollapsed) {
                    $composer.startReplaceGroup(1092910744);
                    $this$cache$iv = StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getForegroundColor($composer, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable);
                    $composer.endReplaceGroup();
                    l2 = $this$cache$iv;
                } else {
                    $composer.startReplaceGroup(1092950889);
                    $this$cache$iv = JewelTheme.Companion.getGlobalColors($composer, 6).getText().getNormal-0d7_KjU();
                    $composer.endReplaceGroup();
                    l2 = $this$cache$iv;
                }
                long textColor = l2;
                TextStyle mediumTextStyle = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer, (int)6).getMedium($composer, 0);
                Alignment.Vertical vertical = Alignment.Companion.getCenterVertically();
                int $this$dp$iv22 = 4;
                boolean $i$f$getDp22 = false;
                Arrangement.HorizontalOrVertical horizontalOrVertical = Arrangement.INSTANCE.spacedBy-0680j_4(Dp.constructor-impl((float)$this$dp$iv22));
                Modifier $this$dp$iv22 = modifier;
                Arrangement.Horizontal $i$f$getDp22 = (Arrangement.Horizontal)horizontalOrVertical;
                Alignment.Vertical bl2 = vertical;
                value$iv = $composer;
                int $changed$iv = 0x1B0 | 0xE & $dirty >> 6;
                boolean $i$f$Row = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv2, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                MeasurePolicy measurePolicy$iv = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv2, (Alignment.Vertical)verticalAlignment$iv, (Composer)$composer$iv2, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
                void var20_29 = modifier$iv;
                MeasurePolicy measurePolicy = measurePolicy$iv;
                void var22_31 = $composer$iv2;
                int n2 = 0x70 & $changed$iv << 3;
                boolean $i$f$Layout = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv2, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv2, (int)0));
                CompositionLocalMap localMap$iv$iv = $composer$iv$iv2.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv2, (Modifier)modifier$iv$iv2);
                Function0 function0 = ComposeUiNode.Companion.getConstructor();
                void var29_38 = $composer$iv$iv2;
                int n3 = 6 | 0x380 & $changed$iv$iv2 << 6;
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
                boolean bl3 = false;
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)measurePolicy$iv$iv2, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)localMap$iv$iv, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)compositeKeyHash$iv$iv, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)materialized$iv$iv, (Function2)ComposeUiNode.Companion.getSetModifier());
                int n4 = 0xE & $changed$iv$iv$iv2 >> 6;
                void $composer$iv3 = $composer$iv$iv$iv2;
                boolean bl4 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv3, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                int n5 = 6 | 0x70 & $changed$iv >> 6;
                void var38_47 = $composer$iv3;
                RowScope $this$ShellCommandHeader_u24lambda_u241 = (RowScope)RowScopeInstance.INSTANCE;
                boolean bl5 = false;
                int $this$dp$iv = 16;
                boolean $i$f$getDp = false;
                KnownIconKt.KnownIcon(BasicToolIcon.SHELL.getIcon(), AlphaKt.alpha((Modifier)SizeKt.size-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv)), (float)(isCollapsed ? 0.7f : 1.0f)), null, (Composer)$composer3, 0, 4);
                int $this$dp$iv32 = 8;
                boolean $i$f$getDp3 = false;
                Arrangement.Horizontal $this$dp$iv32 = (Arrangement.Horizontal)Arrangement.INSTANCE.spacedBy-0680j_4(Dp.constructor-impl((float)$this$dp$iv32));
                void var44_56 = $composer3;
                int $changed$iv2 = 48;
                boolean $i$f$Row2 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                Modifier modifier$iv2 = (Modifier)Modifier.Companion;
                Alignment.Vertical verticalAlignment$iv2 = Alignment.Companion.getTop();
                MeasurePolicy measurePolicy$iv2 = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv, (Alignment.Vertical)verticalAlignment$iv2, (Composer)$composer$iv, (int)(0xE & $changed$iv2 >> 3 | 0x70 & $changed$iv2 >> 3));
                Modifier modifier2 = modifier$iv2;
                MeasurePolicy measurePolicy2 = measurePolicy$iv2;
                void var50_62 = $composer$iv;
                int n6 = 0x70 & $changed$iv2 << 3;
                boolean $i$f$Layout2 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv2 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
                CompositionLocalMap localMap$iv$iv2 = $composer$iv$iv.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv2 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
                Function0 function02 = ComposeUiNode.Companion.getConstructor();
                void var57_69 = $composer$iv$iv;
                int n7 = 6 | 0x380 & $changed$iv$iv << 6;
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
                int n8 = 0xE & $changed$iv$iv$iv >> 6;
                void $composer$iv4 = $composer$iv$iv$iv;
                $i$a$-Layout-RowKt$Row$1$iv = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv4, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                int n9 = 6 | 0x70 & $changed$iv2 >> 6;
                void var66_78 = $composer$iv4;
                RowScope $this$ShellCommandHeader_u24lambda_u241_u240 = (RowScope)RowScopeInstance.INSTANCE;
                boolean bl6 = false;
                CharSequence charSequence2 = toolHandler.getDescription();
                if (StringsKt.isBlank((CharSequence)charSequence2)) {
                    boolean bl7 = false;
                    charSequence = "Run terminal command";
                } else {
                    charSequence = charSequence2;
                }
                String string3 = (String)charSequence;
                int n10 = TextOverflow.Companion.getEllipsis-gIe3tQ8();
                Modifier bl7 = $this$ShellCommandHeader_u24lambda_u241_u240.weight((Modifier)Modifier.Companion, 1.0f, false);
                TextKt.Text-bAzTDeA((String)string3, (Modifier)bl7, (long)textColor, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)n10, (boolean)false, (int)1, null, (TextStyle)mediumTextStyle, (Composer)$composer2, (int)0, (int)3120, (int)22520);
                if (!StringsKt.isBlank((CharSequence)commandNames)) {
                    Object object2;
                    void $this$cache$iv2;
                    $composer2.startReplaceGroup(674670341);
                    TextStyle consoleTextStyle = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer2, (int)6).getConsoleTextStyle((Composer)$composer2, 0);
                    bl7 = $composer2;
                    boolean invalid$iv2 = $composer2.changed((Object)consoleTextStyle) | $composer2.changed((Object)mediumTextStyle);
                    boolean $i$f$cache2 = false;
                    Object it$iv2 = $this$cache$iv2.rememberedValue();
                    $i$a$-let-ComposerKt$cache$1$iv = false;
                    if (invalid$iv2 || it$iv2 == Composer.Companion.getEmpty()) {
                        boolean bl8 = false;
                        TextStyle value$iv2 = TextStyle.copy-p1EtxEg$default((TextStyle)consoleTextStyle, (long)0L, (long)mediumTextStyle.getFontSize-XSAIIZE(), null, null, null, null, null, (long)0L, null, null, null, (long)0L, null, null, null, (int)0, (int)0, (long)TextUnit.Companion.getUnspecified-XSAIIZE(), null, null, null, (int)0, (int)0, null, (int)0xFDFFFD, null);
                        $this$cache$iv2.updateRememberedValue((Object)value$iv2);
                        object2 = value$iv2;
                    } else {
                        object2 = it$iv2;
                    }
                    TextStyle commandNameTextStyle = (TextStyle)object2;
                    int n11 = TextOverflow.Companion.getEllipsis-gIe3tQ8();
                    InfoTextKt.InfoText-bAzTDeA((String)commandNames, null, (long)0L, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)n11, (boolean)false, (int)1, null, (TextStyle)commandNameTextStyle, (Composer)$composer2, (int)0, (int)3120, (int)22526);
                    $composer2.endReplaceGroup();
                } else {
                    $composer2.startReplaceGroup(675051858);
                    $composer2.endReplaceGroup();
                }
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv4);
                $composer$iv$iv$iv.endNode();
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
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
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block26;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallKt.ShellCommandHeader$lambda$2(toolHandler, isCollapsed, modifier, $changed, n, arg_0, arg_1));
        }
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final void ExpandedShellCommandText(String command, Composer $composer, int $changed) {
        block7: {
            $composer = $composer.startRestartGroup(320093078);
            int $dirty = $changed;
            if (($changed & 6) == 0) {
                $dirty |= $composer.changed((Object)command) ? 4 : 2;
            }
            if ($composer.shouldExecute(($dirty & 3) != 2, $dirty & 1)) {
                Object object;
                void $this$cache$iv;
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)320093078, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.ExpandedShellCommandText (RunShellCommandToolCall.kt:436)");
                }
                TextStyle smallStyle = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer, (int)6).getSmall($composer, 0);
                TextStyle consoleTextStyle = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer, (int)6).getConsoleTextStyle($composer, 0);
                Composer composer = $composer;
                boolean invalid$iv = $composer.changed((Object)consoleTextStyle) | $composer.changed((Object)smallStyle);
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv.rememberedValue();
                boolean bl = false;
                if (invalid$iv || it$iv == Composer.Companion.getEmpty()) {
                    boolean bl2 = false;
                    long l2 = smallStyle.getFontSize-XSAIIZE();
                    long l3 = smallStyle.getLineHeight-XSAIIZE();
                    FontWeight fontWeight = FontWeight.Companion.getBold();
                    TextStyle value$iv = TextStyle.copy-p1EtxEg$default((TextStyle)consoleTextStyle, (long)0L, (long)l2, (FontWeight)fontWeight, null, null, null, null, (long)0L, null, null, null, (long)0L, null, null, null, (int)0, (int)0, (long)l3, null, null, null, (int)0, (int)0, null, (int)0xFDFFF9, null);
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv;
                }
                TextStyle textStyle = (TextStyle)object;
                long l4 = JewelTheme.Companion.getGlobalColors($composer, 6).getText().getNormal-0d7_KjU();
                Modifier modifier = SizeKt.fillMaxWidth$default((Modifier)((Modifier)Modifier.Companion), (float)0.0f, (int)1, null);
                int $this$dp$iv = 8;
                boolean $i$f$getDp = false;
                float f = Dp.constructor-impl((float)$this$dp$iv);
                int $this$dp$iv2 = 8;
                boolean $i$f$getDp2 = false;
                float f2 = Dp.constructor-impl((float)$this$dp$iv2);
                int $this$dp$iv3 = 8;
                boolean $i$f$getDp3 = false;
                float f3 = Dp.constructor-impl((float)$this$dp$iv3);
                Modifier modifier2 = PaddingKt.padding-qDBjuR0$default((Modifier)modifier, (float)f, (float)f3, (float)f2, (float)0.0f, (int)8, null);
                TextKt.Text-bAzTDeA((String)command, (Modifier)modifier2, (long)l4, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)0, (boolean)false, (int)0, null, (TextStyle)textStyle, (Composer)$composer, (int)(0xE & $dirty), (int)0, (int)32760);
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventEnd();
                }
            } else {
                $composer.skipToGroupEnd();
            }
            ScopeUpdateScope scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope == null) break block7;
            scopeUpdateScope.updateScope((arg_0, arg_1) -> RunShellCommandToolCallKt.ExpandedShellCommandText$lambda$1(command, $changed, arg_0, arg_1));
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
            ComposerKt.traceEventStart((int)180331789, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.rememberShellToolLinkStyle (RunShellCommandToolCall.kt:452)");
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
    private static final void ShellCommandBottomBar(RunShellStateProvider toolHandler, Instant startTime, String approvalRationale, TerminalState terminalState, Composer $composer, int $changed) {
        block77: {
            ScopeUpdateScope scopeUpdateScope;
            $composer = $composer.startRestartGroup(-310949303);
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
            if (($changed & 0xC00) == 0) {
                $dirty |= $composer.changed((Object)terminalState) ? 2048 : 1024;
            }
            if ($composer.shouldExecute(($dirty & 0x493) != 1170, $dirty & 1)) {
                void $composer2;
                void $changed$iv$iv$iv;
                void measurePolicy$iv$iv;
                void $composer$iv$iv$iv;
                void $changed$iv$iv;
                void modifier$iv$iv;
                void $composer$iv$iv;
                void verticalAlignment$iv;
                void horizontalArrangement$iv;
                void $composer$iv;
                int n;
                int n2;
                void factory$iv$iv$iv;
                Modifier materialized$iv$iv;
                TextStyle textStyle;
                void $composer3;
                void $changed$iv$iv$iv2;
                void measurePolicy$iv$iv2;
                void factory$iv$iv$iv2;
                void $composer$iv$iv$iv22;
                void $changed$iv$iv2;
                MeasurePolicy modifier$iv$iv2;
                void $composer$iv$iv22;
                void modifier$iv;
                void $changed$iv;
                void verticalAlignment$iv2;
                Modifier horizontalArrangement$iv2;
                void $composer$iv2;
                void $composer4;
                void $changed$iv$iv$iv3;
                void measurePolicy$iv$iv3;
                void $composer$iv$iv$iv3;
                void $changed$iv$iv3;
                void modifier$iv$iv3;
                void $composer$iv$iv3;
                void modifier$iv2;
                void $changed$iv2;
                void verticalAlignment$iv3;
                void horizontalArrangement$iv3;
                void $composer$iv3;
                Object object;
                int n3;
                void $this$cache$iv$iv;
                void $composer$iv4;
                void this_$iv;
                Composer $composer$iv5;
                Object object2;
                Object value$iv;
                void $this$cache$iv;
                if (ComposerKt.isTraceInProgress()) {
                    ComposerKt.traceEventStart((int)-310949303, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.ShellCommandBottomBar (RunShellCommandToolCall.kt:480)");
                }
                State status$delegate = SnapshotStateKt.collectAsState(toolHandler.getStatus(), null, (Composer)$composer, (int)0, (int)1);
                State handlerState$delegate = SnapshotStateKt.collectAsState(toolHandler.getState(), null, (Composer)$composer, (int)0, (int)1);
                UserApprovalProvider.ApprovalStatus approval = RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$1((State<? extends ToolStateWithApproval>)handlerState$delegate).getApprovalStatus();
                State exitCode$delegate = SnapshotStateKt.collectAsState(toolHandler.getExitCode(), null, (Composer)$composer, (int)0, (int)1);
                State exitCodeInfo$delegate = SnapshotStateKt.collectAsState(toolHandler.getExitCodeInfo(), null, (Composer)$composer, (int)0, (int)1);
                Composer composer = $composer;
                boolean bl = false;
                boolean $i$f$cache22 = false;
                Object it$iv = $this$cache$iv.rememberedValue();
                boolean bl2 = false;
                if (it$iv == Composer.Companion.getEmpty()) {
                    boolean bl3 = false;
                    value$iv = SnapshotStateKt.mutableStateOf$default((Object)Duration.ZERO, null, (int)2, null);
                    $this$cache$iv.updateRememberedValue(value$iv);
                    object2 = value$iv;
                } else {
                    object2 = it$iv;
                }
                MutableState elapsedTime$delegate = (MutableState)object2;
                CompositionLocal invalid$iv = (CompositionLocal)CompositionLocalsKt.getLocalClipboard();
                Composer $i$f$cache22 = $composer;
                boolean $changed$iv222 = false;
                boolean $i$f$getCurrent = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv5, (int)2023513938, (String)"CC(<get-current>):CompositionLocal.kt#9igjgp");
                value$iv = $composer$iv5.consume((CompositionLocal)this_$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv5);
                Clipboard clipboard = (Clipboard)value$iv;
                Composer $changed$iv222 = $composer;
                $i$f$getCurrent = false;
                boolean $i$f$rememberCoroutineScope = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv4, (int)773894976, (String)"CC(rememberCoroutineScope)N(getContext)600@27430L68:Effects.kt#9igjgp");
                void composer$iv = $composer$iv4;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv4, (int)683736516, (String)"CC(remember):Effects.kt#9igjgp");
                void var20_36 = $composer$iv4;
                boolean invalid$iv$iv = false;
                boolean $i$f$cache32 = false;
                Object it$iv$iv = $this$cache$iv$iv.rememberedValue();
                boolean $i$a$-let-ComposerKt$cache$1$iv$iv22 = false;
                if (it$iv$iv == Composer.Companion.getEmpty()) {
                    n3 = 0;
                    boolean bl4 = false;
                    CoroutineScope value$iv$iv = EffectsKt.createCompositionCoroutineScope((CoroutineContext)((CoroutineContext)EmptyCoroutineContext.INSTANCE), (Composer)composer$iv);
                    $this$cache$iv$iv.updateRememberedValue((Object)value$iv$iv);
                    object = value$iv$iv;
                } else {
                    object = it$iv$iv;
                }
                CoroutineScope coroutineScope = (CoroutineScope)object;
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv4);
                CoroutineScope coroutineScope2 = coroutineScope;
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv4);
                CoroutineScope coroutineScope3 = coroutineScope2;
                if (startTime != null && RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$0((State<? extends Status>)status$delegate) == Status.Waiting) {
                    Object object3;
                    void $this$cache$iv2;
                    $composer.startReplaceGroup(754406433);
                    Unit unit = Unit.INSTANCE;
                    $composer$iv5 = $composer;
                    boolean invalid$iv2 = $composer.changedInstance((Object)startTime);
                    boolean $i$f$cache = false;
                    Object it$iv2 = $this$cache$iv2.rememberedValue();
                    $i$a$-let-ComposerKt$cache$1$iv2 = false;
                    if (invalid$iv2 || it$iv2 == Composer.Companion.getEmpty()) {
                        Unit unit2 = unit;
                        boolean bl5 = false;
                        Function2 function2 = (Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(startTime, (MutableState<Duration>)elapsedTime$delegate, null){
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
                                            RunShellCommandToolCallKt.access$ShellCommandBottomBar$lambda$6(this.$elapsedTime$delegate, Duration.between(this.$startTime, Instant.now()));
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
                        unit = unit2;
                        Function2 value$iv2 = function2;
                        $this$cache$iv2.updateRememberedValue((Object)value$iv2);
                        object3 = value$iv2;
                    } else {
                        object3 = it$iv2;
                    }
                    EffectsKt.LaunchedEffect((Object)unit, (Function2)((Function2)object3), (Composer)$composer, (int)6);
                    $composer.endReplaceGroup();
                } else {
                    $composer.startReplaceGroup(754552505);
                    $composer.endReplaceGroup();
                }
                int $this$dp$iv = 8;
                boolean $i$f$getDp = false;
                float f = Dp.constructor-impl((float)$this$dp$iv);
                $this$dp$iv = 4;
                $i$f$getDp = false;
                Modifier $this$dp$iv2 = PaddingKt.padding-VpY3zN4((Modifier)SizeKt.fillMaxWidth$default((Modifier)((Modifier)Modifier.Companion), (float)0.0f, (int)1, null), (float)f, (float)Dp.constructor-impl((float)$this$dp$iv));
                Arrangement.Horizontal $i$f$getDp2 = (Arrangement.Horizontal)Arrangement.INSTANCE.getSpaceBetween();
                Alignment.Vertical $i$f$cache = Alignment.Companion.getCenterVertically();
                Composer it$iv2 = $composer;
                int $i$a$-let-ComposerKt$cache$1$iv2 = 438;
                boolean $i$f$Row = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv3, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                MeasurePolicy measurePolicy$iv = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv3, (Alignment.Vertical)verticalAlignment$iv3, (Composer)$composer$iv3, (int)(0xE & $changed$iv2 >> 3 | 0x70 & $changed$iv2 >> 3));
                void $i$f$cache32 = modifier$iv2;
                it$iv$iv = measurePolicy$iv;
                void $i$a$-let-ComposerKt$cache$1$iv$iv22 = $composer$iv3;
                n3 = 0x70 & $changed$iv2 << 3;
                boolean $i$f$Layout = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv3, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv3, (int)0));
                CompositionLocalMap localMap$iv$iv = $composer$iv$iv3.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv2 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv3, (Modifier)modifier$iv$iv3);
                Function0 function0 = ComposeUiNode.Companion.getConstructor();
                void var31_58 = $composer$iv$iv3;
                int n4 = 6 | 0x380 & $changed$iv$iv3 << 6;
                boolean $i$f$ReusableComposeNode = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv3, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                if (!($composer$iv$iv$iv3.getApplier() instanceof Applier)) {
                    ComposablesKt.invalidApplier();
                }
                $composer$iv$iv$iv3.startReusableNode();
                if ($composer$iv$iv$iv3.getInserting()) {
                    void factory$iv$iv$iv3;
                    $composer$iv$iv$iv3.createNode((Function0)factory$iv$iv$iv3);
                } else {
                    $composer$iv$iv$iv3.useNode();
                }
                Composer $this$Layout_u24lambda_u240$iv$iv = Updater.constructor-impl((Composer)$composer$iv$iv$iv3);
                boolean bl6 = false;
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)measurePolicy$iv$iv3, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)localMap$iv$iv, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)compositeKeyHash$iv$iv, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)materialized$iv$iv2, (Function2)ComposeUiNode.Companion.getSetModifier());
                int n5 = 0xE & $changed$iv$iv$iv3 >> 6;
                void $composer$iv6 = $composer$iv$iv$iv3;
                boolean bl7 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv6, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                int n6 = 6 | 0x70 & $changed$iv2 >> 6;
                void var40_67 = $composer$iv6;
                RowScope $this$ShellCommandBottomBar_u24lambda_u248 = (RowScope)RowScopeInstance.INSTANCE;
                boolean bl8 = false;
                Modifier modifier = RowScope.weight$default((RowScope)$this$ShellCommandBottomBar_u24lambda_u248, (Modifier)((Modifier)Modifier.Companion), (float)1.0f, (boolean)false, (int)2, null);
                Alignment.Vertical vertical = Alignment.Companion.getCenterVertically();
                int $this$dp$iv32 = 4;
                boolean $i$f$getDp32 = false;
                Arrangement.HorizontalOrVertical horizontalOrVertical = Arrangement.INSTANCE.spacedBy-0680j_4(Dp.constructor-impl((float)$this$dp$iv32));
                Modifier $this$dp$iv32 = modifier;
                Arrangement.Horizontal $i$f$getDp32 = (Arrangement.Horizontal)horizontalOrVertical;
                Alignment.Vertical vertical2 = vertical;
                void var49_82 = $composer4;
                int n7 = 432;
                boolean $i$f$Row2 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv2, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                MeasurePolicy measurePolicy$iv2 = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv2, (Alignment.Vertical)verticalAlignment$iv2, (Composer)$composer$iv2, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
                void var53_88 = modifier$iv;
                MeasurePolicy measurePolicy = measurePolicy$iv2;
                void var55_90 = $composer$iv2;
                int n8 = 0x70 & $changed$iv << 3;
                boolean $i$f$Layout2 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv22, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv2 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv22, (int)0));
                CompositionLocalMap localMap$iv$iv2 = $composer$iv$iv22.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv3 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv22, (Modifier)modifier$iv$iv2);
                Function0 function02 = ComposeUiNode.Companion.getConstructor();
                void var62_99 = $composer$iv$iv22;
                int n9 = 6 | 0x380 & $changed$iv$iv2 << 6;
                boolean $i$f$ReusableComposeNode2 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv22, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                if (!($composer$iv$iv$iv22.getApplier() instanceof Applier)) {
                    ComposablesKt.invalidApplier();
                }
                $composer$iv$iv$iv22.startReusableNode();
                if ($composer$iv$iv$iv22.getInserting()) {
                    $composer$iv$iv$iv22.createNode((Function0)factory$iv$iv$iv2);
                } else {
                    $composer$iv$iv$iv22.useNode();
                }
                Composer $this$Layout_u24lambda_u240$iv$iv2 = Updater.constructor-impl((Composer)$composer$iv$iv$iv22);
                int $i$a$-ReusableComposeNode-LayoutKt$Layout$1$iv$iv2 = 0;
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)measurePolicy$iv$iv2, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)localMap$iv$iv2, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)compositeKeyHash$iv$iv2, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)materialized$iv$iv3, (Function2)ComposeUiNode.Companion.getSetModifier());
                int n10 = 0xE & $changed$iv$iv$iv2 >> 6;
                void $composer$iv7 = $composer$iv$iv$iv22;
                int $i$a$-Layout-RowKt$Row$1$iv2 = 0;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv7, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                int n11 = 6 | 0x70 & $changed$iv >> 6;
                void var71_114 = $composer$iv7;
                RowScope $this$ShellCommandBottomBar_u24lambda_u248_u240 = (RowScope)RowScopeInstance.INSTANCE;
                boolean bl9 = false;
                String statusText = switch (WhenMappings.$EnumSwitchMapping$0[RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$0((State<? extends Status>)status$delegate).ordinal()]) {
                    case 1 -> {
                        if (toolHandler.getRanInSandbox()) {
                            yield "Running in sandbox\u2026";
                        }
                        yield "";
                    }
                    case 2 -> {
                        if (toolHandler.getRanInSandbox()) {
                            yield "Ran in sandbox (may be related to failure).";
                        }
                        ExitCodeInfo v6 = RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$3((State<ExitCodeInfo>)exitCodeInfo$delegate);
                        boolean v7 = v6 != null ? !v6.isError() : false;
                        if (v7) {
                            yield "Finished with non-standard result.";
                        }
                        yield "Ran terminal command.";
                    }
                    case 3 -> {
                        if (toolHandler.getRanInSandbox()) {
                            yield "Failed (may be due to sandbox).";
                        }
                        yield "Failed.";
                    }
                    case 4 -> "Interrupted.";
                    case 5 -> {
                        if (approval instanceof UserApprovalProvider.ApprovalStatus.AskForPermission) {
                            yield "Waiting for permission...";
                        }
                        yield "Unknown status.";
                    }
                    default -> throw new NoWhenBranchMatchedException();
                };
                if (!Intrinsics.areEqual((Object)RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$2((State<String>)exitCode$delegate), (Object)"0")) {
                    $composer3.startReplaceGroup(-181853508);
                    textStyle = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer3, (int)6).getSmall((Composer)$composer3, 0);
                    long l2 = JewelTheme.Companion.getGlobalColors((Composer)$composer3, 6).getText().getInfo-0d7_KjU();
                    int n12 = TextOverflow.Companion.getEllipsis-gIe3tQ8();
                    Modifier modifier2 = $this$ShellCommandBottomBar_u24lambda_u248_u240.weight((Modifier)Modifier.Companion, 1.0f, false);
                    TextKt.Text-bAzTDeA((String)statusText, (Modifier)modifier2, (long)l2, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)n12, (boolean)false, (int)1, null, (TextStyle)textStyle, (Composer)$composer3, (int)0, (int)3120, (int)22520);
                    $composer3.endReplaceGroup();
                } else {
                    $composer3.startReplaceGroup(-181594751);
                    $composer3.endReplaceGroup();
                }
                if (approvalRationale != null) {
                    Object object4;
                    boolean bl10;
                    String string;
                    void $this$cache$iv3;
                    void $composer5;
                    void $changed$iv$iv$iv4;
                    void measurePolicy$iv$iv4;
                    void $composer$iv$iv$iv4;
                    void $changed$iv$iv4;
                    void modifier$iv$iv4;
                    void $composer$iv$iv4;
                    void $changed$iv3;
                    void $composer$iv8;
                    Object object5;
                    MutableState value$iv3;
                    String $this$cache$iv4;
                    void $composer6;
                    void $changed$iv$iv$iv5;
                    void measurePolicy$iv$iv5;
                    void $composer$iv$iv$iv5;
                    void $changed$iv$iv5;
                    void modifier$iv$iv5;
                    void $composer$iv$iv5;
                    void modifier$iv3;
                    void verticalAlignment$iv4;
                    void $composer$iv9;
                    $composer3.startReplaceGroup(-181511795);
                    textStyle = $this$ShellCommandBottomBar_u24lambda_u248_u240.weight((Modifier)Modifier.Companion, 1.0f, false);
                    Alignment.Vertical vertical3 = Alignment.Companion.getCenterVertically();
                    void var78_124 = $composer3;
                    int $changed$iv4 = 384;
                    boolean $i$f$Row3 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv9, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                    Arrangement.Horizontal horizontalArrangement$iv4 = Arrangement.INSTANCE.getStart();
                    MeasurePolicy measurePolicy$iv3 = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv4, (Alignment.Vertical)verticalAlignment$iv4, (Composer)$composer$iv9, (int)(0xE & $changed$iv4 >> 3 | 0x70 & $changed$iv4 >> 3));
                    void var84_141 = modifier$iv3;
                    MeasurePolicy measurePolicy2 = measurePolicy$iv3;
                    void var86_143 = $composer$iv9;
                    int n13 = 0x70 & $changed$iv4 << 3;
                    boolean $i$f$Layout3 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv5, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                    int compositeKeyHash$iv$iv3 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv5, (int)0));
                    CompositionLocalMap localMap$iv$iv3 = $composer$iv$iv5.getCurrentCompositionLocalMap();
                    materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv5, (Modifier)modifier$iv$iv5);
                    Function0 function03 = ComposeUiNode.Companion.getConstructor();
                    void var93_152 = $composer$iv$iv5;
                    int n14 = 6 | 0x380 & $changed$iv$iv5 << 6;
                    boolean $i$f$ReusableComposeNode3 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv5, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                    if (!($composer$iv$iv$iv5.getApplier() instanceof Applier)) {
                        ComposablesKt.invalidApplier();
                    }
                    $composer$iv$iv$iv5.startReusableNode();
                    if ($composer$iv$iv$iv5.getInserting()) {
                        $composer$iv$iv$iv5.createNode((Function0)factory$iv$iv$iv);
                    } else {
                        $composer$iv$iv$iv5.useNode();
                    }
                    Composer $this$Layout_u24lambda_u240$iv$iv3 = Updater.constructor-impl((Composer)$composer$iv$iv$iv5);
                    n2 = 0;
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv3, (Object)measurePolicy$iv$iv5, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv3, (Object)localMap$iv$iv3, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                    Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv3, (Object)compositeKeyHash$iv$iv3, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                    Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv3, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv3, (Object)materialized$iv$iv, (Function2)ComposeUiNode.Companion.getSetModifier());
                    int n15 = 0xE & $changed$iv$iv$iv5 >> 6;
                    void $composer$iv10 = $composer$iv$iv$iv5;
                    n = 0;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv10, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                    int n16 = 6 | 0x70 & $changed$iv4 >> 6;
                    void var102_167 = $composer$iv10;
                    RowScope $this$ShellCommandBottomBar_u24lambda_u248_u240_u240 = (RowScope)RowScopeInstance.INSTANCE;
                    boolean bl11 = false;
                    void var105_172 = $composer6;
                    boolean bl12 = false;
                    boolean $i$f$cache4 = false;
                    Object it$iv3 = $this$cache$iv4.rememberedValue();
                    int n17 = 0;
                    if (it$iv3 == Composer.Companion.getEmpty()) {
                        boolean bl13 = false;
                        value$iv3 = SnapshotStateKt.mutableStateOf$default((Object)false, null, (int)2, null);
                        $this$cache$iv4.updateRememberedValue((Object)value$iv3);
                        object5 = value$iv3;
                    } else {
                        object5 = it$iv3;
                    }
                    MutableState expanded$delegate = (MutableState)object5;
                    $this$cache$iv4 = ExecutePermission.Companion.isAlreadyApprovedCommandMessage(approvalRationale) ? "Previously approved (" : "Auto approved (";
                    TextStyle invalid$iv3 = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer6, (int)6).getSmall((Composer)$composer6, 0);
                    long l3 = StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getForegroundColor((Composer)$composer6, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable);
                    n17 = TextOverflow.Companion.getEllipsis-gIe3tQ8();
                    value$iv3 = $this$ShellCommandBottomBar_u24lambda_u248_u240_u240.weight((Modifier)Modifier.Companion, 1.0f, false);
                    TextKt.Text-bAzTDeA((String)$this$cache$iv4, (Modifier)value$iv3, (long)l3, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)n17, (boolean)false, (int)1, null, (TextStyle)invalid$iv3, (Composer)$composer6, (int)0, (int)3120, (int)22520);
                    it$iv3 = $composer6;
                    n17 = 0;
                    boolean $i$f$Box = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv8, (int)1042775818, (String)"CC(Box)N(modifier,contentAlignment,propagateMinConstraints,content)71@3424L131:Box.kt#2w3rfo");
                    Modifier modifier$iv4 = (Modifier)Modifier.Companion;
                    Alignment contentAlignment$iv = Alignment.Companion.getTopStart();
                    boolean propagateMinConstraints$iv = false;
                    MeasurePolicy measurePolicy$iv4 = BoxKt.maybeCachedBoxMeasurePolicy((Alignment)contentAlignment$iv, (boolean)propagateMinConstraints$iv);
                    Modifier modifier3 = modifier$iv4;
                    MeasurePolicy measurePolicy3 = measurePolicy$iv4;
                    void var117_191 = $composer$iv8;
                    int n18 = 0x70 & $changed$iv3 << 3;
                    boolean $i$f$Layout4 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv4, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                    int compositeKeyHash$iv$iv4 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv4, (int)0));
                    CompositionLocalMap localMap$iv$iv4 = $composer$iv$iv4.getCurrentCompositionLocalMap();
                    Modifier materialized$iv$iv4 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv4, (Modifier)modifier$iv$iv4);
                    Function0 function04 = ComposeUiNode.Companion.getConstructor();
                    void var124_198 = $composer$iv$iv4;
                    int n19 = 6 | 0x380 & $changed$iv$iv4 << 6;
                    boolean $i$f$ReusableComposeNode4 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv4, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                    if (!($composer$iv$iv$iv4.getApplier() instanceof Applier)) {
                        ComposablesKt.invalidApplier();
                    }
                    $composer$iv$iv$iv4.startReusableNode();
                    if ($composer$iv$iv$iv4.getInserting()) {
                        void factory$iv$iv$iv4;
                        $composer$iv$iv$iv4.createNode((Function0)factory$iv$iv$iv4);
                    } else {
                        $composer$iv$iv$iv4.useNode();
                    }
                    Composer $this$Layout_u24lambda_u240$iv$iv4 = Updater.constructor-impl((Composer)$composer$iv$iv$iv4);
                    boolean $i$a$-ReusableComposeNode-LayoutKt$Layout$1$iv$iv3 = false;
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv4, (Object)measurePolicy$iv$iv4, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv4, (Object)localMap$iv$iv4, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                    Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv4, (Object)compositeKeyHash$iv$iv4, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                    Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv4, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv4, (Object)materialized$iv$iv4, (Function2)ComposeUiNode.Companion.getSetModifier());
                    int n20 = 0xE & $changed$iv$iv$iv4 >> 6;
                    void $composer$iv11 = $composer$iv$iv$iv4;
                    boolean bl14 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv11, (int)1833054614, (String)"C72@3469L9:Box.kt#2w3rfo");
                    int n21 = 6 | 0x70 & $changed$iv3 >> 6;
                    void var133_207 = $composer$iv11;
                    BoxScope $this$ShellCommandBottomBar_u24lambda_u248_u240_u240_u243 = (BoxScope)BoxScopeInstance.INSTANCE;
                    boolean bl15 = false;
                    LinkStyle linkStyle = RunShellCommandToolCallKt.rememberShellToolLinkStyle((Composer)$composer5, 0);
                    String string2 = "see details";
                    void var137_211 = $composer5;
                    boolean bl16 = false;
                    boolean $i$f$cache5 = false;
                    Object it$iv4 = $this$cache$iv3.rememberedValue();
                    boolean $i$a$-let-ComposerKt$cache$1$iv3 = false;
                    if (it$iv4 == Composer.Companion.getEmpty()) {
                        string = string2;
                        bl10 = false;
                        string2 = string;
                        Function0 value$iv4 = () -> RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$8$0$0$3$0$0(expanded$delegate);
                        $this$cache$iv3.updateRememberedValue((Object)value$iv4);
                        object4 = value$iv4;
                    } else {
                        object4 = it$iv4;
                    }
                    LinkKt.Link-kye4rC8((String)string2, (Function0)((Function0)object4), null, (boolean)false, (TextStyle)TextStyle.copy-p1EtxEg$default((TextStyle)TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer5, (int)6).getSmall((Composer)$composer5, 0), (long)0L, (long)0L, null, null, null, null, null, (long)0L, null, null, null, (long)0L, (TextDecoration)TextDecoration.Companion.getUnderline(), null, null, (int)0, (int)0, (long)0L, null, null, null, (int)0, (int)0, null, (int)0xFFEFFF, null), (int)0, null, (LinkStyle)linkStyle, (Composer)$composer5, (int)54, (int)108);
                    if (RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$8$0$0$1((MutableState<Boolean>)expanded$delegate)) {
                        Object object6;
                        void $this$cache$iv5;
                        boolean val1$iv$iv;
                        void x$iv;
                        $composer5.startReplaceGroup(649438936);
                        $i$f$cache5 = false;
                        int y$iv = -10;
                        boolean $i$f$IntOffset22 = false;
                        bl10 = x$iv;
                        int val2$iv$iv = y$iv;
                        boolean $i$f$packInts = false;
                        long l4 = IntOffset.constructor-impl((long)((long)val1$iv$iv << 32 | (long)val2$iv$iv & 0xFFFFFFFFL));
                        Alignment alignment = Alignment.Companion.getTopCenter();
                        PopupProperties popupProperties = new PopupProperties(true, false, false, false, 14, null);
                        Object object7 = alignment;
                        long l5 = l4;
                        void $i$f$IntOffset22 = $composer5;
                        val1$iv$iv = false;
                        boolean $i$f$cache6 = false;
                        Object it$iv5 = $this$cache$iv5.rememberedValue();
                        boolean bl17 = false;
                        if (it$iv5 == Composer.Companion.getEmpty()) {
                            long l6 = l5;
                            string = object7;
                            boolean bl18 = false;
                            Function0 function05 = () -> RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$8$0$0$3$1$0(expanded$delegate);
                            object7 = string;
                            l5 = l6;
                            Function0 value$iv5 = function05;
                            $this$cache$iv5.updateRememberedValue((Object)value$iv5);
                            object6 = value$iv5;
                        } else {
                            object6 = it$iv5;
                        }
                        Popup_skikoKt.Popup-K5zGePQ((Alignment)object7, (long)l5, (Function0)((Function0)object6), (PopupProperties)popupProperties, (Function2)((Function2)ComposableLambdaKt.rememberComposableLambda((int)905112557, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$8$0$0$3$2(approvalRationale, arg_0, arg_1), (Composer)$composer5, (int)54)), (Composer)$composer5, (int)28086, (int)0);
                        $composer5.endReplaceGroup();
                    } else {
                        $composer5.startReplaceGroup(649826653);
                        $composer5.endReplaceGroup();
                    }
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv11);
                    $composer$iv$iv$iv4.endNode();
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv4);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv4);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv8);
                    modifier$iv4 = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer6, (int)6).getSmall((Composer)$composer6, 0);
                    long l7 = StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getForegroundColor((Composer)$composer6, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable);
                    TextKt.Text-bAzTDeA((String)").", null, (long)l7, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)0, (boolean)false, (int)1, null, (TextStyle)modifier$iv4, (Composer)$composer6, (int)6, (int)3072, (int)24570);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv10);
                    $composer$iv$iv$iv5.endNode();
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv5);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv5);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv9);
                    $composer3.endReplaceGroup();
                } else {
                    $composer3.startReplaceGroup(-180139487);
                    $composer3.endReplaceGroup();
                }
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv7);
                $composer$iv$iv$iv22.endNode();
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv22);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv22);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv2);
                modifier = Alignment.Companion.getCenterVertically();
                int $this$dp$iv4 = 8;
                boolean $i$f$getDp42 = false;
                Arrangement.Horizontal $i$f$getDp42 = (Arrangement.Horizontal)Arrangement.INSTANCE.spacedBy-0680j_4(Dp.constructor-impl((float)$this$dp$iv4));
                horizontalArrangement$iv2 = modifier;
                verticalAlignment$iv2 = $composer4;
                int $changed$iv5 = 432;
                boolean $i$f$Row4 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                Modifier modifier$iv5 = (Modifier)Modifier.Companion;
                MeasurePolicy measurePolicy$iv5 = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv, (Alignment.Vertical)verticalAlignment$iv, (Composer)$composer$iv, (int)(0xE & $changed$iv5 >> 3 | 0x70 & $changed$iv5 >> 3));
                measurePolicy$iv2 = modifier$iv5;
                modifier$iv$iv2 = measurePolicy$iv5;
                measurePolicy$iv$iv2 = $composer$iv;
                int $composer$iv$iv22 = 0x70 & $changed$iv5 << 3;
                boolean $i$f$Layout5 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv5 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
                CompositionLocalMap localMap$iv$iv5 = $composer$iv$iv.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv5 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
                materialized$iv$iv3 = ComposeUiNode.Companion.getConstructor();
                factory$iv$iv$iv2 = $composer$iv$iv;
                int $composer$iv$iv$iv22 = 6 | 0x380 & $changed$iv$iv << 6;
                boolean $i$f$ReusableComposeNode5 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                if (!($composer$iv$iv$iv.getApplier() instanceof Applier)) {
                    ComposablesKt.invalidApplier();
                }
                $composer$iv$iv$iv.startReusableNode();
                if ($composer$iv$iv$iv.getInserting()) {
                    void factory$iv$iv$iv5;
                    $composer$iv$iv$iv.createNode((Function0)factory$iv$iv$iv5);
                } else {
                    $composer$iv$iv$iv.useNode();
                }
                Composer $this$Layout_u24lambda_u240$iv$iv5 = Updater.constructor-impl((Composer)$composer$iv$iv$iv);
                boolean bl19 = false;
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv5, (Object)measurePolicy$iv$iv, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv5, (Object)localMap$iv$iv5, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv5, (Object)compositeKeyHash$iv$iv5, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv5, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv5, (Object)materialized$iv$iv5, (Function2)ComposeUiNode.Companion.getSetModifier());
                $i$a$-ReusableComposeNode-LayoutKt$Layout$1$iv$iv2 = 0xE & $changed$iv$iv$iv >> 6;
                void $composer$iv12 = $composer$iv$iv$iv;
                boolean bl20 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv12, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                $i$a$-Layout-RowKt$Row$1$iv2 = 6 | 0x70 & $changed$iv5 >> 6;
                void $changed2 = $composer$iv12;
                RowScope $this$ShellCommandBottomBar_u24lambda_u248_u241 = (RowScope)RowScopeInstance.INSTANCE;
                boolean bl21 = false;
                if (RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$0((State<? extends Status>)status$delegate) == Status.Finished || RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$0((State<? extends Status>)status$delegate) == Status.Failed || RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$0((State<? extends Status>)status$delegate) == Status.Interrupted) {
                    $composer2.startReplaceGroup(-322473296);
                    LinkStyle linkStyle = RunShellCommandToolCallKt.rememberShellToolLinkStyle((Composer)$composer2, 0);
                    SelectionContainerKt.DisableSelection((Function2)((Function2)ComposableLambdaKt.rememberComposableLambda((int)-1802043458, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$8$1$0(toolHandler, terminalState, coroutineScope3, clipboard, linkStyle, arg_0, arg_1), (Composer)$composer2, (int)54)), (Composer)$composer2, (int)6);
                    $composer2.endReplaceGroup();
                } else {
                    $composer2.startReplaceGroup(-321942824);
                    $composer2.endReplaceGroup();
                }
                if (RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$0((State<? extends Status>)status$delegate) == Status.Waiting && startTime != null) {
                    Object object8;
                    void $this$cache$iv6;
                    $composer2.startReplaceGroup(-321870098);
                    long seconds = RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$5((MutableState<Duration>)elapsedTime$delegate).getSeconds();
                    TextStyle consoleTextStyle = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer2, (int)6).getConsoleTextStyle((Composer)$composer2, 0);
                    TextStyle smallTextStyle = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer2, (int)6).getSmall((Composer)$composer2, 0);
                    void $composer$iv9 = $composer2;
                    boolean invalid$iv4 = $composer2.changed((Object)consoleTextStyle) | $composer2.changed((Object)smallTextStyle);
                    boolean $i$f$cache7 = false;
                    Object it$iv6 = $this$cache$iv6.rememberedValue();
                    boolean bl22 = false;
                    if (invalid$iv4 || it$iv6 == Composer.Companion.getEmpty()) {
                        boolean bl23 = false;
                        value$iv = TextStyle.copy-p1EtxEg$default((TextStyle)consoleTextStyle, (long)0L, (long)smallTextStyle.getFontSize-XSAIIZE(), null, null, null, null, null, (long)0L, null, null, null, (long)0L, null, null, null, (int)0, (int)0, (long)TextUnit.Companion.getUnspecified-XSAIIZE(), null, null, null, (int)0, (int)0, null, (int)0xFDFFFD, null);
                        $this$cache$iv6.updateRememberedValue((Object)value$iv);
                        object8 = value$iv;
                    } else {
                        object8 = it$iv6;
                    }
                    commandNameTextStyle = (TextStyle)object8;
                    TextKt.Text-bAzTDeA((String)(seconds + "s"), null, (long)0L, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)0, (boolean)false, (int)1, null, (TextStyle)commandNameTextStyle, (Composer)$composer2, (int)0, (int)3072, (int)24574);
                    $composer2.endReplaceGroup();
                } else {
                    void $composer7;
                    IntelliJIconKey icon;
                    void $changed$iv$iv$iv6;
                    void measurePolicy$iv$iv6;
                    void $composer$iv$iv$iv6;
                    void $changed$iv$iv6;
                    void modifier$iv$iv6;
                    void $composer$iv$iv6;
                    void verticalAlignment$iv5;
                    void horizontalArrangement$iv5;
                    void $composer$iv13;
                    $composer2.startReplaceGroup(-321372796);
                    Alignment.Vertical vertical4 = Alignment.Companion.getCenterVertically();
                    int $this$dp$iv5 = 4;
                    boolean $i$f$getDp52 = false;
                    Arrangement.Horizontal $i$f$getDp52 = (Arrangement.Horizontal)Arrangement.INSTANCE.spacedBy-0680j_4(Dp.constructor-impl((float)$this$dp$iv5));
                    commandNameTextStyle = vertical4;
                    void $this$cache$iv6 = $composer2;
                    int $changed$iv6 = 432;
                    boolean $i$f$Row5 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv13, (int)844473419, (String)"CC(Row)N(modifier,horizontalArrangement,verticalAlignment,content)99@5125L58,100@5188L131:Row.kt#2w3rfo");
                    Modifier modifier$iv6 = (Modifier)Modifier.Companion;
                    MeasurePolicy measurePolicy$iv6 = RowKt.rowMeasurePolicy((Arrangement.Horizontal)horizontalArrangement$iv5, (Alignment.Vertical)verticalAlignment$iv5, (Composer)$composer$iv13, (int)(0xE & $changed$iv6 >> 3 | 0x70 & $changed$iv6 >> 3));
                    Modifier bl22 = modifier$iv6;
                    MeasurePolicy bl23 = measurePolicy$iv6;
                    value$iv = $composer$iv13;
                    int $composer$iv$iv5 = 0x70 & $changed$iv6 << 3;
                    boolean $i$f$Layout6 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv6, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                    int compositeKeyHash$iv$iv6 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv6, (int)0));
                    CompositionLocalMap localMap$iv$iv6 = $composer$iv$iv6.getCurrentCompositionLocalMap();
                    Modifier materialized$iv$iv6 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv6, (Modifier)modifier$iv$iv6);
                    materialized$iv$iv = ComposeUiNode.Companion.getConstructor();
                    factory$iv$iv$iv = $composer$iv$iv6;
                    int $composer$iv$iv$iv5 = 6 | 0x380 & $changed$iv$iv6 << 6;
                    boolean $i$f$ReusableComposeNode6 = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv$iv6, (int)-553112988, (String)"CC(ReusableComposeNode)N(factory,update,content)399@15590L9:Composables.kt#9igjgp");
                    if (!($composer$iv$iv$iv6.getApplier() instanceof Applier)) {
                        ComposablesKt.invalidApplier();
                    }
                    $composer$iv$iv$iv6.startReusableNode();
                    if ($composer$iv$iv$iv6.getInserting()) {
                        void factory$iv$iv$iv6;
                        $composer$iv$iv$iv6.createNode((Function0)factory$iv$iv$iv6);
                    } else {
                        $composer$iv$iv$iv6.useNode();
                    }
                    Composer $this$Layout_u24lambda_u240$iv$iv6 = Updater.constructor-impl((Composer)$composer$iv$iv$iv6);
                    $i$a$-ReusableComposeNode-LayoutKt$Layout$1$iv$iv = false;
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv6, (Object)measurePolicy$iv$iv6, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv6, (Object)localMap$iv$iv6, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
                    Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv6, (Object)compositeKeyHash$iv$iv6, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                    Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv6, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                    Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv6, (Object)materialized$iv$iv6, (Function2)ComposeUiNode.Companion.getSetModifier());
                    n2 = 0xE & $changed$iv$iv$iv6 >> 6;
                    void $composer$iv14 = $composer$iv$iv$iv6;
                    $i$a$-Layout-RowKt$Row$1$iv = false;
                    ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv14, (int)1456264949, (String)"C101@5233L9:Row.kt#2w3rfo");
                    n = 6 | 0x70 & $changed$iv6 >> 6;
                    void $changed3 = $composer$iv14;
                    RowScope $this$ShellCommandBottomBar_u24lambda_u248_u241_u242 = (RowScope)RowScopeInstance.INSTANCE;
                    boolean bl24 = false;
                    switch (WhenMappings.$EnumSwitchMapping$0[RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$0((State<? extends Status>)status$delegate).ordinal()]) {
                        case 2: {
                            IntelliJIconKey intelliJIconKey;
                            ExitCodeInfo exitCodeInfo = RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$3((State<ExitCodeInfo>)exitCodeInfo$delegate);
                            boolean bl25 = exitCodeInfo != null ? !exitCodeInfo.isError() : false;
                            if (bl25) {
                                intelliJIconKey = null;
                                break;
                            }
                            intelliJIconKey = SmlIconsCompose.INSTANCE.getErrorInline();
                            break;
                        }
                        case 3: {
                            IntelliJIconKey intelliJIconKey = SmlIconsCompose.INSTANCE.getErrorInline();
                            break;
                        }
                        case 4: {
                            IntelliJIconKey intelliJIconKey = SmlIconsCompose.INSTANCE.getWarningInline();
                            break;
                        }
                        case 5: {
                            IntelliJIconKey intelliJIconKey;
                            if (approval instanceof UserApprovalProvider.ApprovalStatus.AskForPermission) {
                                intelliJIconKey = null;
                                break;
                            }
                            intelliJIconKey = SmlIconsCompose.INSTANCE.getWarningInline();
                            break;
                        }
                        default: {
                            IntelliJIconKey intelliJIconKey = icon = null;
                        }
                    }
                    if (icon != null) {
                        $composer7.startReplaceGroup(1716965713);
                        int $this$dp$iv6 = 16;
                        boolean $i$f$getDp6 = false;
                        IconKt.Icon-FHprtrg((IconKey)((IconKey)icon), null, (Modifier)SizeKt.size-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv6)), null, (long)0L, (PainterHint[])new PainterHint[0], (Composer)$composer7, (int)(0x1B0 | IntelliJIconKey.$stable), (int)24);
                        $composer7.endReplaceGroup();
                    } else {
                        $composer7.startReplaceGroup(1717063735);
                        $composer7.endReplaceGroup();
                    }
                    String exitCodeValue = RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$2((State<String>)exitCode$delegate);
                    if (exitCodeValue != null && !Intrinsics.areEqual((Object)exitCodeValue, (Object)"0")) {
                        $composer7.startReplaceGroup(1717175955);
                        Object object9 = RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$3((State<ExitCodeInfo>)exitCodeInfo$delegate);
                        if (object9 == null || (object9 = ((ExitCodeInfo)object9).getSummary()) == null) {
                            object9 = StringsKt.toIntOrNull((String)exitCodeValue) != null ? "Exit code " + exitCodeValue : exitCodeValue;
                        }
                        Object label = object9;
                        TextStyle textStyle2 = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer7, (int)6).getSmall((Composer)$composer7, 0);
                        long l8 = JewelTheme.Companion.getGlobalColors((Composer)$composer7, 6).getText().getNormal-0d7_KjU();
                        int n22 = TextOverflow.Companion.getEllipsis-gIe3tQ8();
                        TextKt.Text-bAzTDeA((String)label, null, (long)l8, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)n22, (boolean)false, (int)1, null, (TextStyle)textStyle2, (Composer)$composer7, (int)0, (int)3120, (int)22522);
                        $composer7.endReplaceGroup();
                    } else {
                        $composer7.startReplaceGroup(1717548823);
                        $composer7.endReplaceGroup();
                    }
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv14);
                    $composer$iv$iv$iv6.endNode();
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv6);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv6);
                    ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv13);
                    $composer2.endReplaceGroup();
                }
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv12);
                $composer$iv$iv$iv.endNode();
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv6);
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
            ScopeUpdateScope scopeUpdateScope2 = scopeUpdateScope = $composer.endRestartGroup();
            if (scopeUpdateScope2 == null) break block77;
            scopeUpdateScope2.updateScope((arg_0, arg_1) -> RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$9(toolHandler, startTime, approvalRationale, terminalState, $changed, arg_0, arg_1));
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

    /*
     * WARNING - void declaration
     */
    private static final Status RunShellCommandToolCall$lambda$0(State<? extends Status> $status$delegate) {
        void $this$getValue$iv;
        State<? extends Status> state2 = $status$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (Status)((Object)$this$getValue$iv.getValue());
    }

    private static final Unit RunShellCommandToolCall$lambda$1(RunShellStateProvider $toolHandler, Modifier $modifier, LayoutTags.Timeline.Content.History.Message.ChunkWithIndex $chunkTag, int $$changed, int $$default, Composer $composer, int $force) {
        RunShellCommandToolCallKt.RunShellCommandToolCall($toolHandler, $modifier, $chunkTag, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)), $$default);
        return Unit.INSTANCE;
    }

    private static final MutableState ActiveRunShellCommandToolCall$lambda$5$0() {
        return SnapshotStateKt.mutableStateOf$default((Object)true, null, (int)2, null);
    }

    private static final MutableState ActiveRunShellCommandToolCall$lambda$8$0() {
        return SnapshotStateKt.mutableStateOf$default((Object)false, null, (int)2, null);
    }

    private static final DisposableEffectResult ActiveRunShellCommandToolCall$lambda$14$0(State $ttyConnector$delegate, TerminalState $terminalState, DisposableEffectScope $this$DisposableEffect) {
        Intrinsics.checkNotNullParameter((Object)$this$DisposableEffect, (String)"$this$DisposableEffect");
        TtyConnector ttyConnector = RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$13((State<? extends TtyConnector>)$ttyConnector$delegate);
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

    private static final Unit ActiveRunShellCommandToolCall$lambda$15$0$0(MutableState $hasUserControlledCollapsedState$delegate, MutableState $isBodyCollapsed$delegate, boolean collapsed) {
        RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$10((MutableState<Boolean>)$hasUserControlledCollapsedState$delegate, true);
        RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$7((MutableState<Boolean>)$isBodyCollapsed$delegate, collapsed);
        return Unit.INSTANCE;
    }

    private static final Unit ActiveRunShellCommandToolCall$lambda$15$1$0$0$0(RunShellStateProvider.Active $toolHandler) {
        $toolHandler.cancel();
        return Unit.INSTANCE;
    }

    private static final Unit ActiveRunShellCommandToolCall$lambda$15$2$0$0$0$0(MutableState $statusMessage$delegate, String it) {
        RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$4((MutableState<String>)$statusMessage$delegate, it);
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ActiveRunShellCommandToolCall$lambda$15$1(RunShellStateProvider.Active $toolHandler, MutableState $statusMessage$delegate, State $currentStatus$delegate, Composer $composer, int $changed) {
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
                ComposerKt.traceEventStart((int)-1532112159, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.ActiveRunShellCommandToolCall.<anonymous>.<anonymous> (RunShellCommandToolCall.kt:229)");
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
            void var14_14 = $composer$iv;
            int n = 0x70 & $changed$iv << 3;
            boolean $i$f$Layout = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
            int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
            CompositionLocalMap localMap$iv$iv = $composer$iv$iv.getCurrentCompositionLocalMap();
            Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
            Function0 function0 = ComposeUiNode.Companion.getConstructor();
            void var21_21 = $composer$iv$iv;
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
            void var30_30 = $composer$iv2;
            RowScope $this$ActiveRunShellCommandToolCall_u24lambda_u2415_u241_u240 = (RowScope)RowScopeInstance.INSTANCE;
            boolean bl3 = false;
            String currentStatusMessage = RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$3((MutableState<String>)$statusMessage$delegate);
            if (currentStatusMessage != null) {
                $composer2.startReplaceGroup(697962389);
                String string = currentStatusMessage;
                TextStyle textStyle = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer2, (int)6).getMedium((Composer)$composer2, 0);
                int $this$dp$iv = 8;
                boolean $i$f$getDp = false;
                TextKt.Text-bAzTDeA((String)string, (Modifier)PaddingKt.padding-qDBjuR0$default((Modifier)((Modifier)Modifier.Companion), (float)0.0f, (float)0.0f, (float)Dp.constructor-impl((float)$this$dp$iv), (float)0.0f, (int)11, null), (long)0L, (long)0L, null, null, null, (long)0L, null, (int)0, (long)0L, (int)0, (boolean)false, (int)0, null, (TextStyle)textStyle, (Composer)$composer2, (int)48, (int)0, (int)32764);
                $composer2.endReplaceGroup();
            } else {
                $composer2.startReplaceGroup(698095782);
                if (RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$0((State<? extends Status>)$currentStatus$delegate) == Status.Waiting) {
                    $composer2.startReplaceGroup(698244365);
                    int $this$dp$iv = 16;
                    boolean $i$f$getDp = false;
                    CircularProgressIndicatorKt.CircularProgressIndicator((Modifier)SizeKt.size-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv)), null, null, (Composer)$composer2, (int)6, (int)6);
                    $composer2.endReplaceGroup();
                } else {
                    $composer2.startReplaceGroup(698328933);
                    $composer2.endReplaceGroup();
                }
                $composer2.endReplaceGroup();
            }
            if (RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$0((State<? extends Status>)$currentStatus$delegate) == Status.Waiting) {
                Object object;
                void invalid$iv;
                void $this$cache$iv;
                $composer2.startReplaceGroup(698397443);
                int $this$dp$iv22 = 8;
                boolean $i$f$getDp = false;
                SpacerKt.Spacer((Modifier)SizeKt.requiredWidth-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv22)), (Composer)$composer2, (int)6);
                void $this$dp$iv22 = $composer2;
                $i$f$getDp = $composer2.changedInstance((Object)$toolHandler);
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv.rememberedValue();
                boolean bl4 = false;
                if (invalid$iv != false || it$iv == Composer.Companion.getEmpty()) {
                    boolean bl5 = false;
                    Function0 value$iv = () -> RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$15$1$0$0$0($toolHandler);
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv;
                }
                IconButtonKt.IconButton((Function0)((Function0)object), null, (boolean)false, (boolean)false, (IconButtonStyle)JewelThemeKt.getIconButtonStyle((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer2, (int)6), null, ComposableSingletons$RunShellCommandToolCallKt.INSTANCE.getLambda$-909942156$aiplugin_core_aicore(), (Composer)$composer2, (int)0x180000, (int)46);
                $composer2.endReplaceGroup();
            } else {
                $composer2.startReplaceGroup(698676133);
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
    private static final Unit ActiveRunShellCommandToolCall$lambda$15$2(RunShellStateProvider.Active $toolHandler, TerminalState $terminalState, State $ttyConnector$delegate, MutableState $statusMessage$delegate, State $currentStatus$delegate, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            void $composer2;
            void $changed$iv$iv$iv;
            void measurePolicy$iv$iv;
            void $composer$iv$iv$iv;
            void $changed$iv$iv;
            void modifier$iv$iv;
            void $composer$iv$iv;
            void $changed$iv;
            void $composer$iv;
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-360903488, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.ActiveRunShellCommandToolCall.<anonymous>.<anonymous> (RunShellCommandToolCall.kt:254)");
            }
            Composer composer = $composer;
            boolean bl = false;
            boolean $i$f$Column = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv, (int)1341605231, (String)"CC(Column)N(modifier,verticalArrangement,horizontalAlignment,content)87@4443L61,88@4509L134:Column.kt#2w3rfo");
            Modifier modifier$iv = (Modifier)Modifier.Companion;
            Arrangement.Vertical verticalArrangement$iv = Arrangement.INSTANCE.getTop();
            Alignment.Horizontal horizontalAlignment$iv = Alignment.Companion.getStart();
            MeasurePolicy measurePolicy$iv = ColumnKt.columnMeasurePolicy((Arrangement.Vertical)verticalArrangement$iv, (Alignment.Horizontal)horizontalAlignment$iv, (Composer)$composer$iv, (int)(0xE & $changed$iv >> 3 | 0x70 & $changed$iv >> 3));
            Modifier modifier = modifier$iv;
            MeasurePolicy measurePolicy = measurePolicy$iv;
            void var16_16 = $composer$iv;
            int n = 0x70 & $changed$iv << 3;
            boolean $i$f$Layout = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
            int compositeKeyHash$iv$iv = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv, (int)0));
            CompositionLocalMap localMap$iv$iv = $composer$iv$iv.getCurrentCompositionLocalMap();
            Modifier materialized$iv$iv = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv, (Modifier)modifier$iv$iv);
            Function0 function0 = ComposeUiNode.Companion.getConstructor();
            void var23_23 = $composer$iv$iv;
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
            boolean bl2 = false;
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)measurePolicy$iv$iv, (Function2)ComposeUiNode.Companion.getSetMeasurePolicy());
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)localMap$iv$iv, (Function2)ComposeUiNode.Companion.getSetResolvedCompositionLocals());
            Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)compositeKeyHash$iv$iv, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
            Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
            Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv, (Object)materialized$iv$iv, (Function2)ComposeUiNode.Companion.getSetModifier());
            int n3 = 0xE & $changed$iv$iv$iv >> 6;
            void $composer$iv2 = $composer$iv$iv$iv;
            boolean bl3 = false;
            ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv2, (int)2093002350, (String)"C89@4557L9:Column.kt#2w3rfo");
            int n4 = 6 | 0x70 & $changed$iv >> 6;
            void var32_32 = $composer$iv2;
            ColumnScope $this$ActiveRunShellCommandToolCall_u24lambda_u2415_u242_u240 = (ColumnScope)ColumnScopeInstance.INSTANCE;
            boolean bl4 = false;
            RunShellCommandToolCallKt.ExpandedShellCommandText($toolHandler.getCommand(), (Composer)$composer2, 0);
            if (RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$13((State<? extends TtyConnector>)$ttyConnector$delegate) != null) {
                Object object;
                void $this$cache$iv;
                void $composer3;
                void $changed$iv$iv$iv2;
                void measurePolicy$iv$iv2;
                void $composer$iv$iv$iv2;
                void $changed$iv$iv2;
                void modifier$iv$iv2;
                void $composer$iv$iv2;
                void modifier$iv2;
                void $composer$iv3;
                $composer2.startReplaceGroup(-586426653);
                int $this$dp$iv22 = 250;
                boolean $i$f$getDp = false;
                Modifier $this$dp$iv22 = SizeKt.fillMaxWidth$default((Modifier)SizeKt.heightIn-VpY3zN4$default((Modifier)SizeKt.wrapContentHeight$default((Modifier)((Modifier)Modifier.Companion), null, (boolean)false, (int)3, null), (float)0.0f, (float)Dp.constructor-impl((float)$this$dp$iv22), (int)1, null), (float)0.0f, (int)1, null);
                void var37_41 = $composer2;
                int $changed$iv2 = 6;
                boolean $i$f$Box = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv3, (int)1042775818, (String)"CC(Box)N(modifier,contentAlignment,propagateMinConstraints,content)71@3424L131:Box.kt#2w3rfo");
                Alignment contentAlignment$iv = Alignment.Companion.getTopStart();
                boolean propagateMinConstraints$iv = false;
                MeasurePolicy measurePolicy$iv2 = BoxKt.maybeCachedBoxMeasurePolicy((Alignment)contentAlignment$iv, (boolean)propagateMinConstraints$iv);
                void var42_46 = modifier$iv2;
                MeasurePolicy measurePolicy2 = measurePolicy$iv2;
                void var44_48 = $composer$iv3;
                int n5 = 0x70 & $changed$iv2 << 3;
                boolean $i$f$Layout2 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv$iv2, (int)-1159599143, (String)"CC(Layout)N(content,modifier,measurePolicy)81@3355L27,84@3521L416:Layout.kt#80mrfh");
                int compositeKeyHash$iv$iv2 = Long.hashCode(ComposablesKt.getCurrentCompositeKeyHashCode((Composer)$composer$iv$iv2, (int)0));
                CompositionLocalMap localMap$iv$iv2 = $composer$iv$iv2.getCurrentCompositionLocalMap();
                Modifier materialized$iv$iv2 = ComposedModifierKt.materializeModifier((Composer)$composer$iv$iv2, (Modifier)modifier$iv$iv2);
                Function0 function02 = ComposeUiNode.Companion.getConstructor();
                void var51_55 = $composer$iv$iv2;
                int n6 = 6 | 0x380 & $changed$iv$iv2 << 6;
                boolean $i$f$ReusableComposeNode2 = false;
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
                Updater.init-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)compositeKeyHash$iv$iv2, (Function2)ComposeUiNode.Companion.getSetCompositeKeyHash());
                Updater.reconcile-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Function1)ComposeUiNode.Companion.getApplyOnDeactivatedNodeAssertion());
                Updater.set-impl((Composer)$this$Layout_u24lambda_u240$iv$iv2, (Object)materialized$iv$iv2, (Function2)ComposeUiNode.Companion.getSetModifier());
                int n7 = 0xE & $changed$iv$iv$iv2 >> 6;
                void $composer$iv4 = $composer$iv$iv$iv2;
                boolean bl5 = false;
                ComposerKt.sourceInformationMarkerStart((Composer)$composer$iv4, (int)1833054614, (String)"C72@3469L9:Box.kt#2w3rfo");
                int n8 = 6 | 0x70 & $changed$iv2 >> 6;
                void var60_64 = $composer$iv4;
                BoxScope $this$ActiveRunShellCommandToolCall_u24lambda_u2415_u242_u240_u240 = (BoxScope)BoxScopeInstance.INSTANCE;
                boolean bl6 = false;
                TtyConnector ttyConnector = $composer3;
                boolean bl7 = false;
                boolean $i$f$cache = false;
                Object it$iv = $this$cache$iv.rememberedValue();
                boolean bl8 = false;
                if (it$iv == Composer.Companion.getEmpty()) {
                    boolean bl9 = false;
                    Function1 value$iv = arg_0 -> RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$15$2$0$0$0$0($statusMessage$delegate, arg_0);
                    $this$cache$iv.updateRememberedValue((Object)value$iv);
                    object = value$iv;
                } else {
                    object = it$iv;
                }
                Function1 onUpdateStatusMessage = (Function1)object;
                TtyConnector ttyConnector2 = RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$13((State<? extends TtyConnector>)$ttyConnector$delegate);
                Intrinsics.checkNotNull((Object)ttyConnector2);
                ttyConnector = ttyConnector2;
                bl7 = RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$0((State<? extends Status>)$currentStatus$delegate) == Status.Waiting;
                boolean bl10 = $toolHandler.getInteractive();
                boolean bl11 = $toolHandler.getInteractive();
                ComposeTerminalWidgetKt.ComposeTerminalWidget($terminalState, ttyConnector, null, bl7, bl10, false, bl11, (Function1<? super String, Unit>)onUpdateStatusMessage, (Composer)$composer3, 0xC00000, 36);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv4);
                $composer$iv$iv$iv2.endNode();
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv2);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv2);
                ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv3);
                $composer2.endReplaceGroup();
            } else {
                $composer2.startReplaceGroup(-585876155);
                int $this$dp$iv = 8;
                boolean $i$f$getDp = false;
                SpacerKt.Spacer((Modifier)SizeKt.height-3ABfNKs((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv)), (Composer)$composer2, (int)6);
                $composer2.endReplaceGroup();
            }
            DividerKt.Divider-RLL6an4((Orientation)Orientation.Horizontal, (Modifier)SizeKt.fillMaxWidth$default((Modifier)((Modifier)Modifier.Companion), (float)0.0f, (int)1, null), (long)StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getBorderColor((Composer)$composer2, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable), (float)0.0f, (float)0.0f, null, (Composer)$composer2, (int)54, (int)56);
            RunShellCommandToolCallKt.ShellCommandBottomBar($toolHandler, $toolHandler.getStartTime(), $toolHandler.getApprovalRationale(), $terminalState, (Composer)$composer2, 0);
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
    private static final Status ActiveRunShellCommandToolCall$lambda$0(State<? extends Status> $currentStatus$delegate) {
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
    private static final ToolStateWithApproval ActiveRunShellCommandToolCall$lambda$1(State<? extends ToolStateWithApproval> $handlerState$delegate) {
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
    private static final String ActiveRunShellCommandToolCall$lambda$3(MutableState<String> $statusMessage$delegate) {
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
    private static final void ActiveRunShellCommandToolCall$lambda$4(MutableState<String> $statusMessage$delegate, String string) {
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
    private static final boolean ActiveRunShellCommandToolCall$lambda$6(MutableState<Boolean> $isBodyCollapsed$delegate) {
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
    private static final void ActiveRunShellCommandToolCall$lambda$7(MutableState<Boolean> $isBodyCollapsed$delegate, boolean bl) {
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
    private static final boolean ActiveRunShellCommandToolCall$lambda$9(MutableState<Boolean> $hasUserControlledCollapsedState$delegate) {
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
    private static final void ActiveRunShellCommandToolCall$lambda$10(MutableState<Boolean> $hasUserControlledCollapsedState$delegate, boolean bl) {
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
    private static final TtyConnector ActiveRunShellCommandToolCall$lambda$13(State<? extends TtyConnector> $ttyConnector$delegate) {
        void $this$getValue$iv;
        State<? extends TtyConnector> state2 = $ttyConnector$delegate;
        Object var2_2 = null;
        Object property$iv = null;
        boolean $i$f$getValue = false;
        return (TtyConnector)$this$getValue$iv.getValue();
    }

    private static final Unit ActiveRunShellCommandToolCall$lambda$16(LayoutTags.Timeline.Content.History.Message.ChunkWithIndex $chunkTag, RunShellStateProvider.Active $toolHandler, Modifier $modifier, int $$changed, int $$default, Composer $composer, int $force) {
        RunShellCommandToolCallKt.ActiveRunShellCommandToolCall($chunkTag, $toolHandler, $modifier, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)), $$default);
        return Unit.INSTANCE;
    }

    private static final MutableState RestoredRunShellCommandToolCall$lambda$1$0() {
        return SnapshotStateKt.mutableStateOf$default((Object)true, null, (int)2, null);
    }

    private static final Unit RestoredRunShellCommandToolCall$lambda$5$0(MutableState $isBodyCollapsed$delegate, boolean collapsed) {
        RunShellCommandToolCallKt.RestoredRunShellCommandToolCall$lambda$3((MutableState<Boolean>)$isBodyCollapsed$delegate, collapsed);
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    private static final boolean RestoredRunShellCommandToolCall$lambda$2(MutableState<Boolean> $isBodyCollapsed$delegate) {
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
    private static final void RestoredRunShellCommandToolCall$lambda$3(MutableState<Boolean> $isBodyCollapsed$delegate, boolean bl) {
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
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit RestoredRunShellCommandToolCall$lambda$6(RunShellStateProvider.Restored $toolHandler, TerminalState $terminalState, Composer $composer, int $changed) {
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
                ComposerKt.traceEventStart((int)-210630986, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.RestoredRunShellCommandToolCall.<anonymous> (RunShellCommandToolCall.kt:359)");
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
            ColumnScope $this$RestoredRunShellCommandToolCall_u24lambda_u246_u240 = (ColumnScope)ColumnScopeInstance.INSTANCE;
            boolean bl4 = false;
            RunShellCommandToolCallKt.ExpandedShellCommandText($toolHandler.getCommand(), (Composer)$composer3, 0);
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
            BoxScope $this$RestoredRunShellCommandToolCall_u24lambda_u246_u240_u240 = (BoxScope)BoxScopeInstance.INSTANCE;
            boolean bl6 = false;
            ComposeTerminalWidgetKt.ComposeTerminalWidget($terminalState, new RestoredTtyConnector(""), null, false, false, false, false, null, (Composer)$composer2, 1600512, 164);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv4);
            $composer$iv$iv$iv.endNode();
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv$iv);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv$iv);
            ComposerKt.sourceInformationMarkerEnd((Composer)$composer$iv);
            DividerKt.Divider-RLL6an4((Orientation)Orientation.Horizontal, (Modifier)SizeKt.fillMaxWidth$default((Modifier)((Modifier)Modifier.Companion), (float)0.0f, (int)1, null), (long)StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.INSTANCE.getBorderColor((Composer)$composer3, StudioBotComposeUi.Timeline.History.Message.BotResponse.Tool.$stable), (float)0.0f, (float)0.0f, null, (Composer)$composer3, (int)54, (int)56);
            RunShellCommandToolCallKt.ShellCommandBottomBar($toolHandler, null, null, $terminalState, (Composer)$composer3, 432);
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

    private static final Unit RestoredRunShellCommandToolCall$lambda$7(LayoutTags.Timeline.Content.History.Message.ChunkWithIndex $chunkTag, RunShellStateProvider.Restored $toolHandler, Modifier $modifier, int $$changed, int $$default, Composer $composer, int $force) {
        RunShellCommandToolCallKt.RestoredRunShellCommandToolCall($chunkTag, $toolHandler, $modifier, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)), $$default);
        return Unit.INSTANCE;
    }

    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ShellCommandOutlinedToolCall$lambda$0(RunShellStateProvider $toolHandler, RowScope $this$OutlinedToolCallUi, boolean collapsed, Composer $composer, int $changed) {
        Intrinsics.checkNotNullParameter((Object)$this$OutlinedToolCallUi, (String)"$this$OutlinedToolCallUi");
        int $dirty = $changed;
        if (($changed & 0x30) == 0) {
            $dirty |= $composer.changed(collapsed) ? 32 : 16;
        }
        if ($composer.shouldExecute(($dirty & 0x91) != 144, $dirty & 1)) {
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)615013907, (int)$dirty, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.ShellCommandOutlinedToolCall.<anonymous> (RunShellCommandToolCall.kt:389)");
            }
            int $this$dp$iv = 2;
            boolean $i$f$getDp = false;
            RunShellCommandToolCallKt.ShellCommandHeader($toolHandler, collapsed, PaddingKt.padding-qDBjuR0$default((Modifier)((Modifier)Modifier.Companion), (float)Dp.constructor-impl((float)$this$dp$iv), (float)0.0f, (float)0.0f, (float)0.0f, (int)14, null), $composer, 0x180 | 0x70 & $dirty, 0);
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventEnd();
            }
        } else {
            $composer.skipToGroupEnd();
        }
        return Unit.INSTANCE;
    }

    private static final Unit ShellCommandOutlinedToolCall$lambda$2(RunShellStateProvider $toolHandler, LayoutTags.Timeline.Content.History.Message.ChunkWithIndex.ToolCall $toolCallTag, boolean $isCollapsed, Modifier $modifier, Function1 $onCollapsedChange, Function2 $extraAction, Function2 $toolContent, int $$changed, int $$default, Composer $composer, int $force) {
        RunShellCommandToolCallKt.ShellCommandOutlinedToolCall($toolHandler, $toolCallTag, $isCollapsed, $modifier, (Function1<? super Boolean, Unit>)$onCollapsedChange, (Function2<? super Composer, ? super Integer, Unit>)$extraAction, (Function2<? super Composer, ? super Integer, Unit>)$toolContent, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)), $$default);
        return Unit.INSTANCE;
    }

    private static final Unit ShellCommandHeader$lambda$2(RunShellStateProvider $toolHandler, boolean $isCollapsed, Modifier $modifier, int $$changed, int $$default, Composer $composer, int $force) {
        RunShellCommandToolCallKt.ShellCommandHeader($toolHandler, $isCollapsed, $modifier, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)), $$default);
        return Unit.INSTANCE;
    }

    private static final Unit ExpandedShellCommandText$lambda$1(String $command, int $$changed, Composer $composer, int $force) {
        RunShellCommandToolCallKt.ExpandedShellCommandText($command, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)));
        return Unit.INSTANCE;
    }

    private static final Unit ShellCommandBottomBar$lambda$8$0$0$3$0$0(MutableState $expanded$delegate) {
        RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$8$0$0$2((MutableState<Boolean>)$expanded$delegate, true);
        return Unit.INSTANCE;
    }

    private static final Unit ShellCommandBottomBar$lambda$8$0$0$3$1$0(MutableState $expanded$delegate) {
        RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$8$0$0$2((MutableState<Boolean>)$expanded$delegate, false);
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
                ComposerKt.traceEventStart((int)515967499, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.ShellCommandBottomBar.<anonymous>.<anonymous>.<anonymous>.<anonymous>.<anonymous>.<anonymous>.<anonymous> (RunShellCommandToolCall.kt:561)");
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
                ComposerKt.traceEventStart((int)1694690238, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.ShellCommandBottomBar.<anonymous>.<anonymous>.<anonymous>.<anonymous>.<anonymous>.<anonymous> (RunShellCommandToolCall.kt:561)");
            }
            TooltipContainerKt.TooltipContainer(null, null, (Function2<? super Composer, ? super Integer, Unit>)((Function2)ComposableLambdaKt.rememberComposableLambda((int)515967499, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$8$0$0$3$2$0$0($approvalRationale, arg_0, arg_1), (Composer)$composer, (int)54)), $composer, 384, 3);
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
                ComposerKt.traceEventStart((int)905112557, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.ShellCommandBottomBar.<anonymous>.<anonymous>.<anonymous>.<anonymous>.<anonymous> (RunShellCommandToolCall.kt:561)");
            }
            SelectionContainerKt.DisableSelection((Function2)((Function2)ComposableLambdaKt.rememberComposableLambda((int)1694690238, (boolean)true, (arg_0, arg_1) -> RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$8$0$0$3$2$0($approvalRationale, arg_0, arg_1), (Composer)$composer, (int)54)), (Composer)$composer, (int)6);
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

    private static final Unit ShellCommandBottomBar$lambda$8$1$0$0$0(RunShellStateProvider $toolHandler, TerminalState $terminalState, CoroutineScope $coroutineScope, Clipboard $clipboard) {
        String text = RunShellCommandToolCallKt.generateCopyText($toolHandler.getCommand(), $toolHandler.getEffectiveDirectory(), $terminalState);
        BuildersKt.launch$default((CoroutineScope)$coroutineScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>($clipboard, text, null){
            int label;
            final /* synthetic */ Clipboard $clipboard;
            final /* synthetic */ String $text;
            {
                this.$clipboard = $clipboard;
                this.$text = $text;
                super(2, $completion);
            }

            /*
             * WARNING - void declaration
             * Enabled force condition propagation
             * Lifted jumps to return sites
             */
            public final Object invokeSuspend(Object object) {
                Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)object);
                        this.label = 1;
                        Object object3 = this.$clipboard.setClipEntry(new ClipEntry((Object)new StringSelection(this.$text)), (Continuation)this);
                        if (object3 != object2) return Unit.INSTANCE;
                        return object2;
                    }
                    case 1: {
                        void $result;
                        ResultKt.throwOnFailure((Object)$result);
                        Object object3 = $result;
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
        }), (int)3, null);
        return Unit.INSTANCE;
    }

    /*
     * WARNING - void declaration
     */
    @Composable
    @ComposableTarget(applier="androidx.compose.ui.UiComposable")
    private static final Unit ShellCommandBottomBar$lambda$8$1$0(RunShellStateProvider $toolHandler, TerminalState $terminalState, CoroutineScope $coroutineScope, Clipboard $clipboard, LinkStyle $linkStyle, Composer $composer, int $changed) {
        if ($composer.shouldExecute(($changed & 3) != 2, $changed & 1)) {
            Object object;
            void invalid$iv;
            void $this$cache$iv;
            if (ComposerKt.isTraceInProgress()) {
                ComposerKt.traceEventStart((int)-1802043458, (int)$changed, (int)-1, (String)"com.android.studio.ml.bot.agents.tools.execute.ShellCommandBottomBar.<anonymous>.<anonymous>.<anonymous> (RunShellCommandToolCall.kt:574)");
            }
            TextStyle textStyle = TypographyKt.getTypography((JewelTheme.Companion)JewelTheme.Companion, (Composer)$composer, (int)6).getSmall($composer, 0);
            Modifier modifier = PointerIconKt.pointerHoverIcon$default((Modifier)((Modifier)Modifier.Companion), (PointerIcon)PointerIcon.Companion.getHand(), (boolean)false, (int)2, null);
            String string = "Copy output";
            Composer composer = $composer;
            boolean bl = $composer.changedInstance((Object)$toolHandler) | $composer.changed((Object)$terminalState) | $composer.changedInstance((Object)$coroutineScope) | $composer.changedInstance((Object)$clipboard);
            boolean $i$f$cache = false;
            Object it$iv = $this$cache$iv.rememberedValue();
            boolean bl2 = false;
            if (invalid$iv != false || it$iv == Composer.Companion.getEmpty()) {
                String string2 = string;
                boolean bl3 = false;
                string = string2;
                Function0 value$iv = () -> RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$8$1$0$0$0($toolHandler, $terminalState, $coroutineScope, $clipboard);
                $this$cache$iv.updateRememberedValue((Object)value$iv);
                object = value$iv;
            } else {
                object = it$iv;
            }
            LinkKt.Link-kye4rC8((String)string, (Function0)((Function0)object), (Modifier)modifier, (boolean)false, (TextStyle)textStyle, (int)0, null, (LinkStyle)$linkStyle, (Composer)$composer, (int)6, (int)104);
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

    private static final Unit ShellCommandBottomBar$lambda$9(RunShellStateProvider $toolHandler, Instant $startTime, String $approvalRationale, TerminalState $terminalState, int $$changed, Composer $composer, int $force) {
        RunShellCommandToolCallKt.ShellCommandBottomBar($toolHandler, $startTime, $approvalRationale, $terminalState, $composer, RecomposeScopeImplKt.updateChangedFlags((int)($$changed | 1)));
        return Unit.INSTANCE;
    }

    public static final /* synthetic */ Status access$ActiveRunShellCommandToolCall$lambda$0(State $currentStatus$delegate) {
        return RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$0((State<? extends Status>)$currentStatus$delegate);
    }

    public static final /* synthetic */ boolean access$ActiveRunShellCommandToolCall$lambda$9(MutableState $hasUserControlledCollapsedState$delegate) {
        return RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$9((MutableState<Boolean>)$hasUserControlledCollapsedState$delegate);
    }

    public static final /* synthetic */ void access$ActiveRunShellCommandToolCall$lambda$7(MutableState $isBodyCollapsed$delegate, boolean bl) {
        RunShellCommandToolCallKt.ActiveRunShellCommandToolCall$lambda$7((MutableState<Boolean>)$isBodyCollapsed$delegate, bl);
    }

    public static final /* synthetic */ void access$ShellCommandBottomBar$lambda$6(MutableState $elapsedTime$delegate, Duration duration) {
        RunShellCommandToolCallKt.ShellCommandBottomBar$lambda$6((MutableState<Duration>)$elapsedTime$delegate, duration);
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


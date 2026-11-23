/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.android.annotations.concurrency.AnyThread
 *  com.android.annotations.concurrency.UiThread
 *  com.android.sdklib.deviceprovisioner.ActivationAction
 *  com.android.sdklib.deviceprovisioner.DeactivationAction
 *  com.android.sdklib.deviceprovisioner.DeviceHandle
 *  com.android.sdklib.deviceprovisioner.DeviceId
 *  com.android.sdklib.deviceprovisioner.DeviceProperties
 *  com.android.sdklib.deviceprovisioner.DeviceProvisioner
 *  com.android.sdklib.deviceprovisioner.DeviceTemplate
 *  com.android.sdklib.deviceprovisioner.DeviceType
 *  com.android.sdklib.deviceprovisioner.RunningAvd
 *  com.android.sdklib.deviceprovisioner.TemplateActivationAction
 *  com.android.sdklib.internal.avd.AvdInfo
 *  com.android.tools.idea.concurrency.CoroutineUtilsKt
 *  com.android.tools.idea.flags.StudioFlags
 *  com.android.utils.FlightRecorder
 *  com.android.utils.TraceUtils
 *  com.github.benmanes.caffeine.cache.Cache
 *  com.intellij.codeWithMe.ClientId
 *  com.intellij.icons.AllIcons$General
 *  com.intellij.ide.actions.ToggleToolbarAction
 *  com.intellij.ide.util.PropertiesComponent
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.actionSystem.ActionButtonComponent
 *  com.intellij.openapi.actionSystem.ActionGroup
 *  com.intellij.openapi.actionSystem.ActionManager
 *  com.intellij.openapi.actionSystem.ActionPlaces
 *  com.intellij.openapi.actionSystem.ActionUpdateThread
 *  com.intellij.openapi.actionSystem.AnAction
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  com.intellij.openapi.actionSystem.DataContext
 *  com.intellij.openapi.actionSystem.DefaultActionGroup
 *  com.intellij.openapi.actionSystem.PlatformCoreDataKeys
 *  com.intellij.openapi.actionSystem.Separator
 *  com.intellij.openapi.actionSystem.ToggleAction
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.CoroutinesKt
 *  com.intellij.openapi.components.ComponentManager
 *  com.intellij.openapi.components.ServicesKt
 *  com.intellij.openapi.project.DumbAware
 *  com.intellij.openapi.project.DumbAwareAction
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.DialogWrapper
 *  com.intellij.openapi.ui.Splitter
 *  com.intellij.openapi.ui.popup.JBPopupFactory
 *  com.intellij.openapi.ui.popup.JBPopupFactory$ActionSelectionAid
 *  com.intellij.openapi.ui.popup.ListPopup
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.util.UserDataHolder
 *  com.intellij.openapi.wm.ToolWindow
 *  com.intellij.openapi.wm.ToolWindowManager
 *  com.intellij.openapi.wm.ex.ToolWindowEx
 *  com.intellij.openapi.wm.ex.ToolWindowManagerListener
 *  com.intellij.openapi.wm.ex.ToolWindowManagerListener$ToolWindowManagerEventType
 *  com.intellij.openapi.wm.impl.InternalDecorator
 *  com.intellij.toolWindow.InternalDecoratorImpl
 *  com.intellij.ui.JBColor
 *  com.intellij.ui.content.Content
 *  com.intellij.ui.content.ContentFactory
 *  com.intellij.ui.content.ContentManager
 *  com.intellij.ui.content.ContentManagerEvent
 *  com.intellij.ui.content.ContentManagerEvent$ContentOperation
 *  com.intellij.ui.content.ContentManagerListener
 *  com.intellij.ui.popup.list.ListPopupImpl
 *  com.intellij.util.Alarm
 *  com.intellij.util.Alarm$ThreadToUse
 *  com.intellij.util.IncorrectOperationException
 *  com.intellij.util.concurrency.AppExecutorUtil
 *  com.intellij.util.containers.ContainerUtil
 *  com.intellij.util.messages.MessageBusConnection
 *  com.intellij.util.messages.Topic
 *  kotlin.Metadata
 *  kotlin.NoWhenBranchMatchedException
 *  kotlin.Pair
 *  kotlin.ResultKt
 *  kotlin.TuplesKt
 *  kotlin.Unit
 *  kotlin._Assertions
 *  kotlin.collections.ArraysKt
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.MapsKt
 *  kotlin.collections.SetsKt
 *  kotlin.comparisons.ComparisonsKt
 *  kotlin.coroutines.Continuation
 *  kotlin.coroutines.CoroutineContext
 *  kotlin.coroutines.intrinsics.IntrinsicsKt
 *  kotlin.jvm.functions.Function0
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.functions.Function2
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.PropertyReference0Impl
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.jvm.internal.TypeIntrinsics
 *  kotlin.ranges.RangesKt
 *  kotlin.reflect.KProperty0
 *  kotlin.sequences.Sequence
 *  kotlin.sequences.SequenceScope
 *  kotlin.sequences.SequencesKt
 *  kotlin.time.Duration
 *  kotlin.time.DurationKt
 *  kotlin.time.DurationUnit
 *  kotlinx.coroutines.BuildersKt
 *  kotlinx.coroutines.CoroutineScope
 *  kotlinx.coroutines.CoroutineScopeKt
 *  kotlinx.coroutines.Deferred
 *  kotlinx.coroutines.DelayKt
 *  kotlinx.coroutines.Dispatchers
 *  kotlinx.coroutines.ExecutorsKt
 *  kotlinx.coroutines.Job
 *  kotlinx.coroutines.flow.FlowCollector
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.tools.idea.streaming.core;

import com.android.annotations.concurrency.AnyThread;
import com.android.annotations.concurrency.UiThread;
import com.android.sdklib.deviceprovisioner.ActivationAction;
import com.android.sdklib.deviceprovisioner.DeactivationAction;
import com.android.sdklib.deviceprovisioner.DeviceHandle;
import com.android.sdklib.deviceprovisioner.DeviceId;
import com.android.sdklib.deviceprovisioner.DeviceProperties;
import com.android.sdklib.deviceprovisioner.DeviceProvisioner;
import com.android.sdklib.deviceprovisioner.DeviceTemplate;
import com.android.sdklib.deviceprovisioner.DeviceType;
import com.android.sdklib.deviceprovisioner.RunningAvd;
import com.android.sdklib.deviceprovisioner.TemplateActivationAction;
import com.android.sdklib.internal.avd.AvdInfo;
import com.android.tools.idea.avdmanager.AvdManagerConnection;
import com.android.tools.idea.avdmanager.RunningAvdTracker;
import com.android.tools.idea.concurrency.CoroutineUtilsKt;
import com.android.tools.idea.deviceprovisioner.DeviceActionsKt;
import com.android.tools.idea.deviceprovisioner.DeviceProvisionerService;
import com.android.tools.idea.flags.StudioFlags;
import com.android.tools.idea.run.DeviceHeadsUpListener;
import com.android.tools.idea.streaming.DeviceMirroringSettings;
import com.android.tools.idea.streaming.EmulatorSettings;
import com.android.tools.idea.streaming.MirroringHandle;
import com.android.tools.idea.streaming.MirroringManager;
import com.android.tools.idea.streaming.MirroringState;
import com.android.tools.idea.streaming.actions.StreamingActionKt;
import com.android.tools.idea.streaming.actions.ToggleFloatingXrToolbarAction;
import com.android.tools.idea.streaming.core.AbstractDevicePanel;
import com.android.tools.idea.streaming.core.ActivationLevel;
import com.android.tools.idea.streaming.core.ConnectedDevice;
import com.android.tools.idea.streaming.core.DeviceClientRegistry;
import com.android.tools.idea.streaming.core.EmptyStatePanel;
import com.android.tools.idea.streaming.core.PairLayout;
import com.android.tools.idea.streaming.core.PairedDevicesLayoutStorage;
import com.android.tools.idea.streaming.core.SimplePairLayout;
import com.android.tools.idea.streaming.core.SplitLayoutOptimizerKt;
import com.android.tools.idea.streaming.core.StreamingConstants;
import com.android.tools.idea.streaming.core.StreamingDeviceId;
import com.android.tools.idea.streaming.core.StreamingToolWindowManager;
import com.android.tools.idea.streaming.core.StreamingToolWindowManagerKt;
import com.android.tools.idea.streaming.core.StreamingUtilsKt;
import com.android.tools.idea.streaming.device.DeviceClient;
import com.android.tools.idea.streaming.device.DeviceConfiguration;
import com.android.tools.idea.streaming.device.DeviceConfigurationKt;
import com.android.tools.idea.streaming.device.DeviceToolWindowPanel;
import com.android.tools.idea.streaming.device.dialogs.MirroringConfirmationDialog;
import com.android.tools.idea.streaming.emulator.EmulatorConfiguration;
import com.android.tools.idea.streaming.emulator.EmulatorController;
import com.android.tools.idea.streaming.emulator.EmulatorId;
import com.android.tools.idea.streaming.emulator.EmulatorNotificationDispatcher;
import com.android.tools.idea.streaming.emulator.EmulatorToolWindowPanel;
import com.android.tools.idea.streaming.emulator.EmulatorUtilsKt;
import com.android.tools.idea.streaming.emulator.RunningEmulatorCatalog;
import com.android.utils.FlightRecorder;
import com.android.utils.TraceUtils;
import com.github.benmanes.caffeine.cache.Cache;
import com.intellij.codeWithMe.ClientId;
import com.intellij.icons.AllIcons;
import com.intellij.ide.actions.ToggleToolbarAction;
import com.intellij.ide.util.PropertiesComponent;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.actionSystem.ActionButtonComponent;
import com.intellij.openapi.actionSystem.ActionGroup;
import com.intellij.openapi.actionSystem.ActionManager;
import com.intellij.openapi.actionSystem.ActionPlaces;
import com.intellij.openapi.actionSystem.ActionUpdateThread;
import com.intellij.openapi.actionSystem.AnAction;
import com.intellij.openapi.actionSystem.AnActionEvent;
import com.intellij.openapi.actionSystem.DataContext;
import com.intellij.openapi.actionSystem.DefaultActionGroup;
import com.intellij.openapi.actionSystem.PlatformCoreDataKeys;
import com.intellij.openapi.actionSystem.Separator;
import com.intellij.openapi.actionSystem.ToggleAction;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.CoroutinesKt;
import com.intellij.openapi.components.ComponentManager;
import com.intellij.openapi.components.ServicesKt;
import com.intellij.openapi.project.DumbAware;
import com.intellij.openapi.project.DumbAwareAction;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.DialogWrapper;
import com.intellij.openapi.ui.Splitter;
import com.intellij.openapi.ui.popup.JBPopupFactory;
import com.intellij.openapi.ui.popup.ListPopup;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.util.UserDataHolder;
import com.intellij.openapi.wm.ToolWindow;
import com.intellij.openapi.wm.ToolWindowManager;
import com.intellij.openapi.wm.ex.ToolWindowEx;
import com.intellij.openapi.wm.ex.ToolWindowManagerListener;
import com.intellij.openapi.wm.impl.InternalDecorator;
import com.intellij.toolWindow.InternalDecoratorImpl;
import com.intellij.ui.JBColor;
import com.intellij.ui.content.Content;
import com.intellij.ui.content.ContentFactory;
import com.intellij.ui.content.ContentManager;
import com.intellij.ui.content.ContentManagerEvent;
import com.intellij.ui.content.ContentManagerListener;
import com.intellij.ui.popup.list.ListPopupImpl;
import com.intellij.util.Alarm;
import com.intellij.util.IncorrectOperationException;
import com.intellij.util.concurrency.AppExecutorUtil;
import com.intellij.util.containers.ContainerUtil;
import com.intellij.util.messages.MessageBusConnection;
import com.intellij.util.messages.Topic;
import java.awt.Color;
import java.awt.Component;
import java.awt.Container;
import java.awt.EventQueue;
import java.awt.event.ContainerEvent;
import java.awt.event.ContainerListener;
import java.beans.PropertyChangeEvent;
import java.beans.PropertyChangeListener;
import java.lang.invoke.LambdaMetafactory;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.function.Supplier;
import javax.swing.JComponent;
import javax.swing.JList;
import kotlin.Metadata;
import kotlin.NoWhenBranchMatchedException;
import kotlin.Pair;
import kotlin.ResultKt;
import kotlin.TuplesKt;
import kotlin.Unit;
import kotlin._Assertions;
import kotlin.collections.ArraysKt;
import kotlin.collections.CollectionsKt;
import kotlin.collections.MapsKt;
import kotlin.collections.SetsKt;
import kotlin.comparisons.ComparisonsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.CoroutineContext;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.PropertyReference0Impl;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.jvm.internal.TypeIntrinsics;
import kotlin.ranges.RangesKt;
import kotlin.reflect.KProperty0;
import kotlin.sequences.Sequence;
import kotlin.sequences.SequenceScope;
import kotlin.sequences.SequencesKt;
import kotlin.time.Duration;
import kotlin.time.DurationKt;
import kotlin.time.DurationUnit;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.CoroutineScopeKt;
import kotlinx.coroutines.Deferred;
import kotlinx.coroutines.DelayKt;
import kotlinx.coroutines.Dispatchers;
import kotlinx.coroutines.ExecutorsKt;
import kotlinx.coroutines.Job;
import kotlinx.coroutines.flow.FlowCollector;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@UiThread
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u008b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010$\n\u0002\u0010\u000e\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010%\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0010!\n\u0002\u0010 \n\u0000\n\u0002\b\u0003\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\b\n\n\u0002\u0010\u0002\n\u0002\b\u0007\n\u0002\u0010\"\n\u0002\b\t\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0007\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u001c\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u0005\n\u0002\u0018\u0002\n\u0002\b\f\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0000\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0002\b\u000b\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u000f*\u0003HKP\b\u0001\u0018\u00002\u00020\u00012\u00020\u00022\u00020\u00032\u00020\u0004:\u001a\u00c4\u0001\u00c5\u0001\u00c6\u0001\u00c7\u0001\u00c8\u0001\u00c9\u0001\u00ca\u0001\u00cb\u0001\u00cc\u0001\u00cd\u0001\u00ce\u0001\u00cf\u0001\u00d0\u0001B\u0011\b\u0007\u0012\u0006\u0010\u0005\u001a\u00020\u0006\u00a2\u0006\u0004\b\u0007\u0010\bJ\b\u0010Y\u001a\u00020ZH\u0016J \u0010[\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+2\u0006\u0010]\u001a\u0002042\u0006\u0010\t\u001a\u00020\nH\u0003J\u0018\u0010^\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+2\u0006\u0010]\u001a\u000204H\u0002J\u0018\u0010_\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+2\u0006\u0010]\u001a\u000204H\u0002J&\u0010`\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+2\f\u0010a\u001a\b\u0012\u0004\u0012\u00020'0b2\u0006\u0010]\u001a\u000204H\u0002J\u0018\u0010`\u001a\u00020Z2\u0006\u0010c\u001a\u0002062\u0006\u0010]\u001a\u000204H\u0002J\b\u0010d\u001a\u00020ZH\u0002J\b\u0010e\u001a\u00020ZH\u0002J\u0010\u0010f\u001a\u00020Z2\u0006\u0010g\u001a\u000209H\u0002J\u0010\u0010h\u001a\u00020Z2\u0006\u0010g\u001a\u000209H\u0002J\u0010\u0010i\u001a\u00020Z2\u0006\u0010j\u001a\u00020'H\u0002J\"\u0010k\u001a\u0004\u0018\u00010l2\n\u0010m\u001a\u0006\u0012\u0002\b\u00030n2\n\b\u0002\u0010o\u001a\u0004\u0018\u000109H\u0002J\u0010\u0010p\u001a\u00020Z2\u0006\u0010q\u001a\u00020lH\u0002J\"\u0010r\u001a\u0010\u0012\u0004\u0012\u00020t\u0012\u0004\u0012\u00020u\u0018\u00010s2\n\u0010m\u001a\u0006\u0012\u0002\b\u00030nH\u0002J\u0010\u0010v\u001a\u00020\u001c2\u0006\u0010j\u001a\u00020'H\u0002J\u0010\u0010w\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+H\u0002J\b\u0010x\u001a\u00020ZH\u0002J\b\u0010y\u001a\u00020ZH\u0002J\u0014\u0010z\u001a\u00020Z2\n\u0010m\u001a\u0006\u0012\u0002\b\u00030nH\u0002J\b\u0010{\u001a\u00020ZH\u0002J(\u0010|\u001a\u0014\u0012\u0010\u0012\u000e\u0012\u0004\u0012\u00020l\u0012\u0004\u0012\u00020;0s0}2\f\u0010~\u001a\b\u0012\u0004\u0012\u00020;0\u007fH\u0002J\u0014\u0010\u0080\u0001\u001a\u0004\u0018\u00010l2\u0007\u0010\u0081\u0001\u001a\u00020\"H\u0002J\u0015\u0010\u0082\u0001\u001a\u0004\u0018\u00010l2\b\u0010\u0083\u0001\u001a\u00030\u0084\u0001H\u0002J\u0013\u0010\u0085\u0001\u001a\u0004\u0018\u00010l2\u0006\u0010c\u001a\u000206H\u0002J\u0013\u0010\u0086\u0001\u001a\u0004\u0018\u00010l2\u0006\u0010\\\u001a\u00020+H\u0002J\u0013\u0010\u0087\u0001\u001a\u0004\u0018\u00010l2\u0006\u0010\\\u001a\u00020+H\u0002J!\u0010\u0088\u0001\u001a\u0004\u0018\u00010l2\u0014\u0010\u0089\u0001\u001a\u000f\u0012\u0004\u0012\u00020l\u0012\u0004\u0012\u00020\u001c0\u008a\u0001H\u0002J\u0012\u0010\u008b\u0001\u001a\u00020Z2\u0007\u0010\u008c\u0001\u001a\u00020+H\u0002J\t\u0010\u008d\u0001\u001a\u00020ZH\u0002J\t\u0010\u008e\u0001\u001a\u00020ZH\u0002J\u0012\u0010\u008f\u0001\u001a\u00020Z2\u0007\u0010\u0090\u0001\u001a\u00020\u001cH\u0002J\t\u0010\u0091\u0001\u001a\u00020ZH\u0002J\t\u0010\u0092\u0001\u001a\u00020ZH\u0002J\u0011\u0010\u0093\u0001\u001a\u00020Z2\u0006\u0010j\u001a\u00020'H\u0017J\u0011\u0010\u0094\u0001\u001a\u00020Z2\u0006\u0010j\u001a\u00020'H\u0017J\u001f\u0010\u0095\u0001\u001a\u00020Z2\b\u0010\u0096\u0001\u001a\u00030\u0097\u00012\n\u0010\u0098\u0001\u001a\u0005\u0018\u00010\u0099\u0001H\u0016J\u001f\u0010\u009a\u0001\u001a\u00020Z2\b\u0010\u0096\u0001\u001a\u00030\u0097\u00012\n\u0010\u0098\u0001\u001a\u0005\u0018\u00010\u0099\u0001H\u0016J\u0012\u0010\u009b\u0001\u001a\u00020Z2\u0007\u0010m\u001a\u00030\u009c\u0001H\u0002J\u0011\u0010\u009d\u0001\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+H\u0002J\u0011\u0010\u009e\u0001\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+H\u0002J\u0016\u0010\u009f\u0001\u001a\u00020Z*\u00030\u00a0\u00012\u0006\u0010]\u001a\u000204H\u0002J\u001e\u0010\u00a1\u0001\u001a\u00020Z2\u0007\u0010\u00a2\u0001\u001a\u0002012\n\b\u0002\u0010g\u001a\u0004\u0018\u000109H\u0002J,\u0010\u00a1\u0001\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+2\u0007\u0010\u00a3\u0001\u001a\u00020;2\b\u0010\u00a4\u0001\u001a\u00030\u00a5\u00012\u0006\u0010]\u001a\u000204H\u0002J8\u0010\u00a6\u0001\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+2\u0007\u0010\u00a3\u0001\u001a\u00020;2\b\u0010\u00a4\u0001\u001a\u00030\u00a5\u00012\u0006\u0010]\u001a\u0002042\n\b\u0002\u0010g\u001a\u0004\u0018\u000109H\u0002J8\u0010\u00a7\u0001\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+2\u0007\u0010\u00a8\u0001\u001a\u00020;2\b\u0010\u00a4\u0001\u001a\u00030\u00a5\u00012\u0006\u0010]\u001a\u0002042\n\b\u0002\u0010g\u001a\u0004\u0018\u000109H\u0002J8\u0010\u00a7\u0001\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+2\b\u0010\u00a9\u0001\u001a\u00030\u0097\u00012\u0007\u0010\u00a8\u0001\u001a\u00020;2\u0006\u0010]\u001a\u0002042\n\b\u0002\u0010g\u001a\u0004\u0018\u000109H\u0002J\t\u0010\u00aa\u0001\u001a\u00020ZH\u0002J\u001a\u0010\u00ab\u0001\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+2\u0007\u0010\u00ac\u0001\u001a\u00020,H\u0003J$\u0010\u00ab\u0001\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+2\u0007\u0010\u00a8\u0001\u001a\u00020;2\b\u0010\u00a4\u0001\u001a\u00030\u00a5\u0001H\u0002J\u0011\u0010\u00ad\u0001\u001a\u00020Z2\u0006\u0010\\\u001a\u00020+H\u0002J%\u0010\u00ae\u0001\u001a\u00030\u0097\u00012\u0006\u0010\\\u001a\u00020+2\u0007\u0010\u00a8\u0001\u001a\u00020;2\b\u0010\u00a4\u0001\u001a\u00030\u00a5\u0001H\u0002J+\u0010\u00af\u0001\u001a\u00020/2\u0006\u0010\\\u001a\u00020+2\u0007\u0010\u00a8\u0001\u001a\u00020;2\u000f\u0010\u00b0\u0001\u001a\n\u0012\u0005\u0012\u00030\u0097\u00010\u00b1\u0001H\u0002J\u001f\u0010\u00b2\u0001\u001a\u00020Z2\n\u0010\u00b3\u0001\u001a\u0005\u0018\u00010\u00b4\u00012\b\u0010\u00b5\u0001\u001a\u00030\u00b6\u0001H\u0002J\n\u0010\u00b7\u0001\u001a\u00030\u00b8\u0001H\u0002J\u0010\u0010\u00b9\u0001\u001a\t\u0012\u0005\u0012\u00030\u00ba\u00010FH\u0002J=\u0010\u00bb\u0001\u001a\u00020Z2,\u0010\u00bc\u0001\u001a'\b\u0001\u0012\u0004\u0012\u00020?\u0012\u000b\u0012\t\u0012\u0004\u0012\u00020Z0\u00be\u0001\u0012\u0007\u0012\u0005\u0018\u00010\u0099\u00010\u00bd\u0001\u00a2\u0006\u0003\b\u00bf\u0001H\u0003\u00a2\u0006\u0003\u0010\u00c0\u0001J\u001b\u0010\u00c1\u0001\u001a\u00020Z2\u0010\b\u0001\u0010\u00bc\u0001\u001a\t\u0012\u0004\u0012\u00020Z0\u00c2\u0001H\u0003J\u001b\u0010\u00c3\u0001\u001a\u00020Z2\u0010\b\u0001\u0010\u00bc\u0001\u001a\t\u0012\u0004\u0012\u00020Z0\u00c2\u0001H\u0003R\u000e\u0010\u0005\u001a\u00020\u0006X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0019\u0010\t\u001a\u00070\n\u00a2\u0006\u0002\b\u000b8CX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b\f\u0010\rR\u0016\u0010\u000e\u001a\n \u0010*\u0004\u0018\u00010\u000f0\u000fX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0011\u001a\u00020\u0012X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0013\u001a\u00020\u0014X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0015\u001a\u00020\u00168CX\u0082\u0004\u00a2\u0006\u0006\u001a\u0004\b\u0017\u0010\u0018R\u000e\u0010\u0019\u001a\u00020\u001aX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u001b\u001a\u00020\u001cX\u0082\u000e\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u001d\u001a\u00020\u001cX\u0082\u000e\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u001e\u001a\u00020\u001cX\u0082\u000e\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u001f\u001a\u00020\u001cX\u0082\u000e\u00a2\u0006\u0002\n\u0000R*\u0010 \u001a\u001e\u0012\u0004\u0012\u00020\"\u0012\u0004\u0012\u00020#0!j\u000e\u0012\u0004\u0012\u00020\"\u0012\u0004\u0012\u00020#`$X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001e\u0010%\u001a\u0012\u0012\u0004\u0012\u00020'0&j\b\u0012\u0004\u0012\u00020'`(X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u0010)\u001a\u000e\u0012\u0004\u0012\u00020+\u0012\u0004\u0012\u00020,0*X\u0082\u000e\u00a2\u0006\u0002\n\u0000R\u001a\u0010-\u001a\u000e\u0012\u0004\u0012\u00020+\u0012\u0004\u0012\u00020/0.X\u0082\u000e\u00a2\u0006\u0002\n\u0000R\u001a\u00100\u001a\u000e\u0012\u0004\u0012\u00020+\u0012\u0004\u0012\u0002010.X\u0082\u000e\u00a2\u0006\u0002\n\u0000R\u001a\u00102\u001a\u000e\u0012\u0004\u0012\u00020+\u0012\u0004\u0012\u00020403X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u00105\u001a\u000e\u0012\u0004\u0012\u000206\u0012\u0004\u0012\u00020403X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u00107\u001a\u000e\u0012\u0004\u0012\u00020+\u0012\u0004\u0012\u00020403X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u00108\u001a\u000e\u0012\u0004\u0012\u00020+\u0012\u0004\u0012\u00020903X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001a\u0010:\u001a\u000e\u0012\u0004\u0012\u00020;\u0012\u0004\u0012\u00020903X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010<\u001a\u00020=X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010>\u001a\u00020?X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u001e\u0010A\u001a\u00020\u001c2\u0006\u0010@\u001a\u00020\u001c@BX\u0082\u000e\u00a2\u0006\b\n\u0000\"\u0004\bB\u0010CR:\u0010D\u001a.\u0012\f\u0012\n \u0010*\u0004\u0018\u00010909 \u0010*\u0015\u0012\f\u0012\n \u0010*\u0004\u0018\u000109090F\u00a2\u0006\u0002\b\u000b0E\u00a2\u0006\u0002\b\u000bX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0010\u0010G\u001a\u00020HX\u0082\u0004\u00a2\u0006\u0004\n\u0002\u0010IR\u0010\u0010J\u001a\u00020KX\u0082\u0004\u00a2\u0006\u0004\n\u0002\u0010LR\u000e\u0010M\u001a\u00020NX\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0010\u0010O\u001a\u00020PX\u0082\u0004\u00a2\u0006\u0004\n\u0002\u0010QR$\u0010R\u001a\u00020\u001c2\u0006\u0010@\u001a\u00020\u001c8B@BX\u0082\u000e\u00a2\u0006\f\u001a\u0004\bS\u0010T\"\u0004\bU\u0010CR$\u0010V\u001a\u00020\u001c2\u0006\u0010@\u001a\u00020\u001c8B@BX\u0082\u000e\u00a2\u0006\f\u001a\u0004\bW\u0010T\"\u0004\bX\u0010C\u00a8\u0006\u00d1\u0001"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager;", "Lcom/android/tools/idea/streaming/emulator/RunningEmulatorCatalog$Listener;", "Lcom/android/tools/idea/streaming/core/DeviceClientRegistry$Listener;", "Lcom/intellij/openapi/project/DumbAware;", "Lcom/intellij/openapi/Disposable;", "toolWindow", "Lcom/intellij/openapi/wm/ex/ToolWindowEx;", "<init>", "(Lcom/intellij/openapi/wm/ex/ToolWindowEx;)V", "project", "Lcom/intellij/openapi/project/Project;", "Lorg/jetbrains/annotations/NotNull;", "getProject", "()Lcom/intellij/openapi/project/Project;", "projectProperties", "Lcom/intellij/ide/util/PropertiesComponent;", "kotlin.jvm.PlatformType", "emulatorSettings", "Lcom/android/tools/idea/streaming/EmulatorSettings;", "deviceMirroringSettings", "Lcom/android/tools/idea/streaming/DeviceMirroringSettings;", "deviceProvisioner", "Lcom/android/sdklib/deviceprovisioner/DeviceProvisioner;", "getDeviceProvisioner", "()Lcom/android/sdklib/deviceprovisioner/DeviceProvisioner;", "deviceClientRegistry", "Lcom/android/tools/idea/streaming/core/DeviceClientRegistry;", "initialized", "", "contentShown", "initialContentUpdate", "mirroringConfirmationDialogShowing", "savedUiState", "Ljava/util/HashMap;", "Lcom/android/tools/idea/streaming/core/StreamingDeviceId;", "Lcom/android/tools/idea/streaming/core/AbstractDevicePanel$UiState;", "Lkotlin/collections/HashMap;", "emulators", "Ljava/util/HashSet;", "Lcom/android/tools/idea/streaming/emulator/EmulatorController;", "Lkotlin/collections/HashSet;", "onlineDevices", "", "", "Lcom/android/tools/idea/streaming/core/ConnectedDevice;", "deviceClients", "", "Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$DeviceClientWithHandle;", "devicesExcludedFromMirroring", "Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$DeviceDescription;", "recentAttentionRequests", "Lcom/github/benmanes/caffeine/cache/Cache;", "Lcom/android/tools/idea/streaming/core/ActivationLevel;", "recentAvdLaunches", "Ljava/nio/file/Path;", "recentDisconnections", "recentAvdStartRequesters", "Lcom/intellij/ui/content/ContentManager;", "recentRemoteDeviceRequesters", "Lcom/android/sdklib/deviceprovisioner/DeviceHandle;", "alarm", "Lcom/intellij/util/Alarm;", "toolWindowScope", "Lkotlinx/coroutines/CoroutineScope;", "value", "pairedDevicesLayoutUpdateRequired", "setPairedDevicesLayoutUpdateRequired", "(Z)V", "contentManagers", "", "", "contentManagerListener", "com/android/tools/idea/streaming/core/StreamingToolWindowManager$contentManagerListener$1", "Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$contentManagerListener$1;", "decoratorListener", "com/android/tools/idea/streaming/core/StreamingToolWindowManager$decoratorListener$1", "Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$decoratorListener$1;", "proportionChangeListener", "Ljava/beans/PropertyChangeListener;", "connectionStateListener", "com/android/tools/idea/streaming/core/StreamingToolWindowManager$connectionStateListener$1", "Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$connectionStateListener$1;", "deviceFrameVisible", "getDeviceFrameVisible", "()Z", "setDeviceFrameVisible", "zoomToolbarIsVisible", "getZoomToolbarIsVisible", "setZoomToolbarIsVisible", "dispose", "", "onDeviceHeadsUp", "serialNumber", "activation", "addAttentionRequestAndTriggerEmulatorCatalogUpdate", "onPhysicalDeviceHeadsUp", "onEmulatorHeadsUp", "runningEmulators", "", "avdFolder", "onToolWindowShown", "onToolWindowHidden", "adoptContentManager", "contentManager", "removeContentManager", "addEmulatorPanel", "emulator", "addPanel", "Lcom/intellij/ui/content/Content;", "panel", "Lcom/android/tools/idea/streaming/core/AbstractDevicePanel;", "targetContentManager", "reportDuplicatePanel", "content", "getPairLayoutAndDecorator", "Lkotlin/Pair;", "Lcom/android/tools/idea/streaming/core/PairLayout;", "Lcom/intellij/openapi/wm/impl/InternalDecorator;", "removeEmulatorPanel", "removePhysicalDevicePanel", "createEmptyStatePanel", "viewSelectionChanged", "createContentIfNecessary", "updatePairedDevicesLayouts", "buildContentDeviceHandleMapping", "Lkotlin/sequences/Sequence;", "devices", "", "findContentByDeviceId", "deviceId", "findContentByEmulatorId", "emulatorId", "Lcom/android/tools/idea/streaming/emulator/EmulatorId;", "findContentByAvdFolder", "findContentBySerialNumber", "findContentBySerialNumberOfPhysicalDevice", "findContent", "predicate", "Lkotlin/Function1;", "dumpTraceAndShowNotification", "message", "repairContentManagesBookkeeping", "updateLiveIndicator", "setLiveIndicator", "live", "showToolWindowName", "hideToolWindowName", "emulatorAdded", "emulatorRemoved", "deviceClientAdded", "client", "Lcom/android/tools/idea/streaming/device/DeviceClient;", "requester", "", "deviceClientRemoved", "panelClosed", "Lcom/android/tools/idea/streaming/device/DeviceToolWindowPanel;", "deactivateMirroring", "stopMirroring", "activate", "Lcom/intellij/openapi/wm/ToolWindow;", "activateMirroring", "deviceDescription", "handle", "config", "Lcom/android/tools/idea/streaming/device/DeviceConfiguration;", "startMirroringIfConfirmed", "startMirroring", "deviceHandle", "deviceClient", "updateMirroringHandlesFlow", "deviceConnected", "device", "rememberDisconnectedDevice", "getOrCreateDeviceClient", "adoptDeviceClient", "clientSupplier", "Ljava/util/function/Supplier;", "showDeviceActionPopup", "anchorComponent", "Ljava/awt/Component;", "dataContext", "Lcom/intellij/openapi/actionSystem/DataContext;", "createDeviceActions", "Lcom/intellij/openapi/actionSystem/DefaultActionGroup;", "getStartableVirtualDevices", "Lcom/android/sdklib/internal/avd/AvdInfo;", "launchOnEdt", "block", "Lkotlin/Function2;", "Lkotlin/coroutines/Continuation;", "Lkotlin/ExtensionFunctionType;", "(Lkotlin/jvm/functions/Function2;)V", "invokeLater", "Lkotlin/Function0;", "invokeLaterIfNeeded", "MyDeviceHeadsUpListener", "ToggleDeviceFrameAction", "ToggleZoomToolbarAction", "PhysicalDeviceWatcher", "DeviceClientWithHandle", "NewTabAction", "StartDeviceMirroringAction", "StartRemoteDeviceAction", "ReserveRemoteDeviceAction", "StartAvdAction", "MirroringActivator", "MirroringDeactivator", "DeviceDescription", "intellij.android.streaming"})
@SourceDebugExtension(value={"SMAP\nStreamingToolWindowManager.kt\nKotlin\n*S Kotlin\n*F\n+ 1 StreamingToolWindowManager.kt\ncom/android/tools/idea/streaming/core/StreamingToolWindowManager\n+ 2 service.kt\ncom/intellij/openapi/components/ServiceKt\n+ 3 services.kt\ncom/intellij/openapi/components/ServicesKt\n+ 4 fake.kt\nkotlin/jvm/internal/FakeKt\n+ 5 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n+ 6 ArraysJVM.kt\nkotlin/collections/ArraysKt__ArraysJVMKt\n+ 7 Maps.kt\nkotlin/collections/MapsKt__MapsKt\n*L\n1#1,1781:1\n42#2,3:1782\n30#3,2:1785\n30#3,2:1793\n1#4:1787\n777#5:1788\n873#5,2:1789\n1915#5,2:1791\n777#5:1804\n873#5,2:1805\n37#6,2:1795\n567#7:1797\n552#7,6:1798\n*S KotlinDebug\n*F\n+ 1 StreamingToolWindowManager.kt\ncom/android/tools/idea/streaming/core/StreamingToolWindowManager\n*L\n187#1:1782,3\n185#1:1785,2\n1080#1:1793,2\n465#1:1788\n465#1:1789,2\n853#1:1791,2\n1222#1:1804\n1222#1:1805,2\n1179#1:1795,2\n1221#1:1797\n1221#1:1798,6\n*E\n"})
public final class StreamingToolWindowManager
implements RunningEmulatorCatalog.Listener,
DeviceClientRegistry.Listener,
DumbAware,
Disposable {
    @NotNull
    private final ToolWindowEx toolWindow;
    private final PropertiesComponent projectProperties;
    @NotNull
    private final EmulatorSettings emulatorSettings;
    @NotNull
    private final DeviceMirroringSettings deviceMirroringSettings;
    @NotNull
    private final DeviceClientRegistry deviceClientRegistry;
    private boolean initialized;
    private boolean contentShown;
    private boolean initialContentUpdate;
    private boolean mirroringConfirmationDialogShowing;
    @NotNull
    private final HashMap<StreamingDeviceId, AbstractDevicePanel.UiState> savedUiState;
    @NotNull
    private final HashSet<EmulatorController> emulators;
    @NotNull
    private Map<String, ConnectedDevice> onlineDevices;
    @NotNull
    private Map<String, DeviceClientWithHandle> deviceClients;
    @NotNull
    private Map<String, DeviceDescription> devicesExcludedFromMirroring;
    @NotNull
    private final Cache<String, ActivationLevel> recentAttentionRequests;
    @NotNull
    private final Cache<Path, ActivationLevel> recentAvdLaunches;
    @NotNull
    private final Cache<String, ActivationLevel> recentDisconnections;
    @NotNull
    private final Cache<String, ContentManager> recentAvdStartRequesters;
    @NotNull
    private final Cache<DeviceHandle, ContentManager> recentRemoteDeviceRequesters;
    @NotNull
    private final Alarm alarm;
    @NotNull
    private final CoroutineScope toolWindowScope;
    private boolean pairedDevicesLayoutUpdateRequired;
    @NotNull
    private final List<ContentManager> contentManagers;
    @NotNull
    private final contentManagerListener.1 contentManagerListener;
    @NotNull
    private final decoratorListener.1 decoratorListener;
    @NotNull
    private final PropertyChangeListener proportionChangeListener;
    @NotNull
    private final connectionStateListener.1 connectionStateListener;

    @AnyThread
    public StreamingToolWindowManager(@NotNull ToolWindowEx toolWindow) {
        Intrinsics.checkNotNullParameter((Object)toolWindow, (String)"toolWindow");
        this.toolWindow = toolWindow;
        this.projectProperties = PropertiesComponent.getInstance((Project)this.getProject());
        this.emulatorSettings = EmulatorSettings.Companion.getInstance();
        this.deviceMirroringSettings = DeviceMirroringSettings.Companion.getInstance();
        boolean $i$f$service = false;
        Class<DeviceClientRegistry> serviceClass$iv = DeviceClientRegistry.class;
        Object object = ApplicationManager.getApplication().getService(serviceClass$iv);
        if (object == null) {
            throw new RuntimeException("Cannot find service " + serviceClass$iv.getName() + " (classloader=" + serviceClass$iv.getClassLoader() + ", client=" + ClientId.Companion.getCurrentOrNull() + ')');
        }
        this.deviceClientRegistry = (DeviceClientRegistry)object;
        this.savedUiState = new HashMap();
        this.emulators = new HashSet();
        this.onlineDevices = MapsKt.emptyMap();
        this.deviceClients = new LinkedHashMap();
        this.devicesExcludedFromMirroring = new LinkedHashMap();
        this.recentAttentionRequests = StreamingToolWindowManagerKt.access$buildCache-LRDsOJo(StreamingToolWindowManagerKt.access$getATTENTION_REQUEST_EXPIRATION$p());
        this.recentAvdLaunches = StreamingToolWindowManagerKt.access$buildCache-LRDsOJo(StreamingToolWindowManagerKt.access$getATTENTION_REQUEST_EXPIRATION$p());
        this.recentDisconnections = StreamingToolWindowManagerKt.access$buildCache-LRDsOJo(StreamingToolWindowManagerKt.access$getAUTO_RECONNECTION_TIMEOUT$p());
        this.recentAvdStartRequesters = StreamingToolWindowManagerKt.access$buildCache-LRDsOJo(StreamingToolWindowManagerKt.access$getATTENTION_REQUEST_EXPIRATION$p());
        this.recentRemoteDeviceRequesters = StreamingToolWindowManagerKt.access$buildWeakCache-LRDsOJo(StreamingToolWindowManagerKt.access$getREMOTE_DEVICE_REQUEST_EXPIRATION$p());
        this.alarm = new Alarm(Alarm.ThreadToUse.SWING_THREAD, (Disposable)this);
        this.toolWindowScope = CoroutineUtilsKt.createCoroutineScope$default((Disposable)this, null, null, (int)3, null);
        List list2 = ContainerUtil.createLockFreeCopyOnWriteList();
        Intrinsics.checkNotNullExpressionValue((Object)list2, (String)"createLockFreeCopyOnWriteList(...)");
        this.contentManagers = list2;
        this.contentManagerListener = new ContentManagerListener(this){
            final /* synthetic */ StreamingToolWindowManager this$0;
            {
                this.this$0 = $receiver;
            }

            public void selectionChanged(ContentManagerEvent event) {
                Intrinsics.checkNotNullParameter((Object)event, (String)"event");
                FlightRecorder.log(() -> contentManagerListener.1.selectionChanged$lambda$0(event, this.this$0));
                if (event.getOperation() != ContentManagerEvent.ContentOperation.remove || !((Boolean)Content.TEMPORARY_REMOVED_KEY.get((UserDataHolder)event.getContent(), (Object)false)).booleanValue()) {
                    StreamingToolWindowManager.access$viewSelectionChanged(this.this$0);
                }
            }

            public void contentRemoveQuery(ContentManagerEvent event) {
                Intrinsics.checkNotNullParameter((Object)event, (String)"event");
                Content content2 = event.getContent();
                Intrinsics.checkNotNullExpressionValue((Object)content2, (String)"getContent(...)");
                Content content3 = content2;
                FlightRecorder.log(() -> contentManagerListener.1.contentRemoveQuery$lambda$1(content3, this.this$0));
                if (((Boolean)Content.TEMPORARY_REMOVED_KEY.get((UserDataHolder)content3, (Object)false)).booleanValue()) {
                    return;
                }
                JComponent jComponent = content3.getComponent();
                AbstractDevicePanel abstractDevicePanel = jComponent instanceof AbstractDevicePanel ? (AbstractDevicePanel)((Object)jComponent) : null;
                if (abstractDevicePanel == null) {
                    return;
                }
                AbstractDevicePanel panel2 = abstractDevicePanel;
                if (!StreamingToolWindowManager.access$getInitialContentUpdate$p(this.this$0)) {
                    AbstractDevicePanel abstractDevicePanel2 = panel2;
                    if (abstractDevicePanel2 instanceof EmulatorToolWindowPanel) {
                        ((EmulatorToolWindowPanel)panel2).getEmulator().shutdown();
                    } else if (abstractDevicePanel2 instanceof DeviceToolWindowPanel) {
                        StreamingToolWindowManager.access$panelClosed(this.this$0, (DeviceToolWindowPanel)panel2);
                    }
                }
                StreamingToolWindowManager.access$getSavedUiState$p(this.this$0).remove(panel2.getId());
                if (StreamingToolWindowManager.access$getContentManagers$p(this.this$0).size() == 1) {
                    ContentManager contentManager = content3.getManager();
                    boolean bl = contentManager != null ? contentManager.getContentCount() == 1 : false;
                    if (bl) {
                        if (StreamingToolWindowManager.access$getContentShown$p(this.this$0)) {
                            StreamingToolWindowManager.access$createEmptyStatePanel(this.this$0);
                        }
                        StreamingToolWindowManager.access$setLiveIndicator(this.this$0, false);
                    }
                }
            }

            private static final Object selectionChanged$lambda$0(ContentManagerEvent $event, StreamingToolWindowManager this$0) {
                String string = TraceUtils.getCurrentTime();
                Content content2 = $event.getContent();
                Intrinsics.checkNotNullExpressionValue((Object)content2, (String)"getContent(...)");
                return string + " ContentManagerListener.selectionChanged " + StreamingToolWindowManagerKt.access$getDeviceId(content2) + " contentManager: " + TraceUtils.getSimpleId((Object)$event.getContent().getManager()) + " " + StreamingToolWindowManagerKt.access$getTemporarilyRemoved($event.getContent()) + " contentManagers.size: " + StreamingToolWindowManager.access$getContentManagers$p(this$0).size();
            }

            private static final Object contentRemoveQuery$lambda$1(Content $content, StreamingToolWindowManager this$0) {
                return TraceUtils.getCurrentTime() + " ContentManagerListener.contentRemoveQuery " + StreamingToolWindowManagerKt.access$getTracingId($content) + " contentManager: " + TraceUtils.getSimpleId((Object)$content.getManager()) + " " + StreamingToolWindowManagerKt.access$getTemporarilyRemoved($content) + " contentManagers.size: " + StreamingToolWindowManager.access$getContentManagers$p(this$0).size();
            }
        };
        this.decoratorListener = new ContainerListener(this){
            final /* synthetic */ StreamingToolWindowManager this$0;
            {
                this.this$0 = $receiver;
            }

            public void componentAdded(ContainerEvent event) {
                Intrinsics.checkNotNullParameter((Object)event, (String)"event");
                Component child = event.getChild();
                if (child instanceof Splitter) {
                    ((Splitter)child).addPropertyChangeListener("proportion", StreamingToolWindowManager.access$getProportionChangeListener$p(this.this$0));
                    StreamingToolWindowManager.access$setPairedDevicesLayoutUpdateRequired(this.this$0, true);
                }
            }

            public void componentRemoved(ContainerEvent event) {
                Intrinsics.checkNotNullParameter((Object)event, (String)"event");
                Component child = event.getChild();
                if (child instanceof Splitter) {
                    ((Splitter)child).removePropertyChangeListener("proportion", StreamingToolWindowManager.access$getProportionChangeListener$p(this.this$0));
                    StreamingToolWindowManager.access$setPairedDevicesLayoutUpdateRequired(this.this$0, true);
                }
            }
        };
        this.proportionChangeListener = arg_0 -> StreamingToolWindowManager.proportionChangeListener$lambda$0(this, arg_0);
        this.connectionStateListener = new EmulatorController.ConnectionStateListener(this){
            final /* synthetic */ StreamingToolWindowManager this$0;
            {
                this.this$0 = $receiver;
            }

            @AnyThread
            public void connectionStateChanged(EmulatorController emulator, EmulatorController.ConnectionState connectionState) {
                Intrinsics.checkNotNullParameter((Object)((Object)emulator), (String)"emulator");
                Intrinsics.checkNotNullParameter((Object)((Object)connectionState), (String)"connectionState");
                if (connectionState == EmulatorController.ConnectionState.DISCONNECTED) {
                    StreamingToolWindowManager.access$invokeLaterIfNeeded(this.this$0, () -> connectionStateListener.1.connectionStateChanged$lambda$0(this.this$0, emulator));
                }
            }

            private static final Unit connectionStateChanged$lambda$0(StreamingToolWindowManager this$0, EmulatorController $emulator) {
                if (StreamingToolWindowManager.access$removeEmulatorPanel(this$0, $emulator)) {
                    StreamingToolWindowManager.access$getEmulators$p(this$0).remove((Object)((Object)$emulator));
                }
                return Unit.INSTANCE;
            }
        };
        FlightRecorder.initialize((int)10000);
        Disposer.register((Disposable)this.toolWindow.getDisposable(), (Disposable)this);
        EmulatorNotificationDispatcher.Companion.getInstance();
        RunningEmulatorCatalog.Companion.getInstance().addListener(this, 10000L);
        this.deviceClientRegistry.addListener(this);
        new PhysicalDeviceWatcher(this);
        MessageBusConnection messageBusConnection = this.getProject().getMessageBus().connect((Disposable)this);
        Topic topic = ToolWindowManagerListener.TOPIC;
        Intrinsics.checkNotNullExpressionValue((Object)topic, (String)"TOPIC");
        messageBusConnection.subscribe(topic, (Object)new ToolWindowManagerListener(){

            public void stateChanged(ToolWindowManager toolWindowManager, ToolWindow toolWindow, ToolWindowManagerListener.ToolWindowManagerEventType changeType) {
                Intrinsics.checkNotNullParameter((Object)toolWindowManager, (String)"toolWindowManager");
                Intrinsics.checkNotNullParameter((Object)toolWindow, (String)"toolWindow");
                Intrinsics.checkNotNullParameter((Object)changeType, (String)"changeType");
                if (!Intrinsics.areEqual((Object)toolWindow, (Object)toolWindow)) {
                    return;
                }
                switch (WhenMappings.$EnumSwitchMapping$0[changeType.ordinal()]) {
                    case 1: 
                    case 2: 
                    case 3: 
                    case 4: {
                        toolWindowManager.invokeLater(() -> 1.stateChanged$lambda$0(toolWindow, this));
                    }
                }
            }

            /*
             * WARNING - Removed try catching itself - possible behaviour change.
             */
            private static final void stateChanged$lambda$0(ToolWindow $toolWindow, StreamingToolWindowManager this$0) {
                if (!$toolWindow.isDisposed()) {
                    if ($toolWindow.isVisible()) {
                        this$0.initialContentUpdate = true;
                        try {
                            this$0.onToolWindowShown();
                        }
                        finally {
                            this$0.initialContentUpdate = false;
                        }
                    } else {
                        this$0.onToolWindowHidden();
                    }
                }
            }

            @Metadata(mv={2, 0, 0}, k=3, xi=48)
            public static final class WhenMappings {
                public static final /* synthetic */ int[] $EnumSwitchMapping$0;

                static {
                    int[] nArray = new int[ToolWindowManagerListener.ToolWindowManagerEventType.values().length];
                    try {
                        nArray[ToolWindowManagerListener.ToolWindowManagerEventType.ActivateToolWindow.ordinal()] = 1;
                    }
                    catch (NoSuchFieldError noSuchFieldError) {
                        // empty catch block
                    }
                    try {
                        nArray[ToolWindowManagerListener.ToolWindowManagerEventType.ShowToolWindow.ordinal()] = 2;
                    }
                    catch (NoSuchFieldError noSuchFieldError) {
                        // empty catch block
                    }
                    try {
                        nArray[ToolWindowManagerListener.ToolWindowManagerEventType.HideToolWindow.ordinal()] = 3;
                    }
                    catch (NoSuchFieldError noSuchFieldError) {
                        // empty catch block
                    }
                    try {
                        nArray[ToolWindowManagerListener.ToolWindowManagerEventType.MovedOrResized.ordinal()] = 4;
                    }
                    catch (NoSuchFieldError noSuchFieldError) {
                        // empty catch block
                    }
                    $EnumSwitchMapping$0 = nArray;
                }
            }
        });
        Topic<DeviceHeadsUpListener> topic2 = DeviceHeadsUpListener.TOPIC;
        Intrinsics.checkNotNullExpressionValue(topic2, (String)"TOPIC");
        messageBusConnection.subscribe(topic2, (Object)new MyDeviceHeadsUpListener());
    }

    @AnyThread
    private final Project getProject() {
        Project project = this.toolWindow.getProject();
        Intrinsics.checkNotNullExpressionValue((Object)project, (String)"getProject(...)");
        return project;
    }

    @AnyThread
    private final DeviceProvisioner getDeviceProvisioner() {
        ComponentManager $this$service$iv = (ComponentManager)this.getProject();
        boolean $i$f$service = false;
        Class<DeviceProvisionerService> serviceClass$iv = DeviceProvisionerService.class;
        Object object = $this$service$iv.getService(serviceClass$iv);
        if (object == null) {
            throw ServicesKt.serviceNotFoundError((ComponentManager)$this$service$iv, serviceClass$iv);
        }
        return ((DeviceProvisionerService)object).getDeviceProvisioner();
    }

    private final void setPairedDevicesLayoutUpdateRequired(boolean value2) {
        if (this.pairedDevicesLayoutUpdateRequired != value2) {
            this.pairedDevicesLayoutUpdateRequired = value2;
            if (value2) {
                this.launchOnEdt((Function2<? super CoroutineScope, ? super Continuation<? super Unit>, ? extends Object>)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, null){
                    int label;
                    final /* synthetic */ StreamingToolWindowManager this$0;
                    {
                        this.this$0 = $receiver;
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
                                this.label = 1;
                                v0 = DelayKt.delay-VtjQ1oo((long)DurationKt.toDuration((int)500, (DurationUnit)DurationUnit.MILLISECONDS), (Continuation)((Continuation)this));
                                if (v0 == var2_2) {
                                    return var2_2;
                                }
                                ** GOTO lbl14
                            }
                            case 1: {
                                ResultKt.throwOnFailure((Object)$result);
                                v0 = $result;
lbl14:
                                // 2 sources

                                StreamingToolWindowManager.access$updatePairedDevicesLayouts(this.this$0);
                                StreamingToolWindowManager.access$setPairedDevicesLayoutUpdateRequired$p(this.this$0, false);
                                return Unit.INSTANCE;
                            }
                        }
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }

                    public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }
                }));
            }
        }
    }

    private final boolean getDeviceFrameVisible() {
        return this.projectProperties.getBoolean("com.android.tools.idea.streaming.emulator.frame.visible", true);
    }

    private final void setDeviceFrameVisible(boolean value2) {
        this.projectProperties.setValue("com.android.tools.idea.streaming.emulator.frame.visible", value2, true);
        for (ContentManager contentManager : this.contentManagers) {
            int n = contentManager.getContentCount();
            for (int i = 0; i < n; ++i) {
                Content content2 = contentManager.getContent(i);
                JComponent jComponent = content2 != null ? content2.getComponent() : null;
                AbstractDevicePanel abstractDevicePanel = jComponent instanceof AbstractDevicePanel ? (AbstractDevicePanel)((Object)jComponent) : null;
                if (abstractDevicePanel == null) continue;
                abstractDevicePanel.setDeviceFrameVisible$intellij_android_streaming(value2);
            }
        }
    }

    private final boolean getZoomToolbarIsVisible() {
        return this.projectProperties.getBoolean("com.android.tools.idea.streaming.zoom.toolbar.visible", true);
    }

    private final void setZoomToolbarIsVisible(boolean value2) {
        this.projectProperties.setValue("com.android.tools.idea.streaming.zoom.toolbar.visible", value2, true);
        for (ContentManager contentManager : this.contentManagers) {
            int n = contentManager.getContentCount();
            for (int i = 0; i < n; ++i) {
                Content content2 = contentManager.getContent(i);
                JComponent jComponent = content2 != null ? content2.getComponent() : null;
                AbstractDevicePanel abstractDevicePanel = jComponent instanceof AbstractDevicePanel ? (AbstractDevicePanel)((Object)jComponent) : null;
                if (abstractDevicePanel == null) continue;
                abstractDevicePanel.setZoomToolbarVisible$intellij_android_streaming(value2);
            }
        }
    }

    public void dispose() {
        this.deviceClientRegistry.removeListener(this);
        this.contentManagers.clear();
        this.onToolWindowHidden();
        RunningEmulatorCatalog.Companion.getInstance().removeListener(this);
    }

    @AnyThread
    private final void onDeviceHeadsUp(String serialNumber, ActivationLevel activation, Project project) {
        if (Intrinsics.areEqual((Object)project, (Object)this.toolWindow.getProject())) {
            this.invokeLaterIfNeeded((Function0<Unit>)((Function0)() -> StreamingToolWindowManager.onDeviceHeadsUp$lambda$0(this, serialNumber, activation)));
        }
    }

    private final void addAttentionRequestAndTriggerEmulatorCatalogUpdate(String serialNumber, ActivationLevel activation) {
        this.recentAttentionRequests.put((Object)serialNumber, (Object)activation);
        this.alarm.addRequest(() -> this.recentAttentionRequests.cleanUp(), Duration.getInWholeMicroseconds-impl((long)StreamingToolWindowManagerKt.access$getATTENTION_REQUEST_EXPIRATION$p()));
        if (StreamingToolWindowManagerKt.access$isLocalEmulator(serialNumber)) {
            Deferred<Set<EmulatorController>> deferred = RunningEmulatorCatalog.Companion.getInstance().updateNow();
            this.launchOnEdt((Function2<? super CoroutineScope, ? super Continuation<? super Unit>, ? extends Object>)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(deferred, this, serialNumber, activation, null){
                int label;
                final /* synthetic */ Deferred<Set<EmulatorController>> $deferred;
                final /* synthetic */ StreamingToolWindowManager this$0;
                final /* synthetic */ String $serialNumber;
                final /* synthetic */ ActivationLevel $activation;
                {
                    this.$deferred = $deferred;
                    this.this$0 = $receiver;
                    this.$serialNumber = $serialNumber;
                    this.$activation = $activation;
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
                            this.label = 1;
                            v0 = this.$deferred.await((Continuation)this);
                            ** if (v0 != var3_2) goto lbl11
lbl10:
                            // 1 sources

                            return var3_2;
lbl11:
                            // 1 sources

                            ** GOTO lbl17
                        }
                        case 1: {
                            try {
                                ResultKt.throwOnFailure((Object)$result);
                                v0 = $result;
lbl17:
                                // 2 sources

                                emulators = (Set)v0;
                                StreamingToolWindowManager.access$onEmulatorHeadsUp(this.this$0, this.$serialNumber, emulators, this.$activation);
                            }
                            catch (Exception var2_4) {
                                // empty catch block
                            }
                            return Unit.INSTANCE;
                        }
                    }
                    throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                }

                public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                    return (Continuation)new /* invalid duplicate definition of identical inner class */;
                }

                public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                    return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                }
            }));
        }
    }

    private final void onPhysicalDeviceHeadsUp(String serialNumber, ActivationLevel activation) {
        Content content2;
        Content content3 = content2 = this.findContentBySerialNumberOfPhysicalDevice(serialNumber);
        if (content3 != null) {
            StreamingToolWindowManagerKt.access$select(content3, activation);
        } else {
            this.recentAttentionRequests.put((Object)serialNumber, (Object)activation);
        }
        this.activate((ToolWindow)this.toolWindow, activation);
    }

    private final void onEmulatorHeadsUp(String serialNumber, Set<EmulatorController> runningEmulators, ActivationLevel activation) {
        Object v0;
        block3: {
            Iterable iterable = runningEmulators;
            for (Object t : iterable) {
                EmulatorController it = (EmulatorController)((Object)t);
                boolean bl = false;
                if (!Intrinsics.areEqual((Object)it.getEmulatorId().getSerialNumber(), (Object)serialNumber)) continue;
                v0 = t;
                break block3;
            }
            v0 = null;
        }
        EmulatorController emulatorController = v0;
        if (emulatorController == null) {
            return;
        }
        EmulatorController emulator = emulatorController;
        if (emulator.getEmulatorId().isEmbedded()) {
            this.onEmulatorHeadsUp(emulator.getEmulatorId().getAvdFolder(), activation);
        }
    }

    private final void onEmulatorHeadsUp(Path avdFolder, ActivationLevel activation) {
        this.activate((ToolWindow)this.toolWindow, activation);
        Content content2 = this.findContentByAvdFolder(avdFolder);
        if (content2 == null) {
            RunningEmulatorCatalog.Companion.getInstance().updateNow();
            this.recentAvdLaunches.put((Object)avdFolder, (Object)activation);
            this.alarm.addRequest(() -> this.recentAvdLaunches.cleanUp(), Duration.getInWholeMicroseconds-impl((long)StreamingToolWindowManagerKt.access$getATTENTION_REQUEST_EXPIRATION$p()));
        } else {
            StreamingToolWindowManagerKt.access$select(content2, activation);
        }
    }

    /*
     * WARNING - void declaration
     */
    private final void onToolWindowShown() {
        void $this$filterTo$iv$iv;
        void $this$filter$iv;
        if (!this.initialized) {
            this.initialized = true;
            NewTabAction newTabAction = new NewTabAction();
            newTabAction.registerCustomShortcutSet(84, 192, this.toolWindow.getComponent());
            AnAction[] anActionArray = new AnAction[]{newTabAction};
            this.toolWindow.setTabActions(anActionArray);
            DefaultActionGroup actionGroup22 = new DefaultActionGroup();
            actionGroup22.addAction((AnAction)new ToggleZoomToolbarAction());
            actionGroup22.addAction((AnAction)new ToggleFloatingXrToolbarAction());
            actionGroup22.addAction((AnAction)new ToggleDeviceFrameAction());
            this.toolWindow.setAdditionalGearActions((ActionGroup)actionGroup22);
            ContentManager contentManager = this.toolWindow.getContentManager();
            Intrinsics.checkNotNullExpressionValue((Object)contentManager, (String)"getContentManager(...)");
            this.adoptContentManager(contentManager);
        }
        if (this.contentShown) {
            return;
        }
        this.contentShown = true;
        RunningEmulatorCatalog emulatorCatalog = RunningEmulatorCatalog.Companion.getInstance();
        emulatorCatalog.updateNow();
        emulatorCatalog.addListener(this, 1000L);
        boolean actionGroup22 = this.emulators.isEmpty();
        if (_Assertions.ENABLED && !actionGroup22) {
            String string = "Assertion failed";
            throw new AssertionError((Object)string);
        }
        Iterable actionGroup22 = emulatorCatalog.getEmulators();
        HashSet<EmulatorController> hashSet = this.emulators;
        boolean $i$f$filter = false;
        Content[] contentArray = $this$filter$iv;
        Collection destination$iv$iv = new ArrayList();
        boolean $i$f$filterTo = false;
        for (Object element$iv$iv : $this$filterTo$iv$iv) {
            EmulatorController it = (EmulatorController)((Object)element$iv$iv);
            boolean bl = false;
            if (!it.getEmulatorId().isEmbedded()) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        hashSet.addAll((List)destination$iv$iv);
        Iterator<EmulatorController> iterator2 = this.emulators.iterator();
        Intrinsics.checkNotNullExpressionValue(iterator2, (String)"iterator(...)");
        Iterator<Object> iterator3 = iterator2;
        while (iterator3.hasNext()) {
            EmulatorController emulator;
            Intrinsics.checkNotNullExpressionValue((Object)((Object)iterator3.next()), (String)"next(...)");
            if (this.findContentByEmulatorId(emulator.getEmulatorId()) != null) continue;
            this.addEmulatorPanel(emulator);
        }
        this.deviceClientRegistry.forEachClient((Function1<? super DeviceClient, Unit>)((Function1)arg_0 -> StreamingToolWindowManager.onToolWindowShown$lambda$1(this, arg_0)));
        for (DeviceClientWithHandle emulator : this.deviceClients.values()) {
            DeviceClient client = emulator.component1();
            DeviceHandle handle = emulator.component2();
            if (this.findContentBySerialNumberOfPhysicalDevice(client.getDeviceSerialNumber()) != null) continue;
            Disposable disposable = this.toolWindow.getDisposable();
            Intrinsics.checkNotNullExpressionValue((Object)disposable, (String)"getDisposable(...)");
            StreamingToolWindowManager.addPanel$default(this, new DeviceToolWindowPanel(disposable, this.getProject(), handle, client), null, 2, null);
        }
        for (ContentManager contentManager : this.contentManagers) {
            Content[] contentArray2 = contentManager.getContents();
            Intrinsics.checkNotNullExpressionValue((Object)contentArray2, (String)"getContents(...)");
            for (Content content2 : contentArray2) {
                StreamingDeviceId deviceId;
                Intrinsics.checkNotNull((Object)content2);
                if (StreamingToolWindowManagerKt.access$getDeviceId(content2) == null) continue;
                StreamingDeviceId streamingDeviceId = deviceId;
                if (streamingDeviceId instanceof StreamingDeviceId.EmulatorDeviceId) {
                    Object v4;
                    block13: {
                        Iterable iterable = this.emulators;
                        for (Object t : iterable) {
                            EmulatorController it = (EmulatorController)((Object)t);
                            boolean bl = false;
                            if (!Intrinsics.areEqual((Object)it.getEmulatorId(), (Object)((StreamingDeviceId.EmulatorDeviceId)deviceId).getEmulatorId())) continue;
                            v4 = t;
                            break block13;
                        }
                        v4 = null;
                    }
                    EmulatorController emulator = v4;
                    if (emulator != null && !emulator.isShuttingDown()) continue;
                    this.savedUiState.remove(deviceId);
                    StreamingToolWindowManagerKt.access$removeAndDispose(content2);
                    continue;
                }
                if (streamingDeviceId instanceof StreamingDeviceId.PhysicalDeviceId) {
                    DeviceClientWithHandle clientWithHandle = this.deviceClients.get(deviceId.getSerialNumber());
                    if (clientWithHandle != null) continue;
                    this.savedUiState.remove(deviceId);
                    StreamingToolWindowManagerKt.access$removeAndDispose(content2);
                    continue;
                }
                throw new NoWhenBranchMatchedException();
            }
            Content[] contentArray3 = contentManager.getSelectedContents();
            Intrinsics.checkNotNullExpressionValue((Object)contentArray3, (String)"getSelectedContents(...)");
            for (Content content2 : contentArray3) {
                AbstractDevicePanel panel2;
                JComponent jComponent = content2.getComponent();
                AbstractDevicePanel abstractDevicePanel = jComponent instanceof AbstractDevicePanel ? (AbstractDevicePanel)((Object)jComponent) : null;
                if (abstractDevicePanel == null || (panel2 = abstractDevicePanel).getHasContent$intellij_android_streaming()) continue;
                panel2.createContent$intellij_android_streaming(this.getDeviceFrameVisible(), this.savedUiState.get(panel2.getId()));
            }
        }
        if (this.contentManagers.size() == 1 && this.contentManagers.get(0).getContentCount() == 0) {
            this.createEmptyStatePanel();
        }
        this.viewSelectionChanged();
    }

    private final void onToolWindowHidden() {
        if (!this.contentShown) {
            return;
        }
        this.contentShown = false;
        RunningEmulatorCatalog.Companion.getInstance().addListener(this, Long.MAX_VALUE);
        Iterator<EmulatorController> iterator2 = this.emulators.iterator();
        Intrinsics.checkNotNullExpressionValue(iterator2, (String)"iterator(...)");
        Iterator<EmulatorController> iterator3 = iterator2;
        while (iterator3.hasNext()) {
            EmulatorController emulator;
            Intrinsics.checkNotNullExpressionValue((Object)((Object)iterator3.next()), (String)"next(...)");
            emulator.removeConnectionStateListener(this.connectionStateListener);
        }
        this.emulators.clear();
        this.recentAttentionRequests.invalidateAll();
        this.recentAvdLaunches.invalidateAll();
        for (ContentManager contentManager : this.contentManagers) {
            AbstractDevicePanel panel2;
            Content content2 = contentManager.getSelectedContent();
            JComponent jComponent = content2 != null ? content2.getComponent() : null;
            if ((jComponent instanceof AbstractDevicePanel ? (AbstractDevicePanel)((Object)jComponent) : null) == null) continue;
            panel2 = panel2;
            ((Map)this.savedUiState).put(panel2.getId(), panel2.destroyContent$intellij_android_streaming());
        }
    }

    private final void adoptContentManager(ContentManager contentManager) {
        block1: {
            if (this.contentManagers.contains(contentManager) || !Disposer.tryRegister((Disposable)((Disposable)contentManager), () -> StreamingToolWindowManager.adoptContentManager$lambda$0(this, contentManager))) break block1;
            this.contentManagers.add(contentManager);
            contentManager.addContentManagerListener((ContentManagerListener)this.contentManagerListener);
            StreamingToolWindowManagerKt.access$addSelectedPanelDataProvider(contentManager);
            JComponent jComponent = contentManager.getComponent();
            Intrinsics.checkNotNullExpressionValue((Object)jComponent, (String)"getComponent(...)");
            InternalDecorator internalDecorator = StreamingToolWindowManagerKt.access$getContainingDecorator(jComponent);
            if (internalDecorator != null) {
                internalDecorator.addContainerListener((ContainerListener)this.decoratorListener);
            }
        }
    }

    private final void removeContentManager(ContentManager contentManager) {
        this.contentManagers.remove(contentManager);
        this.toolWindow.updateContentUi();
    }

    private final void addEmulatorPanel(EmulatorController emulator) {
        emulator.addConnectionStateListener(this.connectionStateListener);
        String avdId = emulator.getEmulatorId().getAvdId();
        ContentManager contentManager = (ContentManager)StreamingToolWindowManagerKt.access$remove(this.recentAvdStartRequesters, avdId);
        Disposable disposable = this.toolWindow.getDisposable();
        Intrinsics.checkNotNullExpressionValue((Object)disposable, (String)"getDisposable(...)");
        this.addPanel(new EmulatorToolWindowPanel(disposable, this.getProject(), emulator), contentManager);
    }

    /*
     * WARNING - void declaration
     */
    private final Content addPanel(AbstractDevicePanel<?> panel2, ContentManager targetContentManager) {
        Content placeholderContent2;
        Content content2;
        block16: {
            Object object;
            Comparable comparable;
            ActivationLevel activation;
            block18: {
                block17: {
                    void p0;
                    Object object2;
                    Content content3;
                    ContentFactory contentFactory = ContentFactory.getInstance();
                    Content $this$addPanel_u24lambda_u240 = content3 = contentFactory.createContent((JComponent)((Object)panel2), StreamingToolWindowManagerKt.access$shortenTitleText(panel2.getTitle$intellij_android_streaming()), false);
                    boolean bl = false;
                    $this$addPanel_u24lambda_u240.putUserData(ToolWindow.SHOW_CONTENT_ICON, (Object)true);
                    $this$addPanel_u24lambda_u240.setTabName(panel2.getTitle$intellij_android_streaming());
                    $this$addPanel_u24lambda_u240.setDescription(panel2.getDescription$intellij_android_streaming());
                    $this$addPanel_u24lambda_u240.setIcon(panel2.getIcon$intellij_android_streaming());
                    $this$addPanel_u24lambda_u240.setPopupIcon(panel2.getIcon$intellij_android_streaming());
                    Intrinsics.checkNotNull((Object)$this$addPanel_u24lambda_u240);
                    StreamingToolWindowManagerKt.access$setDeviceId($this$addPanel_u24lambda_u240, panel2.getId());
                    $this$addPanel_u24lambda_u240.setPreferredFocusedComponent(() -> StreamingToolWindowManager.addPanel$lambda$0$0((KProperty0)new PropertyReference0Impl(panel2){

                        public Object get() {
                            return ((AbstractDevicePanel)this.receiver).getPreferredFocusableComponent$intellij_android_streaming();
                        }
                    }));
                    Content content4 = content3;
                    Intrinsics.checkNotNullExpressionValue((Object)content4, (String)"apply(...)");
                    content2 = content4;
                    content2.addPropertyChangeListener(arg_0 -> StreamingToolWindowManager.addPanel$lambda$1(content2, this, arg_0));
                    panel2.setZoomToolbarVisible$intellij_android_streaming(this.getZoomToolbarIsVisible());
                    if (this.findContentByDeviceId(panel2.getId()) != null) {
                        this.reportDuplicatePanel(content2);
                        return null;
                    }
                    ContentManager contentManager = targetContentManager;
                    if (contentManager == null) {
                        ContentManager contentManager2 = this.toolWindow.getContentManager();
                        contentManager = contentManager2;
                        Intrinsics.checkNotNullExpressionValue((Object)contentManager2, (String)"getContentManager(...)");
                    }
                    ContentManager contentManager3 = contentManager;
                    placeholderContent2 = StreamingToolWindowManagerKt.access$getPlaceholderContent(contentManager3);
                    boolean contentAdded = false;
                    activation = ActivationLevel.CREATE_TAB;
                    Pair<PairLayout, InternalDecorator> pairLayoutAndDecorator = this.getPairLayoutAndDecorator(panel2);
                    if (pairLayoutAndDecorator != null) {
                        Pair<PairLayout, InternalDecorator> pair = pairLayoutAndDecorator;
                        PairLayout layout = (PairLayout)pair.component1();
                        InternalDecorator decorator2 = (InternalDecorator)pair.component2();
                        if (layout.getSide() == -1) {
                            activation = ActivationLevel.ACTIVATE_TAB;
                        } else if (layout.getSide() != 0) {
                            FlightRecorder.log(() -> StreamingToolWindowManager.addPanel$lambda$2(content2, contentManager3, layout, this));
                            Intrinsics.checkNotNull((Object)decorator2, (String)"null cannot be cast to non-null type com.intellij.toolWindow.InternalDecoratorImpl");
                            ((InternalDecoratorImpl)decorator2).splitWithContent(content2, layout.getSide(), -1);
                            contentAdded = true;
                            JComponent jComponent = content2.getComponent();
                            Intrinsics.checkNotNullExpressionValue((Object)jComponent, (String)"getComponent(...)");
                            InternalDecorator internalDecorator = StreamingToolWindowManagerKt.access$getContainingDecorator(jComponent);
                            object2 = internalDecorator != null ? internalDecorator.getParent() : null;
                            Splitter splitter = object2 instanceof Splitter ? (Splitter)object2 : null;
                            if (splitter != null) {
                                splitter.setProportion(layout.getSplitRatio());
                            }
                            this.createContentIfNecessary(panel2);
                        }
                    } else {
                        this.setPairedDevicesLayoutUpdateRequired(true);
                    }
                    if (!contentAdded) {
                        FlightRecorder.log(() -> StreamingToolWindowManager.addPanel$lambda$3(content2, contentManager3, this));
                        contentManager3.addContent(content2);
                    }
                    if (content2.isSelected()) break block16;
                    StreamingDeviceId deviceId = panel2.getId();
                    Comparable comparable2 = (Comparable)((Object)activation);
                    ActivationLevel activationLevel = (ActivationLevel)((Object)StreamingToolWindowManagerKt.access$remove(this.recentAttentionRequests, deviceId.getSerialNumber()));
                    if (activationLevel == null) {
                        activationLevel = ActivationLevel.CREATE_TAB;
                    }
                    comparable = RangesKt.coerceAtLeast((Comparable)comparable2, (Comparable)((Comparable)((Object)activationLevel)));
                    object = StreamingToolWindowManagerKt.access$getAvdFolder(deviceId);
                    if (object == null) break block17;
                    Path path = object;
                    object2 = this.recentAvdLaunches;
                    Path path2 = path;
                    Comparable comparable3 = comparable;
                    boolean bl2 = false;
                    ActivationLevel activationLevel2 = (ActivationLevel)((Object)StreamingToolWindowManagerKt.access$remove(object2, p0));
                    comparable = comparable3;
                    object = activationLevel2;
                    if (activationLevel2 != null) break block18;
                }
                object = ActivationLevel.CREATE_TAB;
            }
            if ((activation = (ActivationLevel)((Object)RangesKt.coerceAtLeast((Comparable)comparable, (Comparable)object))).compareTo((Enum)ActivationLevel.SELECT_TAB) >= 0) {
                StreamingToolWindowManagerKt.access$select(content2, activation);
            }
        }
        Content content5 = placeholderContent2;
        if (content5 != null) {
            StreamingToolWindowManagerKt.access$removeAndDispose(content5);
        }
        this.setLiveIndicator(true);
        this.hideToolWindowName();
        return content2;
    }

    static /* synthetic */ Content addPanel$default(StreamingToolWindowManager streamingToolWindowManager, AbstractDevicePanel abstractDevicePanel, ContentManager contentManager, int n, Object object) {
        if ((n & 2) != 0) {
            contentManager = null;
        }
        return streamingToolWindowManager.addPanel(abstractDevicePanel, contentManager);
    }

    private final void reportDuplicatePanel(Content content2) {
        StreamingToolWindowManagerKt.access$getLogger$p().error("An attempt to add a duplicate panel " + TraceUtils.getSimpleId((Object)content2) + " " + content2.getDisplayName());
    }

    private final Pair<PairLayout, InternalDecorator> getPairLayoutAndDecorator(AbstractDevicePanel<?> panel2) {
        PairLayout pairLayout;
        Object v4;
        DeviceHandle device2;
        block10: {
            Function1 function1;
            List devices2 = (List)this.getDeviceProvisioner().getDevices().getValue();
            DeviceHandle deviceHandle = StreamingUtilsKt.findByStreamingDeviceId(devices2, panel2.getId());
            if (deviceHandle == null) {
                return null;
            }
            device2 = deviceHandle;
            Sequence<Pair<Content, DeviceHandle>> mapping = this.buildContentDeviceHandleMapping(devices2);
            DeviceType deviceType = StreamingUtilsKt.getDeviceType(device2);
            if ((deviceType == null ? -1 : WhenMappings.$EnumSwitchMapping$0[deviceType.ordinal()]) == 1) {
                DeviceId deviceId = StreamingUtilsKt.getPairedPhoneId(device2);
                if (deviceId == null) {
                    return null;
                }
                DeviceId pairedPhoneId = deviceId;
                function1 = arg_0 -> StreamingToolWindowManager.getPairLayoutAndDecorator$lambda$0(pairedPhoneId, arg_0);
            } else {
                function1 = arg_0 -> StreamingToolWindowManager.getPairLayoutAndDecorator$lambda$1(device2, arg_0);
            }
            Function1 predicate = function1;
            Sequence<Pair<Content, DeviceHandle>> sequence = mapping;
            for (Object e : sequence) {
                if (!((Boolean)predicate.invoke(e)).booleanValue()) continue;
                v4 = e;
                break block10;
            }
            v4 = null;
        }
        Pair pair = v4;
        if (pair == null) {
            return null;
        }
        Pair pair2 = pair;
        Content pairedContent = (Content)pair2.component1();
        DeviceHandle pairedDevice = (DeviceHandle)pair2.component2();
        DeviceType deviceType = StreamingUtilsKt.getDeviceType(device2);
        if ((deviceType == null ? -1 : WhenMappings.$EnumSwitchMapping$0[deviceType.ordinal()]) == 1) {
            pairLayout = PairedDevicesLayoutStorage.Companion.getInstance().getLayout(device2.getId());
        } else {
            PairLayout pairLayout2 = PairedDevicesLayoutStorage.Companion.getInstance().getLayout(pairedDevice.getId());
            pairLayout = pairLayout2 != null ? pairLayout2.withOppositeSide() : null;
        }
        if (pairLayout == null) {
            return null;
        }
        PairLayout layout = pairLayout;
        JComponent jComponent = pairedContent.getComponent();
        Intrinsics.checkNotNullExpressionValue((Object)jComponent, (String)"getComponent(...)");
        InternalDecorator internalDecorator = StreamingToolWindowManagerKt.access$getContainingDecorator(jComponent);
        if (internalDecorator == null) {
            return null;
        }
        InternalDecorator decorator2 = internalDecorator;
        return new Pair((Object)layout, (Object)decorator2);
    }

    private final boolean removeEmulatorPanel(EmulatorController emulator) {
        emulator.removeConnectionStateListener(this.connectionStateListener);
        Content content2 = this.findContentByEmulatorId(emulator.getEmulatorId());
        if (content2 == null) {
            return false;
        }
        Content content3 = content2;
        Map map2 = this.savedUiState;
        StreamingDeviceId streamingDeviceId = StreamingToolWindowManagerKt.access$getDeviceId(content3);
        TypeIntrinsics.asMutableMap((Object)map2).remove(streamingDeviceId);
        StreamingToolWindowManagerKt.access$removeAndDispose(content3);
        return true;
    }

    private final void removePhysicalDevicePanel(String serialNumber) {
        DeviceClientWithHandle deviceClientWithHandle = this.deviceClients.remove(serialNumber);
        if (deviceClientWithHandle != null) {
            DeviceClientWithHandle it = deviceClientWithHandle;
            boolean bl = false;
            this.deviceClientRegistry.removeDeviceClient(serialNumber, this);
            this.updateMirroringHandlesFlow();
        }
        Content content2 = this.findContentBySerialNumberOfPhysicalDevice(serialNumber);
        if (content2 == null) {
            return;
        }
        Content content3 = content2;
        Map map2 = this.savedUiState;
        StreamingDeviceId streamingDeviceId = StreamingToolWindowManagerKt.access$getDeviceId(content3);
        TypeIntrinsics.asMutableMap((Object)map2).remove(streamingDeviceId);
        StreamingToolWindowManagerKt.access$removeAndDispose(content3);
    }

    private final void createEmptyStatePanel() {
        Content content2;
        EmptyStatePanel emptyStatePanel;
        try {
            emptyStatePanel = new EmptyStatePanel(this.getProject(), this);
        }
        catch (IncorrectOperationException incorrectOperationException) {
            return;
        }
        EmptyStatePanel panel2 = emptyStatePanel;
        ContentFactory contentFactory = ContentFactory.getInstance();
        Content $this$createEmptyStatePanel_u24lambda_u240 = content2 = contentFactory.createContent((JComponent)((Object)panel2), null, false);
        boolean bl = false;
        $this$createEmptyStatePanel_u24lambda_u240.setCloseable(false);
        Content content3 = content2;
        Intrinsics.checkNotNullExpressionValue((Object)content3, (String)"apply(...)");
        Content content4 = content3;
        ContentManager contentManager = this.toolWindow.getContentManager();
        Intrinsics.checkNotNullExpressionValue((Object)contentManager, (String)"getContentManager(...)");
        ContentManager contentManager2 = contentManager;
        try {
            contentManager2.addContent(content4);
            contentManager2.setSelectedContent(content4);
            this.showToolWindowName();
        }
        catch (IncorrectOperationException incorrectOperationException) {
            Disposer.dispose((Disposable)((Disposable)content4));
        }
    }

    private final void viewSelectionChanged() {
        for (ContentManager contentManager : this.contentManagers) {
            int n = contentManager.getContentCount();
            for (int i = 0; i < n && contentManager.getContent(i) != null; ++i) {
                JComponent panel2;
                Content content2;
                Intrinsics.checkNotNullExpressionValue((Object)content2.getComponent(), (String)"getComponent(...)");
                if (!(panel2 instanceof AbstractDevicePanel)) continue;
                if (content2.isSelected()) {
                    this.createContentIfNecessary((AbstractDevicePanel)((Object)panel2));
                    continue;
                }
                if (!((AbstractDevicePanel)((Object)panel2)).getHasContent$intellij_android_streaming()) continue;
                ((Map)this.savedUiState).put(((AbstractDevicePanel)((Object)panel2)).getId(), ((AbstractDevicePanel)((Object)panel2)).destroyContent$intellij_android_streaming());
            }
        }
        this.updatePairedDevicesLayouts();
    }

    private final void createContentIfNecessary(AbstractDevicePanel<?> panel2) {
        if (!panel2.getHasContent$intellij_android_streaming()) {
            panel2.createContent$intellij_android_streaming(this.getDeviceFrameVisible(), this.savedUiState.remove(panel2.getId()));
            ToggleToolbarAction.setToolbarVisible((ToolWindow)((ToolWindow)this.toolWindow), (PropertiesComponent)PropertiesComponent.getInstance((Project)this.getProject()), null);
        }
    }

    private final void updatePairedDevicesLayouts() {
        List devices2 = (List)this.getDeviceProvisioner().getDevices().getValue();
        List deviceHandleContentPairs = SequencesKt.toList(this.buildContentDeviceHandleMapping(devices2));
        PairedDevicesLayoutStorage layoutStorage = PairedDevicesLayoutStorage.Companion.getInstance();
        for (Pair pair : deviceHandleContentPairs) {
            InternalDecorator decorator2;
            Splitter splitter;
            InternalDecorator decorator1;
            Pair pair2;
            Object v0;
            Object it;
            DeviceHandle device2;
            Content content2;
            block4: {
                content2 = (Content)pair.component1();
                device2 = (DeviceHandle)pair.component2();
                if (StreamingUtilsKt.getPairedPhoneId(device2) == null) continue;
                Iterable iterable = deviceHandleContentPairs;
                for (Object t : iterable) {
                    DeviceId pairedPhoneId;
                    it = (Pair)t;
                    boolean bl = false;
                    if (!Intrinsics.areEqual((Object)((DeviceHandle)it.getSecond()).getId(), (Object)pairedPhoneId)) continue;
                    v0 = t;
                    break block4;
                }
                v0 = null;
            }
            if ((pair2 = (Pair)v0) == null || (pair2 = (Content)pair2.getFirst()) == null) continue;
            Pair pairedContent = pair2;
            DeviceId layoutKey = device2.getId();
            if (Intrinsics.areEqual((Object)content2.getManager(), (Object)pairedContent.getManager())) {
                if (content2.isSelected()) {
                    layoutStorage.setLayout(layoutKey, -1, 1.0f);
                    continue;
                }
                layoutStorage.setLayout(layoutKey, 0, 0.0f);
                continue;
            }
            JComponent jComponent = content2.getComponent();
            Intrinsics.checkNotNullExpressionValue((Object)jComponent, (String)"getComponent(...)");
            if (StreamingToolWindowManagerKt.access$getContainingDecorator(jComponent) == null) continue;
            JComponent jComponent2 = pairedContent.getComponent();
            Intrinsics.checkNotNullExpressionValue((Object)jComponent2, (String)"getComponent(...)");
            if (StreamingToolWindowManagerKt.access$getContainingDecorator(jComponent2) == null || ((it = decorator1.getParent()) instanceof Splitter ? (Splitter)it : null) == null) continue;
            splitter = splitter;
            if (!Intrinsics.areEqual((Object)decorator2.getParent(), (Object)splitter)) continue;
            boolean naturalOrder = Intrinsics.areEqual((Object)splitter.getFirstComponent(), (Object)decorator1);
            int side = splitter.isVertical() ? (naturalOrder ? 1 : 3) : (naturalOrder ? 2 : 4);
            float proportion = naturalOrder ? splitter.getProportion() : 1.0f - splitter.getProportion();
            layoutStorage.setLayout(layoutKey, side, proportion);
        }
    }

    private final Sequence<Pair<Content, DeviceHandle>> buildContentDeviceHandleMapping(Iterable<? extends DeviceHandle> devices2) {
        return SequencesKt.sequence((Function2)((Function2)new Function2<SequenceScope<? super Pair<? extends Content, ? extends DeviceHandle>>, Continuation<? super Unit>, Object>(this, devices2, null){
            Object L$1;
            Object L$2;
            int I$0;
            int I$1;
            int label;
            private /* synthetic */ Object L$0;
            final /* synthetic */ StreamingToolWindowManager this$0;
            final /* synthetic */ Iterable<DeviceHandle> $devices;
            {
                this.this$0 = $receiver;
                this.$devices = $devices;
                super(2, $completion);
            }

            /*
             * Unable to fully structure code
             */
            public final Object invokeSuspend(Object var1_1) {
                var10_2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                switch (this.label) {
                    case 0: {
                        ResultKt.throwOnFailure((Object)var1_1);
                        $this$sequence = (SequenceScope)this.L$0;
                        var3_4 = StreamingToolWindowManager.access$getContentManagers$p(this.this$0).iterator();
                        while (var3_4.hasNext()) {
                            contentManager = (ContentManager)var3_4.next();
                            i = 0;
                            var6_7 = contentManager.getContentCount();
lbl11:
                            // 2 sources

                            while (i < var6_7) {
                                if (contentManager.getContent(i) != null && StreamingToolWindowManagerKt.access$getDeviceId(content) != null && StreamingUtilsKt.findByStreamingDeviceId(this.$devices, deviceId) != null) {
                                    this.L$0 = $this$sequence;
                                    this.L$1 = var3_4;
                                    this.L$2 = contentManager;
                                    this.I$0 = i;
                                    this.I$1 = var6_7;
                                    this.label = 1;
                                    v0 = $this$sequence.yield((Object)TuplesKt.to((Object)content, (Object)device), (Continuation)this);
                                    if (v0 == var10_2) {
                                        return var10_2;
                                    }
                                }
                                ** GOTO lbl33
                            }
                        }
                        break;
                    }
                    case 1: {
                        var6_7 = this.I$1;
                        i = this.I$0;
                        contentManager = (ContentManager)this.L$2;
                        var3_4 = (Iterator)this.L$1;
                        $this$sequence = (SequenceScope)this.L$0;
                        ResultKt.throwOnFailure((Object)$result);
                        v0 = $result;
lbl33:
                        // 2 sources

                        ++i;
                        ** GOTO lbl11
                    }
                }
                return Unit.INSTANCE;
                throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
            }

            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                var var3_3 = new /* invalid duplicate definition of identical inner class */;
                var3_3.L$0 = value2;
                return (Continuation)var3_3;
            }

            public final Object invoke(SequenceScope<? super Pair<? extends Content, ? extends DeviceHandle>> p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }));
    }

    private final Content findContentByDeviceId(StreamingDeviceId deviceId) {
        return this.findContent((Function1<? super Content, Boolean>)((Function1)arg_0 -> StreamingToolWindowManager.findContentByDeviceId$lambda$0(deviceId, arg_0)));
    }

    private final Content findContentByEmulatorId(EmulatorId emulatorId) {
        return this.findContent((Function1<? super Content, Boolean>)((Function1)arg_0 -> StreamingToolWindowManager.findContentByEmulatorId$lambda$0(emulatorId, arg_0)));
    }

    private final Content findContentByAvdFolder(Path avdFolder) {
        return this.findContent((Function1<? super Content, Boolean>)((Function1)arg_0 -> StreamingToolWindowManager.findContentByAvdFolder$lambda$0(avdFolder, arg_0)));
    }

    private final Content findContentBySerialNumber(String serialNumber) {
        return this.findContent((Function1<? super Content, Boolean>)((Function1)arg_0 -> StreamingToolWindowManager.findContentBySerialNumber$lambda$0(serialNumber, arg_0)));
    }

    private final Content findContentBySerialNumberOfPhysicalDevice(String serialNumber) {
        return this.findContent((Function1<? super Content, Boolean>)((Function1)arg_0 -> StreamingToolWindowManager.findContentBySerialNumberOfPhysicalDevice$lambda$0(serialNumber, arg_0)));
    }

    private final Content findContent(Function1<? super Content, Boolean> predicate) {
        for (ContentManager contentManager : this.contentManagers) {
            int n = contentManager.getContentCount();
            for (int i = 0; i < n && contentManager.getContent(i) != null; ++i) {
                Content content2;
                if (!((Boolean)predicate.invoke((Object)content2)).booleanValue()) continue;
                return content2;
            }
        }
        for (Object object : this.toolWindow.getContentManager().getContentsRecursively()) {
            Intrinsics.checkNotNullExpressionValue((Object)object, (String)"next(...)");
            Content content3 = (Content)object;
            if (!((Boolean)predicate.invoke((Object)content3)).booleanValue()) continue;
            ContentManager contentManager = content3.getManager();
            String message = this.contentManagers.contains(contentManager) ? "b/505398395 Content manager " + TraceUtils.getSimpleId((Object)contentManager) + " is registered but " + StreamingToolWindowManagerKt.access$getTracingId(content3) + " was missed contentManagers.size: " + this.contentManagers.size() : "b/505398395 Found unregistered content manager " + TraceUtils.getSimpleId((Object)contentManager) + " owning " + StreamingToolWindowManagerKt.access$getTracingId(content3) + " contentManagers.size: " + this.contentManagers.size();
            this.dumpTraceAndShowNotification(message);
            this.repairContentManagesBookkeeping();
            return content3;
        }
        return null;
    }

    private final void dumpTraceAndShowNotification(String message) {
        StringBuilder stringBuilder;
        List trace = FlightRecorder.getAndClear();
        if (trace.isEmpty()) {
            StreamingToolWindowManagerKt.access$getLogger$p().info(message + " - no content managers registered");
            return;
        }
        StringBuilder $this$dumpTraceAndShowNotification_u24lambda_u240 = stringBuilder = new StringBuilder();
        boolean bl = false;
        $this$dumpTraceAndShowNotification_u24lambda_u240.append(message).append('\n');
        $this$dumpTraceAndShowNotification_u24lambda_u240.append("--- Content manager registration trace: ---").append('\n');
        Intrinsics.checkNotNull((Object)trace);
        Iterable $this$forEach$iv = trace;
        boolean $i$f$forEach = false;
        Iterator iterator2 = $this$forEach$iv.iterator();
        while (iterator2.hasNext()) {
            Object element$iv;
            Object it = element$iv = iterator2.next();
            boolean bl2 = false;
            $this$dumpTraceAndShowNotification_u24lambda_u240.append(it).append('\n');
        }
        String log2 = stringBuilder.toString();
        StreamingToolWindowManagerKt.access$getLogger$p().info(log2);
        if (ApplicationManager.getApplication().isInternal()) {
            StreamingConstants.getRUNNING_DEVICES_NOTIFICATION_GROUP().createNotification("Internal error detected. Attach idea.log to b/505398395.", NotificationType.ERROR).notify(this.getProject());
        }
    }

    private final void repairContentManagesBookkeeping() {
        for (Object e : this.toolWindow.getContentManager().getContentsRecursively()) {
            ContentManager it;
            Intrinsics.checkNotNullExpressionValue(e, (String)"next(...)");
            Content content2 = (Content)e;
            if (content2.getManager() == null) continue;
            boolean bl = false;
            this.adoptContentManager(it);
        }
    }

    private final void updateLiveIndicator() {
        Object v0;
        block1: {
            Iterable iterable = RunningEmulatorCatalog.Companion.getInstance().getEmulators();
            for (Object t : iterable) {
                EmulatorController it = (EmulatorController)((Object)t);
                boolean bl = false;
                if (!it.getEmulatorId().isEmbedded()) continue;
                v0 = t;
                break block1;
            }
            v0 = null;
        }
        boolean embeddedEmulatorsRunning = v0 != null;
        this.setLiveIndicator(embeddedEmulatorsRunning || !this.deviceClientRegistry.isEmpty());
    }

    private final void setLiveIndicator(boolean live) {
        this.toolWindow.setIcon(live ? StreamingToolWindowManagerKt.getLIVE_ICON() : StreamingToolWindowManagerKt.getINACTIVE_ICON());
    }

    private final void showToolWindowName() {
        if (((Boolean)StudioFlags.RUNNING_DEVICES_HIDE_TOOL_WINDOW_NAME.get()).booleanValue()) {
            this.toolWindow.getDecorator().putClientProperty((Object)"HideIdLabel", null);
            this.toolWindow.updateContentUi();
        }
    }

    private final void hideToolWindowName() {
        if (((Boolean)StudioFlags.RUNNING_DEVICES_HIDE_TOOL_WINDOW_NAME.get()).booleanValue()) {
            this.toolWindow.getDecorator().putClientProperty((Object)"HideIdLabel", (Object)"true");
            this.toolWindow.updateContentUi();
        }
    }

    @Override
    @AnyThread
    public void emulatorAdded(@NotNull EmulatorController emulator) {
        Intrinsics.checkNotNullParameter((Object)((Object)emulator), (String)"emulator");
        if (emulator.getEmulatorId().isEmbedded() && emulator.getEmulatorConfig().isValid()) {
            this.invokeLater((Function0<Unit>)((Function0)() -> StreamingToolWindowManager.emulatorAdded$lambda$0(this, emulator)));
        }
    }

    @Override
    @AnyThread
    public void emulatorRemoved(@NotNull EmulatorController emulator) {
        Intrinsics.checkNotNullParameter((Object)((Object)emulator), (String)"emulator");
        if (emulator.getEmulatorId().isEmbedded()) {
            this.invokeLater((Function0<Unit>)((Function0)() -> StreamingToolWindowManager.emulatorRemoved$lambda$0(this, emulator)));
        }
    }

    @Override
    public void deviceClientAdded(@NotNull DeviceClient client, @Nullable Object requester) {
        String serialNumber;
        Intrinsics.checkNotNullParameter((Object)client, (String)"client");
        if (!Intrinsics.areEqual((Object)requester, (Object)this) && this.findContentBySerialNumberOfPhysicalDevice(serialNumber = client.getDeviceSerialNumber()) == null) {
            ConnectedDevice connectedDevice2 = this.onlineDevices.get(serialNumber);
            if (connectedDevice2 == null || (connectedDevice2 = connectedDevice2.getHandle()) == null) {
                return;
            }
            ConnectedDevice handle = connectedDevice2;
            this.adoptDeviceClient(serialNumber, (DeviceHandle)handle, () -> StreamingToolWindowManager.deviceClientAdded$lambda$0(client));
            StreamingToolWindowManager.startMirroring$default(this, serialNumber, (DeviceHandle)handle, client.getDeviceConfig(), ActivationLevel.CREATE_TAB, null, 16, null);
        }
    }

    /*
     * Enabled aggressive block sorting
     */
    @Override
    public void deviceClientRemoved(@NotNull DeviceClient client, @Nullable Object requester) {
        Intrinsics.checkNotNullParameter((Object)client, (String)"client");
        String serialNumber = client.getDeviceSerialNumber();
        if (!Intrinsics.areEqual((Object)requester, (Object)this)) {
            DeviceClientWithHandle deviceClientWithHandle = this.deviceClients.get(serialNumber);
            if (Intrinsics.areEqual((Object)(deviceClientWithHandle != null ? deviceClientWithHandle.getClient() : null), (Object)client)) {
                this.deactivateMirroring(serialNumber);
                this.deviceClients.remove(serialNumber);
                return;
            }
        }
        this.updateLiveIndicator();
    }

    private final void panelClosed(DeviceToolWindowPanel panel2) {
        block3: {
            DeactivationAction deactivationAction2;
            block2: {
                DeactivationAction deactivationAction3 = StreamingToolWindowManagerKt.access$isLocalEmulator(panel2.getDeviceSerialNumber()) ? null : panel2.getDeviceHandle().getDeactivationAction();
                deactivationAction2 = deactivationAction3;
                if (deactivationAction2 == null) break block2;
                DeactivationAction it = deactivationAction2;
                boolean bl = false;
                Job job2 = BuildersKt.launch$default((CoroutineScope)CoroutineScopeKt.CoroutineScope((CoroutineContext)((CoroutineContext)Dispatchers.getIO())), null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(it, null){
                    int label;
                    final /* synthetic */ DeactivationAction $it;
                    {
                        this.$it = $it;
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
                                Object object3 = this.$it.deactivate((Continuation)this);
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

                    public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }
                }), (int)3, null);
                deactivationAction2 = job2;
                if (job2 != null) break block3;
            }
            this.stopMirroring(panel2.getDeviceSerialNumber());
            deactivationAction2 = Unit.INSTANCE;
        }
    }

    private final void deactivateMirroring(String serialNumber) {
        Content content2 = this.findContentBySerialNumberOfPhysicalDevice(serialNumber);
        if (content2 != null) {
            StreamingToolWindowManagerKt.access$removeAndDispose(content2);
        }
        this.stopMirroring(serialNumber);
    }

    private final void stopMirroring(String serialNumber) {
        block0: {
            DeviceClientWithHandle deviceClientWithHandle = this.deviceClients.remove(serialNumber);
            if (deviceClientWithHandle == null) break block0;
            DeviceClientWithHandle it = deviceClientWithHandle;
            boolean bl = false;
            this.devicesExcludedFromMirroring.put(serialNumber, new DeviceDescription(it.getClient().getDeviceName(), serialNumber, it.getHandle(), it.getClient().getDeviceConfig()));
            this.deviceClientRegistry.removeDeviceClient(serialNumber, this);
            this.updateMirroringHandlesFlow();
        }
    }

    private final void activate(ToolWindow $this$activate, ActivationLevel activation) {
        if ($this$activate.isVisible()) {
            if (activation.compareTo((Enum)ActivationLevel.ACTIVATE_TAB) >= 0) {
                $this$activate.activate(null);
            }
        } else {
            $this$activate.show(() -> StreamingToolWindowManager.activate$lambda$0(activation, $this$activate));
        }
    }

    private final void activateMirroring(DeviceDescription deviceDescription, ContentManager contentManager) {
        String serialNumber = deviceDescription.getSerialNumber();
        if (!this.deviceClients.containsKey(serialNumber)) {
            this.startMirroringIfConfirmed(serialNumber, deviceDescription.getHandle(), deviceDescription.getConfig(), ActivationLevel.ACTIVATE_TAB, contentManager);
        }
    }

    static /* synthetic */ void activateMirroring$default(StreamingToolWindowManager streamingToolWindowManager, DeviceDescription deviceDescription, ContentManager contentManager, int n, Object object) {
        if ((n & 2) != 0) {
            contentManager = null;
        }
        streamingToolWindowManager.activateMirroring(deviceDescription, contentManager);
    }

    private final void activateMirroring(String serialNumber, DeviceHandle handle, DeviceConfiguration config, ActivationLevel activation) {
        if (this.contentShown) {
            ContentManager contentManager = handle.getReservationAction() == null ? null : (ContentManager)StreamingToolWindowManagerKt.access$remove(this.recentRemoteDeviceRequesters, handle);
            this.recentAttentionRequests.invalidate((Object)serialNumber);
            if (!this.deviceClients.containsKey(serialNumber) && !this.devicesExcludedFromMirroring.containsKey(serialNumber)) {
                this.startMirroringIfConfirmed(serialNumber, handle, config, activation, contentManager);
            } else if (activation.compareTo((Enum)ActivationLevel.SELECT_TAB) >= 0) {
                this.onPhysicalDeviceHeadsUp(serialNumber, activation);
            }
        } else if (activation.compareTo((Enum)ActivationLevel.SHOW_TOOL_WINDOW) >= 0) {
            StreamingToolWindowManager.startMirroringIfConfirmed$default(this, serialNumber, handle, config, activation, null, 16, null);
            this.activate((ToolWindow)this.toolWindow, activation);
        }
    }

    private final void startMirroringIfConfirmed(String serialNumber, DeviceHandle handle, DeviceConfiguration config, ActivationLevel activation, ContentManager contentManager) {
        if (this.deviceMirroringSettings.getConfirmationDialogShown() || handle.getReservationAction() != null) {
            this.startMirroring(serialNumber, handle, config, activation, contentManager);
        } else if (!this.mirroringConfirmationDialogShowing) {
            DialogWrapper dialogWrapper;
            this.mirroringConfirmationDialogShowing = true;
            String title2 = "About to Start Mirroring of " + config.getDeviceName();
            DialogWrapper $this$startMirroringIfConfirmed_u24lambda_u240 = dialogWrapper = MirroringConfirmationDialog.createWrapper$default(new MirroringConfirmationDialog(title2), this.getProject(), null, 2, null);
            boolean bl = false;
            $this$startMirroringIfConfirmed_u24lambda_u240.show();
            int exitCode2 = dialogWrapper.getExitCode();
            this.mirroringConfirmationDialogShowing = false;
            if (exitCode2 == 0) {
                this.deviceMirroringSettings.setConfirmationDialogShown(true);
                this.startMirroring(serialNumber, handle, config, activation, contentManager);
            }
        }
    }

    static /* synthetic */ void startMirroringIfConfirmed$default(StreamingToolWindowManager streamingToolWindowManager, String string, DeviceHandle deviceHandle, DeviceConfiguration deviceConfiguration, ActivationLevel activationLevel, ContentManager contentManager, int n, Object object) {
        if ((n & 0x10) != 0) {
            contentManager = null;
        }
        streamingToolWindowManager.startMirroringIfConfirmed(string, deviceHandle, deviceConfiguration, activationLevel, contentManager);
    }

    private final void startMirroring(String serialNumber, DeviceHandle deviceHandle, DeviceConfiguration config, ActivationLevel activation, ContentManager contentManager) {
        DeviceClient deviceClient = this.getOrCreateDeviceClient(serialNumber, deviceHandle, config);
        this.startMirroring(serialNumber, deviceClient, deviceHandle, activation, contentManager);
    }

    static /* synthetic */ void startMirroring$default(StreamingToolWindowManager streamingToolWindowManager, String string, DeviceHandle deviceHandle, DeviceConfiguration deviceConfiguration, ActivationLevel activationLevel, ContentManager contentManager, int n, Object object) {
        if ((n & 0x10) != 0) {
            contentManager = null;
        }
        streamingToolWindowManager.startMirroring(string, deviceHandle, deviceConfiguration, activationLevel, contentManager);
    }

    private final void startMirroring(String serialNumber, DeviceClient deviceClient, DeviceHandle deviceHandle, ActivationLevel activation, ContentManager contentManager) {
        if (this.onlineDevices.containsKey(serialNumber)) {
            if (this.contentShown) {
                this.updateMirroringHandlesFlow();
                deviceClient.establishAgentConnectionWithoutVideoStreamAsync(this.getProject());
                Disposable disposable = this.toolWindow.getDisposable();
                Intrinsics.checkNotNullExpressionValue((Object)disposable, (String)"getDisposable(...)");
                DeviceToolWindowPanel panel2 = new DeviceToolWindowPanel(disposable, this.getProject(), deviceHandle, deviceClient);
                Content content2 = this.addPanel(panel2, contentManager);
                if (activation.compareTo((Enum)ActivationLevel.SELECT_TAB) >= 0 && content2 != null) {
                    StreamingToolWindowManagerKt.access$select(content2, activation);
                }
            }
            if (activation.compareTo((Enum)ActivationLevel.SHOW_TOOL_WINDOW) >= 0) {
                if (!this.contentShown) {
                    this.recentAttentionRequests.put((Object)serialNumber, (Object)activation);
                }
                this.activate((ToolWindow)this.toolWindow, activation);
            }
        }
    }

    static /* synthetic */ void startMirroring$default(StreamingToolWindowManager streamingToolWindowManager, String string, DeviceClient deviceClient, DeviceHandle deviceHandle, ActivationLevel activationLevel, ContentManager contentManager, int n, Object object) {
        if ((n & 0x10) != 0) {
            contentManager = null;
        }
        streamingToolWindowManager.startMirroring(string, deviceClient, deviceHandle, activationLevel, contentManager);
    }

    private final void updateMirroringHandlesFlow() {
        if (this.getProject().isDisposed()) {
            return;
        }
        Map mirroringHandles = new LinkedHashMap();
        for (DeviceDescription deviceDescription : this.devicesExcludedFromMirroring.values()) {
            if (deviceDescription.getHandle().getReservationAction() != null) continue;
            mirroringHandles.put(deviceDescription.getHandle(), new MirroringActivator(deviceDescription));
        }
        for (DeviceClientWithHandle deviceClientWithHandle : this.deviceClients.values()) {
            DeviceClient client = deviceClientWithHandle.component1();
            DeviceHandle handle = deviceClientWithHandle.component2();
            if (handle.getReservationAction() != null) continue;
            mirroringHandles.put(handle, new MirroringDeactivator(client.getDeviceSerialNumber()));
        }
        ComponentManager $this$service$iv = (ComponentManager)this.getProject();
        boolean bl = false;
        Class<MirroringManager> serviceClass$iv = MirroringManager.class;
        Object object = $this$service$iv.getService(serviceClass$iv);
        if (object == null) {
            throw ServicesKt.serviceNotFoundError((ComponentManager)$this$service$iv, serviceClass$iv);
        }
        ((MirroringManager)object).getMirroringHandles().setValue((Object)mirroringHandles);
    }

    @AnyThread
    private final void deviceConnected(String serialNumber, ConnectedDevice device2) {
        DeviceConfiguration config = new DeviceConfiguration(device2.getState().getProperties(), StreamingToolWindowManagerKt.access$isLocalEmulator(serialNumber));
        this.invokeLaterIfNeeded((Function0<Unit>)((Function0)() -> StreamingToolWindowManager.deviceConnected$lambda$0(this, serialNumber, device2, config)));
    }

    private final void deviceConnected(String serialNumber, DeviceHandle deviceHandle, DeviceConfiguration config) {
        if (this.onlineDevices.containsKey(serialNumber) && !this.deviceClients.containsKey(serialNumber)) {
            ActivationLevel activation = StreamingToolWindowManagerKt.access$maxOf(StreamingToolWindowManagerKt.access$maxOf((ActivationLevel)((Object)StreamingToolWindowManagerKt.access$remove(this.recentAttentionRequests, serialNumber)), (ActivationLevel)((Object)StreamingToolWindowManagerKt.access$remove(this.recentDisconnections, serialNumber))), this.deviceMirroringSettings.getActivateOnConnection() ? ActivationLevel.SHOW_TOOL_WINDOW : (this.deviceClientRegistry.containsClientFor(serialNumber) ? ActivationLevel.CREATE_TAB : null));
            if (activation == null) {
                DeviceDescription deviceDescription = this.devicesExcludedFromMirroring.get(serialNumber);
                if (deviceDescription == null) {
                    this.devicesExcludedFromMirroring.put(serialNumber, new DeviceDescription(config.getDeviceName(), serialNumber, deviceHandle, config));
                    this.updateMirroringHandlesFlow();
                }
            } else {
                this.activateMirroring(serialNumber, deviceHandle, config, activation);
            }
        }
    }

    private final void rememberDisconnectedDevice(String serialNumber) {
        Content content2 = this.findContentBySerialNumberOfPhysicalDevice(serialNumber);
        if (content2 == null) {
            return;
        }
        Content content3 = content2;
        JComponent jComponent = content3.getComponent();
        Intrinsics.checkNotNullExpressionValue((Object)jComponent, (String)"getComponent(...)");
        ActivationLevel activation = StreamingUtilsKt.containsFocus(jComponent) ? ActivationLevel.ACTIVATE_TAB : (content3.isSelected() ? ActivationLevel.SELECT_TAB : ActivationLevel.CREATE_TAB);
        this.recentDisconnections.put((Object)serialNumber, (Object)activation);
        this.alarm.addRequest(() -> this.recentDisconnections.cleanUp(), Duration.getInWholeMicroseconds-impl((long)StreamingToolWindowManagerKt.access$getAUTO_RECONNECTION_TIMEOUT$p()));
    }

    private final DeviceClient getOrCreateDeviceClient(String serialNumber, DeviceHandle deviceHandle, DeviceConfiguration config) {
        return this.adoptDeviceClient(serialNumber, deviceHandle, () -> StreamingToolWindowManager.getOrCreateDeviceClient$lambda$0(this, serialNumber, config)).getClient();
    }

    private final DeviceClientWithHandle adoptDeviceClient(String serialNumber, DeviceHandle deviceHandle, Supplier<DeviceClient> clientSupplier) {
        DeviceClientWithHandle clientWithHandle = this.deviceClients.get(serialNumber);
        if (clientWithHandle == null) {
            DeviceClient deviceClient = clientSupplier.get();
            Intrinsics.checkNotNullExpressionValue((Object)deviceClient, (String)"get(...)");
            clientWithHandle = new DeviceClientWithHandle(deviceClient, deviceHandle);
            this.deviceClients.put(serialNumber, clientWithHandle);
            this.devicesExcludedFromMirroring.remove(serialNumber);
            this.updateMirroringHandlesFlow();
        }
        return clientWithHandle;
    }

    private final void showDeviceActionPopup(Component anchorComponent, DataContext dataContext) {
        block2: {
            Object object;
            DefaultActionGroup actionGroup = this.createDeviceActions();
            ListPopup listPopup = JBPopupFactory.getInstance().createActionGroupPopup(null, (ActionGroup)actionGroup, dataContext, JBPopupFactory.ActionSelectionAid.SPEEDSEARCH, true, null, -1, null, ActionPlaces.getActionGroupPopupPlace((String)"ToolwindowToolbar"));
            Intrinsics.checkNotNullExpressionValue((Object)listPopup, (String)"createActionGroupPopup(...)");
            ListPopup popup = listPopup;
            if (anchorComponent == null) {
                popup.showInFocusCenter();
            } else {
                popup.showUnderneathOf(anchorComponent);
            }
            if ((object = popup instanceof ListPopupImpl ? (ListPopupImpl)popup : null) == null || (object = object.getList()) == null) break block2;
            ((JList)object).clearSelection();
        }
    }

    private final DefaultActionGroup createDeviceActions() {
        List remoteDevices;
        List reservedRemoteDevices;
        DefaultActionGroup defaultActionGroup;
        DefaultActionGroup $this$createDeviceActions_u24lambda_u240 = defaultActionGroup = new DefaultActionGroup();
        boolean bl = false;
        Collection<DeviceDescription> $this$toTypedArray$iv = this.devicesExcludedFromMirroring.values();
        boolean $i$f$toTypedArray = false;
        Object thisCollection$iv = $this$toTypedArray$iv;
        List deviceDescriptions = ArraysKt.sorted((Comparable[])thisCollection$iv.toArray(new DeviceDescription[0]));
        if (!((Collection)deviceDescriptions).isEmpty()) {
            $this$createDeviceActions_u24lambda_u240.add((AnAction)new Separator("Connected Devices"));
            for (DeviceDescription deviceDescription : deviceDescriptions) {
                $this$createDeviceActions_u24lambda_u240.add((AnAction)new StartDeviceMirroringAction(deviceDescription));
            }
            $this$createDeviceActions_u24lambda_u240.add((AnAction)Separator.getInstance());
        }
        if (!((Collection)(reservedRemoteDevices = StreamingToolWindowManagerKt.access$reservedAndStartableDevices(this.getDeviceProvisioner()))).isEmpty()) {
            $this$createDeviceActions_u24lambda_u240.add((AnAction)new Separator("Reserved Remote Devices"));
            for (Object device2 : reservedRemoteDevices) {
                $this$createDeviceActions_u24lambda_u240.add((AnAction)new StartRemoteDeviceAction((DeviceHandle)device2));
            }
            $this$createDeviceActions_u24lambda_u240.add((AnAction)Separator.getInstance());
        }
        if (!((Collection)(remoteDevices = StreamingToolWindowManagerKt.access$reservableDevices(this.getDeviceProvisioner()))).isEmpty()) {
            $this$createDeviceActions_u24lambda_u240.add((AnAction)new Separator("Remote Devices"));
            for (DeviceTemplate template : remoteDevices) {
                $this$createDeviceActions_u24lambda_u240.add((AnAction)new ReserveRemoteDeviceAction(template));
            }
            $this$createDeviceActions_u24lambda_u240.add((AnAction)Separator.getInstance());
        }
        Function1[] function1Array = new Function1[]{StreamingToolWindowManager::createDeviceActions$lambda$0$0, StreamingToolWindowManager::createDeviceActions$lambda$0$1};
        List avds = CollectionsKt.sortedWith((Iterable)this.getStartableVirtualDevices(), (Comparator)ComparisonsKt.compareBy((Function1[])function1Array));
        if (!((Collection)avds).isEmpty()) {
            $this$createDeviceActions_u24lambda_u240.add((AnAction)new Separator("Virtual Devices"));
            for (AvdInfo avd : avds) {
                $this$createDeviceActions_u24lambda_u240.add((AnAction)new StartAvdAction(avd, this.getProject()));
            }
            $this$createDeviceActions_u24lambda_u240.add((AnAction)Separator.getInstance());
        }
        $this$createDeviceActions_u24lambda_u240.add(ActionManager.getInstance().getAction("Android.AdbDevicePairing"));
        return defaultActionGroup;
    }

    private final List<AvdInfo> getStartableVirtualDevices() {
        AvdInfo it;
        AvdInfo element$iv$iv;
        Object $this$filterTo$iv$iv;
        List<AvdInfo> avds = AvdManagerConnection.Companion.getDefaultAvdManagerConnection().getAvds(false);
        Object $this$filter$iv = RunningAvdTracker.Companion.getInstance().getRunningAvds();
        boolean $i$f$filter = false;
        Map<Path, RunningAvd> map2 = $this$filter$iv;
        Object destination$iv$iv = new LinkedHashMap();
        boolean $i$f$filterTo = false;
        Iterator iterator2 = $this$filterTo$iv$iv.entrySet().iterator();
        while (iterator2.hasNext()) {
            it = element$iv$iv = iterator2.next();
            boolean bl = false;
            if (!(!((RunningAvd)it.getValue()).isShuttingDown())) continue;
            destination$iv$iv.put(element$iv$iv.getKey(), element$iv$iv.getValue());
        }
        Set runningAvdFolders = destination$iv$iv.keySet();
        $this$filter$iv = avds;
        $i$f$filter = false;
        $this$filterTo$iv$iv = $this$filter$iv;
        destination$iv$iv = new ArrayList();
        $i$f$filterTo = false;
        iterator2 = $this$filterTo$iv$iv.iterator();
        while (iterator2.hasNext()) {
            element$iv$iv = iterator2.next();
            it = element$iv$iv;
            boolean bl = false;
            if (!(!runningAvdFolders.contains(it.getDataFolderPath()) && this.findContentByAvdFolder(it.getDataFolderPath()) == null && ((Boolean)StudioFlags.EMBEDDED_EMULATOR_ALLOW_AI_GLASSES_AVD.get() != false || !it.isAiGlassesDevice()))) continue;
            destination$iv$iv.add(element$iv$iv);
        }
        return (List)destination$iv$iv;
    }

    @AnyThread
    private final void launchOnEdt(Function2<? super CoroutineScope, ? super Continuation<? super Unit>, ? extends Object> block) {
        BuildersKt.launch$default((CoroutineScope)this.toolWindowScope, (CoroutineContext)CoroutinesKt.getEDT((Dispatchers)Dispatchers.INSTANCE), null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(block, null){
            int label;
            private /* synthetic */ Object L$0;
            final /* synthetic */ Function2<CoroutineScope, Continuation<? super Unit>, Object> $block;
            {
                this.$block = $block;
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
                        CoroutineScope $this$launch = (CoroutineScope)this.L$0;
                        this.label = 1;
                        Object object3 = this.$block.invoke((Object)$this$launch, (Object)((Object)this));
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

            public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                var var3_3 = new /* invalid duplicate definition of identical inner class */;
                var3_3.L$0 = value2;
                return (Continuation)var3_3;
            }

            public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
            }
        }), (int)2, null);
    }

    @AnyThread
    private final void invokeLater(@UiThread Function0<Unit> block) {
        EventQueue.invokeLater(() -> StreamingToolWindowManager.invokeLater$lambda$0(this, block));
    }

    @AnyThread
    private final void invokeLaterIfNeeded(@UiThread Function0<Unit> block) {
        if (EventQueue.isDispatchThread()) {
            block.invoke();
        } else {
            this.invokeLater(block);
        }
    }

    private static final void proportionChangeListener$lambda$0(StreamingToolWindowManager this$0, PropertyChangeEvent it) {
        this$0.setPairedDevicesLayoutUpdateRequired(true);
    }

    private static final Unit onDeviceHeadsUp$lambda$0(StreamingToolWindowManager this$0, String $serialNumber, ActivationLevel $activation) {
        DeviceDescription excludedDevice = this$0.devicesExcludedFromMirroring.remove($serialNumber);
        if (excludedDevice != null) {
            this$0.activateMirroring($serialNumber, excludedDevice.getHandle(), excludedDevice.getConfig(), $activation);
        } else if (this$0.deviceClients.containsKey($serialNumber)) {
            this$0.onPhysicalDeviceHeadsUp($serialNumber, $activation);
        } else {
            this$0.addAttentionRequestAndTriggerEmulatorCatalogUpdate($serialNumber, $activation);
        }
        return Unit.INSTANCE;
    }

    private static final DeviceClient onToolWindowShown$lambda$1$0(DeviceClient $deviceClient) {
        return $deviceClient;
    }

    private static final Unit onToolWindowShown$lambda$1(StreamingToolWindowManager this$0, DeviceClient deviceClient) {
        Intrinsics.checkNotNullParameter((Object)deviceClient, (String)"deviceClient");
        String serialNumber = deviceClient.getDeviceSerialNumber();
        if (!this$0.deviceClients.containsKey(serialNumber)) {
            DeviceHandle handle;
            ConnectedDevice connectedDevice2 = this$0.onlineDevices.get(serialNumber);
            Object object = handle = connectedDevice2 != null ? connectedDevice2.getHandle() : null;
            if (handle != null) {
                this$0.adoptDeviceClient(serialNumber, handle, () -> StreamingToolWindowManager.onToolWindowShown$lambda$1$0(deviceClient));
            }
        }
        return Unit.INSTANCE;
    }

    private static final void adoptContentManager$lambda$0(StreamingToolWindowManager this$0, ContentManager $contentManager) {
        this$0.removeContentManager($contentManager);
    }

    private static final JComponent addPanel$lambda$0$0(KProperty0 $tmp0) {
        return (JComponent)((Function0)$tmp0).invoke();
    }

    private static final Object addPanel$lambda$1$0(Content $content, ContentManager $contentManager, StreamingToolWindowManager this$0) {
        return TraceUtils.getCurrentTime() + " Content.PropertyChangeListener " + StreamingToolWindowManagerKt.access$getTracingId($content) + " contentManager: " + TraceUtils.getSimpleId((Object)$contentManager) + " contentManagers.size: " + this$0.contentManagers.size();
    }

    private static final void addPanel$lambda$1(Content $content, StreamingToolWindowManager this$0, PropertyChangeEvent evt) {
        block1: {
            if (!Intrinsics.areEqual((Object)evt.getPropertyName(), (Object)"contentManager")) break block1;
            Object object = evt.getNewValue();
            ContentManager contentManager = object instanceof ContentManager ? (ContentManager)object : null;
            FlightRecorder.log(() -> StreamingToolWindowManager.addPanel$lambda$1$0($content, contentManager, this$0));
            ContentManager contentManager2 = contentManager;
            if (contentManager2 != null) {
                ContentManager it = contentManager2;
                boolean bl = false;
                this$0.adoptContentManager(it);
            }
        }
    }

    private static final Object addPanel$lambda$2(Content $content, ContentManager $contentManager, PairLayout $layout, StreamingToolWindowManager this$0) {
        return TraceUtils.getCurrentTime() + " StreamingToolWindowManager.addPanel " + StreamingToolWindowManagerKt.access$getTracingId($content) + " splitting " + TraceUtils.getSimpleId((Object)$contentManager) + " at " + $layout.getSide() + " contentManagers.size: " + this$0.contentManagers.size();
    }

    private static final Object addPanel$lambda$3(Content $content, ContentManager $contentManager, StreamingToolWindowManager this$0) {
        return TraceUtils.getCurrentTime() + " StreamingToolWindowManager.addPanel " + StreamingToolWindowManagerKt.access$getTracingId($content) + " adding to " + TraceUtils.getSimpleId((Object)$contentManager) + " contentManagers.size: " + this$0.contentManagers.size();
    }

    private static final boolean getPairLayoutAndDecorator$lambda$0(DeviceId $pairedPhoneId, Pair it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        return Intrinsics.areEqual((Object)((DeviceHandle)it.getSecond()).getId(), (Object)$pairedPhoneId);
    }

    private static final boolean getPairLayoutAndDecorator$lambda$1(DeviceHandle $device, Pair it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        return Intrinsics.areEqual((Object)StreamingUtilsKt.getPairedPhoneId((DeviceHandle)it.getSecond()), (Object)$device.getId());
    }

    private static final boolean findContentByDeviceId$lambda$0(StreamingDeviceId $deviceId, Content it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        return Intrinsics.areEqual((Object)StreamingToolWindowManagerKt.access$getDeviceId(it), (Object)$deviceId);
    }

    private static final boolean findContentByEmulatorId$lambda$0(EmulatorId $emulatorId, Content it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        StreamingDeviceId streamingDeviceId = StreamingToolWindowManagerKt.access$getDeviceId(it);
        StreamingDeviceId.EmulatorDeviceId emulatorDeviceId = streamingDeviceId instanceof StreamingDeviceId.EmulatorDeviceId ? (StreamingDeviceId.EmulatorDeviceId)streamingDeviceId : null;
        return Intrinsics.areEqual((Object)(emulatorDeviceId != null ? emulatorDeviceId.getEmulatorId() : null), (Object)$emulatorId);
    }

    private static final boolean findContentByAvdFolder$lambda$0(Path $avdFolder, Content it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        StreamingDeviceId streamingDeviceId = StreamingToolWindowManagerKt.access$getDeviceId(it);
        Object object = streamingDeviceId instanceof StreamingDeviceId.EmulatorDeviceId ? (StreamingDeviceId.EmulatorDeviceId)streamingDeviceId : null;
        return Intrinsics.areEqual((Object)(object != null && (object = ((StreamingDeviceId.EmulatorDeviceId)object).getEmulatorId()) != null ? ((EmulatorId)object).getAvdFolder() : null), (Object)$avdFolder);
    }

    private static final boolean findContentBySerialNumber$lambda$0(String $serialNumber, Content it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        StreamingDeviceId streamingDeviceId = StreamingToolWindowManagerKt.access$getDeviceId(it);
        return Intrinsics.areEqual((Object)(streamingDeviceId != null ? streamingDeviceId.getSerialNumber() : null), (Object)$serialNumber);
    }

    private static final boolean findContentBySerialNumberOfPhysicalDevice$lambda$0(String $serialNumber, Content it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        StreamingDeviceId streamingDeviceId = StreamingToolWindowManagerKt.access$getDeviceId(it);
        return Intrinsics.areEqual((Object)(streamingDeviceId != null ? streamingDeviceId.getSerialNumber() : null), (Object)$serialNumber) && it.getComponent() instanceof DeviceToolWindowPanel;
    }

    private static final Unit emulatorAdded$lambda$0(StreamingToolWindowManager this$0, EmulatorController $emulator) {
        this$0.updateLiveIndicator();
        if (this$0.contentShown && this$0.emulators.add($emulator)) {
            this$0.addEmulatorPanel($emulator);
        }
        return Unit.INSTANCE;
    }

    private static final Unit emulatorRemoved$lambda$0(StreamingToolWindowManager this$0, EmulatorController $emulator) {
        this$0.emulators.remove((Object)$emulator);
        this$0.removeEmulatorPanel($emulator);
        return Unit.INSTANCE;
    }

    private static final DeviceClient deviceClientAdded$lambda$0(DeviceClient $client) {
        return $client;
    }

    private static final void activate$lambda$0(ActivationLevel $activation, ToolWindow $this_activate) {
        if ($activation.compareTo((Enum)ActivationLevel.ACTIVATE_TAB) >= 0) {
            $this_activate.activate(null);
        }
    }

    private static final Unit deviceConnected$lambda$0(StreamingToolWindowManager this$0, String $serialNumber, ConnectedDevice $device, DeviceConfiguration $config) {
        this$0.deviceConnected($serialNumber, $device.getHandle(), $config);
        return Unit.INSTANCE;
    }

    private static final DeviceClient getOrCreateDeviceClient$lambda$0$0(String $serialNumber, DeviceConfiguration $config, StreamingToolWindowManager this$0, String it) {
        DeviceClient deviceClient;
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        DeviceClient $this$getOrCreateDeviceClient_u24lambda_u240_u240_u240 = deviceClient = new DeviceClient($serialNumber, $config, String.valueOf($config.getDeviceProperties().getPrimaryAbi()));
        boolean bl = false;
        $this$getOrCreateDeviceClient_u24lambda_u240_u240_u240.establishAgentConnectionWithoutVideoStreamAsync(this$0.getProject());
        return deviceClient;
    }

    private static final DeviceClient getOrCreateDeviceClient$lambda$0(StreamingToolWindowManager this$0, String $serialNumber, DeviceConfiguration $config) {
        return this$0.deviceClientRegistry.getOrCreateDeviceClient($serialNumber, this$0, (Function1<? super String, DeviceClient>)((Function1)arg_0 -> StreamingToolWindowManager.getOrCreateDeviceClient$lambda$0$0($serialNumber, $config, this$0, arg_0)));
    }

    private static final Comparable createDeviceActions$lambda$0$0(AvdInfo it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        return (Comparable)((Object)it.getDisplayName());
    }

    private static final Comparable createDeviceActions$lambda$0$1(AvdInfo it) {
        Intrinsics.checkNotNullParameter((Object)it, (String)"it");
        return (Comparable)it.getAndroidVersion();
    }

    private static final void invokeLater$lambda$0(StreamingToolWindowManager this$0, Function0 $block) {
        if (CoroutineScopeKt.isActive((CoroutineScope)this$0.toolWindowScope)) {
            $block.invoke();
        }
    }

    public static final /* synthetic */ void access$updatePairedDevicesLayouts(StreamingToolWindowManager $this) {
        $this.updatePairedDevicesLayouts();
    }

    public static final /* synthetic */ void access$setPairedDevicesLayoutUpdateRequired$p(StreamingToolWindowManager $this, boolean bl) {
        $this.pairedDevicesLayoutUpdateRequired = bl;
    }

    public static final /* synthetic */ void access$onEmulatorHeadsUp(StreamingToolWindowManager $this, String serialNumber, Set runningEmulators, ActivationLevel activation) {
        $this.onEmulatorHeadsUp(serialNumber, runningEmulators, activation);
    }

    public static final /* synthetic */ List access$getContentManagers$p(StreamingToolWindowManager $this) {
        return $this.contentManagers;
    }

    public static final /* synthetic */ void access$deviceConnected(StreamingToolWindowManager $this, String serialNumber, ConnectedDevice device2) {
        $this.deviceConnected(serialNumber, device2);
    }

    public static final /* synthetic */ void access$invokeLater(StreamingToolWindowManager $this, Function0 block) {
        $this.invokeLater((Function0<Unit>)block);
    }

    public static final /* synthetic */ void access$updateLiveIndicator(StreamingToolWindowManager $this) {
        $this.updateLiveIndicator();
    }

    public static final /* synthetic */ Cache access$getRecentAvdStartRequesters$p(StreamingToolWindowManager $this) {
        return $this.recentAvdStartRequesters;
    }

    public static final /* synthetic */ void access$onEmulatorHeadsUp(StreamingToolWindowManager $this, Path avdFolder, ActivationLevel activation) {
        $this.onEmulatorHeadsUp(avdFolder, activation);
    }

    public static final /* synthetic */ void access$viewSelectionChanged(StreamingToolWindowManager $this) {
        $this.viewSelectionChanged();
    }

    public static final /* synthetic */ boolean access$getInitialContentUpdate$p(StreamingToolWindowManager $this) {
        return $this.initialContentUpdate;
    }

    public static final /* synthetic */ void access$panelClosed(StreamingToolWindowManager $this, DeviceToolWindowPanel panel2) {
        $this.panelClosed(panel2);
    }

    public static final /* synthetic */ HashMap access$getSavedUiState$p(StreamingToolWindowManager $this) {
        return $this.savedUiState;
    }

    public static final /* synthetic */ void access$createEmptyStatePanel(StreamingToolWindowManager $this) {
        $this.createEmptyStatePanel();
    }

    public static final /* synthetic */ void access$setLiveIndicator(StreamingToolWindowManager $this, boolean live) {
        $this.setLiveIndicator(live);
    }

    public static final /* synthetic */ PropertyChangeListener access$getProportionChangeListener$p(StreamingToolWindowManager $this) {
        return $this.proportionChangeListener;
    }

    public static final /* synthetic */ void access$setPairedDevicesLayoutUpdateRequired(StreamingToolWindowManager $this, boolean value2) {
        $this.setPairedDevicesLayoutUpdateRequired(value2);
    }

    public static final /* synthetic */ boolean access$removeEmulatorPanel(StreamingToolWindowManager $this, EmulatorController emulator) {
        return $this.removeEmulatorPanel(emulator);
    }

    public static final /* synthetic */ HashSet access$getEmulators$p(StreamingToolWindowManager $this) {
        return $this.emulators;
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000,\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\n\n\u0002\u0010\u000b\n\u0002\b\u0002\n\u0002\u0010\b\n\u0000\n\u0002\u0010\u000e\n\u0000\b\u0082\b\u0018\u00002\u00020\u0001B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\u0004\b\u0006\u0010\u0007J\t\u0010\f\u001a\u00020\u0003H\u00c6\u0003J\t\u0010\r\u001a\u00020\u0005H\u00c6\u0003J\u001d\u0010\u000e\u001a\u00020\u00002\b\b\u0002\u0010\u0002\u001a\u00020\u00032\b\b\u0002\u0010\u0004\u001a\u00020\u0005H\u00c6\u0001J\u0014\u0010\u000f\u001a\u00020\u00102\b\u0010\u0011\u001a\u0004\u0018\u00010\u0001H\u00d6\u0083\u0004J\n\u0010\u0012\u001a\u00020\u0013H\u00d6\u0081\u0004J\n\u0010\u0014\u001a\u00020\u0015H\u00d6\u0081\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\b\u0010\tR\u0011\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\u000b\u00a8\u0006\u0016"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$DeviceClientWithHandle;", "", "client", "Lcom/android/tools/idea/streaming/device/DeviceClient;", "handle", "Lcom/android/sdklib/deviceprovisioner/DeviceHandle;", "<init>", "(Lcom/android/tools/idea/streaming/device/DeviceClient;Lcom/android/sdklib/deviceprovisioner/DeviceHandle;)V", "getClient", "()Lcom/android/tools/idea/streaming/device/DeviceClient;", "getHandle", "()Lcom/android/sdklib/deviceprovisioner/DeviceHandle;", "component1", "component2", "copy", "equals", "", "other", "hashCode", "", "toString", "", "intellij.android.streaming"})
    private static final class DeviceClientWithHandle {
        @NotNull
        private final DeviceClient client;
        @NotNull
        private final DeviceHandle handle;

        public DeviceClientWithHandle(@NotNull DeviceClient client, @NotNull DeviceHandle handle) {
            Intrinsics.checkNotNullParameter((Object)client, (String)"client");
            Intrinsics.checkNotNullParameter((Object)handle, (String)"handle");
            this.client = client;
            this.handle = handle;
        }

        @NotNull
        public final DeviceClient getClient() {
            return this.client;
        }

        @NotNull
        public final DeviceHandle getHandle() {
            return this.handle;
        }

        @NotNull
        public final DeviceClient component1() {
            return this.client;
        }

        @NotNull
        public final DeviceHandle component2() {
            return this.handle;
        }

        @NotNull
        public final DeviceClientWithHandle copy(@NotNull DeviceClient client, @NotNull DeviceHandle handle) {
            Intrinsics.checkNotNullParameter((Object)client, (String)"client");
            Intrinsics.checkNotNullParameter((Object)handle, (String)"handle");
            return new DeviceClientWithHandle(client, handle);
        }

        public static /* synthetic */ DeviceClientWithHandle copy$default(DeviceClientWithHandle deviceClientWithHandle, DeviceClient deviceClient, DeviceHandle deviceHandle, int n, Object object) {
            if ((n & 1) != 0) {
                deviceClient = deviceClientWithHandle.client;
            }
            if ((n & 2) != 0) {
                deviceHandle = deviceClientWithHandle.handle;
            }
            return deviceClientWithHandle.copy(deviceClient, deviceHandle);
        }

        @NotNull
        public String toString() {
            return "DeviceClientWithHandle(client=" + this.client + ", handle=" + this.handle + ")";
        }

        public int hashCode() {
            int result2 = this.client.hashCode();
            result2 = result2 * 31 + this.handle.hashCode();
            return result2;
        }

        public boolean equals(@Nullable Object other) {
            if (this == other) {
                return true;
            }
            if (!(other instanceof DeviceClientWithHandle)) {
                return false;
            }
            DeviceClientWithHandle deviceClientWithHandle = (DeviceClientWithHandle)other;
            if (!Intrinsics.areEqual((Object)this.client, (Object)deviceClientWithHandle.client)) {
                return false;
            }
            return Intrinsics.areEqual((Object)this.handle, (Object)deviceClientWithHandle.handle);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000(\n\u0002\u0018\u0002\n\u0002\u0010\u000f\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\f\n\u0002\u0010\b\n\u0002\b\u0002\b\u0002\u0018\u00002\b\u0012\u0004\u0012\u00020\u00000\u0001B'\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0003\u0012\u0006\u0010\u0005\u001a\u00020\u0006\u0012\u0006\u0010\u0007\u001a\u00020\b\u00a2\u0006\u0004\b\t\u0010\nJ\u0012\u0010\u0014\u001a\u00020\u00152\u0006\u0010\u0016\u001a\u00020\u0000H\u0096\u0082\u0004R\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000b\u0010\fR\u0011\u0010\u0004\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\r\u0010\fR\u0011\u0010\u0005\u001a\u00020\u0006\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000e\u0010\u000fR\u0011\u0010\u0007\u001a\u00020\b\u00a2\u0006\b\n\u0000\u001a\u0004\b\u0010\u0010\u0011R\u0011\u0010\u0012\u001a\u00020\u00038F\u00a2\u0006\u0006\u001a\u0004\b\u0013\u0010\f\u00a8\u0006\u0017"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$DeviceDescription;", "", "deviceName", "", "serialNumber", "handle", "Lcom/android/sdklib/deviceprovisioner/DeviceHandle;", "config", "Lcom/android/tools/idea/streaming/device/DeviceConfiguration;", "<init>", "(Ljava/lang/String;Ljava/lang/String;Lcom/android/sdklib/deviceprovisioner/DeviceHandle;Lcom/android/tools/idea/streaming/device/DeviceConfiguration;)V", "getDeviceName", "()Ljava/lang/String;", "getSerialNumber", "getHandle", "()Lcom/android/sdklib/deviceprovisioner/DeviceHandle;", "getConfig", "()Lcom/android/tools/idea/streaming/device/DeviceConfiguration;", "htmlDisplayName", "getHtmlDisplayName", "compareTo", "", "other", "intellij.android.streaming"})
    private static final class DeviceDescription
    implements Comparable<DeviceDescription> {
        @NotNull
        private final String deviceName;
        @NotNull
        private final String serialNumber;
        @NotNull
        private final DeviceHandle handle;
        @NotNull
        private final DeviceConfiguration config;

        public DeviceDescription(@NotNull String deviceName, @NotNull String serialNumber, @NotNull DeviceHandle handle, @NotNull DeviceConfiguration config) {
            Intrinsics.checkNotNullParameter((Object)deviceName, (String)"deviceName");
            Intrinsics.checkNotNullParameter((Object)serialNumber, (String)"serialNumber");
            Intrinsics.checkNotNullParameter((Object)handle, (String)"handle");
            Intrinsics.checkNotNullParameter((Object)config, (String)"config");
            this.deviceName = deviceName;
            this.serialNumber = serialNumber;
            this.handle = handle;
            this.config = config;
        }

        @NotNull
        public final String getDeviceName() {
            return this.deviceName;
        }

        @NotNull
        public final String getSerialNumber() {
            return this.serialNumber;
        }

        @NotNull
        public final DeviceHandle getHandle() {
            return this.handle;
        }

        @NotNull
        public final DeviceConfiguration getConfig() {
            return this.config;
        }

        @NotNull
        public final String getHtmlDisplayName() {
            String string = StreamingUtilsKt.htmlEscaped(this.deviceName);
            String string2 = "(" + StreamingUtilsKt.htmlEscaped(this.serialNumber) + ")";
            JBColor jBColor = JBColor.GRAY;
            Intrinsics.checkNotNullExpressionValue((Object)jBColor, (String)"GRAY");
            return "<html>" + string + " " + StreamingUtilsKt.htmlColored(string2, (Color)jBColor) + "</html>";
        }

        @Override
        public int compareTo(@NotNull DeviceDescription other) {
            Intrinsics.checkNotNullParameter((Object)other, (String)"other");
            int c = this.deviceName.compareTo(other.deviceName);
            return c != 0 ? c : this.serialNumber.compareTo(other.serialNumber);
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\b\u0082\u0004\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\b\u0010\n\u001a\u00020\u000bH\u0016J\n\u0010\f\u001a\u00020\rH\u0096\u0080\u0004R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0006\u001a\u00020\u00078VX\u0096\u0004\u00a2\u0006\u0006\u001a\u0004\b\b\u0010\t\u00a8\u0006\u000e"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$MirroringActivator;", "Lcom/android/tools/idea/streaming/MirroringHandle;", "device", "Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$DeviceDescription;", "<init>", "(Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager;Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$DeviceDescription;)V", "mirroringState", "Lcom/android/tools/idea/streaming/MirroringState;", "getMirroringState", "()Lcom/android/tools/idea/streaming/MirroringState;", "toggleMirroring", "", "toString", "", "intellij.android.streaming"})
    private final class MirroringActivator
    implements MirroringHandle {
        @NotNull
        private final DeviceDescription device;

        public MirroringActivator(DeviceDescription device2) {
            Intrinsics.checkNotNullParameter((Object)device2, (String)"device");
            this.device = device2;
        }

        @Override
        @NotNull
        public MirroringState getMirroringState() {
            return MirroringState.INACTIVE;
        }

        @Override
        public void toggleMirroring() {
            StreamingToolWindowManager.activateMirroring$default(StreamingToolWindowManager.this, this.device, null, 2, null);
        }

        @NotNull
        public String toString() {
            return "MirroringActivator for " + this.device.getSerialNumber();
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\"\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0002\b\u0002\b\u0082\u0004\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\b\u0010\n\u001a\u00020\u000bH\u0016J\n\u0010\f\u001a\u00020\u0003H\u0096\u0080\u0004R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u0014\u0010\u0006\u001a\u00020\u00078VX\u0096\u0004\u00a2\u0006\u0006\u001a\u0004\b\b\u0010\t\u00a8\u0006\r"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$MirroringDeactivator;", "Lcom/android/tools/idea/streaming/MirroringHandle;", "serialNumber", "", "<init>", "(Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager;Ljava/lang/String;)V", "mirroringState", "Lcom/android/tools/idea/streaming/MirroringState;", "getMirroringState", "()Lcom/android/tools/idea/streaming/MirroringState;", "toggleMirroring", "", "toString", "intellij.android.streaming"})
    private final class MirroringDeactivator
    implements MirroringHandle {
        @NotNull
        private final String serialNumber;

        public MirroringDeactivator(String serialNumber) {
            Intrinsics.checkNotNullParameter((Object)serialNumber, (String)"serialNumber");
            this.serialNumber = serialNumber;
        }

        @Override
        @NotNull
        public MirroringState getMirroringState() {
            return MirroringState.ACTIVE;
        }

        @Override
        public void toggleMirroring() {
            StreamingToolWindowManager.this.deactivateMirroring(this.serialNumber);
        }

        @NotNull
        public String toString() {
            return "MirroringDeactivator for " + this.serialNumber;
        }
    }

    @AnyThread
    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000&\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0006\n\u0002\u0010\u000b\n\u0000\b\u0083\u0004\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0018\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0016J \u0010\u0004\u001a\u00020\u00052\u0006\u0010\n\u001a\u00020\u00072\u0006\u0010\u000b\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0016J\u0018\u0010\f\u001a\u00020\u00052\u0006\u0010\n\u001a\u00020\u00072\u0006\u0010\u000b\u001a\u00020\u0007H\u0003J\u0018\u0010\r\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0016J\u0018\u0010\u000e\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0016J\u0010\u0010\u000f\u001a\u00020\u00102\u0006\u0010\u0006\u001a\u00020\u0007H\u0002\u00a8\u0006\u0011"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$MyDeviceHeadsUpListener;", "Lcom/android/tools/idea/run/DeviceHeadsUpListener;", "<init>", "(Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager;)V", "userInvolvementRequired", "", "deviceSerialNumber", "", "project", "Lcom/intellij/openapi/project/Project;", "device1SerialNumber", "device2SerialNumber", "showInSplitView", "launchingApp", "launchingTest", "isNonMirrorableLocalEmulator", "", "intellij.android.streaming"})
    private final class MyDeviceHeadsUpListener
    implements DeviceHeadsUpListener {
        @Override
        public void userInvolvementRequired(@NotNull String deviceSerialNumber, @NotNull Project project) {
            Intrinsics.checkNotNullParameter((Object)deviceSerialNumber, (String)"deviceSerialNumber");
            Intrinsics.checkNotNullParameter((Object)project, (String)"project");
            StreamingToolWindowManager.this.onDeviceHeadsUp(deviceSerialNumber, ActivationLevel.ACTIVATE_TAB, project);
        }

        @Override
        public void userInvolvementRequired(@NotNull String device1SerialNumber, @NotNull String device2SerialNumber, @NotNull Project project) {
            Intrinsics.checkNotNullParameter((Object)device1SerialNumber, (String)"device1SerialNumber");
            Intrinsics.checkNotNullParameter((Object)device2SerialNumber, (String)"device2SerialNumber");
            Intrinsics.checkNotNullParameter((Object)project, (String)"project");
            if (Intrinsics.areEqual((Object)project, (Object)StreamingToolWindowManager.this.toolWindow.getProject())) {
                StreamingToolWindowManager.this.invokeLaterIfNeeded((Function0<Unit>)() -> MyDeviceHeadsUpListener.userInvolvementRequired$lambda$0(this, device1SerialNumber, device2SerialNumber));
            }
        }

        @UiThread
        private final void showInSplitView(String device1SerialNumber, String device2SerialNumber) {
            Content content2 = StreamingToolWindowManager.this.findContentBySerialNumber(device1SerialNumber);
            if (content2 == null) {
                return;
            }
            Content content1 = content2;
            Content content3 = StreamingToolWindowManager.this.findContentBySerialNumber(device2SerialNumber);
            if (content3 == null) {
                return;
            }
            Content content22 = content3;
            if (Intrinsics.areEqual((Object)content1.getManager(), (Object)content22.getManager())) {
                ContentManager contentManager = content1.getManager();
                if (contentManager == null) {
                    return;
                }
                ContentManager contentManager2 = contentManager;
                JComponent jComponent = contentManager2.getComponent();
                Intrinsics.checkNotNullExpressionValue((Object)jComponent, (String)"getComponent(...)");
                InternalDecorator internalDecorator = StreamingToolWindowManagerKt.access$getContainingDecorator(jComponent);
                InternalDecoratorImpl internalDecoratorImpl = internalDecorator instanceof InternalDecoratorImpl ? (InternalDecoratorImpl)internalDecorator : null;
                if (internalDecoratorImpl == null) {
                    return;
                }
                InternalDecoratorImpl decorator2 = internalDecoratorImpl;
                JComponent jComponent2 = content1.getComponent();
                Intrinsics.checkNotNull((Object)jComponent2, (String)"null cannot be cast to non-null type com.android.tools.idea.streaming.core.AbstractDevicePanel<*>");
                AbstractDevicePanel panel1 = (AbstractDevicePanel)((Object)jComponent2);
                JComponent jComponent3 = content22.getComponent();
                Intrinsics.checkNotNull((Object)jComponent3, (String)"null cannot be cast to non-null type com.android.tools.idea.streaming.core.AbstractDevicePanel<*>");
                AbstractDevicePanel panel2 = (AbstractDevicePanel)((Object)jComponent3);
                StreamingToolWindowManager.this.createContentIfNecessary(panel1);
                StreamingToolWindowManager.this.createContentIfNecessary(panel2);
                PairLayout pairLayout = SplitLayoutOptimizerKt.computeOptimalSplitLayout(contentManager2, panel1, panel2);
                if (pairLayout == null) {
                    pairLayout = new SimplePairLayout(3, 0.5f);
                }
                PairLayout pairLayout2 = pairLayout;
                decorator2.splitWithContent(content22, pairLayout2.getSide(), -1);
                JComponent jComponent4 = content1.getComponent();
                Intrinsics.checkNotNullExpressionValue((Object)jComponent4, (String)"getComponent(...)");
                InternalDecorator internalDecorator2 = StreamingToolWindowManagerKt.access$getContainingDecorator(jComponent4);
                Container container = internalDecorator2 != null ? internalDecorator2.getParent() : null;
                Splitter splitter = container instanceof Splitter ? (Splitter)container : null;
                if (splitter != null) {
                    splitter.setProportion(pairLayout2.getSplitRatio());
                }
            }
            StreamingToolWindowManagerKt.access$select(content1, ActivationLevel.ACTIVATE_TAB);
            StreamingToolWindowManagerKt.access$select(content22, ActivationLevel.ACTIVATE_TAB);
        }

        @Override
        public void launchingApp(@NotNull String deviceSerialNumber, @NotNull Project project) {
            boolean activate2;
            Intrinsics.checkNotNullParameter((Object)deviceSerialNumber, (String)"deviceSerialNumber");
            Intrinsics.checkNotNullParameter((Object)project, (String)"project");
            boolean bl = activate2 = this.isNonMirrorableLocalEmulator(deviceSerialNumber) ? StreamingToolWindowManager.this.emulatorSettings.getActivateOnAppLaunch() : StreamingToolWindowManager.this.deviceMirroringSettings.getActivateOnAppLaunch();
            if (activate2) {
                StreamingToolWindowManager.this.onDeviceHeadsUp(deviceSerialNumber, ActivationLevel.SELECT_TAB, project);
            }
        }

        @Override
        public void launchingTest(@NotNull String deviceSerialNumber, @NotNull Project project) {
            boolean activate2;
            Intrinsics.checkNotNullParameter((Object)deviceSerialNumber, (String)"deviceSerialNumber");
            Intrinsics.checkNotNullParameter((Object)project, (String)"project");
            boolean bl = activate2 = this.isNonMirrorableLocalEmulator(deviceSerialNumber) ? StreamingToolWindowManager.this.emulatorSettings.getActivateOnTestLaunch() : StreamingToolWindowManager.this.deviceMirroringSettings.getActivateOnTestLaunch();
            if (activate2) {
                StreamingToolWindowManager.this.onDeviceHeadsUp(deviceSerialNumber, ActivationLevel.SELECT_TAB, project);
            }
        }

        private final boolean isNonMirrorableLocalEmulator(String deviceSerialNumber) {
            return StreamingToolWindowManagerKt.access$isLocalEmulator(deviceSerialNumber) && !StreamingToolWindowManager.this.deviceClients.containsKey(deviceSerialNumber) && !StreamingToolWindowManager.this.devicesExcludedFromMirroring.containsKey(deviceSerialNumber);
        }

        private static final Unit userInvolvementRequired$lambda$0(MyDeviceHeadsUpListener this$0, String $device1SerialNumber, String $device2SerialNumber) {
            this$0.showInSplitView($device1SerialNumber, $device2SerialNumber);
            return Unit.INSTANCE;
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\"\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0082\u0004\u0018\u00002\u00020\u00012\u00020\u0002B\u0007\u00a2\u0006\u0004\b\u0003\u0010\u0004J\u0010\u0010\u0005\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\bH\u0016J\b\u0010\t\u001a\u00020\nH\u0016\u00a8\u0006\u000b"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$NewTabAction;", "Lcom/intellij/openapi/project/DumbAwareAction;", "Lcom/intellij/openapi/project/DumbAware;", "<init>", "(Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager;)V", "actionPerformed", "", "event", "Lcom/intellij/openapi/actionSystem/AnActionEvent;", "getActionUpdateThread", "Lcom/intellij/openapi/actionSystem/ActionUpdateThread;", "intellij.android.streaming"})
    private final class NewTabAction
    extends DumbAwareAction
    implements DumbAware {
        public NewTabAction() {
            super("Add Device", "Show a new device", AllIcons.General.Add);
        }

        public void actionPerformed(@NotNull AnActionEvent event) {
            Intrinsics.checkNotNullParameter((Object)event, (String)"event");
            Component component = (Component)event.getData(PlatformCoreDataKeys.CONTEXT_COMPONENT);
            Component actionComponent = component instanceof ActionButtonComponent ? component : StreamingUtilsKt.findComponentForAction(event, (AnAction)this);
            DataContext dataContext = event.getDataContext();
            Intrinsics.checkNotNullExpressionValue((Object)dataContext, (String)"getDataContext(...)");
            DataContext dataContext2 = dataContext;
            StreamingToolWindowManager.this.showDeviceActionPopup(actionComponent, dataContext2);
        }

        @NotNull
        public ActionUpdateThread getActionUpdateThread() {
            return ActionUpdateThread.BGT;
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001a\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0002\b\u0002\b\u0082\u0004\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0001\u00a2\u0006\u0004\b\u0003\u0010\u0004J\b\u0010\u0007\u001a\u00020\bH\u0003J\b\u0010\t\u001a\u00020\bH\u0016R\u000e\u0010\u0005\u001a\u00020\u0006X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\n"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$PhysicalDeviceWatcher;", "Lcom/intellij/openapi/Disposable;", "disposableParent", "<init>", "(Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager;Lcom/intellij/openapi/Disposable;)V", "coroutineScope", "Lkotlinx/coroutines/CoroutineScope;", "onlineDevicesChanged", "", "dispose", "intellij.android.streaming"})
    private final class PhysicalDeviceWatcher
    implements Disposable {
        @NotNull
        private final CoroutineScope coroutineScope;

        public PhysicalDeviceWatcher(Disposable disposableParent) {
            Intrinsics.checkNotNullParameter((Object)disposableParent, (String)"disposableParent");
            Disposer.register((Disposable)disposableParent, (Disposable)this);
            ExecutorService executorService = AppExecutorUtil.createBoundedApplicationPoolExecutor((String)"EmulatorToolWindowManager.PhysicalDeviceWatcher", (int)1);
            Intrinsics.checkNotNullExpressionValue((Object)executorService, (String)"createBoundedApplicationPoolExecutor(...)");
            ExecutorService executor = executorService;
            this.coroutineScope = CoroutineUtilsKt.createCoroutineScope$default((Disposable)this, (CoroutineContext)((CoroutineContext)ExecutorsKt.from((ExecutorService)executor)), null, (int)2, null);
            BuildersKt.launch$default((CoroutineScope)this.coroutineScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(StreamingToolWindowManager.this, this, null){
                int label;
                final /* synthetic */ StreamingToolWindowManager this$0;
                final /* synthetic */ PhysicalDeviceWatcher this$1;
                {
                    this.this$0 = $receiver;
                    this.this$1 = $receiver2;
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
                            Object object3 = StreamingToolWindowManagerKt.access$mirrorableDevicesBySerialNumber(this.this$0.getDeviceProvisioner()).collect(new FlowCollector(){

                                public final Object emit(Map<String, ConnectedDevice> newOnlineDevices, Continuation<? super Unit> $completion) {
                                    this$0.invokeLaterIfNeeded((Function0<Unit>)() -> 1.emit$lambda$0(this$0, newOnlineDevices, this$1));
                                    return Unit.INSTANCE;
                                }

                                private static final Unit emit$lambda$0(StreamingToolWindowManager this$02, Map $newOnlineDevices, PhysicalDeviceWatcher this$12) {
                                    this$02.onlineDevices = $newOnlineDevices;
                                    this$12.onlineDevicesChanged();
                                    return Unit.INSTANCE;
                                }
                            }, (Continuation)this);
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

                public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                    return (Continuation)new /* invalid duplicate definition of identical inner class */;
                }

                public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                    return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                }
            }), (int)3, null);
        }

        @UiThread
        private final void onlineDevicesChanged() {
            boolean removedExcluded = StreamingToolWindowManager.this.devicesExcludedFromMirroring.keySet().retainAll(StreamingToolWindowManager.this.onlineDevices.keySet());
            Set removed = SetsKt.minus(StreamingToolWindowManager.this.deviceClients.keySet(), (Iterable)StreamingToolWindowManager.this.onlineDevices.keySet());
            if (!((Collection)removed).isEmpty()) {
                if (StreamingToolWindowManager.this.contentShown) {
                    for (String entry : removed) {
                        StreamingToolWindowManager.this.rememberDisconnectedDevice(entry);
                        StreamingToolWindowManager.this.removePhysicalDevicePanel(entry);
                    }
                } else {
                    StreamingToolWindowManager.this.deviceClients.keySet().removeAll(removed);
                }
            }
            if (removedExcluded || !((Collection)removed).isEmpty()) {
                StreamingToolWindowManager.this.updateMirroringHandlesFlow();
            }
            for (Map.Entry entry : StreamingToolWindowManager.this.onlineDevices.entrySet()) {
                String serialNumber = (String)entry.getKey();
                ConnectedDevice device3 = (ConnectedDevice)entry.getValue();
                if (StreamingToolWindowManager.this.deviceClients.containsKey(serialNumber) || StreamingToolWindowManager.this.devicesExcludedFromMirroring.containsKey(serialNumber)) continue;
                BuildersKt.launch$default((CoroutineScope)this.coroutineScope, null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(StreamingToolWindowManager.this, serialNumber, device3, null){
                    int label;
                    final /* synthetic */ StreamingToolWindowManager this$0;
                    final /* synthetic */ String $serialNumber;
                    final /* synthetic */ ConnectedDevice $device;
                    {
                        this.this$0 = $receiver;
                        this.$serialNumber = $serialNumber;
                        this.$device = $device;
                        super(2, $completion);
                    }

                    public final Object invokeSuspend(Object object) {
                        IntrinsicsKt.getCOROUTINE_SUSPENDED();
                        switch (this.label) {
                            case 0: {
                                ResultKt.throwOnFailure((Object)object);
                                StreamingToolWindowManager.access$deviceConnected(this.this$0, this.$serialNumber, this.$device);
                                return Unit.INSTANCE;
                            }
                        }
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }

                    public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }
                }), (int)3, null);
            }
            if (!StreamingToolWindowManager.this.contentShown) {
                BuildersKt.launch$default((CoroutineScope)StreamingToolWindowManager.this.toolWindowScope, (CoroutineContext)((CoroutineContext)Dispatchers.getIO()), null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(StreamingToolWindowManager.this, null){
                    int label;
                    final /* synthetic */ StreamingToolWindowManager this$0;
                    {
                        this.this$0 = $receiver;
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
                                this.label = 1;
                                v0 = RunningEmulatorCatalog.Companion.getInstance().updateNow().await((Continuation)this);
                                if (v0 == var2_2) {
                                    return var2_2;
                                }
                                ** GOTO lbl13
                            }
                            case 1: {
                                ResultKt.throwOnFailure((Object)$result);
                                v0 = $result;
lbl13:
                                // 2 sources

                                StreamingToolWindowManager.access$invokeLater(this.this$0, (Function0)LambdaMetafactory.metafactory(null, null, null, ()Ljava/lang/Object;, invokeSuspend$lambda$0(com.android.tools.idea.streaming.core.StreamingToolWindowManager ), ()Lkotlin/Unit;)((StreamingToolWindowManager)this.this$0));
                                return Unit.INSTANCE;
                            }
                        }
                        throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                    }

                    public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                        return (Continuation)new /* invalid duplicate definition of identical inner class */;
                    }

                    public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                        return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                    }

                    private static final Unit invokeSuspend$lambda$0(StreamingToolWindowManager this$0) {
                        StreamingToolWindowManager.access$updateLiveIndicator(this$0);
                        return Unit.INSTANCE;
                    }
                }), (int)2, null);
            }
        }

        public void dispose() {
            StreamingToolWindowManager.this.deviceClients.clear();
            StreamingToolWindowManager.this.updateMirroringHandlesFlow();
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0082\u0004\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\u0010\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0016J\b\u0010\n\u001a\u00020\u000bH\u0016R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\f"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$ReserveRemoteDeviceAction;", "Lcom/intellij/openapi/project/DumbAwareAction;", "template", "Lcom/android/sdklib/deviceprovisioner/DeviceTemplate;", "<init>", "(Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager;Lcom/android/sdklib/deviceprovisioner/DeviceTemplate;)V", "actionPerformed", "", "e", "Lcom/intellij/openapi/actionSystem/AnActionEvent;", "getActionUpdateThread", "Lcom/intellij/openapi/actionSystem/ActionUpdateThread;", "intellij.android.streaming"})
    private final class ReserveRemoteDeviceAction
    extends DumbAwareAction {
        @NotNull
        private final DeviceTemplate template;

        public ReserveRemoteDeviceAction(DeviceTemplate template) {
            Intrinsics.checkNotNullParameter((Object)template, (String)"template");
            super(DeviceConfigurationKt.composeDeviceName$default(template.getProperties(), false, 1, null), null, template.getProperties().getIcon());
            this.template = template;
        }

        public void actionPerformed(@NotNull AnActionEvent e) {
            Intrinsics.checkNotNullParameter((Object)e, (String)"e");
            CoroutineScope childScope = CoroutineUtilsKt.createChildScope$default((CoroutineScope)StreamingToolWindowManager.this.toolWindowScope, (boolean)true, null, null, (int)6, null);
            DeviceActionsKt.launchCatchingDeviceActionException$default(this.template, childScope, null, (Function2)new Function2<DeviceTemplate, Continuation<? super Unit>, Object>(null){
                int label;
                private /* synthetic */ Object L$0;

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
                            DeviceTemplate $this$launchCatchingDeviceActionException = (DeviceTemplate)this.L$0;
                            this.label = 1;
                            Object object3 = TemplateActivationAction.activate$default((TemplateActivationAction)$this$launchCatchingDeviceActionException.getActivationAction(), null, (Continuation)((Continuation)this), (int)1, null);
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

                public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                    var var3_3 = new /* invalid duplicate definition of identical inner class */;
                    var3_3.L$0 = value2;
                    return (Continuation)var3_3;
                }

                public final Object invoke(DeviceTemplate p1, Continuation<? super Unit> p2) {
                    return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                }
            }, 2, null);
        }

        @NotNull
        public ActionUpdateThread getActionUpdateThread() {
            return ActionUpdateThread.BGT;
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000*\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0082\u0004\u0018\u00002\u00020\u0001B\u0017\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\u0004\b\u0006\u0010\u0007J\u0010\u0010\b\u001a\u00020\t2\u0006\u0010\n\u001a\u00020\u000bH\u0016J\b\u0010\f\u001a\u00020\rH\u0016R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0004\u001a\u00020\u0005X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u000e"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$StartAvdAction;", "Lcom/intellij/openapi/project/DumbAwareAction;", "avd", "Lcom/android/sdklib/internal/avd/AvdInfo;", "project", "Lcom/intellij/openapi/project/Project;", "<init>", "(Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager;Lcom/android/sdklib/internal/avd/AvdInfo;Lcom/intellij/openapi/project/Project;)V", "actionPerformed", "", "event", "Lcom/intellij/openapi/actionSystem/AnActionEvent;", "getActionUpdateThread", "Lcom/intellij/openapi/actionSystem/ActionUpdateThread;", "intellij.android.streaming"})
    private final class StartAvdAction
    extends DumbAwareAction {
        @NotNull
        private final AvdInfo avd;
        @NotNull
        private final Project project;

        public StartAvdAction(@NotNull AvdInfo avd, Project project) {
            Intrinsics.checkNotNullParameter((Object)avd, (String)"avd");
            Intrinsics.checkNotNullParameter((Object)project, (String)"project");
            super(EmulatorUtilsKt.getDisplayNameWithApi(avd), null, StreamingUtilsKt.getIcon(avd));
            this.avd = avd;
            this.project = project;
        }

        public void actionPerformed(@NotNull AnActionEvent event) {
            Intrinsics.checkNotNullParameter((Object)event, (String)"event");
            BuildersKt.launch$default((CoroutineScope)StreamingToolWindowManager.this.toolWindowScope, (CoroutineContext)((CoroutineContext)Dispatchers.getIO()), null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, event, StreamingToolWindowManager.this, null){
                Object L$0;
                int label;
                final /* synthetic */ StartAvdAction this$0;
                final /* synthetic */ AnActionEvent $event;
                final /* synthetic */ StreamingToolWindowManager this$1;
                {
                    this.this$0 = $receiver;
                    this.$event = $event;
                    this.this$1 = $receiver2;
                    super(2, $completion);
                }

                /*
                 * Exception decompiling
                 */
                public final Object invokeSuspend(Object var1_1) {
                    /*
                     * This method has failed to decompile.  When submitting a bug report, please provide this stack trace, and (if you hold appropriate legal rights) the relevant class file.
                     * 
                     * org.benf.cfr.reader.util.ConfusedCFRException: Started 2 blocks at once
                     *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.getStartingBlocks(Op04StructuredStatement.java:412)
                     *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.buildNestedBlocks(Op04StructuredStatement.java:487)
                     *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op03SimpleStatement.createInitialStructuredBlock(Op03SimpleStatement.java:736)
                     *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisInner(CodeAnalyser.java:850)
                     *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysisOrWrapFail(CodeAnalyser.java:278)
                     *     at org.benf.cfr.reader.bytecode.CodeAnalyser.getAnalysis(CodeAnalyser.java:201)
                     *     at org.benf.cfr.reader.entities.attributes.AttributeCode.analyse(AttributeCode.java:94)
                     *     at org.benf.cfr.reader.entities.Method.dump(Method.java:598)
                     *     at org.benf.cfr.reader.entities.classfilehelpers.ClassFileDumperAnonymousInner.dumpWithArgs(ClassFileDumperAnonymousInner.java:87)
                     *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.ConstructorInvokationAnonymousInner.dumpInner(ConstructorInvokationAnonymousInner.java:82)
                     *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dumpWithOuterPrecedence(AbstractExpression.java:142)
                     *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.CastExpression.dumpInner(CastExpression.java:114)
                     *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dumpWithOuterPrecedence(AbstractExpression.java:139)
                     *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.CastExpression.dumpInner(CastExpression.java:114)
                     *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dumpWithOuterPrecedence(AbstractExpression.java:142)
                     *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dump(AbstractExpression.java:98)
                     *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                     *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.StaticFunctionInvokation.dumpInner(StaticFunctionInvokation.java:143)
                     *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dumpWithOuterPrecedence(AbstractExpression.java:142)
                     *     at org.benf.cfr.reader.bytecode.analysis.parse.expression.AbstractExpression.dump(AbstractExpression.java:98)
                     *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                     *     at org.benf.cfr.reader.bytecode.analysis.structured.statement.StructuredExpressionStatement.dump(StructuredExpressionStatement.java:29)
                     *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                     *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.dump(Op04StructuredStatement.java:220)
                     *     at org.benf.cfr.reader.bytecode.analysis.structured.statement.Block.dump(Block.java:564)
                     *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                     *     at org.benf.cfr.reader.bytecode.analysis.opgraph.Op04StructuredStatement.dump(Op04StructuredStatement.java:220)
                     *     at org.benf.cfr.reader.entities.attributes.AttributeCode.dump(AttributeCode.java:135)
                     *     at org.benf.cfr.reader.state.TypeUsageCollectingDumper.dump(TypeUsageCollectingDumper.java:194)
                     *     at org.benf.cfr.reader.entities.Method.dump(Method.java:627)
                     *     at org.benf.cfr.reader.entities.classfilehelpers.AbstractClassFileDumper.dumpMethods(AbstractClassFileDumper.java:211)
                     *     at org.benf.cfr.reader.entities.classfilehelpers.ClassFileDumperNormal.dump(ClassFileDumperNormal.java:70)
                     *     at org.benf.cfr.reader.entities.ClassFile.dumpNamedInnerClasses(ClassFile.java:1161)
                     *     at org.benf.cfr.reader.entities.classfilehelpers.ClassFileDumperNormal.dump(ClassFileDumperNormal.java:71)
                     *     at org.benf.cfr.reader.entities.ClassFile.dump(ClassFile.java:1167)
                     *     at org.benf.cfr.reader.entities.ClassFile.analyseTop(ClassFile.java:952)
                     *     at org.benf.cfr.reader.Driver.doJarVersionTypes(Driver.java:257)
                     *     at org.benf.cfr.reader.Driver.doJar(Driver.java:139)
                     *     at org.benf.cfr.reader.CfrDriverImpl.analyse(CfrDriverImpl.java:76)
                     *     at org.benf.cfr.reader.Main.main(Main.java:54)
                     */
                    throw new IllegalStateException("Decompilation failed");
                }

                public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                    return (Continuation)new /* invalid duplicate definition of identical inner class */;
                }

                public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                    return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                }

                private static final void invokeSuspend$lambda$0(StreamingToolWindowManager this$0, StartAvdAction this$1) {
                    StreamingToolWindowManager.access$onEmulatorHeadsUp(this$0, StartAvdAction.access$getAvd$p(this$1).getDataFolderPath(), ActivationLevel.ACTIVATE_TAB);
                }
            }), (int)2, null);
        }

        @NotNull
        public ActionUpdateThread getActionUpdateThread() {
            return ActionUpdateThread.BGT;
        }

        public static final /* synthetic */ AvdInfo access$getAvd$p(StartAvdAction $this) {
            return $this.avd;
        }

        public static final /* synthetic */ Project access$getProject$p(StartAvdAction $this) {
            return $this.project;
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0082\u0004\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\u0010\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0016J\b\u0010\n\u001a\u00020\u000bH\u0016R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\f"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$StartDeviceMirroringAction;", "Lcom/intellij/openapi/project/DumbAwareAction;", "device", "Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$DeviceDescription;", "<init>", "(Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager;Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$DeviceDescription;)V", "actionPerformed", "", "event", "Lcom/intellij/openapi/actionSystem/AnActionEvent;", "getActionUpdateThread", "Lcom/intellij/openapi/actionSystem/ActionUpdateThread;", "intellij.android.streaming"})
    private final class StartDeviceMirroringAction
    extends DumbAwareAction {
        @NotNull
        private final DeviceDescription device;

        public StartDeviceMirroringAction(DeviceDescription device2) {
            Intrinsics.checkNotNullParameter((Object)device2, (String)"device");
            super(device2.getHtmlDisplayName(), null, device2.getConfig().getDeviceProperties().getIcon());
            this.device = device2;
        }

        public void actionPerformed(@NotNull AnActionEvent event) {
            Intrinsics.checkNotNullParameter((Object)event, (String)"event");
            StreamingToolWindowManager.this.activateMirroring(this.device, StreamingToolWindowManagerKt.access$getContentManager(event));
        }

        @NotNull
        public ActionUpdateThread getActionUpdateThread() {
            return ActionUpdateThread.BGT;
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0082\u0004\u0018\u00002\u00020\u0001B\u000f\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\u0004\b\u0004\u0010\u0005J\u0010\u0010\u0006\u001a\u00020\u00072\u0006\u0010\b\u001a\u00020\tH\u0016J\b\u0010\n\u001a\u00020\u000bH\u0016R\u000e\u0010\u0002\u001a\u00020\u0003X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\f"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$StartRemoteDeviceAction;", "Lcom/intellij/openapi/project/DumbAwareAction;", "device", "Lcom/android/sdklib/deviceprovisioner/DeviceHandle;", "<init>", "(Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager;Lcom/android/sdklib/deviceprovisioner/DeviceHandle;)V", "actionPerformed", "", "event", "Lcom/intellij/openapi/actionSystem/AnActionEvent;", "getActionUpdateThread", "Lcom/intellij/openapi/actionSystem/ActionUpdateThread;", "intellij.android.streaming"})
    private final class StartRemoteDeviceAction
    extends DumbAwareAction {
        @NotNull
        private final DeviceHandle device;

        public StartRemoteDeviceAction(DeviceHandle device2) {
            DeviceTemplate deviceTemplate;
            Intrinsics.checkNotNullParameter((Object)device2, (String)"device");
            DeviceTemplate deviceTemplate2 = device2.getSourceTemplate();
            super(deviceTemplate2 != null && (deviceTemplate2 = deviceTemplate2.getProperties()) != null ? DeviceConfigurationKt.composeDeviceName$default((DeviceProperties)deviceTemplate2, false, 1, null) : null, null, (deviceTemplate = device2.getSourceTemplate()) != null && (deviceTemplate = deviceTemplate.getProperties()) != null ? deviceTemplate.getIcon() : null);
            this.device = device2;
        }

        public void actionPerformed(@NotNull AnActionEvent event) {
            Intrinsics.checkNotNullParameter((Object)event, (String)"event");
            ContentManager contentManager = StreamingToolWindowManagerKt.access$getContentManager(event);
            if (contentManager != null) {
                StreamingToolWindowManager.this.recentRemoteDeviceRequesters.put((Object)this.device, (Object)contentManager);
                StreamingToolWindowManager.this.alarm.addRequest(() -> ((Cache)StreamingToolWindowManager.this.recentRemoteDeviceRequesters).cleanUp(), Duration.getInWholeMicroseconds-impl((long)StreamingToolWindowManagerKt.access$getREMOTE_DEVICE_REQUEST_EXPIRATION$p()));
            }
            BuildersKt.launch$default((CoroutineScope)this.device.getScope(), null, null, (Function2)((Function2)new Function2<CoroutineScope, Continuation<? super Unit>, Object>(this, null){
                int label;
                final /* synthetic */ StartRemoteDeviceAction this$0;
                {
                    this.this$0 = $receiver;
                    super(2, $completion);
                }

                /*
                 * WARNING - void declaration
                 */
                public final Object invokeSuspend(Object object) {
                    Object object2 = IntrinsicsKt.getCOROUTINE_SUSPENDED();
                    switch (this.label) {
                        case 0: {
                            ResultKt.throwOnFailure((Object)object);
                            ActivationAction activationAction2 = StartRemoteDeviceAction.access$getDevice$p(this.this$0).getActivationAction();
                            if (activationAction2 == null) break;
                            this.label = 1;
                            Object object3 = activationAction2.activate((Continuation)this);
                            if (object3 == object2) {
                                return object2;
                            }
                            break;
                        }
                        case 1: {
                            void $result;
                            ResultKt.throwOnFailure((Object)$result);
                            Object object3 = $result;
                            break;
                        }
                    }
                    return Unit.INSTANCE;
                    throw new IllegalStateException("call to 'resume' before 'invoke' with coroutine");
                }

                public final Continuation<Unit> create(Object value2, Continuation<?> $completion) {
                    return (Continuation)new /* invalid duplicate definition of identical inner class */;
                }

                public final Object invoke(CoroutineScope p1, Continuation<? super Unit> p2) {
                    return (this.create(p1, p2)).invokeSuspend(Unit.INSTANCE);
                }
            }), (int)3, null);
        }

        @NotNull
        public ActionUpdateThread getActionUpdateThread() {
            return ActionUpdateThread.BGT;
        }

        public static final /* synthetic */ DeviceHandle access$getDevice$p(StartRemoteDeviceAction $this) {
            return $this.device;
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000*\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\b\u0082\u0004\u0018\u00002\u00020\u00012\u00020\u0002B\u0007\u00a2\u0006\u0004\b\u0003\u0010\u0004J\u0010\u0010\u0005\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\bH\u0016J\u0010\u0010\t\u001a\u00020\n2\u0006\u0010\u0007\u001a\u00020\bH\u0016J\u0018\u0010\u000b\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\b2\u0006\u0010\f\u001a\u00020\nH\u0016J\b\u0010\r\u001a\u00020\u000eH\u0016\u00a8\u0006\u000f"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$ToggleDeviceFrameAction;", "Lcom/intellij/openapi/actionSystem/ToggleAction;", "Lcom/intellij/openapi/project/DumbAware;", "<init>", "(Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager;)V", "update", "", "event", "Lcom/intellij/openapi/actionSystem/AnActionEvent;", "isSelected", "", "setSelected", "state", "getActionUpdateThread", "Lcom/intellij/openapi/actionSystem/ActionUpdateThread;", "intellij.android.streaming"})
    @SourceDebugExtension(value={"SMAP\nStreamingToolWindowManager.kt\nKotlin\n*S Kotlin\n*F\n+ 1 StreamingToolWindowManager.kt\ncom/android/tools/idea/streaming/core/StreamingToolWindowManager$ToggleDeviceFrameAction\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,1781:1\n1#2:1782\n*E\n"})
    private final class ToggleDeviceFrameAction
    extends ToggleAction
    implements DumbAware {
        public ToggleDeviceFrameAction() {
            super("Show Device Frame");
        }

        public void update(@NotNull AnActionEvent event) {
            Intrinsics.checkNotNullParameter((Object)event, (String)"event");
            super.update(event);
            event.getPresentation().setEnabledAndVisible(StreamingToolWindowManager.this.findContent((Function1<? super Content, Boolean>)ToggleDeviceFrameAction::update$lambda$0) != null);
        }

        public boolean isSelected(@NotNull AnActionEvent event) {
            Intrinsics.checkNotNullParameter((Object)event, (String)"event");
            return StreamingToolWindowManager.this.getDeviceFrameVisible();
        }

        public void setSelected(@NotNull AnActionEvent event, boolean state2) {
            Intrinsics.checkNotNullParameter((Object)event, (String)"event");
            StreamingToolWindowManager.this.setDeviceFrameVisible(state2);
        }

        @NotNull
        public ActionUpdateThread getActionUpdateThread() {
            return ActionUpdateThread.EDT;
        }

        private static final boolean update$lambda$0(Content content2) {
            Intrinsics.checkNotNullParameter((Object)content2, (String)"content");
            JComponent jComponent = content2.getComponent();
            EmulatorToolWindowPanel it = jComponent instanceof EmulatorToolWindowPanel ? (EmulatorToolWindowPanel)((Object)jComponent) : null;
            boolean bl = false;
            Object object = it;
            return (object != null && (object = ((EmulatorToolWindowPanel)object).getEmulator()) != null && (object = ((EmulatorController)((Object)object)).getEmulatorConfig()) != null ? ((EmulatorConfiguration)object).getSkinFolder() : null) != null && it.getHasContent$intellij_android_streaming();
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u00000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\b\u0082\u0004\u0018\u00002\u00020\u00012\u00020\u0002B\u0007\u00a2\u0006\u0004\b\u0003\u0010\u0004J\u0010\u0010\u0005\u001a\u00020\u00062\u0006\u0010\u0007\u001a\u00020\bH\u0016J\u0018\u0010\t\u001a\u00020\n2\u0006\u0010\u0007\u001a\u00020\b2\u0006\u0010\u000b\u001a\u00020\u0006H\u0016J\u0010\u0010\f\u001a\u00020\n2\u0006\u0010\u0007\u001a\u00020\bH\u0016J\f\u0010\r\u001a\u00020\u0006*\u00020\u000eH\u0002J\b\u0010\u000f\u001a\u00020\u0010H\u0016\u00a8\u0006\u0011"}, d2={"Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager$ToggleZoomToolbarAction;", "Lcom/intellij/openapi/actionSystem/ToggleAction;", "Lcom/intellij/openapi/project/DumbAware;", "<init>", "(Lcom/android/tools/idea/streaming/core/StreamingToolWindowManager;)V", "isSelected", "", "event", "Lcom/intellij/openapi/actionSystem/AnActionEvent;", "setSelected", "", "state", "update", "isNonXrDevicePanel", "Ljavax/swing/JComponent;", "getActionUpdateThread", "Lcom/intellij/openapi/actionSystem/ActionUpdateThread;", "intellij.android.streaming"})
    @SourceDebugExtension(value={"SMAP\nStreamingToolWindowManager.kt\nKotlin\n*S Kotlin\n*F\n+ 1 StreamingToolWindowManager.kt\ncom/android/tools/idea/streaming/core/StreamingToolWindowManager$ToggleZoomToolbarAction\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,1781:1\n1#2:1782\n*E\n"})
    private final class ToggleZoomToolbarAction
    extends ToggleAction
    implements DumbAware {
        public ToggleZoomToolbarAction() {
            super("Show Zoom Controls");
        }

        public boolean isSelected(@NotNull AnActionEvent event) {
            Intrinsics.checkNotNullParameter((Object)event, (String)"event");
            return StreamingToolWindowManager.this.getZoomToolbarIsVisible();
        }

        public void setSelected(@NotNull AnActionEvent event, boolean state2) {
            Intrinsics.checkNotNullParameter((Object)event, (String)"event");
            StreamingToolWindowManager.this.setZoomToolbarIsVisible(state2);
        }

        /*
         * Unable to fully structure code
         */
        public void update(@NotNull AnActionEvent event) {
            block3: {
                Intrinsics.checkNotNullParameter((Object)event, (String)"event");
                super.update(event);
                var2_2 = StreamingActionKt.getToolWindowContents(event);
                var8_3 = event.getPresentation();
                var3_4 = var2_2;
                for (T var5_6 : var3_4) {
                    it = (Content)var5_6;
                    $i$a$-find-StreamingToolWindowManager$ToggleZoomToolbarAction$update$1 = false;
                    if (!it.isSelected()) ** GOTO lbl-1000
                    v0 = it.getComponent();
                    Intrinsics.checkNotNullExpressionValue((Object)v0, (String)"getComponent(...)");
                    if (this.isNonXrDevicePanel(v0)) {
                        v1 = true;
                    } else lbl-1000:
                    // 2 sources

                    {
                        v1 = false;
                    }
                    if (!v1) continue;
                    v2 = var5_6;
                    break block3;
                }
                v2 = null;
            }
            var8_3.setEnabledAndVisible(v2 != null);
        }

        private final boolean isNonXrDevicePanel(JComponent $this$isNonXrDevicePanel) {
            return $this$isNonXrDevicePanel instanceof AbstractDevicePanel && ((AbstractDevicePanel)((Object)$this$isNonXrDevicePanel)).getDeviceType$intellij_android_streaming() != DeviceType.XR_HEADSET;
        }

        @NotNull
        public ActionUpdateThread getActionUpdateThread() {
            return ActionUpdateThread.EDT;
        }
    }

    @Metadata(mv={2, 0, 0}, k=3, xi=48)
    public static final class WhenMappings {
        public static final /* synthetic */ int[] $EnumSwitchMapping$0;

        static {
            int[] nArray = new int[DeviceType.values().length];
            try {
                nArray[DeviceType.AI_GLASSES.ordinal()] = 1;
            }
            catch (NoSuchFieldError noSuchFieldError) {
                // empty catch block
            }
            $EnumSwitchMapping$0 = nArray;
        }
    }
}


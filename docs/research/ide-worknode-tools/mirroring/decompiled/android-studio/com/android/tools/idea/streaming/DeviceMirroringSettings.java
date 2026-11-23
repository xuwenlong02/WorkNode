/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.codeWithMe.ClientId
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.components.PersistentStateComponent
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.State
 *  com.intellij.openapi.components.Storage
 *  com.intellij.util.messages.MessageBus
 *  com.intellij.util.messages.Topic
 *  com.intellij.util.xmlb.XmlSerializerUtil
 *  kotlin.Metadata
 *  kotlin.jvm.JvmStatic
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.MutablePropertyReference1Impl
 *  kotlin.jvm.internal.SourceDebugExtension
 *  kotlin.reflect.KProperty
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.idea.streaming;

import com.android.tools.idea.streaming.DeviceMirroringSettingsListener;
import com.intellij.codeWithMe.ClientId;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.components.PersistentStateComponent;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.components.State;
import com.intellij.openapi.components.Storage;
import com.intellij.util.messages.MessageBus;
import com.intellij.util.messages.Topic;
import com.intellij.util.xmlb.XmlSerializerUtil;
import kotlin.Metadata;
import kotlin.jvm.JvmStatic;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.MutablePropertyReference1Impl;
import kotlin.jvm.internal.SourceDebugExtension;
import kotlin.reflect.KProperty;
import org.jetbrains.annotations.NotNull;

@Service
@State(name="DeviceMirroringSettingsV2", storages={@Storage(value="device.mirroring.xml")})
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0002\b\u0017\n\u0002\u0010\b\n\u0002\b\u0010\n\u0002\u0010\u0002\n\u0002\b\b\b\u0007\u0018\u0000 32\b\u0012\u0004\u0012\u00020\u00000\u0001:\u0003345B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J\b\u0010,\u001a\u00020\u0000H\u0016J\b\u0010-\u001a\u00020.H\u0016J\u0010\u0010/\u001a\u00020.2\u0006\u00100\u001a\u00020\u0000H\u0016J\b\u00101\u001a\u00020.H\u0016J\b\u00102\u001a\u00020.H\u0002R+\u0010\u0006\u001a\u00020\u00052\u0006\u0010\u0004\u001a\u00020\u00058F@FX\u0086\u008e\u0002\u00a2\u0006\u0012\n\u0004\b\u000b\u0010\f\u001a\u0004\b\u0007\u0010\b\"\u0004\b\t\u0010\nR+\u0010\r\u001a\u00020\u00052\u0006\u0010\u0004\u001a\u00020\u00058F@FX\u0086\u008e\u0002\u00a2\u0006\u0012\n\u0004\b\u0010\u0010\f\u001a\u0004\b\u000e\u0010\b\"\u0004\b\u000f\u0010\nR+\u0010\u0011\u001a\u00020\u00052\u0006\u0010\u0004\u001a\u00020\u00058F@FX\u0086\u008e\u0002\u00a2\u0006\u0012\n\u0004\b\u0014\u0010\f\u001a\u0004\b\u0012\u0010\b\"\u0004\b\u0013\u0010\nR+\u0010\u0015\u001a\u00020\u00052\u0006\u0010\u0004\u001a\u00020\u00058F@FX\u0086\u008e\u0002\u00a2\u0006\u0012\n\u0004\b\u0018\u0010\f\u001a\u0004\b\u0016\u0010\b\"\u0004\b\u0017\u0010\nR+\u0010\u0019\u001a\u00020\u00052\u0006\u0010\u0004\u001a\u00020\u00058F@FX\u0086\u008e\u0002\u00a2\u0006\u0012\n\u0004\b\u001c\u0010\f\u001a\u0004\b\u001a\u0010\b\"\u0004\b\u001b\u0010\nR+\u0010\u001e\u001a\u00020\u001d2\u0006\u0010\u0004\u001a\u00020\u001d8F@FX\u0086\u008e\u0002\u00a2\u0006\u0012\n\u0004\b#\u0010\f\u001a\u0004\b\u001f\u0010 \"\u0004\b!\u0010\"R+\u0010$\u001a\u00020\u00052\u0006\u0010\u0004\u001a\u00020\u00058F@FX\u0086\u008e\u0002\u00a2\u0006\u0012\n\u0004\b'\u0010\f\u001a\u0004\b%\u0010\b\"\u0004\b&\u0010\nR\u001a\u0010(\u001a\u00020\u0005X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b)\u0010\b\"\u0004\b*\u0010\nR\u000e\u0010+\u001a\u00020\u0005X\u0082\u000e\u00a2\u0006\u0002\n\u0000\u00a8\u00066"}, d2={"Lcom/android/tools/idea/streaming/DeviceMirroringSettings;", "Lcom/intellij/openapi/components/PersistentStateComponent;", "<init>", "()V", "<set-?>", "", "activateOnConnection", "getActivateOnConnection", "()Z", "setActivateOnConnection", "(Z)V", "activateOnConnection$delegate", "Lcom/android/tools/idea/streaming/DeviceMirroringSettings$ChangeNotifyingProperty;", "activateOnAppLaunch", "getActivateOnAppLaunch", "setActivateOnAppLaunch", "activateOnAppLaunch$delegate", "activateOnTestLaunch", "getActivateOnTestLaunch", "setActivateOnTestLaunch", "activateOnTestLaunch$delegate", "redirectAudio", "getRedirectAudio", "setRedirectAudio", "redirectAudio$delegate", "synchronizeClipboard", "getSynchronizeClipboard", "setSynchronizeClipboard", "synchronizeClipboard$delegate", "", "maxSyncedClipboardLength", "getMaxSyncedClipboardLength", "()I", "setMaxSyncedClipboardLength", "(I)V", "maxSyncedClipboardLength$delegate", "turnOffDisplayWhileMirroring", "getTurnOffDisplayWhileMirroring", "setTurnOffDisplayWhileMirroring", "turnOffDisplayWhileMirroring$delegate", "confirmationDialogShown", "getConfirmationDialogShown", "setConfirmationDialogShown", "initialized", "getState", "noStateLoaded", "", "loadState", "state", "initializeComponent", "notifyListeners", "Companion", "ChangeNotifyingProperty", "SettingsV1", "intellij.android.core"})
@SourceDebugExtension(value={"SMAP\nDeviceMirroringSettings.kt\nKotlin\n*S Kotlin\n*F\n+ 1 DeviceMirroringSettings.kt\ncom/android/tools/idea/streaming/DeviceMirroringSettings\n+ 2 service.kt\ncom/intellij/openapi/components/ServiceKt\n*L\n1#1,118:1\n42#2,3:119\n*S KotlinDebug\n*F\n+ 1 DeviceMirroringSettings.kt\ncom/android/tools/idea/streaming/DeviceMirroringSettings\n*L\n53#1:119,3\n*E\n"})
public final class DeviceMirroringSettings
implements PersistentStateComponent<DeviceMirroringSettings> {
    @NotNull
    public static final Companion Companion;
    static final /* synthetic */ KProperty<Object>[] $$delegatedProperties;
    @NotNull
    private final ChangeNotifyingProperty activateOnConnection$delegate = new ChangeNotifyingProperty<Boolean>(false);
    @NotNull
    private final ChangeNotifyingProperty activateOnAppLaunch$delegate = new ChangeNotifyingProperty<Boolean>(false);
    @NotNull
    private final ChangeNotifyingProperty activateOnTestLaunch$delegate = new ChangeNotifyingProperty<Boolean>(false);
    @NotNull
    private final ChangeNotifyingProperty redirectAudio$delegate = new ChangeNotifyingProperty<Boolean>(false);
    @NotNull
    private final ChangeNotifyingProperty synchronizeClipboard$delegate = new ChangeNotifyingProperty<Boolean>(true);
    @NotNull
    private final ChangeNotifyingProperty maxSyncedClipboardLength$delegate = new ChangeNotifyingProperty<Integer>(5000);
    @NotNull
    private final ChangeNotifyingProperty turnOffDisplayWhileMirroring$delegate = new ChangeNotifyingProperty<Boolean>(false);
    private boolean confirmationDialogShown;
    private boolean initialized;
    public static final int MAX_SYNCED_CLIPBOARD_LENGTH_DEFAULT = 5000;

    public final boolean getActivateOnConnection() {
        return (Boolean)this.activateOnConnection$delegate.getValue(this, $$delegatedProperties[0]);
    }

    public final void setActivateOnConnection(boolean bl) {
        this.activateOnConnection$delegate.setValue(this, $$delegatedProperties[0], bl);
    }

    public final boolean getActivateOnAppLaunch() {
        return (Boolean)this.activateOnAppLaunch$delegate.getValue(this, $$delegatedProperties[1]);
    }

    public final void setActivateOnAppLaunch(boolean bl) {
        this.activateOnAppLaunch$delegate.setValue(this, $$delegatedProperties[1], bl);
    }

    public final boolean getActivateOnTestLaunch() {
        return (Boolean)this.activateOnTestLaunch$delegate.getValue(this, $$delegatedProperties[2]);
    }

    public final void setActivateOnTestLaunch(boolean bl) {
        this.activateOnTestLaunch$delegate.setValue(this, $$delegatedProperties[2], bl);
    }

    public final boolean getRedirectAudio() {
        return (Boolean)this.redirectAudio$delegate.getValue(this, $$delegatedProperties[3]);
    }

    public final void setRedirectAudio(boolean bl) {
        this.redirectAudio$delegate.setValue(this, $$delegatedProperties[3], bl);
    }

    public final boolean getSynchronizeClipboard() {
        return (Boolean)this.synchronizeClipboard$delegate.getValue(this, $$delegatedProperties[4]);
    }

    public final void setSynchronizeClipboard(boolean bl) {
        this.synchronizeClipboard$delegate.setValue(this, $$delegatedProperties[4], bl);
    }

    public final int getMaxSyncedClipboardLength() {
        return ((Number)this.maxSyncedClipboardLength$delegate.getValue(this, $$delegatedProperties[5])).intValue();
    }

    public final void setMaxSyncedClipboardLength(int n) {
        this.maxSyncedClipboardLength$delegate.setValue(this, $$delegatedProperties[5], n);
    }

    public final boolean getTurnOffDisplayWhileMirroring() {
        return (Boolean)this.turnOffDisplayWhileMirroring$delegate.getValue(this, $$delegatedProperties[6]);
    }

    public final void setTurnOffDisplayWhileMirroring(boolean bl) {
        this.turnOffDisplayWhileMirroring$delegate.setValue(this, $$delegatedProperties[6], bl);
    }

    public final boolean getConfirmationDialogShown() {
        return this.confirmationDialogShown;
    }

    public final void setConfirmationDialogShown(boolean bl) {
        this.confirmationDialogShown = bl;
    }

    @NotNull
    public DeviceMirroringSettings getState() {
        return this;
    }

    public void noStateLoaded() {
        boolean $i$f$service = false;
        Class<SettingsV1> serviceClass$iv = SettingsV1.class;
        Object object = ApplicationManager.getApplication().getService(serviceClass$iv);
        if (object == null) {
            throw new RuntimeException("Cannot find service " + serviceClass$iv.getName() + " (classloader=" + serviceClass$iv.getClassLoader() + ", client=" + ClientId.Companion.getCurrentOrNull() + ')');
        }
        SettingsV1 settingsV1 = (SettingsV1)object;
        this.setActivateOnConnection(settingsV1.getActivateOnConnection() && settingsV1.getDeviceMirroringEnabled());
        this.setActivateOnAppLaunch(settingsV1.getActivateOnAppLaunch() && settingsV1.getDeviceMirroringEnabled());
        this.setActivateOnTestLaunch(settingsV1.getActivateOnTestLaunch() && settingsV1.getDeviceMirroringEnabled());
        this.setSynchronizeClipboard(settingsV1.getSynchronizeClipboard());
        this.setMaxSyncedClipboardLength(settingsV1.getMaxSyncedClipboardLength());
        this.setTurnOffDisplayWhileMirroring(settingsV1.getTurnOffDisplayWhileMirroring());
        this.confirmationDialogShown = settingsV1.getConfirmationDialogShown();
        settingsV1.loadState(new SettingsV1());
    }

    public void loadState(@NotNull DeviceMirroringSettings state2) {
        Intrinsics.checkNotNullParameter((Object)state2, (String)"state");
        XmlSerializerUtil.copyBean((Object)state2, (Object)this);
    }

    public void initializeComponent() {
        this.initialized = true;
    }

    private final void notifyListeners() {
        if (this.initialized && Intrinsics.areEqual((Object)this, (Object)Companion.getInstance())) {
            MessageBus messageBus = ApplicationManager.getApplication().getMessageBus();
            Topic<DeviceMirroringSettingsListener> topic = DeviceMirroringSettingsListener.TOPIC;
            Intrinsics.checkNotNullExpressionValue(topic, (String)"TOPIC");
            ((DeviceMirroringSettingsListener)messageBus.syncPublisher(topic)).settingsChanged(this);
        }
    }

    @JvmStatic
    @NotNull
    public static final DeviceMirroringSettings getInstance() {
        return Companion.getInstance();
    }

    static {
        KProperty[] kPropertyArray = new KProperty[]{new MutablePropertyReference1Impl(DeviceMirroringSettings.class, "activateOnConnection", "getActivateOnConnection()Z", 0), new MutablePropertyReference1Impl(DeviceMirroringSettings.class, "activateOnAppLaunch", "getActivateOnAppLaunch()Z", 0), new MutablePropertyReference1Impl(DeviceMirroringSettings.class, "activateOnTestLaunch", "getActivateOnTestLaunch()Z", 0), new MutablePropertyReference1Impl(DeviceMirroringSettings.class, "redirectAudio", "getRedirectAudio()Z", 0), new MutablePropertyReference1Impl(DeviceMirroringSettings.class, "synchronizeClipboard", "getSynchronizeClipboard()Z", 0), new MutablePropertyReference1Impl(DeviceMirroringSettings.class, "maxSyncedClipboardLength", "getMaxSyncedClipboardLength()I", 0), new MutablePropertyReference1Impl(DeviceMirroringSettings.class, "turnOffDisplayWhileMirroring", "getTurnOffDisplayWhileMirroring()Z", 0)};
        $$delegatedProperties = kPropertyArray;
        Companion = new Companion(null);
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\"\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0000\n\u0002\b\t\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u0002\n\u0002\b\u0003\b\u0082\u0004\u0018\u0000*\u0004\b\u0000\u0010\u00012\u00020\u0002B\u000f\u0012\u0006\u0010\u0003\u001a\u00028\u0000\u00a2\u0006\u0004\b\u0004\u0010\u0005J\"\u0010\u0006\u001a\u00028\u00002\u0006\u0010\u000b\u001a\u00020\f2\n\u0010\r\u001a\u0006\u0012\u0002\b\u00030\u000eH\u0086\u0002\u00a2\u0006\u0002\u0010\u000fJ*\u0010\b\u001a\u00020\u00102\u0006\u0010\u000b\u001a\u00020\f2\n\u0010\r\u001a\u0006\u0012\u0002\b\u00030\u000e2\u0006\u0010\u0011\u001a\u00028\u0000H\u0086\u0002\u00a2\u0006\u0002\u0010\u0012R\u001c\u0010\u0003\u001a\u00028\u0000X\u0086\u000e\u00a2\u0006\u0010\n\u0002\u0010\n\u001a\u0004\b\u0006\u0010\u0007\"\u0004\b\b\u0010\t\u00a8\u0006\u0013"}, d2={"Lcom/android/tools/idea/streaming/DeviceMirroringSettings$ChangeNotifyingProperty;", "T", "", "value", "<init>", "(Lcom/android/tools/idea/streaming/DeviceMirroringSettings;Ljava/lang/Object;)V", "getValue", "()Ljava/lang/Object;", "setValue", "(Ljava/lang/Object;)V", "Ljava/lang/Object;", "thisRef", "Lcom/android/tools/idea/streaming/DeviceMirroringSettings;", "property", "Lkotlin/reflect/KProperty;", "(Lcom/android/tools/idea/streaming/DeviceMirroringSettings;Lkotlin/reflect/KProperty;)Ljava/lang/Object;", "", "newValue", "(Lcom/android/tools/idea/streaming/DeviceMirroringSettings;Lkotlin/reflect/KProperty;Ljava/lang/Object;)V", "intellij.android.core"})
    private final class ChangeNotifyingProperty<T> {
        private T value;

        public ChangeNotifyingProperty(T value2) {
            this.value = value2;
        }

        public final T getValue() {
            return this.value;
        }

        public final void setValue(T t) {
            this.value = t;
        }

        public final T getValue(@NotNull DeviceMirroringSettings thisRef, @NotNull KProperty<?> property2) {
            Intrinsics.checkNotNullParameter((Object)thisRef, (String)"thisRef");
            Intrinsics.checkNotNullParameter(property2, (String)"property");
            return this.value;
        }

        public final void setValue(@NotNull DeviceMirroringSettings thisRef, @NotNull KProperty<?> property2, T newValue) {
            Intrinsics.checkNotNullParameter((Object)thisRef, (String)"thisRef");
            Intrinsics.checkNotNullParameter(property2, (String)"property");
            if (!Intrinsics.areEqual(this.value, newValue)) {
                this.value = newValue;
                DeviceMirroringSettings.this.notifyListeners();
            }
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\b\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\b\u0010\u0004\u001a\u00020\u0005H\u0007R\u000e\u0010\u0006\u001a\u00020\u0007X\u0086T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\b"}, d2={"Lcom/android/tools/idea/streaming/DeviceMirroringSettings$Companion;", "", "<init>", "()V", "getInstance", "Lcom/android/tools/idea/streaming/DeviceMirroringSettings;", "MAX_SYNCED_CLIPBOARD_LENGTH_DEFAULT", "", "intellij.android.core"})
    @SourceDebugExtension(value={"SMAP\nDeviceMirroringSettings.kt\nKotlin\n*S Kotlin\n*F\n+ 1 DeviceMirroringSettings.kt\ncom/android/tools/idea/streaming/DeviceMirroringSettings$Companion\n+ 2 service.kt\ncom/intellij/openapi/components/ServiceKt\n*L\n1#1,118:1\n42#2,3:119\n*S KotlinDebug\n*F\n+ 1 DeviceMirroringSettings.kt\ncom/android/tools/idea/streaming/DeviceMirroringSettings$Companion\n*L\n80#1:119,3\n*E\n"})
    public static final class Companion {
        private Companion() {
        }

        @JvmStatic
        @NotNull
        public final DeviceMirroringSettings getInstance() {
            boolean $i$f$service = false;
            Class<DeviceMirroringSettings> serviceClass$iv = DeviceMirroringSettings.class;
            Object object = ApplicationManager.getApplication().getService(serviceClass$iv);
            if (object == null) {
                throw new RuntimeException("Cannot find service " + serviceClass$iv.getName() + " (classloader=" + serviceClass$iv.getClassLoader() + ", client=" + ClientId.Companion.getCurrentOrNull() + ')');
            }
            return (DeviceMirroringSettings)object;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }

    @Service
    @State(name="DeviceMirroringSettings", storages={@Storage(value="device.mirroring.xml")})
    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010\u000b\n\u0002\b\u0011\n\u0002\u0010\b\n\u0002\b\f\n\u0002\u0010\u0002\n\u0002\b\u0002\b\u0007\u0018\u00002\b\u0012\u0004\u0012\u00020\u00000\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J\b\u0010\"\u001a\u00020\u0000H\u0016J\u0010\u0010#\u001a\u00020$2\u0006\u0010%\u001a\u00020\u0000H\u0016R\u001a\u0010\u0004\u001a\u00020\u0005X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u0006\u0010\u0007\"\u0004\b\b\u0010\tR\u001a\u0010\n\u001a\u00020\u0005X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u000b\u0010\u0007\"\u0004\b\f\u0010\tR\u001a\u0010\r\u001a\u00020\u0005X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u000e\u0010\u0007\"\u0004\b\u000f\u0010\tR\u001a\u0010\u0010\u001a\u00020\u0005X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u0011\u0010\u0007\"\u0004\b\u0012\u0010\tR\u001a\u0010\u0013\u001a\u00020\u0005X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u0014\u0010\u0007\"\u0004\b\u0015\u0010\tR\u001a\u0010\u0016\u001a\u00020\u0017X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u0018\u0010\u0019\"\u0004\b\u001a\u0010\u001bR\u001a\u0010\u001c\u001a\u00020\u0005X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b\u001d\u0010\u0007\"\u0004\b\u001e\u0010\tR\u001a\u0010\u001f\u001a\u00020\u0005X\u0086\u000e\u00a2\u0006\u000e\n\u0000\u001a\u0004\b \u0010\u0007\"\u0004\b!\u0010\t\u00a8\u0006&"}, d2={"Lcom/android/tools/idea/streaming/DeviceMirroringSettings$SettingsV1;", "Lcom/intellij/openapi/components/PersistentStateComponent;", "<init>", "()V", "deviceMirroringEnabled", "", "getDeviceMirroringEnabled", "()Z", "setDeviceMirroringEnabled", "(Z)V", "activateOnConnection", "getActivateOnConnection", "setActivateOnConnection", "activateOnAppLaunch", "getActivateOnAppLaunch", "setActivateOnAppLaunch", "activateOnTestLaunch", "getActivateOnTestLaunch", "setActivateOnTestLaunch", "synchronizeClipboard", "getSynchronizeClipboard", "setSynchronizeClipboard", "maxSyncedClipboardLength", "", "getMaxSyncedClipboardLength", "()I", "setMaxSyncedClipboardLength", "(I)V", "turnOffDisplayWhileMirroring", "getTurnOffDisplayWhileMirroring", "setTurnOffDisplayWhileMirroring", "confirmationDialogShown", "getConfirmationDialogShown", "setConfirmationDialogShown", "getState", "loadState", "", "state", "intellij.android.core"})
    public static final class SettingsV1
    implements PersistentStateComponent<SettingsV1> {
        private boolean deviceMirroringEnabled;
        private boolean activateOnConnection;
        private boolean activateOnAppLaunch = true;
        private boolean activateOnTestLaunch;
        private boolean synchronizeClipboard = true;
        private int maxSyncedClipboardLength = 5000;
        private boolean turnOffDisplayWhileMirroring;
        private boolean confirmationDialogShown;

        public final boolean getDeviceMirroringEnabled() {
            return this.deviceMirroringEnabled;
        }

        public final void setDeviceMirroringEnabled(boolean bl) {
            this.deviceMirroringEnabled = bl;
        }

        public final boolean getActivateOnConnection() {
            return this.activateOnConnection;
        }

        public final void setActivateOnConnection(boolean bl) {
            this.activateOnConnection = bl;
        }

        public final boolean getActivateOnAppLaunch() {
            return this.activateOnAppLaunch;
        }

        public final void setActivateOnAppLaunch(boolean bl) {
            this.activateOnAppLaunch = bl;
        }

        public final boolean getActivateOnTestLaunch() {
            return this.activateOnTestLaunch;
        }

        public final void setActivateOnTestLaunch(boolean bl) {
            this.activateOnTestLaunch = bl;
        }

        public final boolean getSynchronizeClipboard() {
            return this.synchronizeClipboard;
        }

        public final void setSynchronizeClipboard(boolean bl) {
            this.synchronizeClipboard = bl;
        }

        public final int getMaxSyncedClipboardLength() {
            return this.maxSyncedClipboardLength;
        }

        public final void setMaxSyncedClipboardLength(int n) {
            this.maxSyncedClipboardLength = n;
        }

        public final boolean getTurnOffDisplayWhileMirroring() {
            return this.turnOffDisplayWhileMirroring;
        }

        public final void setTurnOffDisplayWhileMirroring(boolean bl) {
            this.turnOffDisplayWhileMirroring = bl;
        }

        public final boolean getConfirmationDialogShown() {
            return this.confirmationDialogShown;
        }

        public final void setConfirmationDialogShown(boolean bl) {
            this.confirmationDialogShown = bl;
        }

        @NotNull
        public SettingsV1 getState() {
            return this;
        }

        public void loadState(@NotNull SettingsV1 state2) {
            Intrinsics.checkNotNullParameter((Object)state2, (String)"state");
            XmlSerializerUtil.copyBean((Object)state2, (Object)this);
        }
    }
}


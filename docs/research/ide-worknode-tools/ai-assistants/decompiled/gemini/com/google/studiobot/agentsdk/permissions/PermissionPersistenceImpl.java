/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.util.PropertiesComponent
 *  com.intellij.openapi.components.BaseState
 *  com.intellij.openapi.components.SimplePersistentStateComponent
 *  com.intellij.openapi.components.State
 *  com.intellij.openapi.components.Storage
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.NoWhenBranchMatchedException
 *  kotlin.Unit
 *  kotlin.collections.SetsKt
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.MutablePropertyReference1Impl
 *  kotlin.properties.ReadWriteProperty
 *  kotlin.reflect.KProperty
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.jetbrains.annotations.TestOnly
 */
package com.google.studiobot.agentsdk.permissions;

import com.google.studiobot.agentsdk.permissions.ExecutePermissionState;
import com.google.studiobot.agentsdk.permissions.FilePermissionState;
import com.google.studiobot.agentsdk.permissions.McpPermissionState;
import com.google.studiobot.agentsdk.permissions.PermissionPersistence;
import com.google.studiobot.agentsdk.permissions.PermissionPolicy;
import com.google.studiobot.agentsdk.permissions.PermissionSettings;
import com.google.studiobot.agentsdk.permissions.PermissionState;
import com.google.studiobot.agentsdk.permissions.SharedPermissions;
import com.google.studiobot.agentsdk.permissions.SimplePermissionState;
import com.google.studiobot.agentsdk.permissions.UrlPermissionState;
import com.intellij.ide.util.PropertiesComponent;
import com.intellij.openapi.components.BaseState;
import com.intellij.openapi.components.SimplePersistentStateComponent;
import com.intellij.openapi.components.Storage;
import com.intellij.openapi.project.Project;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import kotlin.Metadata;
import kotlin.NoWhenBranchMatchedException;
import kotlin.Unit;
import kotlin.collections.SetsKt;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.MutablePropertyReference1Impl;
import kotlin.properties.ReadWriteProperty;
import kotlin.reflect.KProperty;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.jetbrains.annotations.TestOnly;

@com.intellij.openapi.components.State(name="PermissionPersistence", storages={@Storage(value="agent-permissions.xml")})
@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000@\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010%\n\u0002\u0010\u000e\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0002\n\u0002\u0018\u0002\n\u0002\b\u0007\b\u0007\u0018\u0000 \u00192\b\u0012\u0004\u0012\u00020\u00020\u00012\u00020\u0003:\u0002\u0018\u0019B\u0007\u00a2\u0006\u0004\b\u0004\u0010\u0005J\u0010\u0010\f\u001a\u00020\r2\u0006\u0010\u000e\u001a\u00020\u0002H\u0016J\u001c\u0010\u000f\u001a\u00020\u00102\b\u0010\u0011\u001a\u0004\u0018\u00010\u00102\b\u0010\u0012\u001a\u0004\u0018\u00010\u0013H\u0016J\u0010\u0010\u0014\u001a\u00020\r2\u0006\u0010\u0015\u001a\u00020\u0010H\u0016J\b\u0010\u0016\u001a\u00020\rH\u0017J\b\u0010\u0017\u001a\u00020\rH\u0017R\u001a\u0010\u0006\u001a\u000e\u0012\u0004\u0012\u00020\b\u0012\u0004\u0012\u00020\t0\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\n\u001a\u00020\u000bX\u0082\u000e\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u001a"}, d2={"Lcom/google/studiobot/agentsdk/permissions/PermissionPersistenceImpl;", "Lcom/intellij/openapi/components/SimplePersistentStateComponent;", "Lcom/google/studiobot/agentsdk/permissions/PermissionPersistenceImpl$State;", "Lcom/google/studiobot/agentsdk/permissions/PermissionPersistence;", "<init>", "()V", "sharedIdToState", "", "", "Lcom/google/studiobot/agentsdk/permissions/PermissionState;", "isLoaded", "", "loadState", "", "state", "loadPermissionSettings", "Lcom/google/studiobot/agentsdk/permissions/PermissionSettings;", "parent", "project", "Lcom/intellij/openapi/project/Project;", "storePermissionSettings", "settings", "clearCache", "clearMemory", "State", "Companion", "aiplugin.v2.agent-runtime"})
public final class PermissionPersistenceImpl
extends SimplePersistentStateComponent<State>
implements PermissionPersistence {
    @NotNull
    private static final Companion Companion = new Companion(null);
    @NotNull
    private final Map<String, PermissionState> sharedIdToState = new ConcurrentHashMap();
    private boolean isLoaded;
    @Deprecated
    @NotNull
    public static final String FILES_KEY = "files:";
    @Deprecated
    @NotNull
    public static final String MCP_KEY = "tools:";
    @Deprecated
    @NotNull
    public static final String URLS_KEY = "urls:";
    @Deprecated
    @NotNull
    public static final String EXECUTE_KEY = "commands:";

    public PermissionPersistenceImpl() {
        super((BaseState)new State());
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void loadState(@NotNull State state2) {
        Intrinsics.checkNotNullParameter((Object)((Object)state2), (String)"state");
        Map<String, PermissionState> map2 = this.sharedIdToState;
        synchronized (map2) {
            boolean bl = false;
            super.loadState((BaseState)state2);
            this.isLoaded = false;
            Unit unit = Unit.INSTANCE;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    @Override
    @NotNull
    public PermissionSettings loadPermissionSettings(@Nullable PermissionSettings parent, @Nullable Project project2) {
        Map<String, PermissionState> map2 = this.sharedIdToState;
        synchronized (map2) {
            boolean bl = false;
            if (!this.isLoaded) {
                String string;
                Object properties;
                Map loadedMap = new LinkedHashMap();
                if (((State)this.getState()).getEntries$aiplugin_v2_agent_runtime().isEmpty() && !(properties = PropertiesComponent.getInstance()).getBoolean(string = "StudioBot.Agent.MigratedToPermissions", false)) {
                    properties.setValue(string, true);
                    boolean autoApprove = properties.getBoolean("StudioBot.Agent.isAutoApprove", false);
                    if (autoApprove) {
                        loadedMap.put(SharedPermissions.INSTANCE.getWRITE_PROJECT_FILE_PERMISSION().getId(), PermissionState.Companion.getSTATE_APPROVED());
                        loadedMap.put(SharedPermissions.INSTANCE.getWRITE_EXECUTABLE_PROJECT_FILE_PERMISSION().getId(), PermissionState.Companion.getSTATE_APPROVED());
                    }
                }
                for (Map.Entry entry : ((State)this.getState()).getEntries$aiplugin_v2_agent_runtime().entrySet()) {
                    PermissionState permissionState;
                    String id = (String)entry.getKey();
                    String serializedState = (String)entry.getValue();
                    try {
                        permissionState = StringsKt.startsWith$default((String)serializedState, (String)URLS_KEY, (boolean)false, (int)2, null) ? (PermissionState)UrlPermissionState.Companion.fromSerializedString(StringsKt.removePrefix((String)serializedState, (CharSequence)URLS_KEY)) : (StringsKt.startsWith$default((String)serializedState, (String)FILES_KEY, (boolean)false, (int)2, null) ? (PermissionState)FilePermissionState.Companion.fromSerializedString(StringsKt.removePrefix((String)serializedState, (CharSequence)FILES_KEY)) : (StringsKt.startsWith$default((String)serializedState, (String)MCP_KEY, (boolean)false, (int)2, null) ? (PermissionState)McpPermissionState.Companion.fromSerializedString(StringsKt.removePrefix((String)serializedState, (CharSequence)MCP_KEY)) : (StringsKt.startsWith$default((String)serializedState, (String)EXECUTE_KEY, (boolean)false, (int)2, null) ? (PermissionState)ExecutePermissionState.Companion.fromSerializedString(StringsKt.removePrefix((String)serializedState, (CharSequence)EXECUTE_KEY)) : (PermissionState)SimplePermissionState.Companion.fromSerializedString(serializedState))));
                    }
                    catch (Throwable throwable) {
                        continue;
                    }
                    PermissionState stateVal = permissionState;
                    loadedMap.put(id, stateVal);
                }
                Set keysToRemove = SetsKt.minus(this.sharedIdToState.keySet(), (Iterable)loadedMap.keySet());
                for (String k : keysToRemove) {
                    this.sharedIdToState.remove(k);
                }
                this.sharedIdToState.putAll(loadedMap);
                this.isLoaded = true;
            }
            PermissionPolicy policy = PermissionPolicy.Companion.getPolicy(project2);
            PermissionSettings permissionSettings = new PermissionSettings(this.sharedIdToState, parent, policy, project2);
            return permissionSettings;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    @Override
    public void storePermissionSettings(@NotNull PermissionSettings settings2) {
        Intrinsics.checkNotNullParameter((Object)settings2, (String)"settings");
        Map<String, PermissionState> map2 = this.sharedIdToState;
        synchronized (map2) {
            boolean bl = false;
            if (settings2.getIdToState() != this.sharedIdToState) {
                Set keysToRemove = SetsKt.minus(this.sharedIdToState.keySet(), (Iterable)settings2.getIdToState().keySet());
                for (String k : keysToRemove) {
                    this.sharedIdToState.remove(k);
                }
                this.sharedIdToState.putAll(settings2.getIdToState());
                this.isLoaded = true;
            }
            ((State)this.getState()).getEntries$aiplugin_v2_agent_runtime().clear();
            for (Map.Entry<String, PermissionState> entry : this.sharedIdToState.entrySet()) {
                String string;
                String id = entry.getKey();
                PermissionState permissionState = entry.getValue();
                PermissionState permissionState2 = permissionState;
                if (permissionState2 instanceof SimplePermissionState) {
                    string = "";
                } else if (permissionState2 instanceof FilePermissionState) {
                    string = FILES_KEY;
                } else if (permissionState2 instanceof McpPermissionState) {
                    string = MCP_KEY;
                } else if (permissionState2 instanceof ExecutePermissionState) {
                    string = EXECUTE_KEY;
                } else if (permissionState2 instanceof UrlPermissionState) {
                    string = URLS_KEY;
                } else {
                    throw new NoWhenBranchMatchedException();
                }
                String valuePrefix = string;
                ((State)this.getState()).getEntries$aiplugin_v2_agent_runtime().put(id, valuePrefix + permissionState.toSerializedString());
            }
            ((State)this.getState()).intIncrementModificationCount();
            Unit unit = Unit.INSTANCE;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    @Override
    @TestOnly
    public void clearCache() {
        Map<String, PermissionState> map2 = this.sharedIdToState;
        synchronized (map2) {
            boolean bl = false;
            this.isLoaded = false;
            this.sharedIdToState.clear();
            Unit unit = Unit.INSTANCE;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    @Override
    @TestOnly
    public void clearMemory() {
        Map<String, PermissionState> map2 = this.sharedIdToState;
        synchronized (map2) {
            boolean bl = false;
            this.isLoaded = false;
            this.sharedIdToState.clear();
            ((State)this.getState()).getEntries$aiplugin_v2_agent_runtime().clear();
            Unit unit = Unit.INSTANCE;
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0014\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0010\u000e\n\u0002\b\u0004\b\u0082\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003R\u000e\u0010\u0004\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0006\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\u0007\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000R\u000e\u0010\b\u001a\u00020\u0005X\u0086T\u00a2\u0006\u0002\n\u0000\u00a8\u0006\t"}, d2={"Lcom/google/studiobot/agentsdk/permissions/PermissionPersistenceImpl$Companion;", "", "<init>", "()V", "FILES_KEY", "", "MCP_KEY", "URLS_KEY", "EXECUTE_KEY", "aiplugin.v2.agent-runtime"})
    private static final class Companion {
        private Companion() {
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010%\n\u0002\u0010\u000e\n\u0002\b\b\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003RC\u0010\u0007\u001a\u000e\u0012\u0004\u0012\u00020\u0006\u0012\u0004\u0012\u00020\u00060\u00052\u0012\u0010\u0004\u001a\u000e\u0012\u0004\u0012\u00020\u0006\u0012\u0004\u0012\u00020\u00060\u00058@@@X\u0080\u008e\u0002\u00a2\u0006\u0012\n\u0004\b\f\u0010\r\u001a\u0004\b\b\u0010\t\"\u0004\b\n\u0010\u000b\u00a8\u0006\u000e"}, d2={"Lcom/google/studiobot/agentsdk/permissions/PermissionPersistenceImpl$State;", "Lcom/intellij/openapi/components/BaseState;", "<init>", "()V", "<set-?>", "", "", "entries", "getEntries$aiplugin_v2_agent_runtime", "()Ljava/util/Map;", "setEntries$aiplugin_v2_agent_runtime", "(Ljava/util/Map;)V", "entries$delegate", "Lkotlin/properties/ReadWriteProperty;", "aiplugin.v2.agent-runtime"})
    public static final class State
    extends BaseState {
        static final /* synthetic */ KProperty<Object>[] $$delegatedProperties;
        @NotNull
        private final ReadWriteProperty entries$delegate = this.map().provideDelegate((Object)this, $$delegatedProperties[0]);

        @NotNull
        public final Map<String, String> getEntries$aiplugin_v2_agent_runtime() {
            return (Map)this.entries$delegate.getValue((Object)this, $$delegatedProperties[0]);
        }

        public final void setEntries$aiplugin_v2_agent_runtime(@NotNull Map<String, String> map2) {
            Intrinsics.checkNotNullParameter(map2, (String)"<set-?>");
            this.entries$delegate.setValue((Object)this, $$delegatedProperties[0], map2);
        }

        static {
            KProperty[] kPropertyArray = new KProperty[]{new MutablePropertyReference1Impl(State.class, "entries", "getEntries$aiplugin_v2_agent_runtime()Ljava/util/Map;", 0)};
            $$delegatedProperties = kPropertyArray;
        }
    }
}


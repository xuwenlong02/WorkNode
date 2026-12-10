/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  kotlin.Metadata
 *  kotlin.enums.EnumEntries
 *  kotlin.enums.EnumEntriesKt
 *  kotlin.jvm.internal.DefaultConstructorMarker
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 */
package com.android.tools.profilers.tasks;

import kotlin.Metadata;
import kotlin.enums.EnumEntries;
import kotlin.enums.EnumEntriesKt;
import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001e\n\u0002\u0018\u0002\n\u0002\u0010\u0010\n\u0000\n\u0002\u0010\u000e\n\u0000\n\u0002\u0010\u000b\n\u0000\n\u0002\u0010\b\n\u0002\b\u0013\b\u0086\u0081\u0002\u0018\u0000 \u00192\b\u0012\u0004\u0012\u00020\u00000\u0001:\u0001\u0019B!\b\u0002\u0012\u0006\u0010\u0002\u001a\u00020\u0003\u0012\u0006\u0010\u0004\u001a\u00020\u0005\u0012\u0006\u0010\u0006\u001a\u00020\u0007\u00a2\u0006\u0004\b\b\u0010\tR\u0011\u0010\u0002\u001a\u00020\u0003\u00a2\u0006\b\n\u0000\u001a\u0004\b\n\u0010\u000bR\u0011\u0010\u0004\u001a\u00020\u0005\u00a2\u0006\b\n\u0000\u001a\u0004\b\f\u0010\rR\u0011\u0010\u0006\u001a\u00020\u0007\u00a2\u0006\b\n\u0000\u001a\u0004\b\u000e\u0010\u000fj\u0002\b\u0010j\u0002\b\u0011j\u0002\b\u0012j\u0002\b\u0013j\u0002\b\u0014j\u0002\b\u0015j\u0002\b\u0016j\u0002\b\u0017j\u0002\b\u0018\u00a8\u0006\u001a"}, d2={"Lcom/android/tools/profilers/tasks/ProfilerTaskType;", "", "description", "", "prefersProfileable", "", "rank", "", "<init>", "(Ljava/lang/String;ILjava/lang/String;ZI)V", "getDescription", "()Ljava/lang/String;", "getPrefersProfileable", "()Z", "getRank", "()I", "SYSTEM_TRACE", "LIVE_VIEW", "JAVA_KOTLIN_METHOD_RECORDING", "CALLSTACK_SAMPLE", "HEAP_DUMP", "LEAKCANARY", "JAVA_KOTLIN_ALLOCATIONS", "NATIVE_ALLOCATIONS", "UNSPECIFIED", "Companion", "intellij.android.profilers"})
public final class ProfilerTaskType
extends Enum<ProfilerTaskType> {
    @NotNull
    public static final Companion Companion;
    @NotNull
    private final String description;
    private final boolean prefersProfileable;
    private final int rank;
    public static final /* enum */ ProfilerTaskType SYSTEM_TRACE;
    public static final /* enum */ ProfilerTaskType LIVE_VIEW;
    public static final /* enum */ ProfilerTaskType JAVA_KOTLIN_METHOD_RECORDING;
    public static final /* enum */ ProfilerTaskType CALLSTACK_SAMPLE;
    public static final /* enum */ ProfilerTaskType HEAP_DUMP;
    public static final /* enum */ ProfilerTaskType LEAKCANARY;
    public static final /* enum */ ProfilerTaskType JAVA_KOTLIN_ALLOCATIONS;
    public static final /* enum */ ProfilerTaskType NATIVE_ALLOCATIONS;
    public static final /* enum */ ProfilerTaskType UNSPECIFIED;
    private static final /* synthetic */ ProfilerTaskType[] $VALUES;
    private static final /* synthetic */ EnumEntries $ENTRIES;

    private ProfilerTaskType(String description, boolean prefersProfileable, int rank) {
        this.description = description;
        this.prefersProfileable = prefersProfileable;
        this.rank = rank;
    }

    @NotNull
    public final String getDescription() {
        return this.description;
    }

    public final boolean getPrefersProfileable() {
        return this.prefersProfileable;
    }

    public final int getRank() {
        return this.rank;
    }

    public static ProfilerTaskType[] values() {
        return (ProfilerTaskType[])$VALUES.clone();
    }

    public static ProfilerTaskType valueOf(String value) {
        return Enum.valueOf(ProfilerTaskType.class, value);
    }

    @NotNull
    public static EnumEntries<ProfilerTaskType> getEntries() {
        return $ENTRIES;
    }

    static {
        SYSTEM_TRACE = new ProfilerTaskType("System Trace", true, 0);
        LIVE_VIEW = new ProfilerTaskType("Live View", true, 1);
        JAVA_KOTLIN_METHOD_RECORDING = new ProfilerTaskType("Java/Kotlin Method Recording", true, 2);
        CALLSTACK_SAMPLE = new ProfilerTaskType("Callstack Sample", true, 3);
        HEAP_DUMP = new ProfilerTaskType("Heap Dump", false, 4);
        LEAKCANARY = new ProfilerTaskType("LeakCanary", false, 5);
        JAVA_KOTLIN_ALLOCATIONS = new ProfilerTaskType("Java/Kotlin Allocations", false, 6);
        NATIVE_ALLOCATIONS = new ProfilerTaskType("Native Allocations", true, 7);
        UNSPECIFIED = new ProfilerTaskType("Unspecified", false, Integer.MAX_VALUE);
        $VALUES = profilerTaskTypeArray = new ProfilerTaskType[]{ProfilerTaskType.SYSTEM_TRACE, ProfilerTaskType.LIVE_VIEW, ProfilerTaskType.JAVA_KOTLIN_METHOD_RECORDING, ProfilerTaskType.CALLSTACK_SAMPLE, ProfilerTaskType.HEAP_DUMP, ProfilerTaskType.LEAKCANARY, ProfilerTaskType.JAVA_KOTLIN_ALLOCATIONS, ProfilerTaskType.NATIVE_ALLOCATIONS, ProfilerTaskType.UNSPECIFIED};
        $ENTRIES = EnumEntriesKt.enumEntries((Enum[])$VALUES);
        Companion = new Companion(null);
    }

    @Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u0018\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\b\n\u0000\b\u0086\u0003\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u000e\u0010\u0004\u001a\u00020\u00052\u0006\u0010\u0006\u001a\u00020\u0007\u00a8\u0006\b"}, d2={"Lcom/android/tools/profilers/tasks/ProfilerTaskType$Companion;", "", "<init>", "()V", "getNthRankedTask", "Lcom/android/tools/profilers/tasks/ProfilerTaskType;", "rank", "", "intellij.android.profilers"})
    @SourceDebugExtension(value={"SMAP\nProfilerTaskType.kt\nKotlin\n*S Kotlin\n*F\n+ 1 ProfilerTaskType.kt\ncom/android/tools/profilers/tasks/ProfilerTaskType$Companion\n+ 2 fake.kt\nkotlin/jvm/internal/FakeKt\n*L\n1#1,33:1\n1#2:34\n*E\n"})
    public static final class Companion {
        private Companion() {
        }

        @NotNull
        public final ProfilerTaskType getNthRankedTask(int rank) {
            ProfilerTaskType profilerTaskType;
            Object v0;
            block2: {
                Iterable iterable = (Iterable)ProfilerTaskType.getEntries();
                for (Object t : iterable) {
                    ProfilerTaskType it = (ProfilerTaskType)((Object)t);
                    boolean bl = false;
                    if (!(it.getRank() == rank)) continue;
                    v0 = t;
                    break block2;
                }
                v0 = null;
            }
            if ((profilerTaskType = (ProfilerTaskType)v0) == null) {
                profilerTaskType = UNSPECIFIED;
            }
            return profilerTaskType;
        }

        public /* synthetic */ Companion(DefaultConstructorMarker $constructor_marker) {
            this();
        }
    }
}


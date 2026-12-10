/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.hdclib.ohos.devices;

import com.huawei.deveco.hdclib.ohos.devices.DebugClient;
import com.intellij.openapi.diagnostic.Logger;
import java.util.List;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;
import org.jetbrains.annotations.NotNull;

public interface DeviceAppListener {
    public void notifyAppInit(List<DebugClient> var1);

    public void notifyAppAdd(List<DebugClient> var1, List<DebugClient> var2);

    public void notifyAppRemove(List<DebugClient> var1, List<DebugClient> var2);

    default public void shutdownNow() {
    }

    default public void notifyAppChangeDebug(List<DebugClient> allClients, List<DebugClient> changedApps) {
    }

    public static abstract class AbstractAppListener
    implements DeviceAppListener {
        private static final Logger LOG = Logger.getInstance(AbstractAppListener.class);
        private static final int NOTIFY_DELAY_MS = 200;
        private final ScheduledExecutorService executor = Executors.newSingleThreadScheduledExecutor();
        private volatile ScheduledFuture<?> scheduledFuture;
        private long lastNotifiedTime;

        @Override
        public final void notifyAppInit(@NotNull List<DebugClient> allClients) {
            if (allClients == null) {
                AbstractAppListener.$$$reportNull$$$0(0);
            }
            this.executor.execute(() -> this.appInit(allClients));
        }

        @Override
        public final void notifyAppAdd(@NotNull List<DebugClient> allClients, @NotNull List<DebugClient> newClients) {
            if (allClients == null) {
                AbstractAppListener.$$$reportNull$$$0(1);
            }
            if (newClients == null) {
                AbstractAppListener.$$$reportNull$$$0(2);
            }
            this.executor.execute(() -> {
                this.appAdd(newClients);
                this.notifyAppListChanged(allClients);
            });
        }

        @Override
        public final void notifyAppRemove(@NotNull List<DebugClient> allClients, @NotNull List<DebugClient> deadClients) {
            if (allClients == null) {
                AbstractAppListener.$$$reportNull$$$0(3);
            }
            if (deadClients == null) {
                AbstractAppListener.$$$reportNull$$$0(4);
            }
            this.executor.execute(() -> {
                this.appRemove(deadClients);
                this.notifyAppListChanged(allClients);
            });
        }

        @Override
        public final void shutdownNow() {
            if (this.scheduledFuture != null) {
                this.scheduledFuture.cancel(false);
            }
            this.executor.shutdownNow();
        }

        @Override
        public final void notifyAppChangeDebug(@NotNull List<DebugClient> allClients, @NotNull List<DebugClient> changedApps) {
            if (allClients == null) {
                AbstractAppListener.$$$reportNull$$$0(5);
            }
            if (changedApps == null) {
                AbstractAppListener.$$$reportNull$$$0(6);
            }
            this.executor.execute(() -> {
                this.appChangeDebug(changedApps);
                this.notifyAppListChanged(allClients);
            });
        }

        private void notifyAppListChanged(List<DebugClient> clients) {
            long now;
            if (this.scheduledFuture != null && !this.scheduledFuture.isDone()) {
                this.scheduledFuture.cancel(false);
            }
            if ((now = System.currentTimeMillis()) - this.lastNotifiedTime >= 200L) {
                this.appListChange(clients);
                this.lastNotifiedTime = now;
            } else {
                long delay = 200L - (now - this.lastNotifiedTime);
                this.scheduledFuture = this.executor.schedule(() -> {
                    this.appListChange(clients);
                    this.lastNotifiedTime = now;
                }, delay, TimeUnit.MILLISECONDS);
            }
        }

        public abstract void appInit(List<DebugClient> var1);

        public abstract void appAdd(List<DebugClient> var1);

        public abstract void appRemove(List<DebugClient> var1);

        public abstract void appListChange(List<DebugClient> var1);

        public void appChangeDebug(List<DebugClient> changedApps) {
            LOG.info("notifyAppChangeDebug");
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            Object[] objectArray;
            Object[] objectArray2;
            Object[] objectArray3 = new Object[3];
            switch (n) {
                default: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "allClients";
                    break;
                }
                case 2: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "newClients";
                    break;
                }
                case 4: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "deadClients";
                    break;
                }
                case 6: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "changedApps";
                    break;
                }
            }
            objectArray2[1] = "com/huawei/deveco/hdclib/ohos/devices/DeviceAppListener$AbstractAppListener";
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[2] = "notifyAppInit";
                    break;
                }
                case 1: 
                case 2: {
                    objectArray = objectArray2;
                    objectArray2[2] = "notifyAppAdd";
                    break;
                }
                case 3: 
                case 4: {
                    objectArray = objectArray2;
                    objectArray2[2] = "notifyAppRemove";
                    break;
                }
                case 5: 
                case 6: {
                    objectArray = objectArray2;
                    objectArray2[2] = "notifyAppChangeDebug";
                    break;
                }
            }
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }
}


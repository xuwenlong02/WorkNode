/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.common.enums.UnitKey
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 */
package com.huawei.deveco.insight.ohos.ability.grpc.plugin;

import com.huawei.deveco.insight.ohos.ability.grpc.plugin.CpuPluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.plugin.EnergyPluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.plugin.FpsPluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.plugin.FtracePluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.plugin.GpuPluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.plugin.MemoryPluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.plugin.NativeHookPluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.plugin.NetworkPluginConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.plugin.NetworkProfilerConfigurator;
import com.huawei.deveco.insight.ohos.ability.grpc.plugin.PluginConfigurator;
import com.huawei.deveco.insight.ohos.common.enums.UnitKey;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;

public class PluginConfiguratorManager {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(PluginConfiguratorManager.class);
    private static volatile PluginConfiguratorManager instance;
    private final HashMap<UnitKey, PluginConfigurator> configuratorHashMap = new HashMap<UnitKey, PluginConfigurator>(){
        {
            this.put(UnitKey.CPU, new CpuPluginConfigurator());
            this.put(UnitKey.ENERGY, new EnergyPluginConfigurator());
            this.put(UnitKey.FPS, new FpsPluginConfigurator());
            this.put(UnitKey.CPU_TRACE, new FtracePluginConfigurator());
            this.put(UnitKey.GPU, new GpuPluginConfigurator());
            this.put(UnitKey.MEMORY, new MemoryPluginConfigurator());
            this.put(UnitKey.NATIVE_HOOK, new NativeHookPluginConfigurator());
            this.put(UnitKey.NETWORK_PROFILER, new NetworkProfilerConfigurator());
            this.put(UnitKey.NETWORK_PLUGIN, new NetworkPluginConfigurator());
        }
    };

    private PluginConfiguratorManager() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static PluginConfiguratorManager getInstance() {
        if (instance != null) return instance;
        Class<PluginConfiguratorManager> clazz = PluginConfiguratorManager.class;
        synchronized (PluginConfiguratorManager.class) {
            if (instance != null) return instance;
            instance = new PluginConfiguratorManager();
            // ** MonitorExit[var0] (shouldn't be in output)
            return instance;
        }
    }

    public List<PluginConfigurator> getPluginConfigurator(Integer dataMask) {
        ArrayList<PluginConfigurator> result = new ArrayList<PluginConfigurator>();
        if (dataMask == null) {
            return result;
        }
        this.configuratorHashMap.forEach((unitKey, pluginConfigurator) -> {
            if ((unitKey.getMask() & dataMask) != 0) {
                result.add((PluginConfigurator)pluginConfigurator);
                LOGGER.info("Get plugin Configurator. name: {}", new Object[]{unitKey.getType()});
            }
        });
        return result;
    }
}


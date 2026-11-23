/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 *  oshi.SystemInfo
 *  oshi.hardware.CentralProcessor
 */
package com.huawei.deveco.rag.utils;

import com.huawei.deveco.rag.common.enums.ONNXPerformanceMode;
import com.huawei.deveco.rag.model.repository.ONNXConfigurator;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import oshi.SystemInfo;
import oshi.hardware.CentralProcessor;

public class ONNXConfiguratorFactory {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ONNXConfiguratorFactory.class);
    private static final CentralProcessor PROCESSOR = new SystemInfo().getHardware().getProcessor();
    private static final int LOGICAL_CORES = PROCESSOR.getLogicalProcessorCount();
    private static final int PHYSICAL_CORES = PROCESSOR.getPhysicalProcessorCount();

    public static ONNXConfigurator createConfigurator(ONNXPerformanceMode mode) {
        switch (mode) {
            case PERFORMANCE: {
                ONNXConfigurator configurator = new ONNXConfigurator(Math.max(1, LOGICAL_CORES), Math.max(2, PHYSICAL_CORES), false);
                log.info("Use performance mode, {}.", (Object)configurator);
                return configurator;
            }
            case BALANCED: {
                ONNXConfigurator configurator = new ONNXConfigurator(Math.max(1, LOGICAL_CORES / 4), Math.max(1, PHYSICAL_CORES / 4), true);
                log.info("Use balance mode, {}.", (Object)configurator);
                return configurator;
            }
        }
        ONNXConfigurator configurator = new ONNXConfigurator(1, 1, true);
        log.info("Use energy efficient mode, {}.", (Object)configurator);
        return configurator;
    }

    @Generated
    public ONNXConfiguratorFactory() {
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof ONNXConfiguratorFactory)) {
            return false;
        }
        ONNXConfiguratorFactory other = (ONNXConfiguratorFactory)o;
        return other.canEqual(this);
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof ONNXConfiguratorFactory;
    }

    @Generated
    public int hashCode() {
        boolean result = true;
        return 1;
    }

    @Generated
    public String toString() {
        return "ONNXConfiguratorFactory()";
    }
}


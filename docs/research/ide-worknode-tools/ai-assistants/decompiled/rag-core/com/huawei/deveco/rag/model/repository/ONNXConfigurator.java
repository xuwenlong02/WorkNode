/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.rag.model.repository;

import java.util.Locale;

public record ONNXConfigurator(int intraOpNumThreads, int interOpNumThreads, boolean enableMemoryOptimization) {
    @Override
    public String toString() {
        return String.format(Locale.ROOT, "ONNX Configuration [Threads: intra=%d/inter=%d, Memory Optimization: %s]", this.intraOpNumThreads, this.interOpNumThreads, this.enableMemoryOptimization ? "Enabled" : "Disabled");
    }
}


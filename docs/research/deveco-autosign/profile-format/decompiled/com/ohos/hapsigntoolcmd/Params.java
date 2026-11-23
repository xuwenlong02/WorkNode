/*
 * Decompiled with CFR 0.152.
 */
package com.ohos.hapsigntoolcmd;

import com.ohos.hapsigntool.entity.Options;
import java.util.Map;

public class Params {
    private String method;
    private final Options options = new Options();

    public String getMethod() {
        return this.method;
    }

    public void setMethod(String method) {
        this.method = method;
    }

    public Options getOptions() {
        return this.options;
    }

    public String toString() {
        StringBuilder stringBuilder = new StringBuilder();
        stringBuilder.append("Params{ method: ");
        stringBuilder.append(this.method);
        stringBuilder.append(", params: ");
        for (Map.Entry item : this.options.entrySet()) {
            stringBuilder.append('-');
            stringBuilder.append((String)item.getKey());
            stringBuilder.append("='");
            stringBuilder.append(item.getValue());
            stringBuilder.append("';");
        }
        stringBuilder.append('}');
        return stringBuilder.toString();
    }
}


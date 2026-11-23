/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.common.grs.net;

import com.huawei.deveco.common.grs.net.HttpResult;
import java.util.Map;

public interface NetClient {
    public HttpResult get(String var1, Map<String, String> var2);

    public HttpResult post(String var1, Map<String, String> var2);
}


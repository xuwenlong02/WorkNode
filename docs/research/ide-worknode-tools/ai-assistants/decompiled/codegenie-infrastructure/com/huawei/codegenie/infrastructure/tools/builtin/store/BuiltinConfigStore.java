/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  org.apache.ibatis.session.SqlSession
 */
package com.huawei.codegenie.infrastructure.tools.builtin.store;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.huawei.codegenie.infrastructure.database.DatabaseManager;
import com.huawei.codegenie.infrastructure.database.ToolGlobalConfigMapper;
import java.util.LinkedList;
import org.apache.ibatis.session.SqlSession;

public class BuiltinConfigStore {
    private static volatile BuiltinConfigStore builtinConfigStore = null;
    private static final LinkedList<String> defaultWhiteSet = new LinkedList<String>(){};

    private BuiltinConfigStore() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static BuiltinConfigStore getInstance() {
        if (builtinConfigStore != null) return builtinConfigStore;
        Class<BuiltinConfigStore> clazz = BuiltinConfigStore.class;
        synchronized (BuiltinConfigStore.class) {
            if (builtinConfigStore != null) return builtinConfigStore;
            builtinConfigStore = new BuiltinConfigStore();
            // ** MonitorExit[var0] (shouldn't be in output)
            return builtinConfigStore;
        }
    }

    public void createToolGlobalConfigTable() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ToolGlobalConfigMapper mapper = (ToolGlobalConfigMapper)session.getMapper(ToolGlobalConfigMapper.class);
            mapper.createToolGlobalConfigMapper();
            if (mapper.checkWhiteListFieldExists() == 0) {
                mapper.addWhiteListFieldColumn(JSON.toJSONString(defaultWhiteSet));
            }
            mapper.addToolGlobalConfig(JSON.toJSONString(defaultWhiteSet));
            session.commit();
        }
    }

    public boolean updateAutoRunConfig(int autoRunConfig) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ToolGlobalConfigMapper mapper = (ToolGlobalConfigMapper)session.getMapper(ToolGlobalConfigMapper.class);
            int result = mapper.updateAutoRunConfig(autoRunConfig);
            session.commit();
            boolean bl = result > 0;
            return bl;
        }
    }

    public boolean updateWhiteList(LinkedList<String> whiteList) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ToolGlobalConfigMapper mapper = (ToolGlobalConfigMapper)session.getMapper(ToolGlobalConfigMapper.class);
            int result = mapper.updateWhiteList(JSON.toJSONString(whiteList));
            session.commit();
            boolean bl = result > 0;
            return bl;
        }
    }

    public LinkedList<String> getWhiteList() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ToolGlobalConfigMapper mapper = (ToolGlobalConfigMapper)session.getMapper(ToolGlobalConfigMapper.class);
            session.commit();
            LinkedList<String> linkedList = new LinkedList<String>(JSONArray.parseArray((String)mapper.getWhiteList(), String.class));
            return linkedList;
        }
    }

    public int getAutoRunConfig() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ToolGlobalConfigMapper mapper = (ToolGlobalConfigMapper)session.getMapper(ToolGlobalConfigMapper.class);
            int autoRunConfig = mapper.getAutoRunConfig();
            session.commit();
            int n = autoRunConfig;
            return n;
        }
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 *  org.apache.ibatis.exceptions.PersistenceException
 *  org.apache.ibatis.session.SqlSession
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.llm.store;

import com.huawei.codegenie.infrastructure.database.DatabaseManager;
import com.huawei.codegenie.infrastructure.database.ModelConfigMapper;
import com.huawei.codegenie.infrastructure.llm.model.po.CloudModelConfigPo;
import com.huawei.codegenie.infrastructure.llm.model.po.CloudProviderConfigPo;
import com.huawei.codegenie.infrastructure.llm.model.po.EncryptedModelConfigPo;
import com.huawei.codegenie.infrastructure.llm.model.po.ModelVersionPo;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import lombok.Generated;
import org.apache.ibatis.exceptions.PersistenceException;
import org.apache.ibatis.session.SqlSession;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class ModelConfigStore {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ModelConfigStore.class);
    private static volatile ModelConfigStore modelConfigStore = null;

    private ModelConfigStore() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static ModelConfigStore getInstance() {
        if (modelConfigStore != null) return modelConfigStore;
        Class<ModelConfigStore> clazz = ModelConfigStore.class;
        synchronized (ModelConfigStore.class) {
            if (modelConfigStore != null) return modelConfigStore;
            modelConfigStore = new ModelConfigStore();
            // ** MonitorExit[var0] (shouldn't be in output)
            return modelConfigStore;
        }
    }

    public void createModelConfigTable() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.createModelConfigTable();
            session.commit();
        }
    }

    public boolean deleteModelConfig(int primaryId) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            int effectedLine = mapper.deleteModelConfig(primaryId);
            session.commit();
            boolean bl = effectedLine > 0;
            return bl;
        }
    }

    public boolean addEncryptedModelConfig(EncryptedModelConfigPo encryptionModelConfigPo) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            int effectedLine = mapper.addModelConfig(encryptionModelConfigPo);
            session.commit();
            boolean bl = effectedLine > 0;
            return bl;
        }
    }

    /*
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     */
    public boolean doesColumnExist(String tableName, String columnName) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            Map<String, Object> column;
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            List<Map<String, Object>> columns = mapper.getTableColumns(tableName);
            session.commit();
            Iterator<Map<String, Object>> iterator = columns.iterator();
            do {
                if (!iterator.hasNext()) return false;
            } while (!columnName.equalsIgnoreCase((column = iterator.next()).get("name").toString()));
            boolean bl = true;
            return bl;
        }
        catch (PersistenceException e) {
            log.warn("Check column existence failed", (Throwable)e);
        }
        return false;
    }

    public void addTokenUpperLimitField() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.addTokenUpperLimitFieldColumnWithDefaultValue();
            session.commit();
        }
        catch (PersistenceException e) {
            log.warn("add token upper limit failed");
        }
    }

    public void updateTokenUpperLimit(String agentName, double upperLimit) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.updateTokenUpperLimitByCustomName(agentName, upperLimit);
            session.commit();
        }
        catch (PersistenceException e) {
            log.warn("update token upper limit failed");
        }
    }

    public int getTokenUpperLimit(String agentName) {
        int n;
        block8: {
            SqlSession session = DatabaseManager.getInstance().getSqlSession();
            try {
                ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
                int tokenUpperLimit = mapper.getTokenUpperLimitByCustomName(agentName);
                session.commit();
                n = tokenUpperLimit;
                if (session == null) break block8;
            }
            catch (Throwable throwable) {
                try {
                    if (session != null) {
                        try {
                            session.close();
                        }
                        catch (Throwable throwable2) {
                            throwable.addSuppressed(throwable2);
                        }
                    }
                    throw throwable;
                }
                catch (PersistenceException e) {
                    log.warn("get token upper limit failed");
                    return -1;
                }
            }
            session.close();
        }
        return n;
    }

    public void insertModelAgentIndex(Integer modelId, Integer agentId) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.insertModelAgentIndex(modelId, agentId);
            session.commit();
        }
    }

    public void updateEncryptedModelConfig(EncryptedModelConfigPo encryptionModelConfigPo) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.updateModelConfig(encryptionModelConfigPo);
            session.commit();
        }
    }

    public List<EncryptedModelConfigPo> getAllModelInfo() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            List<EncryptedModelConfigPo> list = mapper.getAllModelInfo();
            return list;
        }
    }

    public boolean checkCustomNameExist(String customName) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            boolean bl = mapper.findCustomNameCount(customName) > 0;
            return bl;
        }
    }

    public boolean checkOtherModelCustomNameExist(int primaryId, String newCustomName) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            boolean bl = mapper.checkOtherModelCustomNameExist(primaryId, newCustomName) > 0;
            return bl;
        }
    }

    public Integer getModelIdByName(String modelName) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            Integer n = mapper.selectModelIdByName(modelName);
            return n;
        }
    }

    public List<Integer> getAgentIdsByModelId(Integer modelId) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            List<Integer> list = mapper.selectAgentIdsByModelId(modelId);
            return list;
        }
    }

    public void deleteModelAgentIndex(Integer agentId) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.deleteModelAgentIndex(agentId);
            session.commit();
        }
    }

    public void createModelAgentTable() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.createModelAgentTable();
            session.commit();
        }
    }

    public void createModelVersionTable() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.createModelVersionTable();
            session.commit();
        }
    }

    public void insertOrUpdateModelVersion(ModelVersionPo modelVersionPo) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.insertOrUpdateModelVersion(modelVersionPo);
            session.commit();
        }
    }

    public ModelVersionPo getModelVersion() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            ModelVersionPo modelVersionPo = mapper.getModelVersion();
            return modelVersionPo;
        }
    }

    public void createTaskDefaultModelTable() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.createTaskDefaultModelTable();
            session.commit();
        }
    }

    public void insertOrUpdateTaskDefaultModel(String taskName, String modelName) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.insertTaskDefaultModel(taskName, modelName);
            session.commit();
        }
    }

    public String getDefaultModelByTaskName(String taskName) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            String string = mapper.selectTaskDefaultModel(taskName);
            return string;
        }
    }

    public void createCloudProviderConfigTable() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.createCloudProviderConfigTable();
            session.commit();
        }
    }

    public void createCloudModelConfigTable() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.createCloudModelConfigTable();
            session.commit();
        }
    }

    public List<CloudProviderConfigPo> getAllCloudProviderConfigs() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            List<CloudProviderConfigPo> list = mapper.getAllCloudProviderConfigs();
            return list;
        }
    }

    public CloudProviderConfigPo getCloudProviderConfigByProvider(String provider) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            CloudProviderConfigPo cloudProviderConfigPo = mapper.getCloudProviderConfigByProvider(provider);
            return cloudProviderConfigPo;
        }
    }

    public List<CloudModelConfigPo> getCloudModelConfigsByProviderId(Integer providerId) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            List<CloudModelConfigPo> list = mapper.getCloudModelConfigsByProviderId(providerId);
            return list;
        }
    }

    public CloudModelConfigPo getCloudModelConfigByProviderId(String provider, String model) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            CloudProviderConfigPo providerConfigPo = mapper.getCloudProviderConfigByProvider(provider);
            if (null == providerConfigPo) {
                CloudModelConfigPo cloudModelConfigPo = null;
                return cloudModelConfigPo;
            }
            Integer providerId = providerConfigPo.getId();
            CloudModelConfigPo cloudModelConfigPo = mapper.getCloudModelConfig(providerId, model);
            return cloudModelConfigPo;
        }
    }

    public int insertCloudProviderConfig(CloudProviderConfigPo providerConfig) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            int effectedLine = mapper.insertOrUpdateCloudProviderConfig(providerConfig);
            session.commit();
            int n = effectedLine;
            return n;
        }
    }

    public int insertCloudModelConfig(CloudModelConfigPo modelConfig) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.insertOrUpdateCloudModelConfig(modelConfig);
            session.commit();
            int n = modelConfig.getId();
            return n;
        }
    }

    public void clearAllCloudConfigs() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            mapper.clearAllCloudModelConfigs();
            mapper.clearAllCloudProviderConfigs();
            session.commit();
        }
    }

    public Boolean checkRecommendModelExist(String provider, String model) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            ModelConfigMapper mapper = (ModelConfigMapper)session.getMapper(ModelConfigMapper.class);
            Boolean bl = mapper.checkModelExist(provider, model) != 0;
            return bl;
        }
    }
}


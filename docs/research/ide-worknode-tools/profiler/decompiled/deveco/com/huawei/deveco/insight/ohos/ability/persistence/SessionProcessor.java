/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.insight.ohos.common.ProfilerException
 *  com.huawei.deveco.insight.ohos.model.dto.DataStructure
 *  com.huawei.deveco.insight.ohos.model.dto.DataStructure$ArkUISnapshotFileData
 *  com.huawei.deveco.insight.ohos.model.dto.DataStructure$DatabaseData
 *  com.huawei.deveco.insight.ohos.model.dto.DataStructure$FileData
 *  com.huawei.deveco.insight.ohos.model.dto.Session
 *  com.huawei.deveco.insight.ohos.model.dto.Unit
 *  com.huawei.deveco.insight.ohos.utils.DocumentUtils
 *  com.huawei.deveco.insight.ohos.utils.JsonUtil
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 *  com.huawei.deveco.insight.ohos.utils.ValidateUtil
 */
package com.huawei.deveco.insight.ohos.ability.persistence;

import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.model.dto.DataStructure;
import com.huawei.deveco.insight.ohos.model.dto.Session;
import com.huawei.deveco.insight.ohos.model.dto.Unit;
import com.huawei.deveco.insight.ohos.utils.DocumentUtils;
import com.huawei.deveco.insight.ohos.utils.JsonUtil;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.ValidateUtil;
import java.util.List;
import java.util.Optional;

public class SessionProcessor {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(SessionProcessor.class);
    private static volatile SessionProcessor sessionProcessor = null;

    private SessionProcessor() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static SessionProcessor getInstance() {
        if (sessionProcessor != null) return sessionProcessor;
        Class<SessionProcessor> clazz = SessionProcessor.class;
        synchronized (SessionProcessor.class) {
            if (sessionProcessor != null) return sessionProcessor;
            sessionProcessor = new SessionProcessor();
            // ** MonitorExit[var0] (shouldn't be in output)
            return sessionProcessor;
        }
    }

    public Optional<Session> getOriginalSession(String content) {
        try {
            Session session = (Session)JsonUtil.parseObject((String)content, Session.class);
            ValidateUtil.validate((Object)session);
            return Optional.of(session);
        }
        catch (ProfilerException e) {
            LOGGER.warn("Failed to deserialize or validate original session");
            return Optional.empty();
        }
    }

    public Optional<Session> processSession(Session originalSession) {
        List units = originalSession.getUnits();
        for (Unit unit : units) {
            List dataList = unit.getData();
            for (DataStructure dataStructure : dataList) {
                this.processDataStructure(dataStructure);
            }
        }
        return Optional.of(originalSession);
    }

    private void processDataStructure(DataStructure dataStructure) {
        if ("file".equals(dataStructure.getType())) {
            DataStructure.FileData fileData = dataStructure.getFile();
            String fileDataPath = fileData.getPath();
            fileData.setPath(DocumentUtils.getFileName((String)fileDataPath));
        } else if ("database".equals(dataStructure.getType())) {
            DataStructure.DatabaseData databaseData = dataStructure.getDatabase();
            String databaseDataPath = databaseData.getPath();
            databaseData.setPath(DocumentUtils.getFileName((String)databaseDataPath));
        } else if ("arkuiSnapshot".equals(dataStructure.getType())) {
            DataStructure.ArkUISnapshotFileData snapshot = dataStructure.getArkuiSnapshot();
            snapshot.setTreePath(DocumentUtils.getFileName((String)snapshot.getTreePath()));
            snapshot.setImagePath(DocumentUtils.getFileName((String)snapshot.getImagePath()));
        } else {
            LOGGER.warn("Invoke processDataStructure in Raw type file");
        }
    }
}


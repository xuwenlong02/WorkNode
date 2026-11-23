/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.bitfun.qaagent.QAChatAgent
 *  com.huawei.bitfun.qaagent.search.SemanticSearchManager
 *  com.huawei.bitfun.qaagent.search.canceltoken.CancelToken
 *  com.huawei.bitfun.qaagent.search.indexprogress.IndexProgressReporter
 *  com.huawei.codegenie.common.login.LoginService
 *  com.huawei.codegenie.common.util.PluginInfoUtils
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.Service$Level
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.semantic;

import com.huawei.bitfun.qaagent.QAChatAgent;
import com.huawei.bitfun.qaagent.search.SemanticSearchManager;
import com.huawei.bitfun.qaagent.search.canceltoken.CancelToken;
import com.huawei.bitfun.qaagent.search.indexprogress.IndexProgressReporter;
import com.huawei.codegenie.chat.semantic.IndexCancelTokenImpl;
import com.huawei.codegenie.chat.semantic.IndexProgressReporterImpl;
import com.huawei.codegenie.chat.service.IntelligentServiceImpl;
import com.huawei.codegenie.common.login.LoginService;
import com.huawei.codegenie.common.util.PluginInfoUtils;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.project.Project;
import java.nio.file.InvalidPathException;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import lombok.Generated;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Service(value={Service.Level.PROJECT})
public class SemanticIndexService
implements Disposable {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(SemanticIndexService.class);
    private final Project myProject;
    private SemanticSearchManager semanticSearchManager;
    private IndexProgressReporterImpl indexProgressReporter;
    private IndexCancelTokenImpl indexCancelToken;
    private volatile boolean isIndexing;

    public SemanticIndexService(@NotNull Project project) {
        if (project == null) {
            SemanticIndexService.$$$reportNull$$$0(0);
        }
        this.semanticSearchManager = null;
        this.indexProgressReporter = null;
        this.indexCancelToken = null;
        this.isIndexing = false;
        this.myProject = project;
    }

    public static SemanticIndexService getInstance(@NotNull Project project) {
        if (project == null) {
            SemanticIndexService.$$$reportNull$$$0(1);
        }
        return (SemanticIndexService)project.getService(SemanticIndexService.class);
    }

    public static void startWhileLogin(@NotNull Project project) {
        if (project == null) {
            SemanticIndexService.$$$reportNull$$$0(2);
        }
        SemanticIndexService instance = SemanticIndexService.getInstance(project);
        instance.startSemanticIndexWhileLogin();
    }

    public static void triggerWhileSemanticEnable(@NotNull Project project) {
        if (project == null) {
            SemanticIndexService.$$$reportNull$$$0(3);
        }
        SemanticIndexService instance = SemanticIndexService.getInstance(project);
        instance.triggerSemanticEnable();
    }

    public static void startWhileStartup(@NotNull Project project) {
        if (project == null) {
            SemanticIndexService.$$$reportNull$$$0(4);
        }
        SemanticIndexService instance = SemanticIndexService.getInstance(project);
        boolean isEnable = IntelligentServiceImpl.isEnableSemanticIndex();
        boolean isLogin = LoginService.getInstance().isLogin();
        if (isEnable && isLogin && instance != null) {
            log.info("[Semantic Index] start from semantic index startup activity");
            instance.startIndex();
        }
    }

    public SemanticSearchManager getSemanticSearchManagerInstance(@NotNull Project project) {
        if (project == null) {
            SemanticIndexService.$$$reportNull$$$0(5);
        }
        if (this.semanticSearchManager == null) {
            try {
                String pluginName = PluginInfoUtils.getPluginName().replace(" ", "");
                Path path = Paths.get(PathManager.getLogPath(), "codegenie", pluginName + ".log");
                QAChatAgent.initLogger((String)path.toString(), (String)"info");
            }
            catch (SecurityException | InvalidPathException e) {
                log.warn("[Codebase] Invalid log path or permission denied, error={}", (Object)e.getMessage());
            }
            catch (Exception e) {
                log.warn("[Codebase] Unexpected error, error={}", (Object)e.getMessage());
            }
            try {
                log.info("[Semantic Index] init semantic manager");
                String projectPath = project.getBasePath();
                this.semanticSearchManager = new SemanticSearchManager(projectPath);
            }
            catch (IllegalStateException e) {
                log.warn("[Semantic Index] init semantic manager error={}", (Object)e.getMessage());
            }
        }
        return this.semanticSearchManager;
    }

    public static long getSemanticManagerHandle(@NotNull Project project) {
        SemanticIndexService instance;
        SemanticSearchManager semanticSearchManager;
        if (project == null) {
            SemanticIndexService.$$$reportNull$$$0(6);
        }
        if ((semanticSearchManager = (instance = SemanticIndexService.getInstance(project)).getSemanticSearchManagerInstance(project)) == null) {
            log.error("[Semantic Index] get semantic manager handle failed");
            throw new IllegalStateException("Failed to get SemanticSearchManager handle");
        }
        long handle = semanticSearchManager.handle();
        log.info("[Semantic Index] semantic manager handle: {}", (Object)handle);
        return handle;
    }

    public static void clearSemanticIndexCache(@NotNull Project project) {
        if (project == null) {
            SemanticIndexService.$$$reportNull$$$0(7);
        }
        log.info("[Semantic Index] clear semantic index cache");
        SemanticIndexService instance = SemanticIndexService.getInstance(project);
        SemanticSearchManager semanticSearchManager = instance.getSemanticSearchManagerInstance(project);
        if (semanticSearchManager == null) {
            log.error("[Semantic Index] clear semantic index cache failed");
            return;
        }
        semanticSearchManager.delete();
    }

    public static String getLastIndexTime(@NotNull Project project) {
        SemanticIndexService instance;
        SemanticSearchManager semanticSearchManager;
        if (project == null) {
            SemanticIndexService.$$$reportNull$$$0(8);
        }
        if ((semanticSearchManager = (instance = SemanticIndexService.getInstance(project)).getSemanticSearchManagerInstance(project)) == null) {
            log.error("[Semantic Index] get last index time failed");
            return "";
        }
        long timestamp = semanticSearchManager.indexFinishedTime();
        if (timestamp == 0L) {
            return "";
        }
        log.info("[Semantic Index] last index time: {}", (Object)timestamp);
        DateTimeFormatter formatter = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");
        LocalDateTime dateTime = LocalDateTime.ofInstant(Instant.ofEpochSecond(timestamp), ZoneId.systemDefault());
        return dateTime.format(formatter);
    }

    public static void cancelWhileLogout(@NotNull Project project) {
        if (project == null) {
            SemanticIndexService.$$$reportNull$$$0(9);
        }
        SemanticIndexService instance = SemanticIndexService.getInstance(project);
        log.info("[Semantic Index] canceled while logout");
        instance.cancelSemanticEnable();
    }

    private void getIndexListenerAndCancelToken() {
        if (this.indexProgressReporter == null) {
            log.info("[Semantic Index] init reporter and cancel token");
            this.indexProgressReporter = new IndexProgressReporterImpl(this.myProject);
            this.indexCancelToken = new IndexCancelTokenImpl();
        }
    }

    public void startSemanticIndexWhileLogin() {
        boolean isEnable = IntelligentServiceImpl.isEnableSemanticIndex();
        boolean isLogin = LoginService.getInstance().isLogin();
        if (!isLogin) {
            return;
        }
        if (isEnable) {
            log.info("[Semantic Index] start while login");
            this.startIndex();
        }
    }

    public void triggerSemanticEnable() {
        boolean isEnable = IntelligentServiceImpl.isEnableSemanticIndex();
        boolean isLogin = LoginService.getInstance().isLogin();
        if (!isLogin) {
            return;
        }
        if (isEnable) {
            log.info("[Semantic Index] start while setting enable");
            this.startIndex();
        } else {
            log.info("[Semantic Index] canceled while setting enable canceled");
            this.cancelSemanticEnable();
        }
    }

    public void cancelSemanticEnable() {
        if (this.indexCancelToken != null) {
            this.indexProgressReporter.onEnableCancel();
            this.indexCancelToken.cancelTrigger();
        }
        this.clearIndexProgressReporter();
    }

    public void onComplete() {
        log.info("[Semantic Index] onComplete");
        this.clearIndexProgressReporter();
    }

    public void onError() {
        this.clearIndexProgressReporter();
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void startIndex() {
        if (this.isIndexing) {
            return;
        }
        Class<SemanticIndexService> clazz = SemanticIndexService.class;
        synchronized (SemanticIndexService.class) {
            if (!this.isIndexing) {
                this.isIndexing = true;
                this.doIndex();
            }
            // ** MonitorExit[var1_1] (shouldn't be in output)
            return;
        }
    }

    private void doIndex() {
        log.info("[Semantic Index] get semantic manager and do index");
        this.getIndexListenerAndCancelToken();
        SemanticSearchManager semanticSearchManagerInstance = this.getSemanticSearchManagerInstance(this.myProject);
        if (semanticSearchManagerInstance == null) {
            log.error("[Semantic Index] no semanticSearchManager to do index");
            return;
        }
        semanticSearchManagerInstance.index((IndexProgressReporter)this.indexProgressReporter, (CancelToken)this.indexCancelToken);
    }

    public void clearIndexProgressReporter() {
        this.indexCancelToken = null;
        this.indexProgressReporter = null;
        this.isIndexing = false;
    }

    public void dispose() {
        log.info("[Semantic Index] project dispose");
        this.cancelSemanticEnable();
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        objectArray2[0] = "project";
        objectArray2[1] = "com/huawei/codegenie/chat/semantic/SemanticIndexService";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "<init>";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "getInstance";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[2] = "startWhileLogin";
                break;
            }
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "triggerWhileSemanticEnable";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[2] = "startWhileStartup";
                break;
            }
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "getSemanticSearchManagerInstance";
                break;
            }
            case 6: {
                objectArray = objectArray2;
                objectArray2[2] = "getSemanticManagerHandle";
                break;
            }
            case 7: {
                objectArray = objectArray2;
                objectArray2[2] = "clearSemanticIndexCache";
                break;
            }
            case 8: {
                objectArray = objectArray2;
                objectArray2[2] = "getLastIndexTime";
                break;
            }
            case 9: {
                objectArray = objectArray2;
                objectArray2[2] = "cancelWhileLogout";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


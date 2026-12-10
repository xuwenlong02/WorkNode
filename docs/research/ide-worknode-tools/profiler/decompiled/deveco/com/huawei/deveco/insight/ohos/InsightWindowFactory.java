/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  ch.qos.logback.classic.Level
 *  ch.qos.logback.classic.Logger
 *  ch.qos.logback.classic.LoggerContext
 *  com.huawei.deveco.common.cef.CefMessageRouterHandlerProxy
 *  com.huawei.deveco.common.country.setting.CountryCodeListener
 *  com.huawei.deveco.insight.ohos.LangProps
 *  com.huawei.deveco.insight.ohos.ability.connect.TcpConnector
 *  com.huawei.deveco.insight.ohos.ability.database.TraceDatabase
 *  com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice
 *  com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager
 *  com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceMonitor
 *  com.huawei.deveco.insight.ohos.common.ProfilerError
 *  com.huawei.deveco.insight.ohos.common.ProfilerException
 *  com.huawei.deveco.insight.ohos.common.ProjectContext
 *  com.huawei.deveco.insight.ohos.common.constant.CmdConstants
 *  com.huawei.deveco.insight.ohos.common.constant.URLConstants
 *  com.huawei.deveco.insight.ohos.listeners.CountryCodeListenerImpl
 *  com.huawei.deveco.insight.ohos.manager.CurrentDeviceManager
 *  com.huawei.deveco.insight.ohos.processor.HiPerfProcessor
 *  com.huawei.deveco.insight.ohos.resourcehandler.controller.MappingRegistryManager
 *  com.huawei.deveco.insight.ohos.service.ark.ArkRecordManager
 *  com.huawei.deveco.insight.ohos.service.common.AppProcessService
 *  com.huawei.deveco.insight.ohos.service.file.FileManager
 *  com.huawei.deveco.insight.ohos.service.file.JsTraceFileService
 *  com.huawei.deveco.insight.ohos.service.nativeheap.NativeSnapshotCacheManager
 *  com.huawei.deveco.insight.ohos.utils.BalloonNotification
 *  com.huawei.deveco.insight.ohos.utils.ConfigBundle
 *  com.huawei.deveco.insight.ohos.utils.LogPrinter
 *  com.huawei.deveco.insight.ohos.utils.LogProperties
 *  com.huawei.deveco.insight.ohos.utils.LogProperties$LogLevel
 *  com.huawei.deveco.insight.ohos.utils.NumberUtil
 *  com.huawei.deveco.insight.ohos.utils.StringUtil
 *  com.huawei.deveco.insight.ohos.utils.ThreadUtil$ThreadPool
 *  com.huawei.deveco.insight.ohos.utils.singleton.SingletonContainer
 *  com.huawei.deveco.insight.ohos.utils.trace.TraceUtils
 *  com.intellij.DynamicBundle
 *  com.intellij.ide.plugins.IdeaPluginDescriptor
 *  com.intellij.ide.plugins.PluginManager
 *  com.intellij.ide.ui.LafManagerListener
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.extensions.PluginId
 *  com.intellij.openapi.project.DumbAware
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.project.ProjectManager
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.wm.ToolWindow
 *  com.intellij.openapi.wm.ToolWindowFactory
 *  com.intellij.openapi.wm.ex.ToolWindowManagerListener
 *  com.intellij.ui.content.Content
 *  com.intellij.ui.content.ContentFactory
 *  com.intellij.ui.content.ContentManager
 *  com.intellij.ui.jcef.JBCefApp
 *  com.intellij.ui.jcef.JBCefBrowser
 *  com.intellij.ui.jcef.JBCefBrowserBase
 *  com.intellij.util.messages.MessageBus
 *  com.intellij.util.messages.MessageBusConnection
 *  com.intellij.util.ui.UIUtil
 *  org.cef.CefApp
 *  org.cef.CefApp$CefAppState
 *  org.cef.browser.CefBrowser
 *  org.cef.browser.CefMessageRouter
 *  org.cef.handler.CefContextMenuHandler
 *  org.cef.handler.CefDisplayHandler
 *  org.cef.handler.CefDisplayHandlerAdapter
 *  org.cef.handler.CefDragHandler
 *  org.cef.handler.CefLifeSpanHandler
 *  org.cef.handler.CefLifeSpanHandlerAdapter
 *  org.cef.handler.CefMessageRouterHandler
 *  org.cef.handler.CefRequestHandler
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.ILoggerFactory
 *  org.slf4j.LoggerFactory
 */
package com.huawei.deveco.insight.ohos;

import ch.qos.logback.classic.Level;
import ch.qos.logback.classic.Logger;
import ch.qos.logback.classic.LoggerContext;
import com.huawei.deveco.common.cef.CefMessageRouterHandlerProxy;
import com.huawei.deveco.common.country.setting.CountryCodeListener;
import com.huawei.deveco.insight.ohos.LangProps;
import com.huawei.deveco.insight.ohos.ability.action.WindowSizeInitialState;
import com.huawei.deveco.insight.ohos.ability.connect.TcpConnector;
import com.huawei.deveco.insight.ohos.ability.database.TraceDatabase;
import com.huawei.deveco.insight.ohos.ability.device.IHarmonyDevice;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceManager;
import com.huawei.deveco.insight.ohos.ability.device.OpenHarmonyDeviceMonitor;
import com.huawei.deveco.insight.ohos.action.CallStackJumpAction;
import com.huawei.deveco.insight.ohos.action.FullScreenAction;
import com.huawei.deveco.insight.ohos.action.ImportAction;
import com.huawei.deveco.insight.ohos.action.TraceJumpAction;
import com.huawei.deveco.insight.ohos.action.TraceRangeJumpAction;
import com.huawei.deveco.insight.ohos.common.BuildConfig;
import com.huawei.deveco.insight.ohos.common.ProfilerError;
import com.huawei.deveco.insight.ohos.common.ProfilerException;
import com.huawei.deveco.insight.ohos.common.ProjectContext;
import com.huawei.deveco.insight.ohos.common.constant.CmdConstants;
import com.huawei.deveco.insight.ohos.common.constant.URLConstants;
import com.huawei.deveco.insight.ohos.listeners.CountryCodeListenerImpl;
import com.huawei.deveco.insight.ohos.listeners.ToolWindowViewModelListener;
import com.huawei.deveco.insight.ohos.manager.CurrentDeviceManager;
import com.huawei.deveco.insight.ohos.processor.HiPerfProcessor;
import com.huawei.deveco.insight.ohos.resourcehandler.InsightContextMenuHandlerAdapter;
import com.huawei.deveco.insight.ohos.resourcehandler.InsightDragHandler;
import com.huawei.deveco.insight.ohos.resourcehandler.InsightMsgRouterHandlerAdapter;
import com.huawei.deveco.insight.ohos.resourcehandler.InsightRequestHandler;
import com.huawei.deveco.insight.ohos.resourcehandler.controller.MappingRegistryManager;
import com.huawei.deveco.insight.ohos.service.ark.ArkRecordManager;
import com.huawei.deveco.insight.ohos.service.common.AppProcessService;
import com.huawei.deveco.insight.ohos.service.file.FileManager;
import com.huawei.deveco.insight.ohos.service.file.JsTraceFileService;
import com.huawei.deveco.insight.ohos.service.launch.RedundantDataCacheManager;
import com.huawei.deveco.insight.ohos.service.nativeheap.NativeSnapshotCacheManager;
import com.huawei.deveco.insight.ohos.ui.MessagePanel;
import com.huawei.deveco.insight.ohos.utils.BalloonNotification;
import com.huawei.deveco.insight.ohos.utils.CangjieExtManager;
import com.huawei.deveco.insight.ohos.utils.ConfigBundle;
import com.huawei.deveco.insight.ohos.utils.IDEToolUtils;
import com.huawei.deveco.insight.ohos.utils.IconUtil;
import com.huawei.deveco.insight.ohos.utils.LogPrinter;
import com.huawei.deveco.insight.ohos.utils.LogProperties;
import com.huawei.deveco.insight.ohos.utils.NumberUtil;
import com.huawei.deveco.insight.ohos.utils.ProcessUtils;
import com.huawei.deveco.insight.ohos.utils.StringUtil;
import com.huawei.deveco.insight.ohos.utils.ThreadUtil;
import com.huawei.deveco.insight.ohos.utils.singleton.SingletonContainer;
import com.huawei.deveco.insight.ohos.utils.trace.TraceUtils;
import com.intellij.DynamicBundle;
import com.intellij.ide.plugins.IdeaPluginDescriptor;
import com.intellij.ide.plugins.PluginManager;
import com.intellij.ide.ui.LafManagerListener;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.extensions.PluginId;
import com.intellij.openapi.project.DumbAware;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.project.ProjectManager;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.wm.ToolWindow;
import com.intellij.openapi.wm.ToolWindowFactory;
import com.intellij.openapi.wm.ex.ToolWindowManagerListener;
import com.intellij.ui.content.Content;
import com.intellij.ui.content.ContentFactory;
import com.intellij.ui.content.ContentManager;
import com.intellij.ui.jcef.JBCefApp;
import com.intellij.ui.jcef.JBCefBrowser;
import com.intellij.ui.jcef.JBCefBrowserBase;
import com.intellij.util.messages.MessageBus;
import com.intellij.util.messages.MessageBusConnection;
import com.intellij.util.ui.UIUtil;
import java.awt.Component;
import java.awt.Cursor;
import java.awt.Dimension;
import java.awt.GridBagConstraints;
import java.awt.GridBagLayout;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.beans.PropertyChangeListener;
import java.text.MessageFormat;
import java.util.Collections;
import java.util.Locale;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;
import java.util.function.Function;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import org.cef.CefApp;
import org.cef.browser.CefBrowser;
import org.cef.browser.CefMessageRouter;
import org.cef.handler.CefContextMenuHandler;
import org.cef.handler.CefDisplayHandler;
import org.cef.handler.CefDisplayHandlerAdapter;
import org.cef.handler.CefDragHandler;
import org.cef.handler.CefLifeSpanHandler;
import org.cef.handler.CefLifeSpanHandlerAdapter;
import org.cef.handler.CefMessageRouterHandler;
import org.cef.handler.CefRequestHandler;
import org.jetbrains.annotations.NotNull;
import org.slf4j.ILoggerFactory;
import org.slf4j.LoggerFactory;

public class InsightWindowFactory
implements ToolWindowFactory,
DumbAware {
    private static final LogPrinter LOGGER = LogPrinter.createLogger(InsightWindowFactory.class);
    private static final String CODEGENIE_PLUGIN_ID = "com.huawei.deveco.intelligent-assistant";
    private static final String CODEGENIE_INNER_PLUGIN_ID = "com.huawei.deveco.inner.intelligent-assistant";
    private static final String USE_DEBUG_HOME_PAGE_KEY = "insight.useDebugHomepage";
    private static final String SHUTDOWN_HOOK_THREAD_NAME = "insight toolwindow shutdown hook thread";
    private static final int EXPIRED_DAYS = 1;
    private static volatile int instanceCount = 0;
    private static final String PROFILER_INITIALIZING_MESSAGE = LangProps.message((String)"profiler.initializing.message");
    private static final String PROFILER_INITIALIZED_FAILED_MESSAGE = LangProps.message((String)"profiler.initialize.failed.message");
    private static final String PROFILER_INITIALIZED_JOINER = " .";
    private static final int PROFILER_INITIALIZE_RETRY_COUNT = 60;
    private static final int PROFILER_INITIALIZE_WAIT_TIME = 1000;
    private long startProfileTime;
    private CefMessageRouter router;
    private PropertyChangeListener propertyChangeListener;
    private final InsightRequestHandler insightRequestHandler = new InsightRequestHandler();
    private final InsightDragHandler insightDragHandler = new InsightDragHandler();
    private final InsightContextMenuHandlerAdapter insightContextMenuHandler = new InsightContextMenuHandlerAdapter();
    private final CefLifeSpanHandler lifeSpanHandler = new CefLifeSpanHandlerAdapter(){

        public void onBeforeClose(CefBrowser cefBrowser) {
            InsightWindowFactory.this.destroyInstance(cefBrowser);
        }
    };

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void destroyInstance(CefBrowser cefBrowser) {
        LOGGER.info("destroyInstance, instanceCount:{}", new Object[]{instanceCount});
        Class<InsightWindowFactory> clazz = InsightWindowFactory.class;
        synchronized (InsightWindowFactory.class) {
            LOGGER.info("begin destroy, instanceCount:{}", new Object[]{instanceCount});
            --instanceCount;
            String command = "window.deleteIDB();";
            cefBrowser.executeJavaScript(command, cefBrowser.getURL(), 0);
            ProcessUtils.killProcess(CmdConstants.DIC_SERVER);
            this.removeJBCefHandlers(cefBrowser);
            this.stopDevicePlugins();
            this.stopDeviceListeners();
            ImportAction.setInitialized(false);
            TraceJumpAction.setInitialized(false);
            CallStackJumpAction.setInitialized(false);
            TraceRangeJumpAction.setInitialized(false);
            CangjieExtManager.traceUseTime(String.valueOf(System.currentTimeMillis() - this.startProfileTime));
            LOGGER.info("end destroy, instanceCount:{}", new Object[]{instanceCount});
            // ** MonitorExit[var2_2] (shouldn't be in output)
            this.cleanCache();
            return;
        }
    }

    public static boolean hasInsightInstance() {
        return instanceCount >= 1;
    }

    public void init(@NotNull ToolWindow toolWindow) {
        if (toolWindow == null) {
            InsightWindowFactory.$$$reportNull$$$0(0);
        }
        toolWindow.setIcon(IconUtil.PROFILER_ICON);
    }

    public boolean shouldBeAvailable(@NotNull Project project) {
        if (project == null) {
            InsightWindowFactory.$$$reportNull$$$0(1);
        }
        return false;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void createToolWindowContent(final @NotNull Project project, final @NotNull ToolWindow toolWindow) {
        if (project == null) {
            InsightWindowFactory.$$$reportNull$$$0(2);
        }
        if (toolWindow == null) {
            InsightWindowFactory.$$$reportNull$$$0(3);
        }
        LOGGER.info("instanceCount begin:{}", new Object[]{instanceCount});
        if (instanceCount >= 1) {
            Project[] openProjects = ProjectManager.getInstance().getOpenProjects();
            LOGGER.info("currently open project size:{}", new Object[]{openProjects.length});
            if (instanceCount == openProjects.length) {
                LOGGER.info("begin to destroy old instance,instanceCount:{}", new Object[]{instanceCount});
                this.destroyInstance(ProjectContext.getJbCefBrowser().getCefBrowser());
            }
        }
        this.adaptMacOS(toolWindow, project);
        this.addCountryCodeListener(project);
        if (instanceCount < 1) {
            this.initInsightWindow(project, toolWindow);
            LOGGER.info("start with ui, instanceCount:{}", new Object[]{instanceCount});
            return;
        }
        Class<InsightWindowFactory> clazz = InsightWindowFactory.class;
        synchronized (InsightWindowFactory.class) {
            LOGGER.info("start with empty, instanceCount:{}", new Object[]{instanceCount});
            MessagePanel mPanel = new MessagePanel();
            JPanel messagePanel = mPanel.getRootPanel();
            JLabel messageLabel = mPanel.getMessageLabel();
            final String errorMessage = ConfigBundle.getInstance().getBundleMessage("singleProfilerTip");
            messageLabel.setText(errorMessage);
            ContentFactory contentFactory = ContentFactory.getInstance();
            final Content content = contentFactory.createContent((JComponent)messagePanel, "", false);
            messageLabel.addMouseListener(new MouseAdapter(){

                @Override
                public void mouseClicked(MouseEvent e) {
                    LOGGER.warn("message panel clicked! current instance count: {}", new Object[]{instanceCount});
                    if (instanceCount < 1) {
                        toolWindow.getContentManager().removeContent(content, true);
                        InsightWindowFactory.this.initInsightWindow(project, toolWindow);
                    } else {
                        BalloonNotification.show((String)errorMessage, (String)ConfigBundle.getInstance().getBundleMessage("moreInformationLink"), (String)"SingleProfilerDesc", (NotificationType)NotificationType.INFORMATION, (Project)project);
                    }
                }
            });
            toolWindow.getContentManager().addContent(content);
            // ** MonitorExit[var3_3] (shouldn't be in output)
            return;
        }
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void initInsightWindow(@NotNull Project project, @NotNull ToolWindow toolWindow) {
        if (project == null) {
            InsightWindowFactory.$$$reportNull$$$0(4);
        }
        if (toolWindow == null) {
            InsightWindowFactory.$$$reportNull$$$0(5);
        }
        Class<InsightWindowFactory> clazz = InsightWindowFactory.class;
        synchronized (InsightWindowFactory.class) {
            if (instanceCount >= 1) {
                // ** MonitorExit[var3_3] (shouldn't be in output)
                return;
            }
            LOGGER.info("instanceCount end:{}", new Object[]{++instanceCount});
            // ** MonitorExit[var3_3] (shouldn't be in output)
            this.startProfileTime = System.currentTimeMillis();
            ProjectContext.setProject((Project)project);
            if (ProjectContext.getProjectModel() == null) {
                LOGGER.warn("Project's model is null.");
            }
            OpenHarmonyDeviceManager.getInstance().registerListener();
            FileManager.getInstance().removeExpiredInsightFiles(1);
            TraceUtils.registerTraceAdapter();
            if (!JBCefApp.isSupported()) {
                throw new IllegalStateException("JCEF is not supported");
            }
            FileManager.getInstance().initInsightFolders();
            this.initJCEFBrowser(project, toolWindow);
            MappingRegistryManager.getInstance().loadRequestMapping();
            TraceUtils.trace((String)"openProfiler", null);
            CangjieExtManager.traceOpenProfiler();
            this.checkMacOsVersion();
            return;
        }
    }

    private void checkMacOsVersion() {
        String[] versionComponents;
        String osName = System.getProperty("os.name");
        String osVersion = System.getProperty("os.version");
        if (osName.toLowerCase(Locale.ROOT).contains("mac") && (versionComponents = osVersion.split("\\.")).length > 0) {
            int macVersion;
            try {
                macVersion = Integer.parseInt(versionComponents[0]);
            }
            catch (NumberFormatException e) {
                LOGGER.warn("Failed to parse string type to number type in checkMacOsVersion, cause {}", new Object[]{e.getMessage()});
                throw new ProfilerException(ProfilerError.SERVER_INTERNAL_ERROR, e.getMessage());
            }
            if (macVersion < 12) {
                BalloonNotification.show((String)LangProps.message((String)"dlg.check.macVersion"), (NotificationType)NotificationType.WARNING);
            }
        }
    }

    private void updateJPanel(ContentManager contentManager, String message) {
        JPanel myPanel = new JPanel(new GridBagLayout());
        GridBagConstraints gbc = new GridBagConstraints();
        int panelWidth = 400;
        int panelHeight = 28;
        JLabel label = new JLabel(message);
        label.setPreferredSize(new Dimension(panelWidth, panelHeight));
        label.setMinimumSize(new Dimension(panelWidth, panelHeight));
        label.setMaximumSize(new Dimension(panelWidth, panelHeight));
        gbc.gridx = 0;
        gbc.gridy = 0;
        gbc.weightx = 1.0;
        gbc.weighty = 1.0;
        gbc.anchor = 10;
        myPanel.add((Component)label, gbc);
        Content detaultCcontent = contentManager.getFactory().createContent((JComponent)myPanel, "", false);
        contentManager.removeAllContents(true);
        contentManager.addContent(detaultCcontent);
    }

    private String generateDynamicPrompts(String suffix) {
        return MessageFormat.format("{0}{1}", PROFILER_INITIALIZING_MESSAGE, suffix);
    }

    private boolean checkAndInitProfiler(ToolWindow toolWindow, JBCefBrowser jbCefBrowser, int index) {
        try {
            if (CefApp.getInstance() != null && CefApp.getState() == CefApp.CefAppState.INITIALIZED) {
                Thread.sleep(1000L);
                ApplicationManager.getApplication().invokeLater(() -> {
                    this.initJCEFBrowserProfiler(toolWindow, jbCefBrowser);
                    LOGGER.info("cefApp init success, ");
                });
                return true;
            }
            LOGGER.info("cefApp is initializing, please wait...");
            Thread.sleep(1000L);
            String suffix = PROFILER_INITIALIZED_JOINER.repeat(index % 3 + 1);
            ApplicationManager.getApplication().invokeLater(() -> this.updateJPanel(toolWindow.getContentManager(), this.generateDynamicPrompts(suffix)));
        }
        catch (InterruptedException e) {
            LOGGER.info("cefApp init fail");
        }
        return false;
    }

    private void initProfiler(ToolWindow toolWindow, JBCefBrowser jbCefBrowser) {
        boolean initSuccess = false;
        for (int i = 0; i < 60 && !(initSuccess = this.checkAndInitProfiler(toolWindow, jbCefBrowser, i)); ++i) {
        }
        if (!initSuccess) {
            ApplicationManager.getApplication().invokeLater(() -> {
                this.updateJPanel(toolWindow.getContentManager(), PROFILER_INITIALIZED_FAILED_MESSAGE);
                LOGGER.warn("Profiler jcefApp init timeout. ");
            });
        }
    }

    private void initJCEFBrowser(Project project, ToolWindow toolWindow) {
        LOGGER.info("instanceCount: start initJCEFBrowser");
        ProjectContext.setProject((Project)project);
        ProjectContext.setToolWindow((ToolWindow)toolWindow);
        if (ProjectContext.getProjectModel() == null) {
            LOGGER.warn("init jcef browser, ProjectContext.sProjectModel is null");
        }
        LOGGER.info("instanceCount: start createBrowser");
        this.setLogLevel();
        JBCefBrowser jbCefBrowser = JBCefBrowser.createBuilder().setOffScreenRendering(false).build();
        ProjectContext.setJbCefBrowser((JBCefBrowser)jbCefBrowser);
        this.addCefBrowserHandlers(jbCefBrowser);
        this.addMessageRouter(jbCefBrowser);
        Disposer.register((Disposable)project, (Disposable)jbCefBrowser);
        this.updateJPanel(toolWindow.getContentManager(), this.generateDynamicPrompts(" . . ."));
        CompletableFuture.supplyAsync(() -> {
            this.initProfiler(toolWindow, jbCefBrowser);
            return null;
        });
    }

    private void initJCEFBrowserProfiler(ToolWindow toolWindow, final JBCefBrowser jbCefBrowser) {
        boolean isDebugMode;
        ContentFactory contentFactory = ContentFactory.getInstance();
        Content content = contentFactory.createContent(jbCefBrowser.getComponent(), "", false);
        toolWindow.getContentManager().removeAllContents(true);
        toolWindow.getContentManager().addContent(content);
        this.addPropertyChangeListener(jbCefBrowser);
        jbCefBrowser.getCefBrowser().getClient().addDisplayHandler((CefDisplayHandler)new CefDisplayHandlerAdapter(this){

            public boolean onCursorChange(CefBrowser browser, int cursorType) {
                if (jbCefBrowser.getComponent().getCursor().getType() != cursorType) {
                    ApplicationManager.getApplication().invokeLater(() -> jbCefBrowser.getComponent().setCursor(new Cursor(cursorType)));
                }
                return false;
            }
        });
        String homePage = Boolean.getBoolean(USE_DEBUG_HOME_PAGE_KEY) ? URLConstants.DEBUG_HOME_PAGE : URLConstants.HOME_PAGE;
        boolean isCNCode = IDEToolUtils.isProjectChinaCountryCode();
        String url = homePage + "?language=" + DynamicBundle.getLocale().getLanguage() + "&isCN=" + isCNCode + "&isInner=" + BuildConfig.IS_INNER + "&enableAI=" + this.isSmartProfilerEnable();
        jbCefBrowser.loadURL(url);
        boolean bl = isDebugMode = LogProperties.getLogLevel().getLevel() >= LogProperties.LogLevel.DEBUG.getLevel();
        if (isDebugMode) {
            jbCefBrowser.openDevtools();
        }
        LOGGER.info("instanceCount: end loadURL:{}", new Object[]{url});
    }

    private void setLogLevel() {
        ILoggerFactory factory = LoggerFactory.getILoggerFactory();
        if (factory instanceof LoggerContext) {
            LoggerContext loggerContext = (LoggerContext)factory;
            Logger profilerLogger = loggerContext.getLogger("com.huawei.deveco.insight.ohos");
            profilerLogger.setLevel(Level.INFO);
            Logger grpcLogger = loggerContext.getLogger("io.grpc");
            grpcLogger.setLevel(Level.INFO);
        }
    }

    private void addCefBrowserHandlers(JBCefBrowser jbCefBrowser) {
        jbCefBrowser.getJBCefClient().addRequestHandler((CefRequestHandler)this.insightRequestHandler, jbCefBrowser.getCefBrowser());
        jbCefBrowser.getJBCefClient().addDragHandler((CefDragHandler)this.insightDragHandler, jbCefBrowser.getCefBrowser());
        jbCefBrowser.getJBCefClient().addContextMenuHandler((CefContextMenuHandler)this.insightContextMenuHandler, jbCefBrowser.getCefBrowser());
        jbCefBrowser.getJBCefClient().addLifeSpanHandler(this.lifeSpanHandler, jbCefBrowser.getCefBrowser());
    }

    private void addPropertyChangeListener(JBCefBrowser webView) {
        ApplicationManager.getApplication().getMessageBus().connect().subscribe(LafManagerListener.TOPIC, source -> {
            String command = "window.setTheme(" + UIUtil.isUnderDarcula() + ");window.setSmartProfilerTheme(" + UIUtil.isUnderDarcula() + ");";
            Optional.ofNullable(webView).map(JBCefBrowserBase::getCefBrowser).ifPresent(cefBrowser -> cefBrowser.executeJavaScript(command, cefBrowser.getURL(), 0));
        });
    }

    private void addMessageRouter(JBCefBrowser webView) {
        this.router = CefMessageRouter.create();
        InsightMsgRouterHandlerAdapter cefMessageRouterHandlerAdapter = new InsightMsgRouterHandlerAdapter();
        CefMessageRouterHandlerProxy routerHandlerProxy = CefMessageRouterHandlerProxy.getInstance();
        routerHandlerProxy.putCefRouter(webView.getCefBrowser(), (CefMessageRouterHandler)cefMessageRouterHandlerAdapter);
        this.router.addHandler((CefMessageRouterHandler)routerHandlerProxy, true);
        webView.getCefBrowser().getClient().addMessageRouter(this.router);
    }

    private void cleanCache() {
        ArkRecordManager.getInstance().releaseAllMemoryResources();
        CangjieExtManager.invokeReleaseAllMemoryResources();
        HiPerfProcessor.getInstance().releaseAllHiPerfService();
        TraceDatabase.getInstance().releaseAllDatabaseResources();
        TcpConnector.getInstance().removeAllForwardPort();
        JsTraceFileService.getInstance().releaseAllCacheData();
        ((RedundantDataCacheManager)SingletonContainer.getInstance(RedundantDataCacheManager.class, (Object[])new Object[0])).releaseAllRedundantDataCache();
        ((NativeSnapshotCacheManager)SingletonContainer.getInstance(NativeSnapshotCacheManager.class, (Object[])new Object[0])).releaseAllNativeSnapshotCache();
        ((NativeSnapshotCacheManager)SingletonContainer.getInstance(NativeSnapshotCacheManager.class, (Object[])new Object[0])).releaseAllRawHeapSnapshotCache();
    }

    private void removeJBCefHandlers(CefBrowser cefBrowser) {
        CefMessageRouterHandlerProxy.getInstance().removeRouter(cefBrowser);
        cefBrowser.getClient().removeMessageRouter(this.router);
        cefBrowser.getClient().removeDisplayHandler();
        JBCefBrowser jbCefBrowser = ProjectContext.getJbCefBrowser();
        jbCefBrowser.getJBCefClient().removeRequestHandler((CefRequestHandler)this.insightRequestHandler, cefBrowser);
        jbCefBrowser.getJBCefClient().removeDragHandler((CefDragHandler)this.insightDragHandler, cefBrowser);
        jbCefBrowser.getJBCefClient().removeLifeSpanHandler(this.lifeSpanHandler, cefBrowser);
        jbCefBrowser.getComponent().removePropertyChangeListener("foreground", this.propertyChangeListener);
    }

    private void stopDevicePlugins() {
        Optional currentDevice = CurrentDeviceManager.getCurrentDevice();
        if (currentDevice.isEmpty() || !((IHarmonyDevice)currentDevice.get()).isOnline().booleanValue()) {
            LOGGER.info("before close, currentDevice is null or current Device is offline");
            return;
        }
        CurrentDeviceManager.setCurrentDevice(null);
        ThreadUtil.ThreadPool.getSingleThreadExecutor((String)"onBeforeClose").execute(() -> {
            if (!((IHarmonyDevice)currentDevice.get()).stopHiProfiler().booleanValue()) {
                LOGGER.info("before Close, {} stopHiProfiler failed", new Object[]{StringUtil.anonymousString((String)((IHarmonyDevice)currentDevice.get()).getSerialNumber())});
            }
            if (!((IHarmonyDevice)currentDevice.get()).stopSysEventRecord()) {
                LOGGER.info("before close, {} stopSysEvent failed", new Object[]{StringUtil.anonymousString((String)((IHarmonyDevice)currentDevice.get()).getSerialNumber())});
            }
            if (!((IHarmonyDevice)currentDevice.get()).stopHiPerfProcess().booleanValue()) {
                LOGGER.info("before close, {} stopHiPerf failed", new Object[]{StringUtil.anonymousString((String)((IHarmonyDevice)currentDevice.get()).getSerialNumber())});
            }
        });
    }

    private void adaptMacOS(ToolWindow toolWindow, Project project) {
        String osName = System.getProperty("os.name");
        String osVersion = System.getProperty("os.version");
        String majorVersion = osVersion.split("\\.")[0];
        WindowSizeInitialState windowSizeInitialState = new WindowSizeInitialState();
        this.addToolWindowListeners(project, windowSizeInitialState);
        if (osName != null && osName.toLowerCase(Locale.ENGLISH).contains("mac") && NumberUtil.tryParseInt((String)majorVersion) < 14) {
            return;
        }
        this.addFullScreenAction(toolWindow, project, windowSizeInitialState);
    }

    private void addFullScreenAction(ToolWindow toolWindow, Project project, WindowSizeInitialState windowSizeInitialState) {
        FullScreenAction fullScreenAction = new FullScreenAction(toolWindow, windowSizeInitialState, project);
        toolWindow.setTitleActions(Collections.singletonList(fullScreenAction));
        Disposer.register((Disposable)project, (Disposable)fullScreenAction);
    }

    private void addToolWindowListeners(Project project, WindowSizeInitialState windowSizeInitialState) {
        MessageBus messageBus = project.getMessageBus();
        MessageBusConnection connection = messageBus.connect();
        ToolWindowViewModelListener toolWindowManagerListener = new ToolWindowViewModelListener(connection, windowSizeInitialState, project);
        connection.subscribe(ToolWindowManagerListener.TOPIC, (Object)toolWindowManagerListener);
        Disposer.register((Disposable)project, (Disposable)toolWindowManagerListener);
    }

    private void addCountryCodeListener(Project project) {
        MessageBusConnection connection = project.getMessageBus().connect();
        CountryCodeListenerImpl countryCodeListener = new CountryCodeListenerImpl(connection);
        connection.subscribe(CountryCodeListener.TOPIC, (Object)countryCodeListener);
        Disposer.register((Disposable)project, (Disposable)countryCodeListener);
    }

    private void stopDeviceListeners() {
        OpenHarmonyDeviceMonitor.getInstance().removeAllDeviceChangeListeners();
        AppProcessService.getInstance().stopApplicationMonitorAll();
        AppProcessService.getInstance().stopProcessMonitorAll();
    }

    private boolean isSmartProfilerEnable() {
        Function<String, Boolean> isPluginInstalledAndEnable = pluginId -> {
            PluginId id = PluginId.getId((String)pluginId);
            IdeaPluginDescriptor descriptor = PluginManager.getInstance().findEnabledPlugin(id);
            return descriptor != null;
        };
        boolean isReleaseActive = isPluginInstalledAndEnable.apply(CODEGENIE_PLUGIN_ID);
        boolean isInnerActive = isPluginInstalledAndEnable.apply(CODEGENIE_INNER_PLUGIN_ID);
        return isReleaseActive || isInnerActive;
    }

    static {
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            ProcessUtils.killProcess(CmdConstants.DIC_SERVER);
            ProcessUtils.killProcess(CmdConstants.TRACE_STREAMER);
        }, SHUTDOWN_HOOK_THREAD_NAME));
        ProcessUtils.killProcess(CmdConstants.DIC_SERVER);
        ProcessUtils.killProcess(CmdConstants.TRACE_STREAMER);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "toolWindow";
                break;
            }
            case 1: 
            case 2: 
            case 4: {
                objectArray2 = objectArray3;
                objectArray3[0] = "project";
                break;
            }
        }
        objectArray2[1] = "com/huawei/deveco/insight/ohos/InsightWindowFactory";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "init";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "shouldBeAvailable";
                break;
            }
            case 2: 
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "createToolWindowContent";
                break;
            }
            case 4: 
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "initInsightWindow";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


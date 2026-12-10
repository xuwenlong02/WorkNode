/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.chat.cefrouter.handler.DisclaimerHandler
 *  com.huawei.codegenie.chat.util.LoginStatusChangedHandler
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.huawei.codegenie.common.login.LoginService
 *  com.huawei.codegenie.common.util.EnvPropertiesKey
 *  com.huawei.codegenie.common.util.EnvUtils
 *  com.huawei.deveco.insight.ohos.common.PrivacyAgreeTopic
 *  com.intellij.icons.AllIcons$General
 *  com.intellij.ide.BrowserUtil
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.ModalityState
 *  com.intellij.openapi.options.Configurable
 *  com.intellij.openapi.options.ConfigurationException
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.util.NlsContexts$ConfigurableName
 *  com.intellij.ui.EditorNotificationPanel
 *  com.intellij.ui.LightColors
 *  com.intellij.ui.TitledSeparator
 *  com.intellij.ui.components.ActionLink
 *  com.intellij.util.Alarm
 *  com.intellij.util.Alarm$ThreadToUse
 *  com.intellij.util.ui.FormBuilder
 *  lombok.Generated
 *  org.jetbrains.annotations.Nullable
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.continuation.setting;

import com.huawei.codegenie.chat.cefrouter.handler.DisclaimerHandler;
import com.huawei.codegenie.chat.util.LoginStatusChangedHandler;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.common.login.LoginService;
import com.huawei.codegenie.common.util.EnvPropertiesKey;
import com.huawei.codegenie.common.util.EnvUtils;
import com.huawei.codegenie.continuation.ContinuationConfigManager;
import com.huawei.codegenie.continuation.listener.LoginAndLogoutListener;
import com.huawei.codegenie.continuation.model.ContinuationConfig;
import com.huawei.codegenie.continuation.setting.ui.CheckBox;
import com.huawei.codegenie.continuation.setting.ui.ConfigComponent;
import com.huawei.deveco.insight.ohos.common.PrivacyAgreeTopic;
import com.intellij.icons.AllIcons;
import com.intellij.ide.BrowserUtil;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.ModalityState;
import com.intellij.openapi.options.Configurable;
import com.intellij.openapi.options.ConfigurationException;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.util.NlsContexts;
import com.intellij.ui.EditorNotificationPanel;
import com.intellij.ui.LightColors;
import com.intellij.ui.TitledSeparator;
import com.intellij.ui.components.ActionLink;
import com.intellij.util.Alarm;
import com.intellij.util.ui.FormBuilder;
import java.awt.Component;
import java.awt.FlowLayout;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;
import javax.swing.BorderFactory;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import lombok.Generated;
import org.jetbrains.annotations.Nullable;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class CodeContinuationConfigurable
implements Configurable {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(CodeContinuationConfigurable.class);
    private final Project project;
    private final List<ConfigComponent<?>> configComponents = new ArrayList();
    private final AtomicReference<ContinuationConfig> pageConfig = new AtomicReference();
    private ConfigComponent<Boolean> inlineChatTips;
    private EditorNotificationPanel dutyWarning;
    private EditorNotificationPanel loginWarning;
    private JPanel mainPanel;
    private final AtomicReference<Runnable> callbackRef = new AtomicReference();
    private final Disposable disposable;
    private final Alarm alarm;

    public CodeContinuationConfigurable(Project project) {
        this.project = project;
        this.disposable = Disposer.newDisposable((Disposable)project);
        this.alarm = new Alarm(Alarm.ThreadToUse.SWING_THREAD, this.disposable);
    }

    @NlsContexts.ConfigurableName
    public String getDisplayName() {
        return I18nBundle.message((String)"code.continuation.configurable.display.name", (Object[])new Object[0]);
    }

    @Nullable
    public JComponent createComponent() {
        this.initComponent();
        this.initConfigStatus();
        FormBuilder formBuilder = FormBuilder.createFormBuilder();
        this.loginAndAgreeInit();
        formBuilder.addComponent((JComponent)this.loginWarning);
        formBuilder.addComponent((JComponent)this.dutyWarning);
        formBuilder.addComponent((JComponent)new TitledSeparator(I18nBundle.message((String)"code.inline-chat.title", (Object[])new Object[0])));
        formBuilder.addVerticalGap(16);
        this.inlineChatTips.addToForm(0, formBuilder);
        formBuilder.addComponentFillVertically((JComponent)new JPanel(), 0);
        this.initLoginListener();
        this.resetEnabled();
        this.mainPanel = formBuilder.getPanel();
        Optional.ofNullable(this.callbackRef.getAndSet(null)).ifPresent(Runnable::run);
        return this.mainPanel;
    }

    private void loginAndAgreeInit() {
        this.loginWarning = new EditorNotificationPanel(LightColors.YELLOW);
        this.loginWarning.icon(AllIcons.General.Warning);
        this.loginWarning.setText(I18nBundle.message((String)"code.continuation.login.warning", (Object[])new Object[0]));
        this.loginWarning.createActionLabel(I18nBundle.message((String)"code.continuation.login.now", (Object[])new Object[0]), () -> LoginStatusChangedHandler.loginFromPlugin((Project)this.project));
        this.dutyWarning = new EditorNotificationPanel(LightColors.YELLOW);
        JPanel contentPanel = new JPanel(new FlowLayout(0, 0, 0));
        contentPanel.setOpaque(false);
        contentPanel.add(new JLabel(AllIcons.General.Warning));
        contentPanel.add(new JLabel(" " + I18nBundle.message((String)"code.continuation.duty.warning.0", (Object[])new Object[0])));
        contentPanel.add((Component)new ActionLink(" " + I18nBundle.message((String)"code.continuation.duty.warning.1", (Object[])new Object[0]) + " ", event -> BrowserUtil.browse((String)EnvUtils.getProperty((EnvPropertiesKey)EnvPropertiesKey.HC_DEVECO_PRIVACY_URL))));
        contentPanel.add(new JLabel(I18nBundle.message((String)"code.continuation.duty.warning.2", (Object[])new Object[0])));
        contentPanel.add((Component)new ActionLink(" " + I18nBundle.message((String)"code.continuation.duty.warning.3", (Object[])new Object[0]) + " ", event -> BrowserUtil.browse((String)EnvUtils.getProperty((EnvPropertiesKey)EnvPropertiesKey.HC_DEVECO_TERMS_URL))));
        this.dutyWarning.add((Component)contentPanel, (Object)"Center");
        AtomicBoolean isAgreeing = new AtomicBoolean();
        this.dutyWarning.add((Component)new ActionLink(I18nBundle.message((String)"code.continuation.duty.agree", (Object[])new Object[0]), event -> {
            if (isAgreeing.compareAndSet(false, true)) {
                try {
                    log.info("user click Privacy Policy&Terms of Use agree button");
                    DisclaimerHandler.singAgreement();
                }
                finally {
                    isAgreeing.set(false);
                }
            }
        }), (Object)"East");
    }

    private void initComponent() {
        this.inlineChatTips = new CheckBox("code.inline-chat.shortcut.tips", val -> this.pageConfig.get().setEnableInlineChatTips((Boolean)val), () -> this.pageConfig.get().getEnableInlineChatTips());
        this.configComponents.add(this.inlineChatTips);
    }

    private boolean isLoginAndAgree() {
        return LoginService.getInstance().isLogin() && LoginService.getInstance().getServiceStatement();
    }

    private void resetEnabled() {
        boolean login = this.isLoginAndAgree();
        this.inlineChatTips.setEnabled(login);
        this.loginWarning.setVisible(!LoginService.getInstance().isLogin());
        this.dutyWarning.setVisible(LoginService.getInstance().isLogin() && !LoginService.getInstance().getServiceStatement());
    }

    private void initConfigStatus() {
        if (this.isLoginAndAgree()) {
            this.pageConfig.set(Optional.ofNullable(ContinuationConfigManager.getUserConfig()).orElseGet(ContinuationConfigManager::getDefaultConfig));
        } else {
            this.pageConfig.set(ContinuationConfigManager.getDefaultConfig());
        }
    }

    private void initLoginListener() {
        ApplicationManager.getApplication().getMessageBus().connect(this.disposable).subscribe(LoginAndLogoutListener.TOPIC, (Object)new LoginAndLogoutListener(){

            @Override
            public void logout() {
                CodeContinuationConfigurable.this.refreshUi();
            }

            @Override
            public void login() {
                CodeContinuationConfigurable.this.refreshUi();
            }
        });
        ApplicationManager.getApplication().getMessageBus().connect(this.disposable).subscribe(PrivacyAgreeTopic.TOPIC, this::refreshUi);
    }

    public boolean isModified() {
        for (ConfigComponent<?> component : this.configComponents) {
            if (!component.isModify()) continue;
            return true;
        }
        return false;
    }

    public void apply() throws ConfigurationException {
        for (ConfigComponent<?> configComponent : this.configComponents) {
            configComponent.apply();
        }
    }

    public void reset() {
        for (ConfigComponent<?> component : this.configComponents) {
            component.reset();
        }
    }

    public void disposeUIResources() {
        this.configComponents.clear();
        this.mainPanel = null;
        this.callbackRef.set(null);
        this.alarm.cancelAllRequests();
        Disposer.dispose((Disposable)this.disposable);
    }

    private void refreshUi() {
        if (!this.configComponents.isEmpty() && this.mainPanel != null) {
            ApplicationManager.getApplication().invokeLater(() -> {
                if (!this.configComponents.isEmpty() && this.mainPanel != null) {
                    this.initConfigStatus();
                    this.reset();
                    this.resetEnabled();
                    this.mainPanel.revalidate();
                    this.mainPanel.repaint();
                }
            }, ModalityState.stateForComponent((Component)this.mainPanel));
        }
    }

    public static JPanel wrapWithPanel(int left, boolean isEnable, JComponent component) {
        JPanel panel = new JPanel(new FlowLayout(0, 0, 0));
        panel.setBorder(BorderFactory.createEmptyBorder(0, left, 0, 0));
        component.setEnabled(isEnable);
        panel.add(component);
        return panel;
    }
}


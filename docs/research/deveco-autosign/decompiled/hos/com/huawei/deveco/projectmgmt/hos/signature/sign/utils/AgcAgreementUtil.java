/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.deveco.common.privacy.UserAgreement
 *  com.huawei.deveco.common.privacy.UserAgreement$Document
 *  com.intellij.DynamicBundle
 *  com.intellij.ide.BrowserUtil
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.ModalityState
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.DialogWrapper
 *  com.intellij.openapi.ui.DialogWrapper$DialogWrapperAction
 *  com.intellij.openapi.util.io.FileUtil
 *  com.intellij.platform.ide.bootstrap.SplashManagerKt
 *  com.intellij.ui.HyperlinkAdapter
 *  com.intellij.ui.JBColor
 *  com.intellij.ui.components.JBScrollPane
 *  com.intellij.util.ui.JBUI
 *  com.intellij.util.ui.JBUI$Borders
 *  com.intellij.util.ui.SwingHelper
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.utils;

import com.huawei.deveco.common.privacy.UserAgreement;
import com.huawei.deveco.projectmgmt.hos.resources.HosProjectMgmtBundle;
import com.huawei.deveco.projectmgmt.hos.signature.jcefsign.service.bean.SignatureCodeInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ResultInfo;
import com.huawei.deveco.projectmgmt.hos.signature.sign.service.DeveloperAgreementService;
import com.huawei.deveco.projectmgmt.hos.signature.sign.utils.CommonUtil;
import com.intellij.DynamicBundle;
import com.intellij.ide.BrowserUtil;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.ModalityState;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.DialogWrapper;
import com.intellij.openapi.util.io.FileUtil;
import com.intellij.platform.ide.bootstrap.SplashManagerKt;
import com.intellij.ui.HyperlinkAdapter;
import com.intellij.ui.JBColor;
import com.intellij.ui.components.JBScrollPane;
import com.intellij.util.ui.JBUI;
import com.intellij.util.ui.SwingHelper;
import java.awt.BorderLayout;
import java.awt.Color;
import java.awt.Component;
import java.awt.event.ActionEvent;
import java.io.BufferedInputStream;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicBoolean;
import javax.swing.Action;
import javax.swing.JComponent;
import javax.swing.JEditorPane;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.border.Border;
import javax.swing.event.HyperlinkEvent;
import javax.swing.event.HyperlinkListener;
import org.jetbrains.annotations.NotNull;

public final class AgcAgreementUtil {
    private static final Logger LOGGER = Logger.getInstance(AgcAgreementUtil.class);
    private static final DeveloperAgreementService SERVICE = new DeveloperAgreementService();
    private static boolean isAgree = false;
    private static boolean isSignSuccess = true;
    private static final String DEVELOPER_AGREEMENT_NAME = "BasicServiceAgreement";

    public static boolean isIsAgree() {
        return isAgree;
    }

    public static void setIsAgree(boolean isAgree) {
        AgcAgreementUtil.isAgree = isAgree;
    }

    public static ResultInfo judgmentAgreementSign(Project project, @NotNull ModalityState modalityState) {
        ResultInfo resultInfo;
        if (modalityState == null) {
            AgcAgreementUtil.$$$reportNull$$$0(0);
        }
        if (!(resultInfo = SERVICE.getBasicServiceAgrInfo(project)).isSuccess()) {
            SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.FAIL_TO_LOAD_AGREEMENT, new Object[0]);
            return resultInfo;
        }
        if (resultInfo.isRefreshProfile()) {
            AgcAgreementUtil.showAgreementDialog(project, modalityState);
            if (!isAgree) {
                if (!isSignSuccess) {
                    SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.UNABLE_TO_SIGN_SIGN_AGREEMENT, new Object[0]);
                    return resultInfo;
                }
                SignatureCodeInfo.setCodeMessage(resultInfo, SignatureCodeInfo.CANCEL_SIGN_AGREEMENT, new Object[0]);
                return resultInfo;
            }
        }
        return resultInfo;
    }

    public static boolean showAgreementDialog(Project project, @NotNull ModalityState modalityState) {
        if (modalityState == null) {
            AgcAgreementUtil.$$$reportNull$$$0(1);
        }
        AtomicBoolean clickAgree = new AtomicBoolean(false);
        ApplicationManager.getApplication().invokeAndWait(() -> {
            boolean isOk = AgcAgreementUtil.showEndUserAgreementText();
            clickAgree.set(isOk);
        }, modalityState);
        if (clickAgree.get()) {
            ResultInfo resultInfo = SERVICE.developerSignAgr(project);
            if (resultInfo.isSuccess()) {
                AgcAgreementUtil.setIsAgree(true);
            } else {
                AgcAgreementUtil.setIsAgree(false);
                isSignSuccess = false;
            }
        } else {
            AgcAgreementUtil.setIsAgree(false);
        }
        return isAgree;
    }

    public static boolean showEndUserAgreementText() {
        MyEndUserAgreementTextDialog dialog = new MyEndUserAgreementTextDialog();
        dialog.setModal(true);
        dialog.setTitle(HosProjectMgmtBundle.message("signing.developer.basic.service.agreement.dialog.title", new Object[0]));
        dialog.pack();
        SplashManagerKt.hideSplash();
        dialog.setSize(560, 420);
        dialog.repaint();
        return dialog.showAndGet();
    }

    private static JPanel createPanel(JEditorPane myViewer) {
        myViewer.setFocusable(true);
        myViewer.addHyperlinkListener((HyperlinkListener)AgcAgreementUtil.getHyperlinkListener());
        boolean isZh = Locale.CHINESE.getLanguage().equalsIgnoreCase(DynamicBundle.getLocale().getLanguage());
        UserAgreement.Document developerAgreement = AgcAgreementUtil.loadContent(DEVELOPER_AGREEMENT_NAME, AgcAgreementUtil.class.getResourceAsStream(isZh ? "/messages/BasicServiceAgreement_zh_CN.html" : "/messages/BasicServiceAgreement.html"));
        myViewer.setText(developerAgreement.getText());
        UserAgreement.setHtmlStyle((JEditorPane)myViewer);
        myViewer.setCaretPosition(0);
        myViewer.setBorder((Border)JBUI.Borders.empty((int)0, (int)5, (int)5, (int)5));
        JPanel centerPanel = new JPanel(new BorderLayout(0, JBUI.scale((int)8)));
        centerPanel.add((Component)JBUI.Borders.emptyTop((int)8).wrap((JComponent)new JLabel(HosProjectMgmtBundle.message("auto.sign.agreement.scroll.down.label", new Object[0]))), "North");
        JBScrollPane scrollPane = new JBScrollPane((Component)myViewer, 20, 31);
        centerPanel.add((Component)scrollPane, "Center");
        return centerPanel;
    }

    private static HyperlinkAdapter getHyperlinkListener() {
        return new HyperlinkAdapter(){

            protected void hyperlinkActivated(HyperlinkEvent event) {
                String agreementUrl = CommonUtil.getAgrCloudRequestUrl("space.agr.content.url");
                BrowserUtil.browse((String)agreementUrl);
            }
        };
    }

    static UserAgreement.Document loadContent(String docName, InputStream stream) {
        if (stream != null) {
            UserAgreement.Document document;
            InputStreamReader reader = new InputStreamReader(stream instanceof ByteArrayInputStream ? stream : new BufferedInputStream(stream), StandardCharsets.UTF_8);
            try {
                document = new UserAgreement.Document(docName, new String(FileUtil.adaptiveLoadText((Reader)reader)));
            }
            catch (Throwable throwable) {
                try {
                    try {
                        ((Reader)reader).close();
                    }
                    catch (Throwable throwable2) {
                        throwable.addSuppressed(throwable2);
                    }
                    throw throwable;
                }
                catch (IOException e) {
                    LOGGER.info("load content failed.");
                }
            }
            ((Reader)reader).close();
            return document;
        }
        return new UserAgreement.Document(docName, "");
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        objectArray2[0] = "modalityState";
        objectArray2[1] = "com/huawei/deveco/projectmgmt/hos/signature/sign/utils/AgcAgreementUtil";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "judgmentAgreementSign";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "showAgreementDialog";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }

    private static class MyEndUserAgreementTextDialog
    extends AbstractDialogWrapper {
        protected MyEndUserAgreementTextDialog() {
            super(true);
        }

        protected Action[] createActions() {
            this.setCancelButtonText(HosProjectMgmtBundle.message("auto.sign.agreement.button.disagree", new Object[0]));
            return new Action[]{this.getCancelAction(), new DialogWrapper.DialogWrapperAction(HosProjectMgmtBundle.message("auto.sign.agreement.button.agree", new Object[0])){
                private static final long serialVersionUID = 2142832141089769999L;

                protected void doAction(ActionEvent event) {
                    this.doOKAction();
                }
            }};
        }

        @Override
        protected JComponent createCenterPanel() {
            this.myViewer = SwingHelper.createHtmlViewer((boolean)true, null, (Color)JBColor.WHITE, (Color)JBColor.BLACK);
            return AgcAgreementUtil.createPanel(this.myViewer);
        }
    }

    private static class AbstractDialogWrapper
    extends DialogWrapper {
        JEditorPane myViewer;

        protected AbstractDialogWrapper(boolean canBeParent) {
            super(canBeParent);
        }

        protected JComponent createCenterPanel() {
            return AgcAgreementUtil.createPanel(this.myViewer);
        }

        public JComponent getPreferredFocusedComponent() {
            return this.myViewer;
        }

        protected void createDefaultActions() {
            super.createDefaultActions();
            this.init();
            this.setAutoAdjustable(false);
        }
    }
}


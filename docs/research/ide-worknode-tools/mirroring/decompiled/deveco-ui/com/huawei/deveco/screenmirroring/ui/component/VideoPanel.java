/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.ui.JBColor
 *  com.intellij.ui.components.JBLabel
 *  com.intellij.ui.components.JBLoadingPanel
 *  lombok.Generated
 */
package com.huawei.deveco.screenmirroring.ui.component;

import com.huawei.deveco.screenmirroring.common.configuration.ConnectionState;
import com.huawei.deveco.screenmirroring.common.configuration.VideoDisplayMode;
import com.huawei.deveco.screenmirroring.common.util.ScreenMirroringBundle;
import com.huawei.deveco.screenmirroring.controller.DeviceController;
import com.huawei.deveco.screenmirroring.controller.FileTransferController;
import com.huawei.deveco.screenmirroring.controller.VideoController;
import com.huawei.deveco.screenmirroring.service.video.VideoTransform;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.ui.JBColor;
import com.intellij.ui.components.JBLabel;
import com.intellij.ui.components.JBLoadingPanel;
import java.awt.BorderLayout;
import java.awt.Color;
import java.awt.Component;
import java.awt.Font;
import java.awt.FontMetrics;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.Image;
import java.awt.LayoutManager;
import java.awt.Point;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.util.Locale;
import javax.swing.JPanel;
import javax.swing.UIManager;
import lombok.Generated;

public class VideoPanel
extends JPanel
implements Disposable {
    private static final Logger LOGGER = Logger.getInstance(VideoPanel.class);
    private BufferedImage frame;
    private final VideoTransform transform = new VideoTransform();
    private final VideoController videoController;
    private DeviceController currentDevice;
    private JBLoadingPanel loading;
    private ConnectionState connectionState = ConnectionState.NONE;
    private FileTransferController fileTransferController;
    private boolean isMouse = true;

    public VideoPanel() {
        this.setDoubleBuffered(true);
        this.videoController = new VideoController(this.transform, this);
        this.setLayout(new BorderLayout());
    }

    public void init(Project project) {
        this.fileTransferController = new FileTransferController(this, project);
        this.loading = new JBLoadingPanel((LayoutManager)new BorderLayout(), (Disposable)this);
        this.loading.setLoadingText(ScreenMirroringBundle.message("video.panel.connecting.prompt"));
        JBLabel chooseDevice = new JBLabel();
        this.loading.add((Component)chooseDevice, (Object)"Center");
    }

    public void setDevice(DeviceController device) {
        this.currentDevice = device;
    }

    public DeviceController getDevice() {
        return this.currentDevice;
    }

    public void updateFrame(BufferedImage img) {
        if (this.connectionState != ConnectionState.CONNECTED) {
            return;
        }
        if (this.frame == null) {
            this.loading.stopLoading();
            this.remove((Component)this.loading);
        }
        this.frame = img;
        if (img != null) {
            this.transform.setVideoSize(img.getWidth(), img.getHeight());
        }
        this.repaint();
    }

    public void setDisplayMode(VideoDisplayMode mode) {
        this.transform.setDisplayMode(mode);
        this.repaint();
    }

    public void setZoomEnabled(boolean enabled) {
        this.transform.setZoomEnabled(enabled);
    }

    public Point convertToVideoPoint(int x, int y) {
        return this.transform.panelToVideo(x, y);
    }

    public void setConnectionState(ConnectionState state) {
        this.connectionState = state;
        LOGGER.info(String.format(Locale.ENGLISH, "Connection state changed to: %s", new Object[]{state}));
        if (state == ConnectionState.CONNECTING) {
            this.loading.updateUI();
            this.loading.startLoading();
            this.loading.setLoadingText(ScreenMirroringBundle.message("video.panel.connecting.prompt"));
            this.add((Component)this.loading, "Center");
        } else if (state == ConnectionState.CONNECTED) {
            this.loading.setLoadingText(ScreenMirroringBundle.message("video.panel.connected.prompt"));
        } else {
            this.loading.stopLoading();
            this.remove((Component)this.loading);
        }
        this.videoController.setInteractionEnabled(state == ConnectionState.CONNECTED);
        this.fileTransferController.cancel();
        this.repaint();
    }

    public void clearDevice() {
        LOGGER.info("Clearing device connection");
        this.currentDevice = null;
        this.frame = null;
        this.setConnectionState(ConnectionState.NONE);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    @Override
    protected void paintComponent(Graphics g) {
        super.paintComponent(g);
        if (this.connectionState == ConnectionState.CONNECTING) {
            return;
        }
        Graphics graphics = g.create();
        if (!(graphics instanceof Graphics2D)) {
            return;
        }
        Graphics2D g2 = (Graphics2D)graphics;
        try {
            g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
            if (this.frame != null && this.connectionState == ConnectionState.CONNECTED) {
                this.drawVideoFrame(g2);
            } else {
                this.drawBackgroundAndPrompt(g2);
            }
        }
        finally {
            g2.dispose();
        }
    }

    private void drawVideoFrame(Graphics2D g2) {
        this.transform.setPanelSize(this.getWidth(), this.getHeight());
        g2.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BILINEAR);
        this.transform.applyTransform(g2);
        g2.drawImage((Image)this.frame, 0, 0, null);
    }

    private void drawBackgroundAndPrompt(Graphics2D g2) {
        String promptText = ScreenMirroringBundle.message("video.panel.connect.prompt");
        Font font = UIManager.getFont("Label.font");
        FontMetrics metrics = g2.getFontMetrics(font);
        int textWidth = metrics.stringWidth(promptText);
        int textHeight = metrics.getHeight();
        int x = (this.getWidth() - textWidth) / 2;
        int y = (this.getHeight() - textHeight) / 2 + textHeight / 3;
        g2.setColor((Color)JBColor.GRAY);
        g2.drawString(promptText, x, y);
    }

    public void dispose() {
        this.clearDevice();
    }

    @Generated
    public ConnectionState getConnectionState() {
        return this.connectionState;
    }

    @Generated
    public boolean isMouse() {
        return this.isMouse;
    }

    @Generated
    public void setMouse(boolean isMouse) {
        this.isMouse = isMouse;
    }
}


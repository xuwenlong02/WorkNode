/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.util.SystemInfo
 *  com.intellij.openapi.util.text.StringUtil
 *  lombok.Generated
 */
package com.huawei.deveco.screenmirroring.controller;

import com.huawei.deveco.screenmirroring.common.configuration.VideoDisplayMode;
import com.huawei.deveco.screenmirroring.common.util.KeyCodeMapBundle;
import com.huawei.deveco.screenmirroring.controller.DeviceController;
import com.huawei.deveco.screenmirroring.service.video.VideoTransform;
import com.huawei.deveco.screenmirroring.ui.component.VideoPanel;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.util.SystemInfo;
import com.intellij.openapi.util.text.StringUtil;
import java.awt.Point;
import java.awt.event.KeyAdapter;
import java.awt.event.KeyEvent;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.awt.event.MouseMotionAdapter;
import javax.swing.SwingUtilities;
import lombok.Generated;

public class VideoController {
    private final Logger LOGGER = Logger.getInstance(VideoController.class);
    private final VideoTransform transform;
    private final VideoPanel videoPanel;
    private volatile Point lastDragPoint;
    private volatile boolean interactionEnabled = true;

    public VideoController(VideoTransform transform, VideoPanel videoPanel) {
        this.transform = transform;
        this.videoPanel = videoPanel;
        this.install();
    }

    private void install() {
        this.installMouseListener();
        this.installMouseMotionListener();
        this.installKeyListener();
        this.configurePanelFocus();
    }

    private void installMouseListener() {
        this.videoPanel.addMouseListener(new MouseAdapter(){

            @Override
            public void mousePressed(MouseEvent e) {
                VideoController.this.handleMousePressed(e);
            }

            @Override
            public void mouseReleased(MouseEvent e) {
                VideoController.this.handleMouseReleased(e);
            }

            @Override
            public void mouseClicked(MouseEvent e) {
                VideoController.this.handleMouseClicked(e);
            }
        });
    }

    private void installMouseMotionListener() {
        this.videoPanel.addMouseMotionListener(new MouseMotionAdapter(){

            @Override
            public void mouseDragged(MouseEvent e) {
                VideoController.this.handleMouseDragged(e);
            }
        });
    }

    private void installKeyListener() {
        this.videoPanel.addKeyListener(new KeyAdapter(){

            @Override
            public void keyPressed(KeyEvent e) {
                if (!VideoController.this.interactionEnabled) {
                    return;
                }
                VideoController.this.handleKeyPress(e);
            }

            @Override
            public void keyReleased(KeyEvent e) {
                if (!VideoController.this.interactionEnabled) {
                    return;
                }
                VideoController.this.handleKeyRelease(e);
            }
        });
    }

    private void configurePanelFocus() {
        this.videoPanel.setFocusable(true);
        this.videoPanel.requestFocusInWindow();
    }

    private void handleMousePressed(MouseEvent e) {
        if (!this.interactionEnabled) {
            return;
        }
        this.videoPanel.requestFocus();
        this.lastDragPoint = e.getPoint();
        DeviceController currentDevice = this.videoPanel.getDevice();
        if (currentDevice == null) {
            this.LOGGER.warn("handleMousePressed: do not select a device yet");
            return;
        }
        Point realPoint = this.transform.panelToVideo(e.getX(), e.getY());
        if (realPoint.x == -1) {
            return;
        }
        if (this.videoPanel.isMouse()) {
            currentDevice.mouseDown(this.getMouseType(e), realPoint);
        } else {
            currentDevice.touchDown(realPoint);
        }
    }

    private void handleMouseReleased(MouseEvent e) {
        if (!this.interactionEnabled) {
            return;
        }
        this.lastDragPoint = null;
        DeviceController currentDevice = this.videoPanel.getDevice();
        if (currentDevice == null) {
            this.LOGGER.warn("handleMouseReleased: do not select a device yet");
            return;
        }
        Point realPoint = this.transform.panelToVideo(e.getX(), e.getY());
        if (realPoint.x == -1) {
            return;
        }
        if (this.videoPanel.isMouse()) {
            currentDevice.mouseUp(this.getMouseType(e), realPoint);
        } else {
            currentDevice.touchUp(realPoint);
        }
    }

    private void handleMouseClicked(MouseEvent e) {
        if (!this.interactionEnabled) {
            return;
        }
        if (e.getClickCount() == 2) {
            this.transform.setDisplayMode(VideoDisplayMode.FIT);
            this.videoPanel.repaint();
        }
    }

    private void handleMouseDragged(MouseEvent e) {
        if (!this.interactionEnabled) {
            return;
        }
        if (this.lastDragPoint == null) {
            return;
        }
        DeviceController currentDevice = this.videoPanel.getDevice();
        if (currentDevice == null) {
            this.LOGGER.warn("handleMouseDragged:do not select a device yet");
            return;
        }
        Point realPoint = this.transform.panelToVideo(e.getX(), e.getY());
        if (realPoint.x == -1) {
            if (this.videoPanel.isMouse()) {
                currentDevice.mouseUp(this.getMouseType(e), this.lastDragPoint);
            } else {
                currentDevice.touchUp(this.lastDragPoint);
            }
            this.lastDragPoint = null;
            return;
        }
        this.lastDragPoint = realPoint;
        if (this.videoPanel.isMouse()) {
            currentDevice.mouseMove(this.getMouseType(e), realPoint);
        } else {
            currentDevice.touchMove(realPoint);
        }
    }

    private String getMouseType(MouseEvent event) {
        if (VideoController.isRightMouseButton(event)) {
            return "mouseRight";
        }
        if (SwingUtilities.isMiddleMouseButton(event)) {
            return "mouseMiddle";
        }
        return "mouseLeft";
    }

    private static boolean isRightMouseButton(MouseEvent e) {
        if (SystemInfo.isMac) {
            return e.isControlDown() || SwingUtilities.isRightMouseButton(e);
        }
        return SwingUtilities.isRightMouseButton(e);
    }

    private void handleKeyPress(KeyEvent event) {
        int keyCode = event.getKeyCode();
        if (keyCode == 16 || keyCode == 17 || keyCode == 18) {
            return;
        }
        DeviceController currentDevice = this.videoPanel.getDevice();
        if (currentDevice == null) {
            this.LOGGER.warn("handleKeyPress: do not select a device yet");
            return;
        }
        String key = KeyCodeMapBundle.message(String.valueOf(keyCode));
        if (StringUtil.isEmpty((String)key)) {
            return;
        }
        ApplicationManager.getApplication().executeOnPooledThread(() -> currentDevice.keyPressed(key, event));
    }

    private void handleKeyRelease(KeyEvent event) {
        DeviceController currentDevice = this.videoPanel.getDevice();
        if (currentDevice == null) {
            this.LOGGER.warn("handleKeyRelease: do not select a device yet");
            return;
        }
        int keyCode = event.getKeyCode();
        if (keyCode == 16 || keyCode == 17 || keyCode == 18) {
            String key = KeyCodeMapBundle.message(String.valueOf(keyCode));
            if (StringUtil.isEmpty((String)key)) {
                return;
            }
            ApplicationManager.getApplication().executeOnPooledThread(() -> currentDevice.keyReleased(key));
        }
    }

    @Generated
    public void setInteractionEnabled(boolean interactionEnabled) {
        this.interactionEnabled = interactionEnabled;
    }
}


/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 */
package com.huawei.deveco.screenmirroring.service.video;

import com.huawei.deveco.screenmirroring.common.configuration.VideoDisplayMode;
import java.awt.Graphics2D;
import java.awt.Point;
import lombok.Generated;

public class VideoTransform {
    private VideoDisplayMode displayMode = VideoDisplayMode.FIT;
    private boolean zoomEnabled = true;
    private int videoW;
    private int videoH;
    private int panelW;
    private int panelH;
    private double viewX = 0.0;
    private double viewY = 0.0;
    private double scale = 1.0;
    private final double minScale = 0.1;
    private final double maxScale = 10.0;
    private boolean dirty = true;

    public void setVideoSize(int w, int h) {
        this.videoW = w;
        this.videoH = h;
        this.dirty = true;
    }

    public void setPanelSize(int w, int h) {
        this.panelW = w;
        this.panelH = h;
        this.dirty = true;
    }

    public void setDisplayMode(VideoDisplayMode mode) {
        this.displayMode = mode;
        this.dirty = true;
    }

    private void updateIfNeeded() {
        if (!this.dirty || this.videoW == 0 || this.videoH == 0) {
            return;
        }
        this.scale = this.computeBaseScale();
        double visibleW = (double)this.panelW / this.scale;
        double visibleH = (double)this.panelH / this.scale;
        this.viewX = ((double)this.videoW - visibleW) / 2.0;
        this.viewY = ((double)this.videoH - visibleH) / 2.0;
        this.clampView();
        this.dirty = false;
    }

    private double computeBaseScale() {
        return switch (this.displayMode) {
            default -> throw new MatchException(null, null);
            case VideoDisplayMode.ORIGINAL -> 1.0;
            case VideoDisplayMode.FIT -> Math.min((double)this.panelW / (double)this.videoW, (double)this.panelH / (double)this.videoH);
            case VideoDisplayMode.FILL -> Math.max((double)this.panelW / (double)this.videoW, (double)this.panelH / (double)this.videoH);
        };
    }

    public void zoom(double factor, double pivotPanelX, double pivotPanelY) {
        if (!this.zoomEnabled) {
            return;
        }
        this.updateIfNeeded();
        double oldScale = this.scale;
        this.scale *= factor;
        this.scale = this.clamp(this.scale, 0.1, 10.0);
        double pivotVideoX = this.viewX + pivotPanelX / oldScale;
        double pivotVideoY = this.viewY + pivotPanelY / oldScale;
        this.viewX = pivotVideoX - pivotPanelX / this.scale;
        this.viewY = pivotVideoY - pivotPanelY / this.scale;
        this.clampView();
    }

    public void translate(double dxPanel, double dyPanel) {
        if (!this.zoomEnabled) {
            return;
        }
        this.updateIfNeeded();
        this.viewX -= dxPanel / this.scale;
        this.viewY -= dyPanel / this.scale;
        this.clampView();
    }

    private void clampView() {
        double visibleW = (double)this.panelW / this.scale;
        double visibleH = (double)this.panelH / this.scale;
        this.viewX = visibleW >= (double)this.videoW ? ((double)this.videoW - visibleW) / 2.0 : this.clamp(this.viewX, 0.0, (double)this.videoW - visibleW);
        this.viewY = visibleH >= (double)this.videoH ? ((double)this.videoH - visibleH) / 2.0 : this.clamp(this.viewY, 0.0, (double)this.videoH - visibleH);
    }

    public void applyTransform(Graphics2D g2) {
        this.updateIfNeeded();
        g2.scale(this.scale, this.scale);
        g2.translate(-this.viewX, -this.viewY);
    }

    public Point panelToVideo(int panelX, int panelY) {
        this.updateIfNeeded();
        double vx = this.viewX + (double)panelX / this.scale;
        double vy = this.viewY + (double)panelY / this.scale;
        if (vx < 0.0 || vy < 0.0 || vx >= (double)this.videoW || vy >= (double)this.videoH) {
            return new Point(-1, -1);
        }
        return new Point((int)vx, (int)vy);
    }

    private double clamp(double v, double min, double max) {
        return Math.max(min, Math.min(v, max));
    }

    @Generated
    public void setZoomEnabled(boolean zoomEnabled) {
        this.zoomEnabled = zoomEnabled;
    }
}


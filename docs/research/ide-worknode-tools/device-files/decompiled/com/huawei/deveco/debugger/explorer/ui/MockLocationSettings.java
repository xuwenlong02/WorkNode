/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.components.PersistentStateComponent
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.Service$Level
 *  com.intellij.openapi.components.State
 *  com.intellij.openapi.components.Storage
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.components.PersistentStateComponent;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.components.State;
import com.intellij.openapi.components.Storage;
import org.jetbrains.annotations.NotNull;

@Service(value={Service.Level.APP})
@State(name="MockLocationSettings", storages={@Storage(value="mockLocationSettings.xml")})
public final class MockLocationSettings
implements PersistentStateComponent<MockLocationSettings> {
    public static final double LATITUDE_MIN = -90.0;
    public static final double LATITUDE_MAX = 90.0;
    public static final double LONGITUDE_MIN = -180.0;
    public static final double LONGITUDE_MAX = 180.0;
    public static final double ALTITUDE_MIN = -10000.0;
    public static final double ALTITUDE_MAX = 10000.0;
    public static final double BEARING_MIN = 0.0;
    public static final double BEARING_MAX = 360.0;
    public static final double REPLAY_SPEED_MIN = 1.0;
    public static final double REPLAY_SPEED_MAX = 3600.0;
    private double latitude = 0.0;
    private double longitude = 0.0;
    private double altitude = 0.0;
    private double bearing = 45.0;
    private String trackFile = "";
    private int replaySpeed = 1;

    private MockLocationSettings() {
    }

    private MockLocationSettings(double latitude, double longitude, double altitude, double bearing, String trackFile, int replaySpeed) {
        this();
        this.latitude = latitude;
        this.longitude = longitude;
        this.altitude = altitude;
        this.bearing = bearing;
        this.trackFile = trackFile;
        this.replaySpeed = replaySpeed;
    }

    public static MockLocationSettings getInstance() {
        return (MockLocationSettings)ApplicationManager.getApplication().getService(MockLocationSettings.class);
    }

    public double getLatitude() {
        return this.latitude;
    }

    public void setLatitude(double latitude) {
        if (latitude < -90.0 || latitude > 90.0) {
            throw new IllegalArgumentException("Latitude must be between -90.0 and 90.0");
        }
        this.latitude = latitude;
    }

    public double getLongitude() {
        return this.longitude;
    }

    public void setLongitude(double longitude) {
        if (longitude < -180.0 || longitude > 180.0) {
            throw new IllegalArgumentException("Longitude must be between -180.0 and 180.0");
        }
        this.longitude = longitude;
    }

    public double getAltitude() {
        return this.altitude;
    }

    public void setAltitude(double altitude) {
        if (altitude < -10000.0 || altitude > 10000.0) {
            throw new IllegalArgumentException("Altitude must be between -10000.0 and 10000.0");
        }
        this.altitude = altitude;
    }

    public double getBearing() {
        return this.bearing;
    }

    public void setBearing(double bearing) {
        if (bearing < 0.0 || bearing > 360.0) {
            throw new IllegalArgumentException("Bearing must be between 0.0 and 360.0");
        }
        this.bearing = bearing;
    }

    public String getTrackFile() {
        return this.trackFile;
    }

    public void setTrackFile(String trackFile) {
        this.trackFile = trackFile;
    }

    public int getReplaySpeed() {
        return this.replaySpeed;
    }

    public void setReplaySpeed(int replaySpeed) {
        if ((double)replaySpeed < 1.0 || (double)replaySpeed > 3600.0) {
            throw new IllegalArgumentException("ReplaySpeed must be between 1.0 and 3600.0");
        }
        this.replaySpeed = replaySpeed;
    }

    public MockLocationSettings getState() {
        return new MockLocationSettings(this.latitude, this.longitude, this.altitude, this.bearing, this.trackFile, this.replaySpeed);
    }

    public void loadState(@NotNull MockLocationSettings mockLocationSettings) {
        if (mockLocationSettings == null) {
            MockLocationSettings.$$$reportNull$$$0(0);
        }
        this.latitude = mockLocationSettings.latitude;
        this.longitude = mockLocationSettings.longitude;
        this.altitude = mockLocationSettings.altitude;
        this.bearing = mockLocationSettings.bearing;
        this.trackFile = mockLocationSettings.trackFile;
        this.replaySpeed = mockLocationSettings.replaySpeed;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "mockLocationSettings", "com/huawei/deveco/debugger/explorer/ui/MockLocationSettings", "loadState"));
    }
}


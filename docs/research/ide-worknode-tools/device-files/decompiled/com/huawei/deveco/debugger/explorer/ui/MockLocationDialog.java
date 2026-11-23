/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.fileChooser.FileChooser
 *  com.intellij.openapi.fileChooser.FileChooserDescriptor
 *  com.intellij.openapi.fileChooser.FileChooserDescriptorFactory
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.DialogWrapper
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.uiDesigner.core.GridConstraints
 *  com.intellij.uiDesigner.core.GridLayoutManager
 *  com.intellij.uiDesigner.core.Spacer
 *  com.intellij.util.ui.NamedColorUtil
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import com.huawei.deveco.debugger.explorer.Icons;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.MockLocationUtil;
import com.huawei.deveco.debugger.explorer.ui.MockLocationSettings;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.fileChooser.FileChooser;
import com.intellij.openapi.fileChooser.FileChooserDescriptor;
import com.intellij.openapi.fileChooser.FileChooserDescriptorFactory;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.DialogWrapper;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.uiDesigner.core.GridConstraints;
import com.intellij.uiDesigner.core.GridLayoutManager;
import com.intellij.uiDesigner.core.Spacer;
import com.intellij.util.ui.NamedColorUtil;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.Insets;
import java.awt.LayoutManager;
import java.awt.event.FocusAdapter;
import java.awt.event.FocusEvent;
import java.awt.event.ItemEvent;
import java.awt.event.MouseEvent;
import java.awt.event.MouseMotionAdapter;
import java.awt.font.LineBreakMeasurer;
import java.awt.font.TextAttribute;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.text.AttributedString;
import java.util.regex.Pattern;
import javax.swing.Action;
import javax.swing.Icon;
import javax.swing.JButton;
import javax.swing.JCheckBox;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JTabbedPane;
import javax.swing.JTextField;
import javax.swing.SwingUtilities;
import javax.swing.border.Border;
import javax.swing.border.EmptyBorder;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import javax.swing.text.AbstractDocument;
import javax.swing.text.AttributeSet;
import javax.swing.text.BadLocationException;
import javax.swing.text.DocumentFilter;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class MockLocationDialog
extends DialogWrapper {
    private static final Logger LOG = Logger.getInstance(MockLocationDialog.class);
    private static final String PACKAGE_NAME = "com.huawei.deveco.debugger.explorer.ui";
    private static final Pattern NUMBER_PATTERN = Pattern.compile("-?[0-9]*\\.?[0-9]*");
    private static final int LATITUDE_DECIMAL_MAX = 8;
    private static final int LONGITUDE_DECIMAL_MAX = 8;
    private static final int ALTITUDE_DECIMAL_MAX = 2;
    private static final int BEARING_DECIMAL_MAX = 2;
    private static final int REPLAY_SPEED_DECIMAL_MAX = 0;
    private static final int ERROR_TIPS_MAX_WIDTH = 480;
    private static final double BEARING_ICON_OFFSET = -45.0;
    private static final double ANGLE_OFFSET = 90.0;
    private static final double ANGLE_NORMALIZER = 360.0;
    private JPanel contentPane;
    private JCheckBox enableCheckBox;
    private JTabbedPane tabbedPane;
    private JTextField latitudeEdit;
    private JTextField longitudeEdit;
    private JLabel latitudeLabel;
    private JLabel longitudeLabel;
    private JLabel altitudeLabel;
    private JTextField altitudeEdit;
    private JTextField bearingEdit;
    private JLabel trackFileLabel;
    private JTextField trackFileEdit;
    private JButton openFileButton;
    private JLabel replaySpeedLabel;
    private JTextField replaySpeedEdit;
    private JLabel tipsLabel;
    private JLabel bearingLabel;
    private JLabel bearingView;
    private JLabel errorTips;
    private final Project project;
    private final DeviceEntry deviceEntry;
    private Border originalBorder;
    private boolean mockEnabled = false;
    private boolean isHandlingCheckboxChange = false;

    public MockLocationDialog(Project project, DeviceEntry deviceEntry) {
        super(project);
        this.project = project;
        this.deviceEntry = deviceEntry;
        this.$$$setupUI$$$();
        this.setModal(true);
        this.setTitle(deviceEntry.getName());
        this.setResizable(false);
        this.init();
        this.initFields();
        this.initLabels();
        this.initNumberFilters();
        this.initSettings();
        this.initListeners();
    }

    private void initFields() {
        this.originalBorder = this.trackFileEdit.getBorder();
        this.bearingView.setIcon(new RotatedIcon(Icons.BEAR_VIEW_SELECTED, 0.0));
        this.errorTips.setText("");
        this.errorTips.setForeground(NamedColorUtil.getErrorForeground());
        this.enableCheckBox.setSelected(true);
        this.tabbedPane.setEnabled(true);
        this.setComponentsEnabled(true);
    }

    private void setErrorTips(String message) {
        if (message == null || message.isEmpty()) {
            this.errorTips.setText("");
            return;
        }
        AttributedString attributedString = new AttributedString(message);
        attributedString.addAttribute(TextAttribute.FONT, this.errorTips.getFont());
        LineBreakMeasurer measurer = new LineBreakMeasurer(attributedString.getIterator(), this.errorTips.getFontMetrics(this.errorTips.getFont()).getFontRenderContext());
        StringBuilder sb = new StringBuilder("<html>");
        int start = measurer.getPosition();
        while (measurer.getPosition() < message.length()) {
            measurer.nextLayout(480.0f);
            int end = measurer.getPosition();
            sb.append(message.substring(start, end));
            if (measurer.getPosition() < message.length()) {
                sb.append("<br/>");
            }
            start = end;
        }
        sb.append("</html>");
        this.errorTips.setText(sb.toString());
    }

    private void initLabels() {
        this.latitudeLabel.setText(ExplorerMessageBundle.message("mock.location.latitude", new Object[0]));
        this.longitudeLabel.setText(ExplorerMessageBundle.message("mock.location.longitude", new Object[0]));
        this.altitudeLabel.setText(ExplorerMessageBundle.message("mock.location.altitude", new Object[0]));
        this.bearingLabel.setText(ExplorerMessageBundle.message("mock.location.bearing", new Object[0]));
        this.trackFileLabel.setText(ExplorerMessageBundle.message("mock.location.track.file", new Object[0]));
        this.openFileButton.setText(ExplorerMessageBundle.message("mock.location.open", new Object[0]));
        this.tipsLabel.setText(ExplorerMessageBundle.message("mock.location.tips", new Object[0]));
        this.replaySpeedLabel.setText(ExplorerMessageBundle.message("mock.location.replay.speed", new Object[0]));
        this.enableCheckBox.setText(ExplorerMessageBundle.message("mock.location.enable", new Object[0]));
        this.tabbedPane.setTitleAt(0, ExplorerMessageBundle.message("mock.location.tab.manual", new Object[0]));
        this.tabbedPane.setTitleAt(1, ExplorerMessageBundle.message("mock.location.tab.replay", new Object[0]));
    }

    private void initNumberFilters() {
        this.setNumberFilter(this.latitudeEdit, -90.0, 90.0, ExplorerMessageBundle.message("mock.location.latitude.range", new Object[0]), 8);
        this.setNumberFilter(this.longitudeEdit, -180.0, 180.0, ExplorerMessageBundle.message("mock.location.longitude.range", new Object[0]), 8);
        this.setNumberFilter(this.altitudeEdit, -10000.0, 10000.0, ExplorerMessageBundle.message("mock.location.altitude.range", new Object[0]), 2);
        this.setNumberFilter(this.bearingEdit, 0.0, 360.0, ExplorerMessageBundle.message("mock.location.bearing.range", new Object[0]), 2);
        this.setNumberFilter(this.replaySpeedEdit, 1.0, 3600.0, ExplorerMessageBundle.message("mock.location.replay.speed.range", new Object[0]), 0);
    }

    private void initSettings() {
        MockLocationSettings settings = MockLocationSettings.getInstance();
        this.latitudeEdit.setText(String.valueOf(settings.getLatitude()));
        this.longitudeEdit.setText(String.valueOf(settings.getLongitude()));
        this.altitudeEdit.setText(String.valueOf(settings.getAltitude()));
        this.bearingEdit.setText(String.valueOf(settings.getBearing()));
        this.updateBearingViewFromEdit();
        this.trackFileEdit.setText(settings.getTrackFile());
        this.replaySpeedEdit.setText(String.valueOf(settings.getReplaySpeed()));
    }

    private void initListeners() {
        this.bearingEdit.getDocument().addDocumentListener(new DocumentListener(){

            @Override
            public void insertUpdate(DocumentEvent e) {
                MockLocationDialog.this.updateBearingViewFromEdit();
            }

            @Override
            public void removeUpdate(DocumentEvent e) {
                MockLocationDialog.this.updateBearingViewFromEdit();
            }

            @Override
            public void changedUpdate(DocumentEvent e) {
                MockLocationDialog.this.updateBearingViewFromEdit();
            }
        });
        this.bearingView.addMouseMotionListener(new MouseMotionAdapter(){

            @Override
            public void mouseDragged(MouseEvent e) {
                MockLocationDialog.this.handleBearingDrag(e);
            }
        });
        this.enableCheckBox.addItemListener(this::handleEnableCheckboxChange);
        this.openFileButton.addActionListener(e -> this.handleOpenFile());
        this.trackFileEdit.getDocument().addDocumentListener(new DocumentListener(){

            @Override
            public void insertUpdate(DocumentEvent e) {
                MockLocationDialog.this.clearTrackFileError();
            }

            @Override
            public void removeUpdate(DocumentEvent e) {
                MockLocationDialog.this.clearTrackFileError();
            }

            @Override
            public void changedUpdate(DocumentEvent e) {
                MockLocationDialog.this.clearTrackFileError();
            }
        });
        this.tabbedPane.addChangeListener(e -> this.setErrorTips(""));
    }

    private void handleBearingDrag(MouseEvent e) {
        if (!this.bearingEdit.isEnabled()) {
            return;
        }
        double currentAngle = this.calculateAngle(e);
        int newBearing = (int)currentAngle;
        if (newBearing < 0) {
            newBearing += 360;
        }
        this.bearingEdit.setText(String.valueOf(newBearing));
        this.bearingEdit.setBorder(this.originalBorder);
        this.bearingEdit.setToolTipText(null);
    }

    private void handleEnableCheckboxChange(ItemEvent e) {
        if (this.isHandlingCheckboxChange) {
            return;
        }
        this.isHandlingCheckboxChange = true;
        try {
            this.handleCheckboxChangeUnsafe(e);
        }
        finally {
            this.isHandlingCheckboxChange = false;
        }
    }

    private void handleCheckboxChangeUnsafe(ItemEvent e) {
        boolean enabled;
        boolean bl = enabled = e.getStateChange() == 1;
        if (enabled) {
            if (!this.checkDeviceOnline()) {
                this.enableCheckBox.setSelected(false);
                this.tabbedPane.setEnabled(false);
                this.setComponentsEnabled(false);
                return;
            }
            String enableResult = MockLocationUtil.enableLocationMock(this.deviceEntry);
            if (!MockLocationUtil.isSuccess(enableResult)) {
                this.setErrorTips(MockLocationUtil.formatErrorMessage(enableResult));
                this.enableCheckBox.setSelected(false);
                this.tabbedPane.setEnabled(false);
                this.setComponentsEnabled(false);
                return;
            }
            this.tabbedPane.setEnabled(true);
            this.setComponentsEnabled(true);
            this.setErrorTips("");
            this.mockEnabled = true;
        } else {
            if (!this.checkDeviceOnline()) {
                this.enableCheckBox.setSelected(true);
                return;
            }
            String disableResult = MockLocationUtil.disableLocationMock(this.deviceEntry);
            if (!MockLocationUtil.isSuccess(disableResult)) {
                this.setErrorTips(MockLocationUtil.formatErrorMessage(disableResult));
                this.enableCheckBox.setSelected(true);
                return;
            }
            this.tabbedPane.setEnabled(false);
            this.setComponentsEnabled(false);
            this.setErrorTips("");
            this.mockEnabled = false;
        }
    }

    private boolean checkDeviceOnline() {
        if (!MockLocationUtil.isDeviceOnline(this.deviceEntry)) {
            this.setErrorTips(ExplorerMessageBundle.message("mock.location.device.offline", new Object[0]));
            return false;
        }
        return true;
    }

    private void handleOpenFile() {
        FileChooserDescriptor descriptor = FileChooserDescriptorFactory.createSingleFileDescriptor((String)"gpx");
        FileChooser.chooseFiles((FileChooserDescriptor)descriptor, (Project)this.project, null, files -> {
            if (!files.isEmpty()) {
                this.trackFileEdit.setText(((VirtualFile)files.getFirst()).getPath());
                this.clearTrackFileError();
            }
        });
    }

    private void clearTrackFileError() {
        this.trackFileEdit.setBorder(this.originalBorder);
        this.trackFileEdit.setToolTipText(null);
    }

    private void setNumberFilter(final JTextField textField, final Double min, final Double max, final String rangeHint, int maxDecimal) {
        final Border border = textField.getBorder();
        if (textField.getDocument() instanceof AbstractDocument) {
            NumberDocumentFilter filter = new NumberDocumentFilter(maxDecimal);
            ((AbstractDocument)textField.getDocument()).setDocumentFilter(filter);
        }
        textField.addFocusListener(new FocusAdapter(){

            @Override
            public void focusLost(FocusEvent e) {
                MockLocationDialog.this.validateInput(textField, min, max, rangeHint, border);
            }
        });
    }

    private void validateInput(JTextField textField, Double min, Double max, String rangeHint, Border border) {
        String text = textField.getText();
        try {
            double value = Double.parseDouble(text);
            boolean valid = MockLocationDialog.checkRange(value, min, max);
            if (valid) {
                textField.setBorder(border);
                textField.setToolTipText(null);
            } else {
                textField.setBorder(this.createRoundedErrorBorder());
                textField.setToolTipText(rangeHint);
            }
        }
        catch (NumberFormatException e) {
            textField.setBorder(this.createRoundedErrorBorder());
            textField.setToolTipText(ExplorerMessageBundle.message("mock.location.invalid.number", new Object[0]) + ". " + rangeHint);
        }
    }

    private static boolean checkRange(double value, Double min, Double max) {
        if (min != null && value < min) {
            return false;
        }
        return max == null || !(value > max);
    }

    private void setComponentsEnabled(boolean enabled) {
        this.latitudeEdit.setEnabled(enabled);
        this.longitudeEdit.setEnabled(enabled);
        this.latitudeLabel.setEnabled(enabled);
        this.longitudeLabel.setEnabled(enabled);
        this.altitudeLabel.setEnabled(enabled);
        this.altitudeEdit.setEnabled(enabled);
        this.bearingEdit.setEnabled(enabled);
        this.trackFileLabel.setEnabled(enabled);
        this.trackFileEdit.setEnabled(enabled);
        this.openFileButton.setEnabled(enabled);
        this.replaySpeedLabel.setEnabled(enabled);
        this.replaySpeedEdit.setEnabled(enabled);
        this.tipsLabel.setEnabled(enabled);
        this.bearingLabel.setEnabled(enabled);
    }

    private void updateBearingViewFromEdit() {
        String text = this.bearingEdit.getText();
        if (text.isEmpty()) {
            this.bearingView.setIcon(new RotatedIcon(Icons.BEAR_VIEW_SELECTED, -45.0));
            return;
        }
        try {
            double value = Double.parseDouble(text);
            if (value >= 0.0 && value < 360.0) {
                this.bearingView.setIcon(new RotatedIcon(Icons.BEAR_VIEW_SELECTED, value + -45.0));
                this.setErrorTips("");
            }
        }
        catch (NumberFormatException e) {
            this.bearingView.setIcon(new RotatedIcon(Icons.BEAR_VIEW_SELECTED, -45.0));
            this.setErrorTips(ExplorerMessageBundle.message("mock.location.invalid.bearing", new Object[0]));
        }
    }

    private double calculateAngle(MouseEvent e) {
        int x = e.getX();
        int y = e.getY();
        int centerX = this.bearingView.getWidth() / 2;
        int centerY = this.bearingView.getHeight() / 2;
        double angle = Math.toDegrees(Math.atan2(y - centerY, x - centerX)) + 90.0;
        angle = (angle % 360.0 + 360.0) % 360.0;
        return angle;
    }

    private Border createRoundedErrorBorder() {
        return new EmptyBorder(2, 2, 2, 2){

            @Override
            public void paintBorder(Component c, Graphics g, int x, int y, int width, int height) {
                MockLocationDialog.this.paintErrorBorder(g, x, y, width, height);
            }

            @Override
            public boolean isBorderOpaque() {
                return false;
            }
        };
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void paintErrorBorder(Graphics g, int x, int y, int width, int height) {
        Graphics copy = g.create();
        if (copy != null) {
            try {
                copy.setColor(NamedColorUtil.getErrorForeground());
                copy.drawRoundRect(x, y, width - 1, height - 1, 6, 6);
            }
            finally {
                copy.dispose();
            }
        }
    }

    @Nullable
    protected JComponent createCenterPanel() {
        this.openFileButton.putClientProperty("JButton.buttonType", "primary");
        SwingUtilities.updateComponentTreeUI(this.openFileButton);
        return this.contentPane;
    }

    protected Action @NotNull [] createActions() {
        Action okAction = this.getOKAction();
        okAction.putValue("Name", ExplorerMessageBundle.message("mock.location.apply", new Object[0]));
        Action[] actionArray = new Action[]{okAction};
        if (actionArray == null) {
            MockLocationDialog.$$$reportNull$$$0(0);
        }
        return actionArray;
    }

    protected void doOKAction() {
        if (!this.enableCheckBox.isSelected()) {
            super.doOKAction();
            return;
        }
        this.setErrorTips("");
        int selectedIndex = this.tabbedPane.getSelectedIndex();
        if (selectedIndex == 0) {
            this.handleManualMode();
        } else if (selectedIndex == 1) {
            this.handleReplayMode();
        } else {
            LOG.warn("Unexpected selected index: " + selectedIndex);
        }
    }

    private void handleManualMode() {
        String gpxFilePath;
        if (!this.checkDeviceOnline()) {
            return;
        }
        this.validateAllTextFields(this.latitudeEdit, this.longitudeEdit, this.altitudeEdit, this.bearingEdit);
        if (!this.isAllValid(this.latitudeEdit, this.longitudeEdit, this.altitudeEdit, this.bearingEdit)) {
            this.setErrorTips(ExplorerMessageBundle.message("mock.location.please.fix.input", new Object[0]));
            return;
        }
        double latitude = Double.parseDouble(this.latitudeEdit.getText());
        double longitude = Double.parseDouble(this.longitudeEdit.getText());
        double altitude = Double.parseDouble(this.altitudeEdit.getText());
        double bearing = Double.parseDouble(this.bearingEdit.getText());
        if (!this.mockEnabled) {
            String enableResult = MockLocationUtil.enableLocationMock(this.deviceEntry);
            if (!MockLocationUtil.isSuccess(enableResult)) {
                this.setErrorTips(MockLocationUtil.formatErrorMessage(enableResult));
                return;
            }
            this.mockEnabled = true;
        }
        try {
            gpxFilePath = MockLocationUtil.generateGpxFile(this.project, latitude, longitude, altitude, bearing);
        }
        catch (IOException e) {
            LOG.warn("Failed to generate GPX file", (Throwable)e);
            this.setErrorTips(ExplorerMessageBundle.message("mock.location.failed.to.send.gpx", new Object[0]));
            return;
        }
        LOG.info(String.format("Generated GPX file: %s", gpxFilePath));
        if (!MockLocationUtil.sendGpxFile(this.deviceEntry)) {
            this.setErrorTips(ExplorerMessageBundle.message("mock.location.failed.to.send.gpx", new Object[0]));
            return;
        }
        String setResult = MockLocationUtil.setMockedLocations(this.deviceEntry);
        if (!MockLocationUtil.isSuccess(setResult)) {
            this.setErrorTips(MockLocationUtil.formatErrorMessage(setResult));
            return;
        }
        this.saveLocationSettings(latitude, longitude, altitude, bearing);
        super.doOKAction();
    }

    private void saveLocationSettings(double lat, double lon, double alt, double bear) {
        MockLocationSettings settings = MockLocationSettings.getInstance();
        settings.setLatitude(lat);
        settings.setLongitude(lon);
        settings.setAltitude(alt);
        settings.setBearing(bear);
    }

    private void handleReplayMode() {
        if (!this.checkDeviceOnline()) {
            return;
        }
        if (this.trackFileEdit.getText().isEmpty()) {
            this.trackFileEdit.setBorder(this.createRoundedErrorBorder());
            String msg = ExplorerMessageBundle.message("mock.location.track.file.empty", new Object[0]);
            this.trackFileEdit.setToolTipText(msg);
            this.setErrorTips(msg);
            return;
        }
        Path normalizedPath = Path.of(this.trackFileEdit.getText(), new String[0]).normalize();
        if (!Files.exists(normalizedPath, new LinkOption[0])) {
            this.trackFileEdit.setBorder(this.createRoundedErrorBorder());
            String msg = ExplorerMessageBundle.message("mock.location.track.file.not.exist", new Object[0]);
            this.trackFileEdit.setToolTipText(msg);
            this.setErrorTips(msg);
            return;
        }
        String trackFile = normalizedPath.toString();
        this.validateAllTextFields(this.trackFileEdit, this.replaySpeedEdit);
        if (!this.isAllValid(this.trackFileEdit, this.replaySpeedEdit)) {
            this.setErrorTips(ExplorerMessageBundle.message("mock.location.please.fix.input", new Object[0]));
            return;
        }
        if (!this.mockEnabled) {
            String enableResult = MockLocationUtil.enableLocationMock(this.deviceEntry);
            if (!MockLocationUtil.isSuccess(enableResult)) {
                this.setErrorTips(MockLocationUtil.formatErrorMessage(enableResult));
                return;
            }
            this.mockEnabled = true;
        }
        this.executeReplayMode(trackFile);
    }

    private void executeReplayMode(String trackFile) {
        int replaySpeed = (int)Math.round(Double.parseDouble(this.replaySpeedEdit.getText()));
        try {
            if (!MockLocationUtil.sendTrackFile(this.deviceEntry, trackFile)) {
                this.setErrorTips(ExplorerMessageBundle.message("mock.location.failed.to.send.gpx", new Object[0]));
                return;
            }
        }
        catch (IOException e) {
            LOG.warn("Failed to send track file", (Throwable)e);
            this.setErrorTips(ExplorerMessageBundle.message("mock.location.failed.to.send.gpx", new Object[0]));
            return;
        }
        String setResult = MockLocationUtil.setMockedLocationsWithSpeed(this.deviceEntry, trackFile, replaySpeed);
        if (!MockLocationUtil.isSuccess(setResult)) {
            this.setErrorTips(MockLocationUtil.formatErrorMessage(setResult));
            return;
        }
        this.saveReplaySettings(trackFile, replaySpeed);
        super.doOKAction();
    }

    private void saveReplaySettings(String trackFile, int replaySpeed) {
        MockLocationSettings settings = MockLocationSettings.getInstance();
        settings.setTrackFile(trackFile);
        settings.setReplaySpeed(replaySpeed);
    }

    private void validateAllTextFields(JTextField ... textFields) {
        for (JTextField textField : textFields) {
            textField.dispatchEvent(new FocusEvent(textField, 1005));
        }
    }

    private boolean isAllValid(JTextField ... textFields) {
        for (JTextField textField : textFields) {
            String tooltip = textField.getToolTipText();
            if (tooltip == null || tooltip.isEmpty()) continue;
            return false;
        }
        return true;
    }

    private /* synthetic */ void $$$setupUI$$$() {
        JLabel jLabel;
        JCheckBox jCheckBox;
        JTextField jTextField;
        JLabel jLabel2;
        JLabel jLabel3;
        JButton jButton;
        JTextField jTextField2;
        JLabel jLabel4;
        JLabel jLabel5;
        JTextField jTextField3;
        JLabel jLabel6;
        JTextField jTextField4;
        JLabel jLabel7;
        JTextField jTextField5;
        JLabel jLabel8;
        JTextField jTextField6;
        JLabel jLabel9;
        JTabbedPane jTabbedPane;
        JPanel jPanel;
        this.contentPane = jPanel = new JPanel();
        jPanel.setLayout((LayoutManager)new GridLayoutManager(3, 1, new Insets(0, 0, 0, 0), -1, -1, false, false));
        this.tabbedPane = jTabbedPane = new JTabbedPane();
        jPanel.add((Component)jTabbedPane, new GridConstraints(1, 0, 1, 1, 0, 3, 3, 3, null, new Dimension(200, 200), null));
        JPanel jPanel2 = new JPanel();
        jPanel2.setLayout((LayoutManager)new GridLayoutManager(5, 5, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jTabbedPane.addTab("Manual", null, jPanel2, null);
        this.latitudeLabel = jLabel9 = new JLabel();
        jLabel9.setText("Latitude(\u00b0)");
        jPanel2.add((Component)jLabel9, new GridConstraints(1, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        Spacer spacer = new Spacer();
        jPanel2.add((Component)spacer, new GridConstraints(4, 0, 1, 1, 0, 2, 1, 6, null, null, null));
        this.latitudeEdit = jTextField6 = new JTextField();
        jPanel2.add((Component)jTextField6, new GridConstraints(1, 1, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        this.longitudeLabel = jLabel8 = new JLabel();
        jLabel8.setText("Longitude(\u00b0)");
        jPanel2.add((Component)jLabel8, new GridConstraints(1, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        this.longitudeEdit = jTextField5 = new JTextField();
        jPanel2.add((Component)jTextField5, new GridConstraints(1, 3, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        this.altitudeLabel = jLabel7 = new JLabel();
        jLabel7.setText("Altitude(m)");
        jPanel2.add((Component)jLabel7, new GridConstraints(3, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        this.altitudeEdit = jTextField4 = new JTextField();
        jPanel2.add((Component)jTextField4, new GridConstraints(3, 1, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        this.bearingLabel = jLabel6 = new JLabel();
        jLabel6.setText("Bearing(\u00b0)");
        jPanel2.add((Component)jLabel6, new GridConstraints(3, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        Spacer spacer2 = new Spacer();
        jPanel2.add((Component)spacer2, new GridConstraints(0, 0, 1, 1, 0, 2, 1, 6, null, null, null));
        this.bearingEdit = jTextField3 = new JTextField();
        jPanel2.add((Component)jTextField3, new GridConstraints(3, 3, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        Spacer spacer3 = new Spacer();
        jPanel2.add((Component)spacer3, new GridConstraints(2, 0, 1, 1, 0, 2, 1, 6, null, null, null));
        this.bearingView = jLabel5 = new JLabel();
        jLabel5.setText("");
        jPanel2.add((Component)jLabel5, new GridConstraints(3, 4, 1, 1, 8, 0, 0, 0, null, null, null));
        JPanel jPanel3 = new JPanel();
        jPanel3.setLayout((LayoutManager)new GridLayoutManager(5, 3, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jTabbedPane.addTab("Import File", null, jPanel3, null);
        this.trackFileLabel = jLabel4 = new JLabel();
        jLabel4.setText("Track file");
        jPanel3.add((Component)jLabel4, new GridConstraints(1, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        Spacer spacer4 = new Spacer();
        jPanel3.add((Component)spacer4, new GridConstraints(4, 0, 1, 1, 0, 2, 1, 6, null, null, null));
        this.trackFileEdit = jTextField2 = new JTextField();
        jPanel3.add((Component)jTextField2, new GridConstraints(1, 1, 1, 1, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        this.openFileButton = jButton = new JButton();
        jButton.setText("Open");
        jPanel3.add((Component)jButton, new GridConstraints(1, 2, 1, 1, 0, 1, 3, 0, null, null, null));
        this.tipsLabel = jLabel3 = new JLabel();
        jLabel3.setText("To simulate device movement, open a GPS track");
        jPanel3.add((Component)jLabel3, new GridConstraints(2, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.replaySpeedLabel = jLabel2 = new JLabel();
        jLabel2.setText("Update interval (s)");
        jPanel3.add((Component)jLabel2, new GridConstraints(3, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        this.replaySpeedEdit = jTextField = new JTextField();
        jPanel3.add((Component)jTextField, new GridConstraints(3, 1, 1, 2, 8, 1, 6, 0, null, new Dimension(150, -1), null));
        Spacer spacer5 = new Spacer();
        jPanel3.add((Component)spacer5, new GridConstraints(0, 0, 1, 1, 0, 2, 1, 6, null, null, null));
        this.enableCheckBox = jCheckBox = new JCheckBox();
        jCheckBox.setSelected(true);
        jCheckBox.setText("Enable virtual location.");
        jPanel.add((Component)jCheckBox, new GridConstraints(0, 0, 1, 1, 8, 0, 3, 0, null, null, null));
        this.errorTips = jLabel = new JLabel();
        jLabel.setText("error");
        jPanel.add((Component)jLabel, new GridConstraints(2, 0, 1, 1, 8, 0, 0, 0, null, null, null));
    }

    public /* synthetic */ JComponent $$$getRootComponent$$$() {
        return this.contentPane;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", "com/huawei/deveco/debugger/explorer/ui/MockLocationDialog", "createActions"));
    }

    private static class RotatedIcon
    implements Icon {
        private final Icon delegateIcon;
        private final double degrees;

        RotatedIcon(Icon icon, double degrees) {
            this.delegateIcon = icon;
            this.degrees = degrees;
        }

        @Override
        public void paintIcon(Component c, Graphics g, int x, int y) {
            if (g instanceof Graphics2D) {
                Graphics gCopy = g.create();
                if (gCopy instanceof Graphics2D) {
                    Graphics2D g2d = (Graphics2D)gCopy;
                    int cX = x + this.getIconWidth() / 2;
                    int cY = y + this.getIconHeight() / 2;
                    g2d.translate(cX, cY);
                    g2d.rotate(Math.toRadians(this.degrees));
                    g2d.translate(-cX, -cY);
                    this.delegateIcon.paintIcon(c, g2d, x, y);
                    g2d.dispose();
                }
            } else {
                this.delegateIcon.paintIcon(c, g, x, y);
            }
        }

        @Override
        public int getIconWidth() {
            return this.delegateIcon.getIconWidth();
        }

        @Override
        public int getIconHeight() {
            return this.delegateIcon.getIconHeight();
        }
    }

    private static class NumberDocumentFilter
    extends DocumentFilter {
        private final int maxDecimal;

        NumberDocumentFilter(int maxDecimal) {
            this.maxDecimal = maxDecimal;
        }

        @Override
        public void insertString(DocumentFilter.FilterBypass fb, int offset, String string, AttributeSet attr) {
            try {
                String newText = fb.getDocument().getText(0, fb.getDocument().getLength()) + string;
                if (this.isValidNumber(newText) && this.isValidDecimal(newText)) {
                    super.insertString(fb, offset, string, attr);
                }
            }
            catch (BadLocationException e) {
                LOG.warn("Bad location", (Throwable)e);
            }
        }

        @Override
        public void replace(DocumentFilter.FilterBypass fb, int offset, int length, String string, AttributeSet attr) {
            try {
                String currentText = fb.getDocument().getText(0, fb.getDocument().getLength());
                String newText = currentText.substring(0, offset) + string + currentText.substring(offset + length);
                if (this.isValidNumber(newText) && this.isValidDecimal(newText)) {
                    super.replace(fb, offset, length, string, attr);
                }
            }
            catch (BadLocationException e) {
                LOG.warn("Bad location", (Throwable)e);
            }
        }

        private boolean isValidNumber(String text) {
            if (text.isEmpty()) {
                return false;
            }
            if (text.equals("-")) {
                return true;
            }
            if (!NUMBER_PATTERN.matcher(text).matches()) {
                return false;
            }
            String stripped = text.replace("-", "").replace("+", "");
            return !stripped.isEmpty();
        }

        private boolean isValidDecimal(String text) {
            if (this.maxDecimal < 0) {
                return true;
            }
            int dotIndex = text.indexOf(46);
            if (dotIndex == -1) {
                return true;
            }
            int decimalPlaces = text.length() - dotIndex - 1;
            return decimalPlaces <= this.maxDecimal;
        }
    }
}


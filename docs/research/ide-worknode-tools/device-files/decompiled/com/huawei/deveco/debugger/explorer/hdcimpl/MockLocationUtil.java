/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.ide.fileTemplates.FileTemplate
 *  com.intellij.ide.fileTemplates.FileTemplateManager
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.hdcimpl;

import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.intellij.ide.fileTemplates.FileTemplate;
import com.intellij.ide.fileTemplates.FileTemplateManager;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.OpenOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.attribute.FileAttribute;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import org.jetbrains.annotations.NotNull;

public class MockLocationUtil {
    private static final Logger LOG = Logger.getInstance(MockLocationUtil.class);
    private static final String MOCK_DIR = "mock";
    private static final String MOCK_FILE_NAME = "mock_location.gpx";
    private static final String MOCK_LOCATION_TEMPLATE = "MockLocation.gpx";
    private static final String SUCCESS_KEYWORD = "successfully";
    private static final String ERROR_PREFIX = "Error:";
    private static final int ERROR_MESSAGE_MAX_LENGTH = 50;
    private static final String REMOTE_TMP_PATH = "/data/local/tmp/";
    private static final String COORDINATE_FORMAT = "%.8f";
    private static final String ALTITUDE_FORMAT = "%.2f";
    private static final String BEARING_FORMAT = "%.2f";
    private static final String CMD_ENABLE_LOCATION_MOCK = "testhelper enable-location-mock";
    private static final String CMD_DISABLE_LOCATION_MOCK = "testhelper disable-location-mock";
    private static final String CMD_SET_MOCKED_LOCATIONS = "testhelper set-mocked-locations";
    private static final String FILE_TRANSFER_SUCCESS = "FileTransfer finish";

    @NotNull
    public static String generateGpxFile(Project project, double latitude, double longitude, double altitude, double bearing) throws IOException {
        File mockDir = MockLocationUtil.getMockDir();
        File gpxFile = new File(mockDir, MOCK_FILE_NAME);
        String gpxContent = MockLocationUtil.getGpxTemplate(project, latitude, longitude, altitude, bearing);
        Files.write(gpxFile.toPath(), gpxContent.getBytes(StandardCharsets.UTF_8), new OpenOption[0]);
        String string = gpxFile.getCanonicalPath();
        if (string == null) {
            MockLocationUtil.$$$reportNull$$$0(0);
        }
        return string;
    }

    @NotNull
    public static String enableLocationMock(DeviceEntry deviceEntry) {
        List result = deviceEntry.execShellCommand(CMD_ENABLE_LOCATION_MOCK).orElse(List.of());
        String output = String.join((CharSequence)"", result);
        LOG.info(String.format("Enable location mock result: %s", output));
        String string = output;
        if (string == null) {
            MockLocationUtil.$$$reportNull$$$0(1);
        }
        return string;
    }

    @NotNull
    public static String disableLocationMock(DeviceEntry deviceEntry) {
        List result = deviceEntry.execShellCommand(CMD_DISABLE_LOCATION_MOCK).orElse(List.of());
        String output = String.join((CharSequence)"", result);
        LOG.info(String.format("Disable location mock result: %s", output));
        String string = output;
        if (string == null) {
            MockLocationUtil.$$$reportNull$$$0(2);
        }
        return string;
    }

    @NotNull
    public static String getGpxFilePath() throws IOException {
        String string = new File(MockLocationUtil.getMockDir(), MOCK_FILE_NAME).getCanonicalPath();
        if (string == null) {
            MockLocationUtil.$$$reportNull$$$0(3);
        }
        return string;
    }

    public static boolean sendGpxFile(DeviceEntry deviceEntry) {
        String localPath;
        try {
            localPath = MockLocationUtil.getGpxFilePath();
        }
        catch (IOException e) {
            LOG.warn("Failed to get GPX file path", (Throwable)e);
            return false;
        }
        String remotePath = "/data/local/tmp/mock_location.gpx";
        List resultList = deviceEntry.sendFile(localPath, remotePath).orElse(List.of());
        String result = String.join((CharSequence)"", resultList);
        if (!result.startsWith(FILE_TRANSFER_SUCCESS)) {
            LOG.warn(String.format("Failed to send GPX file: %s", result));
            return false;
        }
        LOG.info("Sent GPX file");
        return true;
    }

    @NotNull
    public static String setMockedLocations(DeviceEntry deviceEntry) {
        String remotePath = "/data/local/tmp/mock_location.gpx";
        List result = deviceEntry.execShellCommand(String.format(Locale.ENGLISH, "%s %s", CMD_SET_MOCKED_LOCATIONS, remotePath)).orElse(List.of());
        String output = String.join((CharSequence)"", result);
        LOG.info(String.format("Set mocked locations result: %s", output));
        String string = output;
        if (string == null) {
            MockLocationUtil.$$$reportNull$$$0(4);
        }
        return string;
    }

    public static boolean sendTrackFile(DeviceEntry deviceEntry, String localPath) throws IOException {
        Path normalizedPath = Paths.get(localPath, new String[0]).normalize();
        if (!Files.exists(normalizedPath, new LinkOption[0])) {
            throw new IOException(String.format("Track file does not exist: %s", localPath));
        }
        String fileName = normalizedPath.getFileName().toString();
        if (fileName.isEmpty()) {
            throw new IOException(String.format("Invalid track file path: %s", localPath));
        }
        String remotePath = REMOTE_TMP_PATH + fileName;
        List resultList = deviceEntry.sendFile(localPath, remotePath).orElse(List.of());
        String result = String.join((CharSequence)"", resultList);
        if (!result.startsWith(FILE_TRANSFER_SUCCESS)) {
            LOG.warn(String.format("Failed to send track file: %s", result));
            return false;
        }
        LOG.info("Sent track file");
        return true;
    }

    @NotNull
    public static String setMockedLocationsWithSpeed(DeviceEntry deviceEntry, String localPath, int replaySpeed) {
        Path normalizedPath = Paths.get(localPath, new String[0]).normalize();
        String fileName = normalizedPath.getFileName().toString();
        String remotePath = REMOTE_TMP_PATH + fileName;
        List result = deviceEntry.execShellCommand(String.format(Locale.ENGLISH, "%s %s %d", CMD_SET_MOCKED_LOCATIONS, remotePath, replaySpeed)).orElse(List.of());
        String output = String.join((CharSequence)"", result);
        LOG.info(String.format("Set mocked locations with speed result: %s", output));
        String string = output;
        if (string == null) {
            MockLocationUtil.$$$reportNull$$$0(5);
        }
        return string;
    }

    public static boolean isSuccess(String result) {
        return result != null && result.contains(SUCCESS_KEYWORD);
    }

    public static boolean isDeviceOnline(DeviceEntry deviceEntry) {
        return deviceEntry != null && deviceEntry.isOnline();
    }

    @NotNull
    public static String formatErrorMessage(String result) {
        if (result == null || result.isEmpty()) {
            String string = result;
            if (string == null) {
                MockLocationUtil.$$$reportNull$$$0(6);
            }
            return string;
        }
        String errorMessage = result;
        int errorIndex = result.indexOf(ERROR_PREFIX);
        if (errorIndex >= 0) {
            errorMessage = result.substring(errorIndex);
        }
        int maxLength = 50;
        StringBuilder sb = new StringBuilder();
        int count = 0;
        for (int i = 0; i < errorMessage.length(); ++i) {
            char c = errorMessage.charAt(i);
            sb.append(c);
            if (++count < maxLength || c != ' ') continue;
            sb.append("\n");
            count = 0;
        }
        String string = sb.toString();
        if (string == null) {
            MockLocationUtil.$$$reportNull$$$0(7);
        }
        return string;
    }

    @NotNull
    private static String getGpxTemplate(Project project, double latitude, double longitude, double altitude, double bearing) throws IOException {
        String templateText = MockLocationUtil.getTemplateText(project);
        if (templateText.isEmpty()) {
            throw new IOException("Failed to read template: MockLocation.gpx");
        }
        Map<String, String> replacements = Map.of("latitude", String.format(Locale.ENGLISH, COORDINATE_FORMAT, latitude), "longitude", String.format(Locale.ENGLISH, COORDINATE_FORMAT, longitude), "altitude", String.format(Locale.ENGLISH, "%.2f", altitude), "bearing", String.format(Locale.ENGLISH, "%.2f", bearing));
        return MockLocationUtil.replaceTemplateInfo(templateText, replacements);
    }

    @NotNull
    private static String getTemplateText(Project project) throws IOException {
        FileTemplateManager templateManager = FileTemplateManager.getInstance((Project)project);
        FileTemplate fileTemplate = templateManager.getCodeTemplate(MOCK_LOCATION_TEMPLATE);
        String string = fileTemplate.getText(templateManager.getDefaultProperties());
        if (string == null) {
            MockLocationUtil.$$$reportNull$$$0(8);
        }
        return string;
    }

    @NotNull
    private static String replaceTemplateInfo(String templateText, Map<String, String> replacements) {
        if (templateText == null || replacements == null) {
            String string = templateText;
            if (string == null) {
                MockLocationUtil.$$$reportNull$$$0(9);
            }
            return string;
        }
        String result = templateText;
        for (Map.Entry<String, String> entry : replacements.entrySet()) {
            String key = "${" + entry.getKey() + "}";
            if (!result.contains(key)) continue;
            result = result.replace(key, entry.getValue());
        }
        String string = result;
        if (string == null) {
            MockLocationUtil.$$$reportNull$$$0(10);
        }
        return string;
    }

    @NotNull
    private static File getMockDir() throws IOException {
        String systemPath = PathManager.getSystemPath();
        Path mockPath = Paths.get(systemPath, MOCK_DIR);
        if (!Files.exists(mockPath, new LinkOption[0])) {
            Files.createDirectories(mockPath, new FileAttribute[0]);
        }
        File file = mockPath.toFile();
        if (file == null) {
            MockLocationUtil.$$$reportNull$$$0(11);
        }
        return file;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[2];
        objectArray2[0] = "com/huawei/deveco/debugger/explorer/hdcimpl/MockLocationUtil";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "generateGpxFile";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[1] = "enableLocationMock";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[1] = "disableLocationMock";
                break;
            }
            case 3: {
                objectArray = objectArray2;
                objectArray2[1] = "getGpxFilePath";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[1] = "setMockedLocations";
                break;
            }
            case 5: {
                objectArray = objectArray2;
                objectArray2[1] = "setMockedLocationsWithSpeed";
                break;
            }
            case 6: 
            case 7: {
                objectArray = objectArray2;
                objectArray2[1] = "formatErrorMessage";
                break;
            }
            case 8: {
                objectArray = objectArray2;
                objectArray2[1] = "getTemplateText";
                break;
            }
            case 9: 
            case 10: {
                objectArray = objectArray2;
                objectArray2[1] = "replaceTemplateInfo";
                break;
            }
            case 11: {
                objectArray = objectArray2;
                objectArray2[1] = "getMockDir";
                break;
            }
        }
        throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", objectArray));
    }
}


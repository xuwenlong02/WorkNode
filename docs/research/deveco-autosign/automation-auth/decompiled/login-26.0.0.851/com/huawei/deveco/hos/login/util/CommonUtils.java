/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.deveco.common.bean.LoginAccount
 *  com.huawei.deveco.common.country.setting.CountryRegionSetting
 *  com.huawei.deveco.common.privacy.UserAgreement
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.popup.JBPopupFactory
 *  com.intellij.openapi.wm.ex.WindowManagerEx
 *  com.intellij.ui.awt.RelativePoint
 *  com.intellij.util.net.HttpConfigurable
 *  org.apache.commons.io.FilenameUtils
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.hos.login.util;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.common.bean.LoginAccount;
import com.huawei.deveco.common.country.setting.CountryRegionSetting;
import com.huawei.deveco.common.privacy.UserAgreement;
import com.huawei.deveco.hos.login.DevEcoOutput;
import com.huawei.deveco.hos.login.IdeProperties;
import com.huawei.deveco.hos.login.http.HttpHelpDeveco;
import com.huawei.deveco.hos.login.model.AgreementInfo;
import com.huawei.deveco.hos.login.resource.I18nBundle;
import com.huawei.deveco.hos.login.service.HiAiLoginService;
import com.huawei.deveco.hos.login.service.RealNameAuthService;
import com.huawei.deveco.hos.login.ui.LoginPanel;
import com.huawei.deveco.hos.login.util.BaseCommonUtils;
import com.huawei.deveco.hos.login.util.GrsAddress;
import com.huawei.deveco.hos.login.util.TmsUtils;
import com.huawei.deveco.hos.login.util.TokenUtils;
import com.huawei.deveco.hos.login.util.jwtcertified.JwtCertifiedService;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.popup.JBPopupFactory;
import com.intellij.openapi.wm.ex.WindowManagerEx;
import com.intellij.ui.awt.RelativePoint;
import com.intellij.util.net.HttpConfigurable;
import java.awt.Graphics2D;
import java.awt.Point;
import java.awt.Rectangle;
import java.awt.RenderingHints;
import java.awt.Window;
import java.io.Closeable;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.channels.FileChannel;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.attribute.FileAttribute;
import java.util.ArrayList;
import java.util.Calendar;
import java.util.HashMap;
import java.util.Properties;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import javax.swing.JComponent;
import javax.swing.JOptionPane;
import org.apache.commons.io.FilenameUtils;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class CommonUtils
extends BaseCommonUtils {
    private static final Logger LOG = Logger.getInstance(CommonUtils.class);
    private static final String APP_STR = "application";
    private static Pattern sPattern = Pattern.compile("\\s*|\t|\r|\n");

    public static Path getModuleBaseLocalPath(String relativePath) {
        Path basePath = CommonUtils.getCachedBaseLocalPath();
        return Paths.get(basePath.toString(), FilenameUtils.normalize((String)relativePath)).normalize();
    }

    public static HttpHelpDeveco getHttpHelp() {
        HttpConfigurable httpConfigurable = HttpConfigurable.getInstance();
        if (httpConfigurable.USE_HTTP_PROXY) {
            return new HttpHelpDeveco(httpConfigurable.PROXY_HOST, httpConfigurable.PROXY_PORT, httpConfigurable.getProxyLogin(), httpConfigurable.getPlainProxyPassword());
        }
        return new HttpHelpDeveco(null, 0, null, null);
    }

    public static Path getCachedBaseLocalPath() {
        String userHome = System.getProperty("user.home");
        if (userHome == null) {
            return Paths.get(FilenameUtils.normalize((String)System.getProperty("java.io.tmpdir")), new String[0]);
        }
        try {
            Path path = Paths.get(CommonUtils.getBaseDirName(), new String[0]);
            if (!Files.exists(path, new LinkOption[0])) {
                Files.createDirectories(path, new FileAttribute[0]);
            }
            return path;
        }
        catch (IOException e) {
            return Paths.get(FilenameUtils.normalize((String)System.getProperty("java.io.tmpdir")), new String[0]);
        }
    }

    private static String getBaseDirName() {
        Object baseDirName = PathManager.getSystemPath() + File.separator + "kits_caches";
        baseDirName = ((String)baseDirName).replace(" ", "%20");
        return baseDirName;
    }

    public static void closeStream(Closeable closeable) {
        if (closeable != null) {
            try {
                closeable.close();
            }
            catch (IOException var2) {
                LOG.error("close resource error");
            }
        }
    }

    public static boolean compareVersion(@NotNull String v1, @NotNull String v2) {
        if (v1 == null) {
            CommonUtils.$$$reportNull$$$0(0);
        }
        if (v2 == null) {
            CommonUtils.$$$reportNull$$$0(1);
        }
        if (StringUtils.isEmpty((CharSequence)v1) || StringUtils.isEmpty((CharSequence)v2)) {
            return false;
        }
        if (v1.equals(v2)) {
            return false;
        }
        String[] version1Array = v1.split("[._]");
        String[] version2Array = v2.split("[._]");
        int minLen = Math.min(version1Array.length, version2Array.length);
        long diff = 0L;
        try {
            int i;
            for (int index = 0; index < minLen && (diff = Long.parseLong(version1Array[index]) - Long.parseLong(version2Array[index])) == 0L; ++index) {
            }
            if (diff != 0L) {
                return diff > 0L;
            }
            for (i = index; i < version1Array.length; ++i) {
                if (Long.parseLong(version1Array[i]) <= 0L) continue;
                return true;
            }
            for (i = index; i < version2Array.length; ++i) {
                if (Long.parseLong(version2Array[i]) <= 0L) continue;
                return false;
            }
        }
        catch (NumberFormatException e) {
            return false;
        }
        return false;
    }

    public static String getNow() {
        Calendar now = Calendar.getInstance();
        Object hour = String.valueOf(now.get(11));
        Object min = String.valueOf(now.get(12));
        Object sec = String.valueOf(now.get(13));
        hour = ((String)hour).length() == 1 ? "0" + (String)hour : hour;
        min = ((String)min).length() == 1 ? "0" + (String)min : min;
        sec = ((String)sec).length() == 1 ? "0" + (String)sec : sec;
        return " " + (String)hour + ":" + (String)min + ":" + (String)sec + " ";
    }

    public static void threadSleep(long time) {
        try {
            Thread.sleep(time);
        }
        catch (InterruptedException e) {
            LOG.error(e.getMessage());
        }
    }

    public static void threadInterrupt(Thread thread) {
        if (thread != null && !thread.isInterrupted() && Thread.interrupted()) {
            return;
        }
    }

    public static String replaceBlank(String str) {
        String dest = "";
        if (str != null) {
            Matcher matcher = sPattern.matcher(str);
            dest = matcher.replaceAll("");
        }
        return dest;
    }

    public static void setRenderingHint(Graphics2D graphics2D) {
        HashMap<RenderingHints.Key, Object> keyObjectHashMap = new HashMap<RenderingHints.Key, Object>();
        keyObjectHashMap.put(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BILINEAR);
        keyObjectHashMap.put(RenderingHints.KEY_ALPHA_INTERPOLATION, RenderingHints.VALUE_ALPHA_INTERPOLATION_QUALITY);
        keyObjectHashMap.put(RenderingHints.KEY_COLOR_RENDERING, RenderingHints.VALUE_COLOR_RENDER_QUALITY);
        keyObjectHashMap.put(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        keyObjectHashMap.put(RenderingHints.KEY_RENDERING, RenderingHints.VALUE_RENDER_QUALITY);
        keyObjectHashMap.put(RenderingHints.KEY_DITHERING, RenderingHints.VALUE_DITHER_ENABLE);
        graphics2D.setRenderingHints(keyObjectHashMap);
    }

    public static String timeToString(long second) {
        Object times = "";
        if (second > 3600L) {
            long hour = second / 3600L;
            long min = (second - hour * 3600L) / 60L;
            long sec = second - hour * 3600L - min * 60L;
            times = hour + "hour" + min + "min" + sec + "sec";
        } else if (second > 60L) {
            long min = second / 60L;
            long sec = second - min * 60L;
            times = min + "min" + sec + "sec";
        } else {
            long sec = second;
            times = sec + "sec";
        }
        return times;
    }

    public static boolean isNumericOrFloat(String str) {
        int pointNum = 0;
        if (str == null) {
            return false;
        }
        int sz = str.length();
        for (int i = 0; i < sz; ++i) {
            if (!Character.isDigit(str.charAt(i)) && str.charAt(i) != '.') {
                return false;
            }
            if ((i == 0 || i == sz - 1) && str.charAt(i) == '.') {
                return false;
            }
            if (str.charAt(i) != '.') continue;
            ++pointNum;
        }
        return pointNum <= true;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public static long getFileSize(File file) {
        FileChannel fc = null;
        long filesize = 0L;
        if (file != null && file.exists() && file.isFile()) {
            try (FileInputStream fis = new FileInputStream(file);){
                fc = fis.getChannel();
                filesize = fc.size();
            }
            catch (IOException e) {
                try {
                    LOG.error("getFileSize fail:{}", new String[]{e.getMessage()});
                }
                catch (Throwable throwable) {
                    CommonUtils.closeStream(fc);
                    throw throwable;
                }
                CommonUtils.closeStream(fc);
            }
            CommonUtils.closeStream(fc);
        }
        return filesize;
    }

    public static String getRelApplicationPath(String pluginName, boolean shouldExtention) {
        StringBuffer localApplicationPath = new StringBuffer(APP_STR).append(File.separator);
        if (pluginName != null) {
            localApplicationPath.append(pluginName);
            localApplicationPath.append(File.separator);
        }
        localApplicationPath.append(APP_STR);
        if (shouldExtention) {
            localApplicationPath.append(".xml");
        }
        return localApplicationPath.toString();
    }

    public static String readProperty() {
        String string;
        Properties properties = new Properties();
        String path = PathManager.getOptionsPath() + File.separator + "login.properties";
        FileInputStream fis = new FileInputStream(path);
        try {
            properties.load(fis);
            String login = properties.getProperty("loginInfo");
            LoginAccount loginAccount = (LoginAccount)JSON.parseObject((String)login, LoginAccount.class);
            LoginAccount.getInstance().setAccessToken(loginAccount.getAccessToken());
            LoginAccount.getInstance().setHdxhdxwv(loginAccount.getHdxhdxwv());
            LoginAccount.getInstance().setRefreshToken(loginAccount.getRefreshToken());
            LoginAccount.getInstance().setToken(loginAccount.getToken());
            LoginAccount.getInstance().setUserId(loginAccount.getUserId());
            string = loginAccount.getToken();
        }
        catch (Throwable throwable) {
            try {
                try {
                    ((InputStream)fis).close();
                }
                catch (Throwable throwable2) {
                    throwable.addSuppressed(throwable2);
                }
                throw throwable;
            }
            catch (JSONException | IOException e) {
                return "";
            }
        }
        ((InputStream)fis).close();
        return string;
    }

    public static void showProjectDisposedTip() {
        Object[] options = new String[]{I18nBundle.message("AI_MARKET_SURE", new Object[0])};
        JOptionPane.showOptionDialog(null, I18nBundle.message("RESTART_TOOL", new Object[0]), I18nBundle.message("ERROR", new Object[0]), -1, 1, null, options, options[0]);
    }

    public static boolean checkToken(Project project) {
        String token = LoginAccount.getInstance().getToken();
        if (!JwtCertifiedService.getInstance().authentication(token)) {
            TokenUtils.showTokenInvalidDialog(project);
            DevEcoOutput.showWarningActivateDevEcoOutput(project, I18nBundle.message("TOKEN_EXPIRED", new Object[0]));
            return false;
        }
        return true;
    }

    public static String getCountryRegionAboutLogin() {
        if (StringUtils.isNotEmpty((CharSequence)LoginAccount.getInstance().getCountryCode())) {
            return LoginAccount.getInstance().getCountryCode();
        }
        return CountryRegionSetting.getInstance().getUserCountryRegion();
    }

    public static boolean judgmentLogicContinue(Project project) {
        if (!HiAiLoginService.getLoginFlag().booleanValue()) {
            HiAiLoginService hiAILoginService = HiAiLoginService.getInstance(project);
            hiAILoginService.vmallLogin();
            if (!HiAiLoginService.getLoginFlag().booleanValue()) {
                return true;
            }
            if (!LoginAccount.getInstance().isAgree()) {
                return true;
            }
        }
        if (!LoginAccount.getInstance().isAgree()) {
            TmsUtils.getInstance(project).showPrivateDialog();
            if (!LoginAccount.getInstance().isAgree()) {
                return true;
            }
        }
        return false;
    }

    public static boolean judgmentLoginPanel(@Nullable Project project) {
        Window focusWindow = WindowManagerEx.getInstanceEx().getMostRecentFocusedWindow();
        if (focusWindow == null) {
            return CommonUtils.judgmentLogicContinue(project);
        }
        Rectangle rectangle = focusWindow.getBounds();
        LoginPanel loginDialog = new LoginPanel(project);
        ApplicationManager.getApplication().invokeLater(() -> {
            JBPopupFactory.getInstance().createComponentPopupBuilder((JComponent)loginDialog, null).setCancelOnWindowDeactivation(true).createPopup().show(new RelativePoint(new Point(rectangle.width, 54)));
            loginDialog.disposeLoginPanel();
        });
        return loginDialog.login(true);
    }

    public static boolean judgmentLoginPanelNullProject() {
        Window focusWindow = WindowManagerEx.getInstanceEx().getMostRecentFocusedWindow();
        if (focusWindow == null) {
            return CommonUtils.judgmentLogicContinue(null);
        }
        Rectangle rectangle = focusWindow.getBounds();
        LoginPanel loginDialog = new LoginPanel(null);
        JBPopupFactory.getInstance().createComponentPopupBuilder((JComponent)loginDialog, null).setCancelOnWindowDeactivation(true).createPopup().show(new RelativePoint(new Point(rectangle.width, 54)));
        loginDialog.disposeLoginPanel();
        return loginDialog.login(false);
    }

    public static void showRealNameAuth(Project project) {
        RealNameAuthService realNameAuthService = RealNameAuthService.getInstance();
        realNameAuthService.showRealNameAuthDialog(project);
    }

    public static JSONObject getAgrParams() {
        AgreementInfo agreementInfo = new AgreementInfo();
        agreementInfo.setAgrType((short)10612);
        agreementInfo.setBranchId(0);
        agreementInfo.setCountry(UserAgreement.getCountryCode());
        ArrayList<AgreementInfo> agreementInfoList = new ArrayList<AgreementInfo>();
        agreementInfoList.add(agreementInfo);
        JSONArray agreementInfos = new JSONArray();
        for (AgreementInfo agreementInfo1 : agreementInfoList) {
            Short agrType = agreementInfo1.getAgrType();
            String country = agreementInfo1.getCountry();
            Integer branchId = agreementInfo1.getBranchId();
            JSONObject jsonObject = new JSONObject();
            jsonObject.put((Object)"agrType", (Object)agrType);
            jsonObject.put((Object)"country", (Object)country);
            jsonObject.put((Object)"branchId", (Object)branchId);
            agreementInfos.add((Object)jsonObject);
        }
        JSONObject jsonObject = new JSONObject();
        jsonObject.put((Object)"agrInfo", (Object)agreementInfos);
        jsonObject.put((Object)"obtainVersion", (Object)true);
        return jsonObject;
    }

    public static String getAgcUpsRequestUrl() {
        String grsUrl = GrsAddress.AGC_UPS.getGrsAddress();
        if (StringUtils.isEmpty((CharSequence)grsUrl)) {
            LOG.warn("The obtained domain name is empty.");
            return grsUrl;
        }
        return grsUrl + IdeProperties.getProperty("user.team");
    }

    public static JSONObject parseJson(String jsonContent) {
        try {
            return JSONObject.parseObject((String)jsonContent);
        }
        catch (JSONException e) {
            LOG.error("Failed to parse data.");
            return null;
        }
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2 = new Object[3];
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[0] = "v1";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[0] = "v2";
                break;
            }
        }
        objectArray[1] = "com/huawei/deveco/hos/login/util/CommonUtils";
        objectArray[2] = "compareVersion";
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


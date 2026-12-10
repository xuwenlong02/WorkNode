/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.google.common.collect.BiMap
 *  com.google.common.collect.HashBiMap
 *  com.google.common.collect.Maps
 *  com.huawei.codegenie.common.exception.ExceptionCaptureUtil
 *  com.huawei.codegenie.common.login.LoginService
 *  com.huawei.deveco.common.security.encrypt.CryptoKit
 *  com.huawei.deveco.common.security.encrypt.CryptoKitFactory
 *  com.huawei.deveco.common.security.encrypt.KeyManager
 *  com.huawei.deveco.common.security.exception.CryptoException
 *  com.intellij.ide.util.PropertiesComponent
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.components.PersistentStateComponent
 *  com.intellij.openapi.components.Service
 *  com.intellij.openapi.components.Service$Level
 *  com.intellij.openapi.components.State
 *  com.intellij.openapi.components.Storage
 *  com.intellij.util.xmlb.annotations.MapAnnotation
 *  com.intellij.util.xmlb.annotations.Tag
 *  com.intellij.util.xmlb.annotations.Transient
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.continuation;

import com.google.common.collect.BiMap;
import com.google.common.collect.HashBiMap;
import com.google.common.collect.Maps;
import com.huawei.codegenie.common.exception.ExceptionCaptureUtil;
import com.huawei.codegenie.common.login.LoginService;
import com.huawei.codegenie.continuation.model.ContinuationConfig;
import com.huawei.deveco.common.security.encrypt.CryptoKit;
import com.huawei.deveco.common.security.encrypt.CryptoKitFactory;
import com.huawei.deveco.common.security.encrypt.KeyManager;
import com.huawei.deveco.common.security.exception.CryptoException;
import com.intellij.ide.util.PropertiesComponent;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.components.PersistentStateComponent;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.components.State;
import com.intellij.openapi.components.Storage;
import com.intellij.util.xmlb.annotations.MapAnnotation;
import com.intellij.util.xmlb.annotations.Tag;
import com.intellij.util.xmlb.annotations.Transient;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Service(value={Service.Level.APP})
@State(name="CodeGenieCodeContinuationInlineChatSetting", storages={@Storage(value="CodeGenieCodeContinuationInlineChatSetting.xml")})
public final class ContinuationConfigManager
implements PersistentStateComponent<ContinuationConfigManager> {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ContinuationConfigManager.class);
    private static final KeyManager KEY_MANAGER = new KeyManager();
    private static final CryptoKit CRYPTO_KIT = CryptoKitFactory.getInstance((String)"AES-GCM-128");
    @Transient
    private final transient BiMap<String, String> userIdMap = Maps.synchronizedBiMap((BiMap)HashBiMap.create());
    @Tag(value="configs")
    @MapAnnotation(entryTagName="config")
    private final Map<String, ContinuationConfig> configMap = new ConcurrentHashMap<String, ContinuationConfig>();

    public static ContinuationConfigManager getInstance() {
        return (ContinuationConfigManager)ApplicationManager.getApplication().getService(ContinuationConfigManager.class);
    }

    @Nullable
    public static ContinuationConfig getUserConfig() {
        String userId = LoginService.getInstance().getId();
        if (StringUtils.isEmpty((CharSequence)userId)) {
            return null;
        }
        return (ContinuationConfig)ExceptionCaptureUtil.executeWithExceptionHandling(() -> ContinuationConfigManager.getInstance().getUserConfig(userId), null, (String)"load config error");
    }

    public static ContinuationConfig getDefaultConfig() {
        return (ContinuationConfig)ExceptionCaptureUtil.executeWithExceptionHandling(ContinuationConfigManager::loadConfigFromOldVersion, (Object)new ContinuationConfig(), (String)"load old version config error");
    }

    private static ContinuationConfig loadConfigFromOldVersion() {
        ContinuationConfig config = new ContinuationConfig();
        PropertiesComponent component = PropertiesComponent.getInstance();
        Optional.ofNullable(component.getValue("com.huawei.codegenie.spirit.ui.settings.SettingsPanel.codePrompt")).ifPresent(val -> config.setEnable(Boolean.TRUE.toString().equals(val)));
        Optional.ofNullable(component.getValue("com.huawei.codegenie.spirit.ui.settings.SettingsPanel.addToChatOverlaySwitch")).ifPresent(val -> config.setEnableInlineChatTips(config.getEnable() != false && Boolean.FALSE.toString().equals(val)));
        return config;
    }

    @NotNull
    private synchronized ContinuationConfig getUserConfig(@NotNull String userId) {
        if (userId == null) {
            ContinuationConfigManager.$$$reportNull$$$0(0);
        }
        if (this.userIdMap.containsKey((Object)userId)) {
            ContinuationConfig continuationConfig = this.configMap.get(this.userIdMap.get((Object)userId));
            if (continuationConfig == null) {
                ContinuationConfigManager.$$$reportNull$$$0(1);
            }
            return continuationConfig;
        }
        ContinuationConfig config = null;
        for (Map.Entry<String, ContinuationConfig> entry : this.configMap.entrySet()) {
            BiMap inverse;
            String decryptedUserId;
            String encryptedUserId = entry.getKey();
            if (StringUtils.isBlank((CharSequence)encryptedUserId) || StringUtils.isEmpty((CharSequence)(decryptedUserId = Optional.ofNullable((String)(inverse = this.userIdMap.inverse()).get((Object)encryptedUserId)).orElseGet(() -> this.decryptUserId(encryptedUserId))))) continue;
            this.userIdMap.put((Object)decryptedUserId, (Object)encryptedUserId);
            if (!Objects.equals(decryptedUserId, userId)) continue;
            config = entry.getValue();
            break;
        }
        if (config != null) {
            ContinuationConfig continuationConfig = config;
            if (continuationConfig == null) {
                ContinuationConfigManager.$$$reportNull$$$0(2);
            }
            return continuationConfig;
        }
        String encryptedUserId = this.encryptUserId(userId);
        this.userIdMap.put((Object)userId, (Object)encryptedUserId);
        ContinuationConfig continuationConfig = this.configMap.computeIfAbsent(encryptedUserId, key -> ContinuationConfigManager.getDefaultConfig());
        if (continuationConfig == null) {
            ContinuationConfigManager.$$$reportNull$$$0(3);
        }
        return continuationConfig;
    }

    private String decryptUserId(@NotNull String userId) {
        if (userId == null) {
            ContinuationConfigManager.$$$reportNull$$$0(4);
        }
        return (String)ExceptionCaptureUtil.executeWithExceptionHandling(() -> {
            try {
                byte[] key = KEY_MANAGER.readOrCreateKey(PathManager.getConfigPath());
                return CRYPTO_KIT.decryptHex2Str(key, userId);
            }
            catch (CryptoException | IllegalStateException exception) {
                log.warn("decryptUserId failed: {}", (Object)exception.getMessage());
                return null;
            }
        }, null, (String)"decryptUserId failed");
    }

    private String encryptUserId(String userId) {
        try {
            byte[] key = KEY_MANAGER.readOrCreateKey(PathManager.getConfigPath());
            return CRYPTO_KIT.encrypt2Hex(key, userId);
        }
        catch (CryptoException | IllegalStateException exception) {
            log.warn("encryptUserId failed: {}", (Object)exception.getMessage());
            return null;
        }
    }

    @NotNull
    public ContinuationConfigManager getState() {
        ContinuationConfigManager continuationConfigManager = this;
        if (continuationConfigManager == null) {
            ContinuationConfigManager.$$$reportNull$$$0(5);
        }
        return continuationConfigManager;
    }

    public void loadState(@NotNull ContinuationConfigManager manager) {
        if (manager == null) {
            ContinuationConfigManager.$$$reportNull$$$0(6);
        }
        this.configMap.clear();
        this.configMap.putAll(manager.configMap);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 1, 2, 3, 5 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "userId";
                break;
            }
            case 1: 
            case 2: 
            case 3: 
            case 5: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/codegenie/continuation/ContinuationConfigManager";
                break;
            }
            case 6: {
                objectArray2 = objectArray3;
                objectArray3[0] = "manager";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/codegenie/continuation/ContinuationConfigManager";
                break;
            }
            case 1: 
            case 2: 
            case 3: {
                objectArray = objectArray2;
                objectArray2[1] = "getUserConfig";
                break;
            }
            case 5: {
                objectArray = objectArray2;
                objectArray2[1] = "getState";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "getUserConfig";
                break;
            }
            case 1: 
            case 2: 
            case 3: 
            case 5: {
                break;
            }
            case 4: {
                objectArray = objectArray;
                objectArray[2] = "decryptUserId";
                break;
            }
            case 6: {
                objectArray = objectArray;
                objectArray[2] = "loadState";
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 1, 2, 3, 5 -> new IllegalStateException(string);
        };
    }
}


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
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.util.xmlb.XmlSerializerUtil
 *  com.intellij.util.xmlb.annotations.XCollection
 *  com.intellij.util.xmlb.annotations.XCollection$Style
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.ui.history;

import com.huawei.deveco.debugger.explorer.DeviceFileExplorerToolWindowFactory;
import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import com.huawei.deveco.debugger.explorer.ui.history.InputRecord;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.components.PersistentStateComponent;
import com.intellij.openapi.components.Service;
import com.intellij.openapi.components.State;
import com.intellij.openapi.components.Storage;
import com.intellij.openapi.ui.Messages;
import com.intellij.util.xmlb.XmlSerializerUtil;
import com.intellij.util.xmlb.annotations.XCollection;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.jetbrains.annotations.NotNull;

@Service(value={Service.Level.APP})
@State(name="HistoryFavoriteManager", storages={@Storage(value="historyFavoriteManager.xml")})
public final class HistoryFavoriteManager
implements PersistentStateComponent<HistoryFavoriteManager> {
    private static final int MAX_HISTORY = 10;
    private static final int MAX_FAVORITE = 10;
    private List<InputRecord> histories = new ArrayList<InputRecord>();
    private List<InputRecord> favorites = new ArrayList<InputRecord>();

    public static HistoryFavoriteManager getInstance() {
        return (HistoryFavoriteManager)ApplicationManager.getApplication().getService(HistoryFavoriteManager.class);
    }

    public void addHistory(String text) {
        this.histories.removeIf(it -> it.getText().equals(text));
        if (this.favorites.stream().anyMatch(it -> {
            if (it.getText().equals(text)) {
                it.setCreateTime(System.currentTimeMillis());
                return true;
            }
            return false;
        })) {
            return;
        }
        InputRecord record = new InputRecord(text);
        this.histories.add(record);
        this.trim();
    }

    public void addFavorite(String path) {
        this.favorites.removeIf(it -> it.getText().equals(path));
        if (this.favorites.size() >= 10) {
            Messages.showInfoMessage((String)ExplorerMessageBundle.message("favorite.count.limit", new Object[0]), (String)DeviceFileExplorerToolWindowFactory.TOOL_WINDOW_ID);
            return;
        }
        this.histories.removeIf(it -> it.getText().equals(path));
        InputRecord record = new InputRecord(path);
        record.setFavorite(true);
        this.favorites.add(record);
    }

    public void remove(InputRecord record) {
        if (record.isFavorite()) {
            this.favorites.removeIf(it -> it.getText().equals(record.getText()));
        } else {
            this.histories.removeIf(it -> it.getText().equals(record.getText()));
        }
    }

    public void toggleFavorite(InputRecord record) {
        this.favorites.removeIf(it -> it.getText().equals(record.getText()));
        if (!record.isFavorite() && this.favorites.size() >= 10) {
            Messages.showInfoMessage((String)ExplorerMessageBundle.message("favorite.count.limit", new Object[0]), (String)DeviceFileExplorerToolWindowFactory.TOOL_WINDOW_ID);
            return;
        }
        this.histories.removeIf(it -> it.getText().equals(record.getText()));
        if (record.isFavorite()) {
            this.histories.add(record);
            this.trim();
        } else {
            record.setCreateTime(System.currentTimeMillis());
            this.favorites.add(record);
        }
        record.setFavorite(!record.isFavorite());
    }

    public List<InputRecord> getDisplayList() {
        ArrayList<InputRecord> list = new ArrayList<InputRecord>();
        list.addAll(this.favorites.stream().sorted(Comparator.comparing(InputRecord::getCreateTime).reversed()).toList());
        list.addAll(this.histories.stream().sorted(Comparator.comparing(InputRecord::getCreateTime).reversed()).toList());
        return list;
    }

    private void trim() {
        if (this.histories.size() <= 10) {
            return;
        }
        this.histories.sort(Comparator.comparing(InputRecord::getCreateTime));
        while (this.histories.size() > 10) {
            this.histories.removeFirst();
        }
    }

    @XCollection(style=XCollection.Style.v2)
    public List<InputRecord> getHistories() {
        return this.histories;
    }

    public void setHistories(List<InputRecord> histories) {
        this.histories = histories.stream().filter(it -> !it.isFavorite()).collect(Collectors.toMap(InputRecord::getText, Function.identity(), (a, b) -> a.getCreateTime() > b.getCreateTime() ? a : b, LinkedHashMap::new)).values().stream().sorted(Comparator.comparing(InputRecord::getCreateTime).reversed()).limit(10L).collect(Collectors.toCollection(ArrayList::new));
    }

    @XCollection(style=XCollection.Style.v2)
    public List<InputRecord> getFavorites() {
        return this.favorites;
    }

    public void setFavorites(List<InputRecord> favorites) {
        this.favorites = favorites.stream().filter(InputRecord::isFavorite).collect(Collectors.toMap(InputRecord::getText, Function.identity(), (a, b) -> a.getCreateTime() > b.getCreateTime() ? a : b, LinkedHashMap::new)).values().stream().sorted(Comparator.comparing(InputRecord::getCreateTime).reversed()).limit(10L).collect(Collectors.toCollection(ArrayList::new));
    }

    public HistoryFavoriteManager getState() {
        return this;
    }

    public void loadState(@NotNull HistoryFavoriteManager historyFavoriteManager) {
        if (historyFavoriteManager == null) {
            HistoryFavoriteManager.$$$reportNull$$$0(0);
        }
        XmlSerializerUtil.copyBean((Object)historyFavoriteManager, (Object)this);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "historyFavoriteManager", "com/huawei/deveco/debugger/explorer/ui/history/HistoryFavoriteManager", "loadState"));
    }
}


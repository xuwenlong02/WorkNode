/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.icons.AllIcons$Actions
 *  com.intellij.icons.AllIcons$General
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.ui.Messages
 *  com.intellij.openapi.ui.popup.JBPopup
 *  com.intellij.openapi.ui.popup.JBPopupFactory
 *  com.intellij.ui.DocumentAdapter
 *  com.intellij.ui.ScrollPaneFactory
 *  com.intellij.ui.awt.RelativePoint
 *  com.intellij.ui.components.JBList
 *  com.intellij.ui.components.fields.ExtendableTextComponent$Extension
 *  com.intellij.ui.components.fields.ExtendableTextField
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.ui.history;

import com.huawei.deveco.debugger.explorer.DeviceFileExplorerToolWindowFactory;
import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import com.huawei.deveco.debugger.explorer.ui.DeviceFileExplorerEditor;
import com.huawei.deveco.debugger.explorer.ui.MouseOption;
import com.huawei.deveco.debugger.explorer.ui.UIUtils;
import com.huawei.deveco.debugger.explorer.ui.columntree.TreeWrapperPanel;
import com.huawei.deveco.debugger.explorer.ui.history.HistoryCellRenderer;
import com.huawei.deveco.debugger.explorer.ui.history.HistoryFavoriteManager;
import com.huawei.deveco.debugger.explorer.ui.history.InputRecord;
import com.intellij.icons.AllIcons;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.ui.Messages;
import com.intellij.openapi.ui.popup.JBPopup;
import com.intellij.openapi.ui.popup.JBPopupFactory;
import com.intellij.ui.DocumentAdapter;
import com.intellij.ui.ScrollPaneFactory;
import com.intellij.ui.awt.RelativePoint;
import com.intellij.ui.components.JBList;
import com.intellij.ui.components.fields.ExtendableTextComponent;
import com.intellij.ui.components.fields.ExtendableTextField;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.Point;
import java.awt.Rectangle;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.awt.event.MouseListener;
import java.awt.event.MouseMotionAdapter;
import java.awt.event.MouseMotionListener;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import javax.swing.DefaultListModel;
import javax.swing.Icon;
import javax.swing.JComponent;
import javax.swing.JScrollPane;
import javax.swing.ListCellRenderer;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import org.jetbrains.annotations.NotNull;

public class FavoriteHistoryField
extends ExtendableTextField {
    private static final Logger LOG = Logger.getInstance(FavoriteHistoryField.class);
    private static final int TIME_OUT = 10000;
    private final HistoryFavoriteManager manager = HistoryFavoriteManager.getInstance();
    private JBPopup popup;
    private HistoryCellRenderer historyCellRenderer;
    private final JBList<InputRecord> list = new JBList();
    private ExtendableTextComponent.Extension extension;
    private DeviceFileExplorerEditor explorerEditor;
    private TreeWrapperPanel treeWrapperPanel;

    public FavoriteHistoryField(DeviceFileExplorerEditor explorerEditor, TreeWrapperPanel treeWrapperPanel) {
        this.explorerEditor = explorerEditor;
        this.treeWrapperPanel = treeWrapperPanel;
        this.historyCellRenderer = new HistoryCellRenderer();
        this.list.setCellRenderer((ListCellRenderer)this.historyCellRenderer);
        this.createExtensions();
        this.initListeners();
    }

    private void initListeners() {
        this.addActionListener(e -> {
            String text = this.getText().trim();
            if (text.isEmpty()) {
                return;
            }
            UIUtils.runInSingleThreadPool(() -> this.doFindPath(text));
        });
        this.list.setSelectionMode(0);
        this.list.addMouseMotionListener((MouseMotionListener)new MouseMotionAdapter(){

            @Override
            public void mouseMoved(MouseEvent e) {
                int index = FavoriteHistoryField.this.list.locationToIndex(e.getPoint());
                if (FavoriteHistoryField.this.historyCellRenderer.getHoverIndex() != index) {
                    FavoriteHistoryField.this.historyCellRenderer.setHoverIndex(index);
                    FavoriteHistoryField.this.list.repaint();
                }
            }
        });
        this.list.addMouseListener((MouseListener)new MouseAdapter(){

            @Override
            public void mouseExited(MouseEvent e) {
                FavoriteHistoryField.this.historyCellRenderer.setHoverIndex(-1);
                FavoriteHistoryField.this.list.repaint();
            }
        });
        this.installMouseHandler();
    }

    private void createExtensions() {
        this.addExtension(ExtendableTextComponent.Extension.create((Icon)AllIcons.General.ArrowDown, (Icon)AllIcons.General.ArrowDown, (String)"", this::showPopup));
        this.extension = ExtendableTextComponent.Extension.create((Icon)AllIcons.Actions.Close, (Icon)AllIcons.Actions.Close, (String)"", () -> this.setText(""));
        this.getDocument().addDocumentListener((DocumentListener)new DocumentAdapter(){

            protected void textChanged(@NotNull DocumentEvent documentEvent) {
                if (documentEvent == null) {
                    3.$$$reportNull$$$0(0);
                }
                if (FavoriteHistoryField.this.getText().isEmpty()) {
                    FavoriteHistoryField.this.removeExtension(FavoriteHistoryField.this.extension);
                } else {
                    FavoriteHistoryField.this.addExtension(FavoriteHistoryField.this.extension);
                }
            }

            private static /* synthetic */ void $$$reportNull$$$0(int n) {
                throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", "documentEvent", "com/huawei/deveco/debugger/explorer/ui/history/FavoriteHistoryField$3", "textChanged"));
            }
        });
    }

    private void showPopup() {
        this.refreshList();
        JScrollPane pane = ScrollPaneFactory.createScrollPane(this.list);
        pane.setPreferredSize(new Dimension(this.getWidth(), 200));
        this.popup = JBPopupFactory.getInstance().createComponentPopupBuilder((JComponent)pane, this.list).setResizable(false).setMovable(false).setRequestFocus(false).setCancelOnClickOutside(true).createPopup();
        this.popup.show(new RelativePoint((Component)((Object)this), new Point(0, this.getHeight())));
    }

    private void refreshList() {
        DefaultListModel model = new DefaultListModel();
        this.manager.getDisplayList().forEach(model::addElement);
        this.historyCellRenderer.setHoverIndex(-1);
        this.list.setModel(model);
        this.list.updateUI();
        this.list.clearSelection();
    }

    private void installMouseHandler() {
        this.list.addMouseListener((MouseListener)new MouseAdapter(){

            @Override
            public void mouseClicked(MouseEvent e) {
                int index = FavoriteHistoryField.this.list.locationToIndex(e.getPoint());
                if (index < 0) {
                    return;
                }
                InputRecord record = (InputRecord)FavoriteHistoryField.this.list.getModel().getElementAt(index);
                Rectangle rect = FavoriteHistoryField.this.list.getCellBounds(index, index);
                int x = e.getX() - rect.x;
                if (x <= 24) {
                    FavoriteHistoryField.this.manager.toggleFavorite(record);
                    FavoriteHistoryField.this.refreshList();
                    return;
                }
                if (x >= rect.width - 24) {
                    FavoriteHistoryField.this.manager.remove(record);
                    FavoriteHistoryField.this.refreshList();
                    return;
                }
                FavoriteHistoryField.this.setText(record.getText());
                if (FavoriteHistoryField.this.popup != null) {
                    FavoriteHistoryField.this.popup.cancel();
                }
                UIUtils.runInSingleThreadPool(() -> FavoriteHistoryField.this.doFindPath(record.getText()));
            }
        });
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void doFindPath(String path) {
        this.treeWrapperPanel.startLoading();
        Future future = null;
        try {
            String formatPath = path.replace("\\", "/");
            if (formatPath.endsWith("/")) {
                formatPath = formatPath.substring(0, formatPath.length() - 1);
            }
            String finalFormatPath = formatPath;
            future = ApplicationManager.getApplication().executeOnPooledThread(() -> MouseOption.expandPath(finalFormatPath, this.explorerEditor.getFileTree(), this.explorerEditor.getDevice()));
            Boolean find = (Boolean)future.get(10000L, TimeUnit.MILLISECONDS);
            if (find.booleanValue()) {
                this.manager.addHistory(formatPath);
            } else {
                UIUtils.runSyncInUIThread(() -> Messages.showErrorDialog((String)String.format(ExplorerMessageBundle.message("path.not.find", new Object[0]), path), (String)DeviceFileExplorerToolWindowFactory.TOOL_WINDOW_ID));
            }
        }
        catch (InterruptedException | ExecutionException | TimeoutException exception) {
            LOG.warn("expand path fail: ", (Throwable)exception);
            future.cancel(true);
            if (exception instanceof TimeoutException) {
                UIUtils.runSyncInUIThread(() -> Messages.showErrorDialog((String)String.format(ExplorerMessageBundle.message("path.find.timeout", new Object[0]), path), (String)DeviceFileExplorerToolWindowFactory.TOOL_WINDOW_ID));
            }
        }
        finally {
            this.treeWrapperPanel.stopLoading();
        }
    }

    public void addFavorite(String path) {
        this.manager.addFavorite(path);
    }
}


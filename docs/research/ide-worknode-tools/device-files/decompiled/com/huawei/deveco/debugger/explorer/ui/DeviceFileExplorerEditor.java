/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.Disposable
 *  com.intellij.openapi.actionSystem.DataProvider
 *  com.intellij.openapi.actionSystem.PlatformCoreDataKeys
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.Disposer
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.wm.ToolWindow
 *  com.intellij.ui.TreeSpeedSearch
 *  com.intellij.ui.components.JBLabel
 *  com.intellij.uiDesigner.core.GridConstraints
 *  com.intellij.uiDesigner.core.GridLayoutManager
 *  com.intellij.util.ui.JBUI$Borders
 *  com.intellij.util.ui.JBUI$Fonts
 *  com.intellij.util.ui.NamedColorUtil
 *  com.intellij.util.ui.UIUtil
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.huawei.deveco.debugger.explorer.ui;

import com.huawei.deveco.debugger.explorer.CommonConstants;
import com.huawei.deveco.debugger.explorer.ExplorerMessageBundle;
import com.huawei.deveco.debugger.explorer.Icons;
import com.huawei.deveco.debugger.explorer.TraceHelp;
import com.huawei.deveco.debugger.explorer.hdcimpl.DeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.FileEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.NewOhosDeviceEntry;
import com.huawei.deveco.debugger.explorer.hdcimpl.SandboxUtil;
import com.huawei.deveco.debugger.explorer.ui.DeviceComboBox;
import com.huawei.deveco.debugger.explorer.ui.DeviceMonitor;
import com.huawei.deveco.debugger.explorer.ui.FileNodeBuilder;
import com.huawei.deveco.debugger.explorer.ui.LinkNodeRefreshOption;
import com.huawei.deveco.debugger.explorer.ui.ListenerBuilder;
import com.huawei.deveco.debugger.explorer.ui.MockLocationDialog;
import com.huawei.deveco.debugger.explorer.ui.UIUtils;
import com.huawei.deveco.debugger.explorer.ui.columntree.AppendixTreeCellRenderer;
import com.huawei.deveco.debugger.explorer.ui.columntree.ColumnTreeBuilder;
import com.huawei.deveco.debugger.explorer.ui.columntree.NameCellRenderer;
import com.huawei.deveco.debugger.explorer.ui.columntree.TreeWrapperPanel;
import com.huawei.deveco.debugger.explorer.ui.history.FavoriteHistoryField;
import com.intellij.openapi.Disposable;
import com.intellij.openapi.actionSystem.DataProvider;
import com.intellij.openapi.actionSystem.PlatformCoreDataKeys;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.Disposer;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.wm.ToolWindow;
import com.intellij.ui.TreeSpeedSearch;
import com.intellij.ui.components.JBLabel;
import com.intellij.uiDesigner.core.GridConstraints;
import com.intellij.uiDesigner.core.GridLayoutManager;
import com.intellij.util.ui.JBUI;
import com.intellij.util.ui.NamedColorUtil;
import com.intellij.util.ui.UIUtil;
import java.awt.BorderLayout;
import java.awt.Color;
import java.awt.Component;
import java.awt.Font;
import java.awt.Insets;
import java.awt.LayoutManager;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.util.List;
import java.util.ResourceBundle;
import javax.swing.BorderFactory;
import javax.swing.FocusManager;
import javax.swing.JButton;
import javax.swing.JComboBox;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JProgressBar;
import javax.swing.JTable;
import javax.swing.JTree;
import javax.swing.border.Border;
import javax.swing.tree.DefaultMutableTreeNode;
import javax.swing.tree.DefaultTreeModel;
import javax.swing.tree.TreeNode;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

public class DeviceFileExplorerEditor
implements DataProvider,
Disposable {
    private static final Logger LOG = Logger.getInstance(DeviceFileExplorerEditor.class);
    private static final String PACKAGE_NAME = "com.huawei.deveco.debugger.explorer";
    protected DeviceEntry device;
    protected JPanel devicePanel;
    protected DeviceComboBox deviceCombo;
    protected JTree fileTree;
    protected JTable table;
    protected DefaultTreeModel treeModel;
    protected JPanel progressPanel;
    protected Project project;
    protected JProgressBar progressBar;
    protected JButton cancelButton;
    protected JLabel normalView;
    protected JLabel sandboxView;
    protected JLabel sandboxFilterView;
    protected FavoriteHistoryField favoriteHistoryField;
    protected NameCellRenderer nameCellRenderer;
    private TreeWrapperPanel treePanel;
    private JPanel emptyJPanel;
    private JBLabel emptyText;
    private JPanel mainPanel;
    private JPanel deviceSelectedPanel;
    private JLabel mockLocationView;
    private TreeSpeedSearch treeSpeedSearch;
    private final ToolWindow toolWindow;

    public DeviceFileExplorerEditor(Project project, ToolWindow toolWindow) {
        this.project = project;
        this.toolWindow = toolWindow;
        this.$$$setupUI$$$();
        this.mainPanel.setBackground(UIUtil.getTreeBackground());
        this.initNoDevicePanel();
        this.initViewButtons();
        this.normalView.setToolTipText(ExplorerMessageBundle.message("normal_view", new Object[0]));
        this.sandboxView.setToolTipText(ExplorerMessageBundle.message("sandbox_view", new Object[0]));
        this.sandboxFilterView.setToolTipText(ExplorerMessageBundle.message("sandboxfilter_view", new Object[0]));
        this.mockLocationView.setToolTipText(ExplorerMessageBundle.message("mock_location_view", new Object[0]));
        this.treePanel.setVisible(false);
        this.deviceSelectedPanel.setVisible(false);
        this.showNoDeviceScreen(ExplorerMessageBundle.message("empty_device_text", new Object[0]), NamedColorUtil.getInactiveTextColor());
        DeviceMonitor.startDeviceMonitor(this.deviceCombo);
    }

    private void initNoDevicePanel() {
        this.emptyJPanel.setBackground(UIUtil.getTreeBackground());
        this.emptyText.setFont((Font)JBUI.Fonts.label((float)16.0f));
        this.emptyText.setForeground(NamedColorUtil.getInactiveTextColor());
        this.devicePanel.addMouseListener(new MouseAdapter(){

            @Override
            public void mousePressed(MouseEvent e) {
                if (DeviceFileExplorerEditor.this.emptyJPanel.isVisible()) {
                    DeviceFileExplorerEditor.this.devicePanel.requestFocus();
                }
            }
        });
    }

    private void createUIComponents() {
        TreeWrapperPanel build;
        this.deviceCombo = new DeviceComboBox(this);
        this.treeModel = new DefaultTreeModel(FileNodeBuilder.getRootNode(null));
        this.fileTree = new JTree(this.treeModel);
        this.fileTree.setRootVisible(false);
        this.treeSpeedSearch = new TreeSpeedSearch(this.fileTree, path -> {
            DefaultMutableTreeNode node;
            Object patt1$temp;
            Object patt0$temp = path.getLastPathComponent();
            if (patt0$temp instanceof DefaultMutableTreeNode && (patt1$temp = (node = (DefaultMutableTreeNode)patt0$temp).getUserObject()) instanceof FileEntry) {
                FileEntry entry = (FileEntry)patt1$temp;
                return entry.getName();
            }
            return null;
        }, true);
        ColumnTreeBuilder columnTreeBuilder = new ColumnTreeBuilder(this.fileTree);
        this.table = columnTreeBuilder.jTable;
        this.nameCellRenderer = new NameCellRenderer(this.treeSpeedSearch);
        this.treePanel = build = this.createTreePanel(columnTreeBuilder);
        this.favoriteHistoryField = new FavoriteHistoryField(this, build);
        this.fileTree.addTreeWillExpandListener(ListenerBuilder.getTreeWillExpandListener(this));
        this.fileTree.addMouseListener(ListenerBuilder.getTreeMouseAdapter(this));
        this.fileTree.addMouseMotionListener(ListenerBuilder.getTreeMouseAdapter(this));
        this.fileTree.addTreeSelectionListener(ListenerBuilder.getNameTreeSelectionListener(this));
        this.createProgressBar();
        this.createCancelButton();
        Object object = this.fileTree.getModel().getRoot();
        if (object instanceof DefaultMutableTreeNode) {
            DefaultMutableTreeNode node = (DefaultMutableTreeNode)object;
            LinkNodeRefreshOption.queryChildNodeSymbolicLinks(node, this);
        }
    }

    private TreeWrapperPanel createTreePanel(ColumnTreeBuilder columnTreeBuilder) {
        columnTreeBuilder.addColumn(new ColumnTreeBuilder.ColumnBuilder().setName(CommonConstants.NAME_TREE_NAME).setPreferredWidth(600).setMinWidth(20).setHeaderAlignment(10).setRenderer(this.nameCellRenderer)).addColumn(new ColumnTreeBuilder.ColumnBuilder().setName(CommonConstants.PERMISSION_TREE_NAME).setPreferredWidth(190).setMinWidth(20).setHeaderAlignment(10).setRenderer(new AppendixTreeCellRenderer(CommonConstants.PERMISSION_TREE_NAME))).addColumn(new ColumnTreeBuilder.ColumnBuilder().setName(CommonConstants.DATE_TREE_NAME).setPreferredWidth(280).setMinWidth(20).setHeaderAlignment(10).setRenderer(new AppendixTreeCellRenderer(CommonConstants.DATE_TREE_NAME))).addColumn(new ColumnTreeBuilder.ColumnBuilder().setName(CommonConstants.SIZE_TREE_NAME).setPreferredWidth(130).setMinWidth(20).setHeaderAlignment(10).setRenderer(new AppendixTreeCellRenderer(CommonConstants.SIZE_TREE_NAME)));
        return columnTreeBuilder.build();
    }

    private void initViewButtons() {
        this.initNormalViewButton(this);
        this.initSandboxViewButton(this);
        this.initSandboxFilterViewButton(this);
        this.initMockLocationButton(this);
    }

    private void initMockLocationButton(DeviceFileExplorerEditor editor) {
        this.mockLocationView.setIcon(Icons.MOCK_VIEW_SELECTED);
        this.mockLocationView.addMouseListener(new MouseAdapter(){

            @Override
            public void mouseClicked(MouseEvent e) {
                DeviceEntry entry = null;
                Object object = DeviceFileExplorerEditor.this.deviceCombo.getSelectedItem();
                if (object instanceof DeviceEntry) {
                    DeviceEntry selectedEntry;
                    entry = selectedEntry = (DeviceEntry)object;
                }
                if (entry == null) {
                    return;
                }
                TraceHelp.traceOpenMockLocation(DeviceFileExplorerEditor.this.project, System.currentTimeMillis());
                MockLocationDialog dialog = new MockLocationDialog(DeviceFileExplorerEditor.this.project, entry);
                dialog.show();
            }
        });
    }

    private void initSandboxFilterViewButton(DeviceFileExplorerEditor editor) {
        this.sandboxFilterView.setIcon(Icons.SANDBOX_FILTER_VIEW);
        final Runnable changeFileViewTask = () -> {
            TreeNode root = FileNodeBuilder.getFilterRootNode(this.device, this.project);
            UIUtils.runSyncInUIThread(() -> {
                this.favoriteHistoryField.setVisible(false);
                this.treeModel.setRoot(root);
                this.treeModel.reload();
                this.normalView.setIcon(Icons.NORMAL_VIEW);
                this.sandboxView.setIcon(Icons.SANDBOX_VIEW);
                this.sandboxFilterView.setIcon(Icons.SANDBOX_FILTER_SELECTED);
                TraceHelp.traceChangeFileView(this.project, true, System.currentTimeMillis());
            });
        };
        this.sandboxFilterView.addMouseListener(new MouseAdapter(){

            @Override
            public void mouseClicked(MouseEvent e) {
                if (!(DeviceFileExplorerEditor.this.device instanceof NewOhosDeviceEntry) && !SandboxUtil.isSupportFtp(DeviceFileExplorerEditor.this.device)) {
                    UIUtils.infoNotify(List.of(ExplorerMessageBundle.message("current.device.not.support", new Object[0])), DeviceFileExplorerEditor.this.project);
                    return;
                }
                DeviceFileExplorerEditor.this.device.setIsSandboxView(true);
                UIUtils.runInSingleThreadPool(changeFileViewTask);
            }
        });
    }

    private void initSandboxViewButton(DeviceFileExplorerEditor editor) {
        this.sandboxView.setIcon(Icons.SANDBOX_VIEW);
        final Runnable changeFileViewTask = () -> {
            if (!(this.device instanceof NewOhosDeviceEntry) && !SandboxUtil.isSupportFtp(this.device)) {
                UIUtils.infoNotify(List.of(ExplorerMessageBundle.message("current.device.not.support", new Object[0])), this.project);
                return;
            }
            this.device.setIsSandboxView(true);
            DefaultMutableTreeNode root = FileNodeBuilder.getRootNode(this.device);
            UIUtils.runSyncInUIThread(() -> {
                this.treeModel.setRoot(root);
                this.treeModel.reload();
                this.normalView.setIcon(Icons.NORMAL_VIEW);
                this.sandboxView.setIcon(Icons.SANDBOX_VIEW_SELECTED);
                this.sandboxFilterView.setIcon(Icons.SANDBOX_FILTER_VIEW);
                TraceHelp.traceChangeFileView(this.project, true, System.currentTimeMillis());
            });
        };
        this.sandboxView.addMouseListener(new MouseAdapter(){

            @Override
            public void mouseClicked(MouseEvent e) {
                DeviceFileExplorerEditor.this.favoriteHistoryField.setVisible(false);
                UIUtils.runInSingleThreadPool(changeFileViewTask);
            }
        });
    }

    private void initNormalViewButton(DeviceFileExplorerEditor editor) {
        this.normalView.setIcon(Icons.NORMAL_VIEW_SELECTED);
        final Runnable changeFileViewTask = () -> {
            DefaultMutableTreeNode root = FileNodeBuilder.getRootNode(this.device);
            UIUtils.runSyncInUIThread(() -> {
                this.favoriteHistoryField.setText("");
                this.treeModel.setRoot(root);
                this.treeModel.reload();
                LinkNodeRefreshOption.queryChildNodeSymbolicLinks(root, this);
                this.normalView.setIcon(Icons.NORMAL_VIEW_SELECTED);
                this.sandboxView.setIcon(Icons.SANDBOX_VIEW);
                this.sandboxFilterView.setIcon(Icons.SANDBOX_FILTER_VIEW);
                TraceHelp.traceChangeFileView(this.project, false, System.currentTimeMillis());
            });
        };
        this.normalView.addMouseListener(new MouseAdapter(){

            @Override
            public void mouseClicked(MouseEvent e) {
                DeviceFileExplorerEditor.this.favoriteHistoryField.setVisible(true);
                DeviceFileExplorerEditor.this.device.setIsSandboxView(false);
                UIUtils.runInSingleThreadPool(changeFileViewTask);
            }
        });
    }

    protected void deviceChanged() {
        this.updatePanel();
        Object object = this.deviceCombo.getSelectedItem();
        if (!(object instanceof DeviceEntry)) {
            return;
        }
        DeviceEntry deviceEntry = (DeviceEntry)object;
        this.favoriteHistoryField.setText("");
        this.device = deviceEntry;
        this.device.setProject(this.project);
        this.device.setIsSandboxView(false);
        this.normalView.setIcon(Icons.NORMAL_VIEW_SELECTED);
        this.sandboxView.setIcon(Icons.SANDBOX_VIEW);
        this.sandboxFilterView.setIcon(Icons.SANDBOX_FILTER_VIEW);
        UIUtils.runInSingleThreadPool(() -> {
            DefaultMutableTreeNode rootNode = FileNodeBuilder.getRootNode(this.device);
            LinkNodeRefreshOption.queryChildNodeSymbolicLinks(rootNode, this);
            UIUtils.runSyncInUIThread(() -> this.treeModel.setRoot(rootNode));
        });
    }

    private void createCancelButton() {
        this.cancelButton = new JButton(Icons.CANCEL_OPERATION);
        this.cancelButton.setBorder((Border)JBUI.Borders.empty());
        this.cancelButton.addActionListener(ListenerBuilder.getCancelOperationListener(this));
    }

    private void createProgressBar() {
        this.progressBar = new JProgressBar();
    }

    public JPanel getPanel() {
        return this.devicePanel;
    }

    public void updatePanel() {
        if (this.deviceCombo == null || this.emptyJPanel == null || this.treePanel == null) {
            return;
        }
        if (this.deviceCombo.getItemCount() == 0) {
            boolean isFocus = false;
            Component component = FocusManager.getCurrentManager().getFocusOwner();
            if (component != null && component.getClass().getName().startsWith(PACKAGE_NAME)) {
                isFocus = true;
            }
            this.treePanel.setVisible(false);
            this.deviceSelectedPanel.setVisible(false);
            this.showNoDeviceScreen(ExplorerMessageBundle.message("empty_device_text", new Object[0]), NamedColorUtil.getInactiveTextColor());
            if (isFocus) {
                this.devicePanel.requestFocus();
            }
        } else {
            this.emptyJPanel.setVisible(false);
            this.treePanel.setVisible(true);
            this.deviceSelectedPanel.setVisible(true);
        }
    }

    private void showNoDeviceScreen(@NotNull String message, @NotNull Color color) {
        if (message == null) {
            DeviceFileExplorerEditor.$$$reportNull$$$0(0);
        }
        if (color == null) {
            DeviceFileExplorerEditor.$$$reportNull$$$0(1);
        }
        this.emptyText.setForeground(color);
        this.emptyText.setIcon(Icons.DEVICES_LINEUP);
        String htmlText = String.format("<html><div style='text-align: center;'>%s</div></html>", StringUtil.escapeXmlEntities((String)message));
        this.emptyText.setText(htmlText);
        this.emptyJPanel.setVisible(true);
    }

    public JComboBox<DeviceEntry> getDeviceCombo() {
        return this.deviceCombo;
    }

    public JTree getFileTree() {
        return this.fileTree;
    }

    public TreeSpeedSearch getTreeSpeedSearch() {
        return this.treeSpeedSearch;
    }

    @Nullable
    public Object getData(@NotNull String dataId) {
        if (dataId == null) {
            DeviceFileExplorerEditor.$$$reportNull$$$0(2);
        }
        if (PlatformCoreDataKeys.HELP_ID.is(dataId)) {
            return "reference.device.file.explorer";
        }
        return null;
    }

    public void initFileNameTree() {
        DeviceFileExplorerEditor editor = this;
        if (editor.getDeviceCombo() != null && editor.getDeviceCombo().getItemCount() > 0) {
            UIUtils.runInSingleThreadPool(() -> {
                JComboBox<DeviceEntry> editorDeviceCombo = editor.getDeviceCombo();
                DeviceEntry deviceEntry = editorDeviceCombo.getItemAt(UIUtils.getFirstDeviceIndex(this.deviceCombo));
                DefaultMutableTreeNode root = FileNodeBuilder.getRootNode(deviceEntry);
                UIUtils.runSyncInUIThread(() -> {
                    this.treeModel.setRoot(root);
                    this.treeModel.reload();
                });
            });
        }
    }

    public DeviceEntry getDevice() {
        return this.device;
    }

    public void dispose() {
        this.treeModel.setRoot(null);
        if (this.treePanel != null) {
            Disposer.dispose((Disposable)this.treePanel);
        }
    }

    private /* synthetic */ void $$$setupUI$$$() {
        JLabel jLabel;
        JLabel jLabel2;
        JLabel jLabel3;
        JLabel jLabel4;
        JPanel jPanel;
        JBLabel jBLabel;
        JPanel jPanel2;
        JPanel jPanel3;
        JPanel jPanel4;
        JPanel jPanel5;
        this.createUIComponents();
        this.devicePanel = jPanel5 = new JPanel();
        jPanel5.setLayout(new BorderLayout(0, 0));
        this.progressPanel = jPanel4 = new JPanel();
        jPanel4.setLayout(new BorderLayout(0, 0));
        ((Component)jPanel4).setVisible(false);
        jPanel5.add((Component)jPanel4, "South");
        JProgressBar jProgressBar = this.progressBar;
        jPanel4.add((Component)jProgressBar, "Center");
        JButton jButton = this.cancelButton;
        jButton.setText("Cancel");
        jPanel4.add((Component)jButton, "East");
        this.mainPanel = jPanel3 = new JPanel();
        jPanel3.setLayout(new BorderLayout(0, 0));
        jPanel5.add((Component)jPanel3, "Center");
        this.emptyJPanel = jPanel2 = new JPanel();
        jPanel2.setLayout(new BorderLayout(0, 0));
        ((Component)jPanel2).setVisible(false);
        jPanel3.add((Component)jPanel2, "North");
        jPanel2.setBorder(BorderFactory.createTitledBorder(BorderFactory.createEmptyBorder(140, 10, 20, 10), null, 0, 0, null, null));
        this.emptyText = jBLabel = new JBLabel();
        jBLabel.setHorizontalAlignment(0);
        jBLabel.setHorizontalTextPosition(0);
        jBLabel.setIconTextGap(24);
        jBLabel.setVerticalAlignment(1);
        jBLabel.setVerticalTextPosition(3);
        jPanel2.add((Component)jBLabel, "Center");
        TreeWrapperPanel treeWrapperPanel = this.treePanel;
        jPanel3.add((Component)treeWrapperPanel, "Center");
        this.deviceSelectedPanel = jPanel = new JPanel();
        jPanel.setLayout((LayoutManager)new GridLayoutManager(2, 5, new Insets(0, 5, 5, 0), -1, -1, false, false));
        jPanel5.add((Component)jPanel, "North");
        DeviceComboBox deviceComboBox = this.deviceCombo;
        jPanel.add((Component)deviceComboBox, new GridConstraints(0, 4, 1, 1, 0, 1, 3, 3, null, null, null));
        this.normalView = jLabel4 = new JLabel();
        jLabel4.setToolTipText(ResourceBundle.getBundle("messages/ExplorerMessageBundle").getString("normal_view"));
        jPanel.add((Component)jLabel4, new GridConstraints(0, 0, 1, 1, 8, 0, 0, 0, null, null, null));
        this.sandboxView = jLabel3 = new JLabel();
        jLabel3.setToolTipText(ResourceBundle.getBundle("messages/ExplorerMessageBundle").getString("sandbox_view"));
        jPanel.add((Component)jLabel3, new GridConstraints(0, 1, 1, 1, 8, 0, 0, 0, null, null, null));
        this.sandboxFilterView = jLabel2 = new JLabel();
        jLabel2.setText("");
        jLabel2.setToolTipText(ResourceBundle.getBundle("messages/ExplorerMessageBundle").getString("sandboxfilter_view"));
        jPanel.add((Component)jLabel2, new GridConstraints(0, 2, 1, 1, 8, 0, 0, 0, null, null, null));
        FavoriteHistoryField favoriteHistoryField = this.favoriteHistoryField;
        jPanel.add((Component)((Object)favoriteHistoryField), new GridConstraints(1, 0, 1, 5, 0, 3, 7, 3, null, null, null));
        this.mockLocationView = jLabel = new JLabel();
        jLabel.setText("");
        jPanel.add((Component)jLabel, new GridConstraints(0, 3, 1, 1, 8, 0, 0, 0, null, null, null));
    }

    public /* synthetic */ JComponent $$$getRootComponent$$$() {
        return this.devicePanel;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "message";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "color";
                break;
            }
            case 2: {
                objectArray2 = objectArray3;
                objectArray3[0] = "dataId";
                break;
            }
        }
        objectArray2[1] = "com/huawei/deveco/debugger/explorer/ui/DeviceFileExplorerEditor";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "showNoDeviceScreen";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[2] = "getData";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}


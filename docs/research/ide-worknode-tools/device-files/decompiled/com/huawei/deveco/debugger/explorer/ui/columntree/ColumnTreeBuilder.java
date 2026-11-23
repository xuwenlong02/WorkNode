/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.diagnostic.Logger
 *  com.intellij.ui.ColoredTreeCellRenderer
 *  com.intellij.ui.table.JBTable
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.deveco.debugger.explorer.ui.columntree;

import com.huawei.deveco.debugger.explorer.ui.columntree.ColumnLayout;
import com.huawei.deveco.debugger.explorer.ui.columntree.ColumnTreeModelListener;
import com.huawei.deveco.debugger.explorer.ui.columntree.ColumnTreeUI;
import com.huawei.deveco.debugger.explorer.ui.columntree.TreeWrapperPanel;
import com.intellij.openapi.diagnostic.Logger;
import com.intellij.ui.ColoredTreeCellRenderer;
import com.intellij.ui.table.JBTable;
import java.awt.Component;
import java.awt.Dimension;
import java.util.LinkedList;
import java.util.List;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JTable;
import javax.swing.JTree;
import javax.swing.plaf.TreeUI;
import javax.swing.table.DefaultTableCellRenderer;
import javax.swing.table.DefaultTableModel;
import javax.swing.table.TableCellRenderer;
import javax.swing.table.TableColumn;
import javax.swing.table.TableColumnModel;
import javax.swing.table.TableModel;
import javax.swing.tree.TreeCellRenderer;
import org.jetbrains.annotations.NotNull;

public class ColumnTreeBuilder {
    private static final Logger LOG = Logger.getInstance(ColumnTreeBuilder.class);
    public final JTable jTable;
    private final JTree jTree;
    private final ColumnTreeCellRenderer columnTreeCellRenderer;
    private final DefaultTableModel defaultTableModel;
    private List<ColumnBuilder> columnBuilders;

    public ColumnTreeBuilder(@NotNull JTree jTree) {
        if (jTree == null) {
            ColumnTreeBuilder.$$$reportNull$$$0(0);
        }
        this.jTree = jTree;
        this.defaultTableModel = new DefaultTableModel();
        this.jTable = new JBTable((TableModel)this.defaultTableModel);
        this.jTable.setAutoCreateColumnsFromModel(true);
        this.jTable.setShowVerticalLines(false);
        this.jTable.setFocusable(false);
        this.columnTreeCellRenderer = new ColumnTreeCellRenderer(jTree, this.jTable.getColumnModel());
        this.columnBuilders = new LinkedList<ColumnBuilder>();
    }

    public ColumnTreeBuilder addColumn(@NotNull ColumnBuilder column) {
        if (column == null) {
            ColumnTreeBuilder.$$$reportNull$$$0(1);
        }
        this.columnBuilders.add(column);
        return this;
    }

    private void handleTreeAndTable() {
        if (this.columnBuilders.isEmpty()) {
            LOG.warn("columnBuilders is empty.");
        }
        this.jTable.setAutoResizeMode(1);
        for (ColumnBuilder column : this.columnBuilders) {
            column.create(this.defaultTableModel);
        }
        for (int i = 0; i < this.columnBuilders.size(); ++i) {
            ColumnBuilder column;
            column = this.columnBuilders.get(i);
            column.configure(i, this.jTable, this.columnTreeCellRenderer);
        }
        boolean showsRootHandles = this.jTree.getShowsRootHandles();
        this.jTree.setUI((TreeUI)((Object)new ColumnTreeUI(this.jTable)));
        this.jTree.addPropertyChangeListener(evt -> {
            if (evt.getPropertyName().equals("UI") && !(evt.getNewValue() instanceof ColumnTreeUI)) {
                this.jTree.setUI((TreeUI)((Object)new ColumnTreeUI(this.jTable)));
            }
        });
        this.jTree.setShowsRootHandles(showsRootHandles);
        this.jTree.setCellRenderer(this.columnTreeCellRenderer);
        this.jTable.getColumnModel().addColumnModelListener(new ColumnTreeModelListener(this.jTree));
    }

    public TreeWrapperPanel build() {
        this.handleTreeAndTable();
        return new TreeWrapperPanel(this.jTable, this.jTree);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "jTree";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "column";
                break;
            }
        }
        objectArray2[1] = "com/huawei/deveco/debugger/explorer/ui/columntree/ColumnTreeBuilder";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "<init>";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "addColumn";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }

    private static class ColumnTreeCellRenderer
    extends JPanel
    implements TreeCellRenderer {
        public ColumnTreeCellRenderer(JTree tree, TableColumnModel columnModel) {
            super(new ColumnLayout(tree, columnModel));
        }

        @Override
        public Dimension getPreferredSize() {
            Dimension dimension = new Dimension();
            for (int i = 0; i < this.getComponentCount(); ++i) {
                Dimension size = this.getComponent(i).getPreferredSize();
                if (size == null) continue;
                dimension.width += size.width;
                dimension.height = Math.max(dimension.height, size.height);
            }
            return dimension;
        }

        @Override
        public Component getTreeCellRendererComponent(JTree tree, Object value, boolean selected, boolean expanded, boolean leaf, int row, boolean hasFocus) {
            this.setFont(tree.getFont());
            String toolTip = null;
            for (int i = 0; i < this.getComponentCount(); ++i) {
                Dimension dimension;
                ColoredTreeCellRenderer coloredTreeCellRenderer;
                Component c;
                Component component = this.getComponent(i);
                if (component instanceof ColoredTreeCellRenderer && (c = (coloredTreeCellRenderer = (ColoredTreeCellRenderer)component).getTreeCellRendererComponent(tree, value, selected, expanded, leaf, row, hasFocus)) instanceof JComponent) {
                    JComponent jComponent = (JComponent)c;
                    if (toolTip == null) {
                        toolTip = jComponent.getToolTipText();
                    }
                }
                if (i != 0 || (dimension = component.getPreferredSize()) == null) continue;
                tree.putClientProperty("last.tree.width", dimension.width);
            }
            this.setToolTipText(toolTip);
            return this;
        }
    }

    public static class ColumnBuilder {
        private String name;
        private int width;
        private int minimumWidth;
        private int headerAlignment;
        private ColoredTreeCellRenderer renderer;

        public ColumnBuilder setName(@NotNull String name) {
            if (name == null) {
                ColumnBuilder.$$$reportNull$$$0(0);
            }
            this.name = name;
            return this;
        }

        public ColumnBuilder setPreferredWidth(int width) {
            this.width = width;
            return this;
        }

        public ColumnBuilder setHeaderAlignment(int alignment) {
            this.headerAlignment = alignment;
            return this;
        }

        @NotNull
        public ColumnBuilder setMinWidth(int width) {
            this.minimumWidth = width;
            ColumnBuilder columnBuilder = this;
            if (columnBuilder == null) {
                ColumnBuilder.$$$reportNull$$$0(1);
            }
            return columnBuilder;
        }

        public void create(DefaultTableModel model) {
            model.addColumn(this.name);
        }

        private void configure(int index, JTable table, ColumnTreeCellRenderer renderer) {
            TableColumn column = table.getColumnModel().getColumn(index);
            column.setPreferredWidth(this.width);
            column.setMinWidth(this.minimumWidth);
            final TableCellRenderer tableCellRenderer = table.getTableHeader().getDefaultRenderer();
            column.setHeaderRenderer(new DefaultTableCellRenderer(){
                private static final long serialVersionUID = -448704990795103344L;

                @Override
                public Component getTableCellRendererComponent(JTable table, Object value, boolean isSelected, boolean hasFocus, int row, int column) {
                    Component component = tableCellRenderer.getTableCellRendererComponent(table, value, isSelected, hasFocus, row, column);
                    if (component instanceof JLabel) {
                        ((JLabel)component).setHorizontalAlignment(headerAlignment);
                    }
                    return component;
                }
            });
            if (this.renderer == null) {
                return;
            }
            renderer.add((Component)this.renderer);
        }

        public ColumnBuilder setRenderer(@NotNull ColoredTreeCellRenderer renderer) {
            if (renderer == null) {
                ColumnBuilder.$$$reportNull$$$0(2);
            }
            this.renderer = renderer;
            return this;
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            Object[] objectArray;
            Object[] objectArray2;
            Object[] objectArray3 = new Object[switch (n) {
                default -> 3;
                case 1 -> 2;
            }];
            switch (n) {
                default: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "name";
                    break;
                }
                case 1: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "com/huawei/deveco/debugger/explorer/ui/columntree/ColumnTreeBuilder$ColumnBuilder";
                    break;
                }
                case 2: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "renderer";
                    break;
                }
            }
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[1] = "com/huawei/deveco/debugger/explorer/ui/columntree/ColumnTreeBuilder$ColumnBuilder";
                    break;
                }
                case 1: {
                    objectArray = objectArray2;
                    objectArray2[1] = "setMinWidth";
                    break;
                }
            }
            switch (n) {
                default: {
                    objectArray = objectArray;
                    objectArray[2] = "setName";
                    break;
                }
                case 1: {
                    break;
                }
                case 2: {
                    objectArray = objectArray;
                    objectArray[2] = "setRenderer";
                    break;
                }
            }
            String string = String.format(v0, objectArray);
            throw switch (n) {
                default -> new IllegalArgumentException(string);
                case 1 -> new IllegalStateException(string);
            };
        }
    }
}


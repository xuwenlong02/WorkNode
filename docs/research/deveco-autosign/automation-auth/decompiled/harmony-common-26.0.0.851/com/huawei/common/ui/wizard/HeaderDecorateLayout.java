/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.uiDesigner.core.GridConstraints
 *  com.intellij.uiDesigner.core.GridLayoutManager
 *  com.intellij.util.ui.JBUI
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.common.ui.wizard;

import com.huawei.common.ui.binding.ObservableValue;
import com.huawei.common.ui.binding.StringObserveValue;
import com.huawei.common.ui.wizard.DecorateLayout;
import com.huawei.common.ui.wizard.TitleHeaderProperty;
import com.intellij.uiDesigner.core.GridConstraints;
import com.intellij.uiDesigner.core.GridLayoutManager;
import com.intellij.util.ui.JBUI;
import java.awt.BorderLayout;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.Font;
import java.awt.Insets;
import java.awt.LayoutManager;
import java.util.Locale;
import java.util.Objects;
import javax.swing.BorderFactory;
import javax.swing.Icon;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.plaf.FontUIResource;
import javax.swing.text.StyleContext;
import org.jetbrains.annotations.NotNull;

public final class HeaderDecorateLayout
implements DecorateLayout {
    private static final Dimension DEFAULT_MIN_SIZE = JBUI.size((int)400, (int)350);
    private static final Dimension DEFAULT_PREFERRED_SIZE = JBUI.size((int)900, (int)650);
    private JPanel rootPanel;
    private JLabel titleLabel;
    private JPanel centerPanel;
    private JLabel stepIcon;
    private JLabel titleIcon;

    public HeaderDecorateLayout() {
        this.$$$setupUI$$$();
    }

    @Override
    @NotNull
    public JPanel decorate(@NotNull TitleHeaderProperty titleHeader, @NotNull JPanel innerPanel) {
        if (titleHeader == null) {
            HeaderDecorateLayout.$$$reportNull$$$0(0);
        }
        if (innerPanel == null) {
            HeaderDecorateLayout.$$$reportNull$$$0(1);
        }
        Objects.requireNonNull(titleHeader, "titleHeader should not be null");
        StringObserveValue titleObserve = titleHeader.getTitle();
        this.titleLabel.setText((String)titleObserve.get());
        titleObserve.addChangeListener(() -> this.titleLabel.setText((String)titleObserve.get()));
        ObservableValue<Icon> stepIconObserve = titleHeader.getStepIcon();
        this.stepIcon.setIcon(stepIconObserve.get());
        stepIconObserve.addChangeListener(() -> this.stepIcon.setIcon((Icon)stepIconObserve.get()));
        ObservableValue<Icon> titleIconObserve = titleHeader.getTitleIcon();
        this.titleIcon.setIcon(titleIconObserve.get());
        titleIconObserve.addChangeListener(() -> this.titleIcon.setIcon((Icon)titleIconObserve.get()));
        this.centerPanel.add(innerPanel);
        JPanel jPanel = this.rootPanel;
        if (jPanel == null) {
            HeaderDecorateLayout.$$$reportNull$$$0(2);
        }
        return jPanel;
    }

    @Override
    public Dimension getDefaultPreferredSize() {
        return DEFAULT_PREFERRED_SIZE;
    }

    @Override
    public Dimension getDefaultMinSize() {
        return DEFAULT_MIN_SIZE;
    }

    private /* synthetic */ void $$$setupUI$$$() {
        JPanel jPanel;
        JLabel jLabel;
        JLabel jLabel2;
        JLabel jLabel3;
        JPanel jPanel2;
        this.rootPanel = jPanel2 = new JPanel();
        jPanel2.setLayout(new BorderLayout(0, 0));
        JPanel jPanel3 = new JPanel();
        jPanel3.setLayout((LayoutManager)new GridLayoutManager(1, 3, new Insets(0, 8, 8, 8), 16, -1, false, false));
        jPanel2.add((Component)jPanel3, "North");
        jPanel3.setBorder(BorderFactory.createTitledBorder(BorderFactory.createEmptyBorder(20, 0, 10, 10), null, 0, 0, null, null));
        JPanel jPanel4 = new JPanel();
        jPanel4.setLayout((LayoutManager)new GridLayoutManager(1, 1, new Insets(0, 0, 0, 0), -1, -1, false, false));
        jPanel3.add((Component)jPanel4, new GridConstraints(0, 1, 1, 1, 8, 0, 6, 6, null, null, null));
        this.titleLabel = jLabel3 = new JLabel();
        Font font = this.$$$getFont$$$(null, -1, 24, jLabel3.getFont());
        if (font != null) {
            jLabel3.setFont(font);
        }
        jLabel3.setText("(Wizard Title)");
        jPanel4.add((Component)jLabel3, new GridConstraints(0, 0, 1, 1, 8, 0, 6, 6, null, null, null));
        this.stepIcon = jLabel2 = new JLabel();
        jLabel2.setAlignmentX(0.5f);
        jLabel2.setHorizontalAlignment(0);
        jLabel2.setHorizontalTextPosition(0);
        jLabel2.setName("right_icon");
        jLabel2.setText("");
        jPanel3.add((Component)jLabel2, new GridConstraints(0, 2, 1, 1, 4, 0, 0, 0, new Dimension(60, 60), new Dimension(60, 60), new Dimension(60, 60)));
        this.titleIcon = jLabel = new JLabel();
        jLabel.setText("");
        jPanel3.add((Component)jLabel, new GridConstraints(0, 0, 1, 1, 8, 0, 0, 3, null, null, null));
        this.centerPanel = jPanel = new JPanel();
        jPanel.setLayout(new BorderLayout(0, 0));
        jPanel2.add((Component)jPanel, "Center");
        jPanel.setBorder(BorderFactory.createTitledBorder(BorderFactory.createEmptyBorder(0, 24, 24, 24), null, 0, 0, null, null));
    }

    public /* synthetic */ JComponent $$$getRootComponent$$$() {
        return this.rootPanel;
    }

    private /* synthetic */ Font $$$getFont$$$(String string, int n, int n2, Font font) {
        Font font2;
        if (font == null) {
            return null;
        }
        String string2 = string == null ? font.getName() : ((font2 = new Font(string, 0, 10)).canDisplay('a') && font2.canDisplay('1') ? string : font.getName());
        Font font3 = new Font(string2, n >= 0 ? n : font.getStyle(), n2 >= 0 ? n2 : font.getSize());
        boolean bl = System.getProperty("os.name", "").toLowerCase(Locale.ENGLISH).startsWith("mac");
        Font font4 = bl ? new Font(font3.getFamily(), font3.getStyle(), font3.getSize()) : new StyleContext().getFont(font3.getFamily(), font3.getStyle(), font3.getSize());
        return font4 instanceof FontUIResource ? font4 : new FontUIResource(font4);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 3;
            case 2 -> 2;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "titleHeader";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "innerPanel";
                break;
            }
            case 2: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/common/ui/wizard/HeaderDecorateLayout";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/common/ui/wizard/HeaderDecorateLayout";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[1] = "decorate";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray;
                objectArray[2] = "decorate";
                break;
            }
            case 2: {
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalArgumentException(string);
            case 2 -> new IllegalStateException(string);
        };
    }
}


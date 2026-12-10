/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.common.ui.wizard;

import com.huawei.common.ui.wizard.TitleHeaderProperty;
import java.awt.Dimension;
import javax.swing.JPanel;

public interface DecorateLayout {
    public JPanel decorate(TitleHeaderProperty var1, JPanel var2);

    public Dimension getDefaultPreferredSize();

    public Dimension getDefaultMinSize();
}


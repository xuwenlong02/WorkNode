/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.util.text.StringUtil
 */
package com.huawei.common.ui.binding;

import com.huawei.common.ui.binding.ObservableUiComponent;
import com.intellij.openapi.util.text.StringUtil;
import javax.swing.event.DocumentEvent;
import javax.swing.event.DocumentListener;
import javax.swing.text.JTextComponent;

public class TextObservable
extends ObservableUiComponent<String> {
    private final JTextComponent textComponent;

    public TextObservable(JTextComponent component) {
        this.textComponent = component;
        this.textComponent.getDocument().addDocumentListener(new DocumentListener(){

            @Override
            public void insertUpdate(DocumentEvent e) {
                TextObservable.this.onChanged();
            }

            @Override
            public void removeUpdate(DocumentEvent e) {
                TextObservable.this.onChanged();
            }

            @Override
            public void changedUpdate(DocumentEvent e) {
            }
        });
    }

    @Override
    public String get() {
        return this.textComponent.getText();
    }

    @Override
    public void set(String value) {
        if (!StringUtil.equals((CharSequence)value, (CharSequence)this.textComponent.getText())) {
            this.textComponent.setText(value);
        }
    }

    @Override
    public void update(String value) {
        this.textComponent.setText(value);
    }
}


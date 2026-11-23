/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.hos.login.aisdk.adapter;

import java.awt.Cursor;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;

public class HandMouseAdapter
extends MouseAdapter {
    @Override
    public void mouseEntered(MouseEvent event) {
        super.mouseEntered(event);
        Cursor cursor = Cursor.getPredefinedCursor(12);
        if (event.getComponent() != null) {
            event.getComponent().setCursor(cursor);
        }
    }

    @Override
    public void mouseExited(MouseEvent event) {
        super.mouseExited(event);
        Cursor cursor = Cursor.getPredefinedCursor(0);
        if (event.getComponent() != null) {
            event.getComponent().setCursor(cursor);
        }
    }
}


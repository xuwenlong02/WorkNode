/*
 * Decompiled with CFR 0.152.
 */
package com.huawei.deveco.projectmgmt.hos.signature.sign.model;

import com.huawei.deveco.projectmgmt.hos.signature.sign.model.ExtAttribute;
import java.util.List;

public class DeviceProjectUploadRequest {
    private String eventId;
    private String operatorId;
    private String entityType;
    private String entityId;
    private String eventAction;
    private String sourceSystem;
    private String sourceId;
    private List<ExtAttribute> extAttributes;

    public String getEventId() {
        return this.eventId;
    }

    public void setEventId(String eventId) {
        this.eventId = eventId;
    }

    public String getOperatorId() {
        return this.operatorId;
    }

    public void setOperatorId(String operatorId) {
        this.operatorId = operatorId;
    }

    public String getEntityType() {
        return this.entityType;
    }

    public void setEntityType(String entityType) {
        this.entityType = entityType;
    }

    public String getEntityId() {
        return this.entityId;
    }

    public void setEntityId(String entityId) {
        this.entityId = entityId;
    }

    public String getEventAction() {
        return this.eventAction;
    }

    public void setEventAction(String eventAction) {
        this.eventAction = eventAction;
    }

    public String getSourceSystem() {
        return this.sourceSystem;
    }

    public void setSourceSystem(String sourceSystem) {
        this.sourceSystem = sourceSystem;
    }

    public String getSourceId() {
        return this.sourceId;
    }

    public void setSourceId(String sourceId) {
        this.sourceId = sourceId;
    }

    public List<ExtAttribute> getExtAttributes() {
        return this.extAttributes;
    }

    public void setExtAttributes(List<ExtAttribute> extAttributes) {
        this.extAttributes = extAttributes;
    }
}


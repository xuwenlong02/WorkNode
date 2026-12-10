/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.util.ProjectUtils
 *  com.intellij.openapi.options.Configurable
 *  com.intellij.openapi.options.ConfigurableProvider
 *  com.intellij.openapi.project.Project
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.continuation.setting;

import com.huawei.codegenie.common.util.ProjectUtils;
import com.huawei.codegenie.continuation.setting.CodeContinuationConfigurable;
import com.intellij.openapi.options.Configurable;
import com.intellij.openapi.options.ConfigurableProvider;
import com.intellij.openapi.project.Project;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class CodeContinuationConfigProvider
extends ConfigurableProvider {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(CodeContinuationConfigProvider.class);
    private final Project project;

    public CodeContinuationConfigProvider(Project project) {
        this.project = project;
    }

    public Configurable createConfigurable() {
        return new CodeContinuationConfigurable(this.project);
    }

    public boolean canCreateConfigurable() {
        return ProjectUtils.isProjectChinaCountryCode();
    }
}


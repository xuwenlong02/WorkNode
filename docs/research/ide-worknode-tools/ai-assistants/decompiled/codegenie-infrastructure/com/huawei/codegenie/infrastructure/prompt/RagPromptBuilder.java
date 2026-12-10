/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.commons.collections.CollectionUtils
 */
package com.huawei.codegenie.infrastructure.prompt;

import java.util.List;
import java.util.Locale;
import java.util.StringJoiner;
import org.apache.commons.collections.CollectionUtils;

public class RagPromptBuilder {
    public String buildRagContext(List<String> retrievedDocs) {
        if (CollectionUtils.isEmpty(retrievedDocs)) {
            return null;
        }
        StringJoiner joiner = new StringJoiner("\n\n");
        for (int i = 0; i < retrievedDocs.size(); ++i) {
            String docContent = retrievedDocs.get(i);
            joiner.add(String.format(Locale.ROOT, "[Document %d]%n%s%n[End of Document %d]", i + 1, docContent, i + 1));
        }
        return joiner.toString();
    }

    public boolean hasRagContext(List<String> retrievedDocs) {
        return CollectionUtils.isNotEmpty(retrievedDocs);
    }
}


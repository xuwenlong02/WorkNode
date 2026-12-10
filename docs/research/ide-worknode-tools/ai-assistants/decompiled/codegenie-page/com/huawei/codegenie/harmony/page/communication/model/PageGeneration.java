/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 */
package com.huawei.codegenie.harmony.page.communication.model;

import java.util.List;
import lombok.Generated;

public class PageGeneration {
    private String query;
    private boolean isSinglePage;
    private String base64;
    private String domain;
    private List<String> function;
    private boolean forceStart;
    private List<String> historyInput;

    @Generated
    public PageGeneration(String query, boolean isSinglePage, String base64, String domain, List<String> function, boolean forceStart, List<String> historyInput) {
        this.query = query;
        this.isSinglePage = isSinglePage;
        this.base64 = base64;
        this.domain = domain;
        this.function = function;
        this.forceStart = forceStart;
        this.historyInput = historyInput;
    }

    @Generated
    public String getQuery() {
        return this.query;
    }

    @Generated
    public boolean isSinglePage() {
        return this.isSinglePage;
    }

    @Generated
    public String getBase64() {
        return this.base64;
    }

    @Generated
    public String getDomain() {
        return this.domain;
    }

    @Generated
    public List<String> getFunction() {
        return this.function;
    }

    @Generated
    public boolean isForceStart() {
        return this.forceStart;
    }

    @Generated
    public List<String> getHistoryInput() {
        return this.historyInput;
    }

    @Generated
    public void setQuery(String query) {
        this.query = query;
    }

    @Generated
    public void setSinglePage(boolean isSinglePage) {
        this.isSinglePage = isSinglePage;
    }

    @Generated
    public void setBase64(String base64) {
        this.base64 = base64;
    }

    @Generated
    public void setDomain(String domain) {
        this.domain = domain;
    }

    @Generated
    public void setFunction(List<String> function) {
        this.function = function;
    }

    @Generated
    public void setForceStart(boolean forceStart) {
        this.forceStart = forceStart;
    }

    @Generated
    public void setHistoryInput(List<String> historyInput) {
        this.historyInput = historyInput;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof PageGeneration)) {
            return false;
        }
        PageGeneration other = (PageGeneration)o;
        if (!other.canEqual(this)) {
            return false;
        }
        if (this.isSinglePage() != other.isSinglePage()) {
            return false;
        }
        if (this.isForceStart() != other.isForceStart()) {
            return false;
        }
        String this$query = this.getQuery();
        String other$query = other.getQuery();
        if (this$query == null ? other$query != null : !this$query.equals(other$query)) {
            return false;
        }
        String this$base64 = this.getBase64();
        String other$base64 = other.getBase64();
        if (this$base64 == null ? other$base64 != null : !this$base64.equals(other$base64)) {
            return false;
        }
        String this$domain = this.getDomain();
        String other$domain = other.getDomain();
        if (this$domain == null ? other$domain != null : !this$domain.equals(other$domain)) {
            return false;
        }
        List<String> this$function = this.getFunction();
        List<String> other$function = other.getFunction();
        if (this$function == null ? other$function != null : !((Object)this$function).equals(other$function)) {
            return false;
        }
        List<String> this$historyInput = this.getHistoryInput();
        List<String> other$historyInput = other.getHistoryInput();
        return !(this$historyInput == null ? other$historyInput != null : !((Object)this$historyInput).equals(other$historyInput));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof PageGeneration;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        result = result * 59 + (this.isSinglePage() ? 79 : 97);
        result = result * 59 + (this.isForceStart() ? 79 : 97);
        String $query = this.getQuery();
        result = result * 59 + ($query == null ? 43 : $query.hashCode());
        String $base64 = this.getBase64();
        result = result * 59 + ($base64 == null ? 43 : $base64.hashCode());
        String $domain = this.getDomain();
        result = result * 59 + ($domain == null ? 43 : $domain.hashCode());
        List<String> $function = this.getFunction();
        result = result * 59 + ($function == null ? 43 : ((Object)$function).hashCode());
        List<String> $historyInput = this.getHistoryInput();
        result = result * 59 + ($historyInput == null ? 43 : ((Object)$historyInput).hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "PageGeneration(query=" + this.getQuery() + ", isSinglePage=" + this.isSinglePage() + ", base64=" + this.getBase64() + ", domain=" + this.getDomain() + ", function=" + String.valueOf(this.getFunction()) + ", forceStart=" + this.isForceStart() + ", historyInput=" + String.valueOf(this.getHistoryInput()) + ")";
    }
}


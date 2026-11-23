/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  lombok.Generated
 *  org.jetbrains.annotations.NotNull
 */
package com.huawei.codegenie.infrastructure.llm.model.po;

import lombok.Generated;
import org.jetbrains.annotations.NotNull;

public class CloudProviderConfigPo {
    private Integer id;
    @NotNull
    private String provider;
    @NotNull
    private String providerCn;
    @NotNull
    private String protocol;
    @NotNull
    private String url;
    private String recommendModels;

    @Generated
    public static CloudProviderConfigPoBuilder builder() {
        return new CloudProviderConfigPoBuilder();
    }

    @Generated
    public Integer getId() {
        return this.id;
    }

    @NotNull
    @Generated
    public String getProvider() {
        String string = this.provider;
        if (string == null) {
            CloudProviderConfigPo.$$$reportNull$$$0(0);
        }
        return string;
    }

    @NotNull
    @Generated
    public String getProviderCn() {
        String string = this.providerCn;
        if (string == null) {
            CloudProviderConfigPo.$$$reportNull$$$0(1);
        }
        return string;
    }

    @NotNull
    @Generated
    public String getProtocol() {
        String string = this.protocol;
        if (string == null) {
            CloudProviderConfigPo.$$$reportNull$$$0(2);
        }
        return string;
    }

    @NotNull
    @Generated
    public String getUrl() {
        String string = this.url;
        if (string == null) {
            CloudProviderConfigPo.$$$reportNull$$$0(3);
        }
        return string;
    }

    @Generated
    public String getRecommendModels() {
        return this.recommendModels;
    }

    @Generated
    public void setId(Integer id) {
        this.id = id;
    }

    @Generated
    public void setProvider(@NotNull String provider) {
        if (provider == null) {
            CloudProviderConfigPo.$$$reportNull$$$0(4);
        }
        if (provider == null) {
            throw new NullPointerException("provider is marked non-null but is null");
        }
        this.provider = provider;
    }

    @Generated
    public void setProviderCn(@NotNull String providerCn) {
        if (providerCn == null) {
            CloudProviderConfigPo.$$$reportNull$$$0(5);
        }
        if (providerCn == null) {
            throw new NullPointerException("providerCn is marked non-null but is null");
        }
        this.providerCn = providerCn;
    }

    @Generated
    public void setProtocol(@NotNull String protocol) {
        if (protocol == null) {
            CloudProviderConfigPo.$$$reportNull$$$0(6);
        }
        if (protocol == null) {
            throw new NullPointerException("protocol is marked non-null but is null");
        }
        this.protocol = protocol;
    }

    @Generated
    public void setUrl(@NotNull String url) {
        if (url == null) {
            CloudProviderConfigPo.$$$reportNull$$$0(7);
        }
        if (url == null) {
            throw new NullPointerException("url is marked non-null but is null");
        }
        this.url = url;
    }

    @Generated
    public void setRecommendModels(String recommendModels) {
        this.recommendModels = recommendModels;
    }

    @Generated
    public boolean equals(Object o) {
        if (o == this) {
            return true;
        }
        if (!(o instanceof CloudProviderConfigPo)) {
            return false;
        }
        CloudProviderConfigPo other = (CloudProviderConfigPo)o;
        if (!other.canEqual(this)) {
            return false;
        }
        Integer this$id = this.getId();
        Integer other$id = other.getId();
        if (this$id == null ? other$id != null : !((Object)this$id).equals(other$id)) {
            return false;
        }
        String this$provider = this.getProvider();
        String other$provider = other.getProvider();
        if (this$provider == null ? other$provider != null : !this$provider.equals(other$provider)) {
            return false;
        }
        String this$providerCn = this.getProviderCn();
        String other$providerCn = other.getProviderCn();
        if (this$providerCn == null ? other$providerCn != null : !this$providerCn.equals(other$providerCn)) {
            return false;
        }
        String this$protocol = this.getProtocol();
        String other$protocol = other.getProtocol();
        if (this$protocol == null ? other$protocol != null : !this$protocol.equals(other$protocol)) {
            return false;
        }
        String this$url = this.getUrl();
        String other$url = other.getUrl();
        if (this$url == null ? other$url != null : !this$url.equals(other$url)) {
            return false;
        }
        String this$recommendModels = this.getRecommendModels();
        String other$recommendModels = other.getRecommendModels();
        return !(this$recommendModels == null ? other$recommendModels != null : !this$recommendModels.equals(other$recommendModels));
    }

    @Generated
    protected boolean canEqual(Object other) {
        return other instanceof CloudProviderConfigPo;
    }

    @Generated
    public int hashCode() {
        int PRIME = 59;
        int result = 1;
        Integer $id = this.getId();
        result = result * 59 + ($id == null ? 43 : ((Object)$id).hashCode());
        String $provider = this.getProvider();
        result = result * 59 + ($provider == null ? 43 : $provider.hashCode());
        String $providerCn = this.getProviderCn();
        result = result * 59 + ($providerCn == null ? 43 : $providerCn.hashCode());
        String $protocol = this.getProtocol();
        result = result * 59 + ($protocol == null ? 43 : $protocol.hashCode());
        String $url = this.getUrl();
        result = result * 59 + ($url == null ? 43 : $url.hashCode());
        String $recommendModels = this.getRecommendModels();
        result = result * 59 + ($recommendModels == null ? 43 : $recommendModels.hashCode());
        return result;
    }

    @Generated
    public String toString() {
        return "CloudProviderConfigPo(id=" + this.getId() + ", provider=" + this.getProvider() + ", providerCn=" + this.getProviderCn() + ", protocol=" + this.getProtocol() + ", url=" + this.getUrl() + ", recommendModels=" + this.getRecommendModels() + ")";
    }

    @Generated
    public CloudProviderConfigPo() {
    }

    @Generated
    public CloudProviderConfigPo(Integer id, @NotNull String provider, @NotNull String providerCn, @NotNull String protocol, @NotNull String url, String recommendModels) {
        if (provider == null) {
            CloudProviderConfigPo.$$$reportNull$$$0(8);
        }
        if (providerCn == null) {
            CloudProviderConfigPo.$$$reportNull$$$0(9);
        }
        if (protocol == null) {
            CloudProviderConfigPo.$$$reportNull$$$0(10);
        }
        if (url == null) {
            CloudProviderConfigPo.$$$reportNull$$$0(11);
        }
        if (provider == null) {
            throw new NullPointerException("provider is marked non-null but is null");
        }
        if (providerCn == null) {
            throw new NullPointerException("providerCn is marked non-null but is null");
        }
        if (protocol == null) {
            throw new NullPointerException("protocol is marked non-null but is null");
        }
        if (url == null) {
            throw new NullPointerException("url is marked non-null but is null");
        }
        this.id = id;
        this.provider = provider;
        this.providerCn = providerCn;
        this.protocol = protocol;
        this.url = url;
        this.recommendModels = recommendModels;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[switch (n) {
            default -> 2;
            case 4, 5, 6, 7, 8, 9, 10, 11 -> 3;
        }];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "com/huawei/codegenie/infrastructure/llm/model/po/CloudProviderConfigPo";
                break;
            }
            case 4: 
            case 8: {
                objectArray2 = objectArray3;
                objectArray3[0] = "provider";
                break;
            }
            case 5: 
            case 9: {
                objectArray2 = objectArray3;
                objectArray3[0] = "providerCn";
                break;
            }
            case 6: 
            case 10: {
                objectArray2 = objectArray3;
                objectArray3[0] = "protocol";
                break;
            }
            case 7: 
            case 11: {
                objectArray2 = objectArray3;
                objectArray3[0] = "url";
                break;
            }
        }
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[1] = "getProvider";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[1] = "getProviderCn";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[1] = "getProtocol";
                break;
            }
            case 3: {
                objectArray = objectArray2;
                objectArray2[1] = "getUrl";
                break;
            }
            case 4: 
            case 5: 
            case 6: 
            case 7: 
            case 8: 
            case 9: 
            case 10: 
            case 11: {
                objectArray = objectArray2;
                objectArray2[1] = "com/huawei/codegenie/infrastructure/llm/model/po/CloudProviderConfigPo";
                break;
            }
        }
        switch (n) {
            default: {
                break;
            }
            case 4: {
                objectArray = objectArray;
                objectArray[2] = "setProvider";
                break;
            }
            case 5: {
                objectArray = objectArray;
                objectArray[2] = "setProviderCn";
                break;
            }
            case 6: {
                objectArray = objectArray;
                objectArray[2] = "setProtocol";
                break;
            }
            case 7: {
                objectArray = objectArray;
                objectArray[2] = "setUrl";
                break;
            }
            case 8: 
            case 9: 
            case 10: 
            case 11: {
                objectArray = objectArray;
                objectArray[2] = "<init>";
                break;
            }
        }
        String string = String.format(v0, objectArray);
        throw switch (n) {
            default -> new IllegalStateException(string);
            case 4, 5, 6, 7, 8, 9, 10, 11 -> new IllegalArgumentException(string);
        };
    }

    @Generated
    public static class CloudProviderConfigPoBuilder {
        @Generated
        private Integer id;
        @Generated
        private String provider;
        @Generated
        private String providerCn;
        @Generated
        private String protocol;
        @Generated
        private String url;
        @Generated
        private String recommendModels;

        @Generated
        CloudProviderConfigPoBuilder() {
        }

        @Generated
        public CloudProviderConfigPoBuilder id(Integer id) {
            this.id = id;
            return this;
        }

        @Generated
        public CloudProviderConfigPoBuilder provider(@NotNull String provider) {
            if (provider == null) {
                CloudProviderConfigPoBuilder.$$$reportNull$$$0(0);
            }
            if (provider == null) {
                throw new NullPointerException("provider is marked non-null but is null");
            }
            this.provider = provider;
            return this;
        }

        @Generated
        public CloudProviderConfigPoBuilder providerCn(@NotNull String providerCn) {
            if (providerCn == null) {
                CloudProviderConfigPoBuilder.$$$reportNull$$$0(1);
            }
            if (providerCn == null) {
                throw new NullPointerException("providerCn is marked non-null but is null");
            }
            this.providerCn = providerCn;
            return this;
        }

        @Generated
        public CloudProviderConfigPoBuilder protocol(@NotNull String protocol) {
            if (protocol == null) {
                CloudProviderConfigPoBuilder.$$$reportNull$$$0(2);
            }
            if (protocol == null) {
                throw new NullPointerException("protocol is marked non-null but is null");
            }
            this.protocol = protocol;
            return this;
        }

        @Generated
        public CloudProviderConfigPoBuilder url(@NotNull String url) {
            if (url == null) {
                CloudProviderConfigPoBuilder.$$$reportNull$$$0(3);
            }
            if (url == null) {
                throw new NullPointerException("url is marked non-null but is null");
            }
            this.url = url;
            return this;
        }

        @Generated
        public CloudProviderConfigPoBuilder recommendModels(String recommendModels) {
            this.recommendModels = recommendModels;
            return this;
        }

        @Generated
        public CloudProviderConfigPo build() {
            return new CloudProviderConfigPo(this.id, this.provider, this.providerCn, this.protocol, this.url, this.recommendModels);
        }

        @Generated
        public String toString() {
            return "CloudProviderConfigPo.CloudProviderConfigPoBuilder(id=" + this.id + ", provider=" + this.provider + ", providerCn=" + this.providerCn + ", protocol=" + this.protocol + ", url=" + this.url + ", recommendModels=" + this.recommendModels + ")";
        }

        private static /* synthetic */ void $$$reportNull$$$0(int n) {
            Object[] objectArray;
            Object[] objectArray2;
            Object[] objectArray3 = new Object[3];
            switch (n) {
                default: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "provider";
                    break;
                }
                case 1: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "providerCn";
                    break;
                }
                case 2: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "protocol";
                    break;
                }
                case 3: {
                    objectArray2 = objectArray3;
                    objectArray3[0] = "url";
                    break;
                }
            }
            objectArray2[1] = "com/huawei/codegenie/infrastructure/llm/model/po/CloudProviderConfigPo$CloudProviderConfigPoBuilder";
            switch (n) {
                default: {
                    objectArray = objectArray2;
                    objectArray2[2] = "provider";
                    break;
                }
                case 1: {
                    objectArray = objectArray2;
                    objectArray2[2] = "providerCn";
                    break;
                }
                case 2: {
                    objectArray = objectArray2;
                    objectArray2[2] = "protocol";
                    break;
                }
                case 3: {
                    objectArray = objectArray2;
                    objectArray2[2] = "url";
                    break;
                }
            }
            throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
        }
    }
}


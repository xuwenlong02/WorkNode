/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 */
package com.huawei.deveco.rag.controller;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.deveco.rag.common.Response;
import com.huawei.deveco.rag.framework.SingletonContainer;
import com.huawei.deveco.rag.model.dto.request.SimilarDocumentContentRequest;
import com.huawei.deveco.rag.model.dto.response.MostSimilarContent;
import com.huawei.deveco.rag.service.RAGService;
import com.huawei.deveco.rag.utils.JsonUtil;
import com.huawei.deveco.rag.utils.ValidateUtil;
import java.util.List;

public class RAGController {
    public static Response<?> queryMostSimilarContent(JSONObject params) {
        SimilarDocumentContentRequest request = JsonUtil.parseObject(params, SimilarDocumentContentRequest.class);
        ValidateUtil.validate(request);
        List<String> contentList = SingletonContainer.getInstance(RAGService.class, new Object[0]).queryMostSimilarContent(request.getContent(), request.getTopK(), request.getKnowledgeBaseList(), request.getUpperBound());
        return Response.success(new MostSimilarContent(contentList));
    }
}


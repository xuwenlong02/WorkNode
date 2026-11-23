/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  dev.langchain4j.data.message.ChatMessage
 *  dev.langchain4j.data.message.ChatMessageDeserializer
 *  dev.langchain4j.data.message.ChatMessageSerializer
 *  dev.langchain4j.store.memory.chat.ChatMemoryStore
 *  lombok.Generated
 *  org.apache.ibatis.session.SqlSession
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.agent.store;

import com.huawei.codegenie.infrastructure.database.DatabaseManager;
import com.huawei.codegenie.infrastructure.database.MessageContextMapper;
import dev.langchain4j.data.message.ChatMessage;
import dev.langchain4j.data.message.ChatMessageDeserializer;
import dev.langchain4j.data.message.ChatMessageSerializer;
import dev.langchain4j.store.memory.chat.ChatMemoryStore;
import java.util.ArrayList;
import java.util.List;
import lombok.Generated;
import org.apache.ibatis.session.SqlSession;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class PersistentChatMemoryStore
implements ChatMemoryStore {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(PersistentChatMemoryStore.class);
    private static volatile PersistentChatMemoryStore persistentChatMemoryStore = null;

    private PersistentChatMemoryStore() {
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled force condition propagation
     * Lifted jumps to return sites
     */
    public static PersistentChatMemoryStore getInstance() {
        if (persistentChatMemoryStore != null) return persistentChatMemoryStore;
        Class<PersistentChatMemoryStore> clazz = PersistentChatMemoryStore.class;
        synchronized (PersistentChatMemoryStore.class) {
            if (persistentChatMemoryStore != null) return persistentChatMemoryStore;
            persistentChatMemoryStore = new PersistentChatMemoryStore();
            // ** MonitorExit[var0] (shouldn't be in output)
            return persistentChatMemoryStore;
        }
    }

    public void createMessageContextTable() {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            MessageContextMapper mapper = (MessageContextMapper)session.getMapper(MessageContextMapper.class);
            mapper.createMessageContextTable();
            session.commit();
        }
    }

    public List<ChatMessage> getMessages(Object memoryId) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            MessageContextMapper mapper = (MessageContextMapper)session.getMapper(MessageContextMapper.class);
            if (!(memoryId instanceof String)) {
                log.error("Get messages error, invalid memoryId: {}", memoryId);
                ArrayList<ChatMessage> arrayList = new ArrayList<ChatMessage>();
                return arrayList;
            }
            String chatId = (String)memoryId;
            String messagesJson = mapper.getMessagesJsonByChatId(chatId);
            if (messagesJson == null) {
                ArrayList<ChatMessage> arrayList = new ArrayList<ChatMessage>();
                return arrayList;
            }
            List list = ChatMessageDeserializer.messagesFromJson((String)messagesJson);
            return list;
        }
    }

    public void updateMessages(Object memoryId, List<ChatMessage> list) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            MessageContextMapper mapper = (MessageContextMapper)session.getMapper(MessageContextMapper.class);
            String messagesJson = ChatMessageSerializer.messagesToJson(list);
            if (!(memoryId instanceof String)) {
                log.error("Update messages error, invalid memoryId: {}", memoryId);
                return;
            }
            String chatId = (String)memoryId;
            mapper.saveOrUpdateMessageContext(chatId, messagesJson);
            session.commit();
        }
    }

    public void deleteMessages(Object memoryId) {
        try (SqlSession session = DatabaseManager.getInstance().getSqlSession();){
            MessageContextMapper mapper = (MessageContextMapper)session.getMapper(MessageContextMapper.class);
            if (!(memoryId instanceof String)) {
                log.error("Delete messages error, invalid memoryId: {}", memoryId);
                return;
            }
            String chatId = (String)memoryId;
            mapper.deleteMessageContext(chatId);
            session.commit();
        }
    }
}


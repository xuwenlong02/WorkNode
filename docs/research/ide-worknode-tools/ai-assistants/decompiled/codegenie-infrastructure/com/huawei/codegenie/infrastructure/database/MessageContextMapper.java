/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  org.apache.ibatis.annotations.Delete
 *  org.apache.ibatis.annotations.Insert
 *  org.apache.ibatis.annotations.Param
 *  org.apache.ibatis.annotations.Select
 *  org.apache.ibatis.annotations.Update
 */
package com.huawei.codegenie.infrastructure.database;

import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;
import org.apache.ibatis.annotations.Update;

public interface MessageContextMapper {
    @Update(value={"CREATE TABLE IF NOT EXISTS message_context (", "  chat_id TEXT PRIMARY KEY,", "  messages_json TEXT NOT NULL", ")"})
    public void createMessageContextTable();

    @Insert(value={"INSERT INTO message_context (chat_id, messages_json) VALUES (#{chatId}, #{messagesJson})"})
    public int saveMessageContext(@Param(value="chatId") String var1, @Param(value="messagesJson") String var2);

    @Update(value={"UPDATE message_context SET messages_json = #{messagesJson} WHERE chat_id = #{chatId}"})
    public int updateMessageContext(@Param(value="chatId") String var1, @Param(value="messagesJson") String var2);

    @Select(value={"SELECT messages_json FROM message_context WHERE chat_id = #{chatId} LIMIT 1"})
    public String getMessagesJsonByChatId(@Param(value="chatId") String var1);

    @Insert(value={"INSERT INTO message_context (chat_id, messages_json)", "VALUES (#{chatId}, #{messagesJson})", "ON CONFLICT(chat_id) DO UPDATE SET messages_json = #{messagesJson}"})
    public int saveOrUpdateMessageContext(@Param(value="chatId") String var1, @Param(value="messagesJson") String var2);

    @Delete(value={"delete from message_context WHERE chat_id = #{chatId}"})
    public int deleteMessageContext(@Param(value="chatId") String var1);
}


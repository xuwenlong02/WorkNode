/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.collections.ArraysKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.text.Charsets
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 */
package com.google.studiobot.agentsdk.conversations;

import com.google.studiobot.agentsdk.conversations.ConversationStoragePathProvider;
import com.intellij.openapi.project.Project;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.Arrays;
import kotlin.Metadata;
import kotlin.collections.ArraysKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.text.Charsets;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=2, xi=48, d1={"\u0000\u0012\n\u0000\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\u001a\u0014\u0010\u0000\u001a\u00020\u0001*\u00020\u00022\u0006\u0010\u0003\u001a\u00020\u0004H\u0000\u00a8\u0006\u0005"}, d2={"getConversationStorage", "Ljava/nio/file/Path;", "Lcom/intellij/openapi/project/Project;", "pathProvider", "Lcom/google/studiobot/agentsdk/conversations/ConversationStoragePathProvider;", "aiplugin.v2.agent-sdk"})
public final class ConversationManagerImplKt {
    @NotNull
    public static final Path getConversationStorage(@NotNull Project $this$getConversationStorage, @NotNull ConversationStoragePathProvider pathProvider) {
        String string;
        block3: {
            block2: {
                Intrinsics.checkNotNullParameter((Object)$this$getConversationStorage, (String)"<this>");
                Intrinsics.checkNotNullParameter((Object)pathProvider, (String)"pathProvider");
                string = $this$getConversationStorage.getProjectFilePath();
                if (string == null) break block2;
                String path2 = string;
                boolean bl = false;
                MessageDigest messageDigest = MessageDigest.getInstance("SHA-1");
                byte[] byArray = path2.getBytes(Charsets.UTF_8);
                Intrinsics.checkNotNullExpressionValue((Object)byArray, (String)"getBytes(...)");
                byte[] bytes2 = messageDigest.digest(byArray);
                Intrinsics.checkNotNull((Object)bytes2);
                String string2 = ArraysKt.joinToString$default((byte[])bytes2, (CharSequence)"", null, null, (int)0, null, ConversationManagerImplKt::getConversationStorage$lambda$0$0, (int)30, null).substring(10);
                Intrinsics.checkNotNullExpressionValue((Object)string2, (String)"substring(...)");
                string = string2;
                if (string2 != null) break block3;
            }
            String string3 = $this$getConversationStorage.getLocationHash();
            string = string3;
            Intrinsics.checkNotNullExpressionValue((Object)string3, (String)"getLocationHash(...)");
        }
        String hash = string;
        Path path3 = pathProvider.getLocation();
        String string4 = $this$getConversationStorage.getName();
        Intrinsics.checkNotNullExpressionValue((Object)string4, (String)"getName(...)");
        Path path4 = path3.resolve(StringsKt.replace$default((String)string4, (char)' ', (char)'-', (boolean)false, (int)4, null) + "-" + hash);
        Intrinsics.checkNotNullExpressionValue((Object)path4, (String)"resolve(...)");
        return path4;
    }

    private static final CharSequence getConversationStorage$lambda$0$0(byte it) {
        String string = "%02x";
        Object[] objectArray = new Object[]{it};
        String string2 = String.format(string, Arrays.copyOf(objectArray, objectArray.length));
        Intrinsics.checkNotNullExpressionValue((Object)string2, (String)"format(...)");
        return string2;
    }
}


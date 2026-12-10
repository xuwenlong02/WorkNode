/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.intellij.openapi.project.Project
 *  kotlin.Metadata
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.jvm.internal.SourceDebugExtension
 *  org.jetbrains.annotations.NotNull
 */
package com.google.studiobot.agentsdk.permissions;

import com.google.aiplugin.mcp.McpHost;
import com.google.aiplugin.mcp.McpHostKt;
import com.google.studiobot.agentsdk.permissions.McpPermission;
import com.google.studiobot.agentsdk.permissions.Permission;
import com.google.studiobot.agentsdk.permissions.PermissionGroup;
import com.google.studiobot.agentsdk.permissions.PermissionProvider;
import com.google.studiobot.agentsdk.permissions.SharedPermissions;
import com.google.studiobot.datamodel.icons.ToolIconEnum;
import com.intellij.openapi.project.Project;
import io.modelcontextprotocol.kotlin.sdk.client.Client;
import java.util.List;
import kotlin.Metadata;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000\u001c\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0003\n\u0002\u0010 \n\u0002\u0018\u0002\n\u0000\n\u0002\u0018\u0002\n\u0000\u0018\u00002\u00020\u0001B\u0007\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u001c\u0010\u0004\u001a\b\u0012\u0004\u0012\u00020\u00060\u00052\f\u0010\u0007\u001a\b\u0012\u0004\u0012\u00020\b0\u0005H\u0016\u00a8\u0006\t"}, d2={"Lcom/google/studiobot/agentsdk/permissions/BuiltinPermissionProvider;", "Lcom/google/studiobot/agentsdk/permissions/PermissionProvider;", "<init>", "()V", "getPermissionGroups", "", "Lcom/google/studiobot/agentsdk/permissions/PermissionGroup;", "projects", "Lcom/intellij/openapi/project/Project;", "aiplugin.v2.agent-runtime"})
@SourceDebugExtension(value={"SMAP\nPermissionProvider.kt\nKotlin\n*S Kotlin\n*F\n+ 1 PermissionProvider.kt\ncom/google/studiobot/agentsdk/permissions/BuiltinPermissionProvider\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,133:1\n1915#2,2:134\n*S KotlinDebug\n*F\n+ 1 PermissionProvider.kt\ncom/google/studiobot/agentsdk/permissions/BuiltinPermissionProvider\n*L\n116#1:134,2\n*E\n"})
public final class BuiltinPermissionProvider
implements PermissionProvider {
    /*
     * WARNING - void declaration
     */
    @Override
    @NotNull
    public List<PermissionGroup> getPermissionGroups(@NotNull List<? extends Project> projects) {
        void $this$getPermissionGroups_u24lambda_u240;
        Intrinsics.checkNotNullParameter(projects, (String)"projects");
        Object[] objectArray = new PermissionGroup[5];
        objectArray[0] = new PermissionGroup(null, "files", ToolIconEnum.EDIT, 100, "File Permissions", "Set file permissions for agents and tools used by the agent.", SharedPermissions.INSTANCE.getALL_FILE_PERMISSIONS());
        Object object = new Permission[]{SharedPermissions.INSTANCE.getEXECUTE_PERMISSION(), SharedPermissions.INSTANCE.getRUN_SAFE_COMMANDS()};
        objectArray[1] = new PermissionGroup(null, "commands", ToolIconEnum.EXECUTE, 200, "Launching Commands", "Set permissions for executable commands that can be used by the agent in the chat and terminal.", CollectionsKt.listOf((Object[])object));
        object = new Permission[]{SharedPermissions.INSTANCE.getWEB_SEARCH_PERMISSION(), SharedPermissions.INSTANCE.getREAD_URL_PERMISSION()};
        objectArray[2] = new PermissionGroup(null, "network", ToolIconEnum.WEB, 300, "Network", "Set permissions for accessing resources on the network.", CollectionsKt.listOf((Object[])object));
        Object object2 = object = CollectionsKt.createListBuilder();
        String string = "Set permissions for MCP servers. To add or configure server JSON go to <a href=\"mcp\">MCP Servers</a>.";
        String string2 = "Model Context Protocol (MCP)";
        int n = 400;
        ToolIconEnum toolIconEnum = ToolIconEnum.MCP;
        String string3 = "mcp";
        PermissionGroup permissionGroup = null;
        int n2 = 3;
        Object[] objectArray2 = objectArray;
        boolean bl = false;
        $this$getPermissionGroups_u24lambda_u240.add(SharedPermissions.INSTANCE.getUSE_MCP_PERMISSION());
        for (Project project2 : projects) {
            try {
                McpHost host = McpHost.Companion.getInstance(project2);
                Iterable $this$forEach$iv = host.getClients();
                boolean $i$f$forEach = false;
                for (Object element$iv : $this$forEach$iv) {
                    Client client2 = (Client)element$iv;
                    boolean bl2 = false;
                    $this$getPermissionGroups_u24lambda_u240.add(new McpPermission(McpHostKt.id(client2), null, null, null, null, 30, null));
                }
            }
            catch (Throwable throwable) {
            }
        }
        Unit unit = Unit.INSTANCE;
        List list = CollectionsKt.build((List)object);
        String string4 = string;
        String string5 = string2;
        int n3 = n;
        ToolIconEnum toolIconEnum2 = toolIconEnum;
        String string6 = string3;
        PermissionGroup permissionGroup2 = permissionGroup;
        objectArray2[n2] = new PermissionGroup(permissionGroup2, string6, toolIconEnum2, n3, string5, string4, list);
        object = ToolIconEnum.READ;
        object2 = CollectionsKt.listOf((Object)SharedPermissions.INSTANCE.getDEVICE_ACCESS());
        objectArray[4] = new PermissionGroup(null, "other", (ToolIconEnum)((Object)object), 500, "Other", "", (List<? extends Permission>)object2);
        return CollectionsKt.listOf((Object[])objectArray);
    }
}


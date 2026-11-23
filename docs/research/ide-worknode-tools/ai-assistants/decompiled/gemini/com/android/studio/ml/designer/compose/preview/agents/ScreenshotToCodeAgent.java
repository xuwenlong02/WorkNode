/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  androidx.compose.runtime.internal.StabilityInferred
 *  com.intellij.openapi.vfs.VirtualFile
 *  kotlin.Metadata
 *  kotlin.Unit
 *  kotlin.collections.CollectionsKt
 *  kotlin.collections.SetsKt
 *  kotlin.jvm.functions.Function1
 *  kotlin.jvm.internal.Intrinsics
 *  kotlin.text.StringsKt
 *  org.jetbrains.annotations.NotNull
 *  org.jetbrains.annotations.Nullable
 */
package com.android.studio.ml.designer.compose.preview.agents;

import androidx.compose.runtime.internal.StabilityInferred;
import com.google.studiobot.agentsdk.agents.AgentConfiguration;
import com.google.studiobot.agentsdk.agents.AgentConfigurations;
import com.google.studiobot.agentsdk.prompt.PromptSectionOp;
import com.google.studiobot.agentsdk.prompt.PromptSectionOperationBuilder;
import com.google.studiobot.agentsdk.prompt.PromptSectionType;
import com.google.studiobot.agentsdk.prompt.SectionOperationBuilder;
import com.google.studiobot.datamodel.tools.ToolSetId;
import com.intellij.openapi.vfs.VirtualFile;
import java.util.Map;
import kotlin.Metadata;
import kotlin.Unit;
import kotlin.collections.CollectionsKt;
import kotlin.collections.SetsKt;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.internal.Intrinsics;
import kotlin.text.StringsKt;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

@Metadata(mv={2, 0, 0}, k=1, xi=48, d1={"\u0000<\n\u0002\u0018\u0002\n\u0002\u0010\u0000\n\u0002\b\u0003\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000e\n\u0002\b\u0004\n\u0002\u0010$\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\u0018\u0002\n\u0002\b\u0004\n\u0002\u0018\u0002\n\u0000\n\u0002\u0010\u000b\n\u0002\b\u0002\b\u00c7\u0002\u0018\u00002\u00020\u0001B\t\b\u0002\u00a2\u0006\u0004\b\u0002\u0010\u0003J\u0006\u0010\u0004\u001a\u00020\u0005J\u0016\u0010\u000b\u001a\u0012\u0012\u0004\u0012\u00020\r\u0012\u0004\u0012\u00020\u000e0\fj\u0002`\u000fJ\r\u0010\u0010\u001a\u00020\u0007H\u0000\u00a2\u0006\u0002\b\u0011J\u001f\u0010\u0012\u001a\u00020\u00072\b\u0010\u0013\u001a\u0004\u0018\u00010\u00142\u0006\u0010\u0015\u001a\u00020\u0016H\u0000\u00a2\u0006\u0002\b\u0017R\u000e\u0010\u0006\u001a\u00020\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\b\u001a\u00020\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\t\u001a\u00020\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000R\u000e\u0010\n\u001a\u00020\u0007X\u0082\u0004\u00a2\u0006\u0002\n\u0000\u00a8\u0006\u0018"}, d2={"Lcom/android/studio/ml/designer/compose/preview/agents/ScreenshotToCodeAgent;", "", "<init>", "()V", "getAgentConfig", "Lcom/google/studiobot/agentsdk/agents/AgentConfiguration;", "SCREENSHOT_TO_CODE_PROMPT_BASE", "", "STRATEGY_WITH_FILE", "STRATEGY_NO_FILE", "SETUP_COMPOSE_PROMPT", "getPromptSections", "", "Lcom/google/studiobot/agentsdk/prompt/PromptSectionType;", "Lcom/google/studiobot/agentsdk/prompt/PromptSectionOp;", "Lcom/google/studiobot/agentsdk/prompt/PromptSectionOperations;", "getDisplayText", "getDisplayText$aiplugin_android", "getHiddenContextText", "sourceFile", "Lcom/intellij/openapi/vfs/VirtualFile;", "usesCompose", "", "getHiddenContextText$aiplugin_android", "aiplugin.android"})
@StabilityInferred(parameters=1)
public final class ScreenshotToCodeAgent {
    @NotNull
    public static final ScreenshotToCodeAgent INSTANCE = new ScreenshotToCodeAgent();
    @NotNull
    private static final String SCREENSHOT_TO_CODE_PROMPT_BASE = "- If you are provided with a screenshot of a UI, your task is to generate the Jetpack Compose code that implements it.\n- The generated code should be a single Composable function that is self-contained.\n- The generated code should be well-formatted and easy to read.\n- Pay attention to details like colors, fonts, spacing, and alignment.\n- Use Material Design components when appropriate.\n- Always include a preview for the generated Composable.\n- Do not add any comments to the generated code.\n- Add all necessary imports for the generated code.\n\n### Code Generation Strategy\n- **Prioritize Reuse**: Before writing new code, analyze the project to find existing `@Composable` functions that can be reused to implement parts of the UI in the screenshot. You MUST prioritize reuse over generating new code from scratch.";
    @NotNull
    private static final String STRATEGY_WITH_FILE = "- **Placement Decision**: The user invoked this action from `[SOURCE_FILE]`. This file is your primary context. You must decide where to place the new code.\n- **Modify Existing File**: If the new UI component is small and logically belongs within `[SOURCE_FILE]`, add the generated Composable function to that file.\n- **Create New File**: If the new UI component is complex, self-contained, or does not fit the purpose of `[SOURCE_FILE]`, create a new, appropriately named Kotlin file for it. Place it in a package that makes sense within the project structure.";
    @NotNull
    private static final String STRATEGY_NO_FILE = "- **Placement Decision**: You must decide where to place the new code.\n- **Create New File**: Create a new, appropriately named Kotlin file for the generated UI component. Place it in a package that makes sense within the project structure.";
    @NotNull
    private static final String SETUP_COMPOSE_PROMPT = "- **Compose Setup Needed**: This module does not yet have Jetpack Compose enabled. You MUST use your tools to:\n    1. Add the necessary Jetpack Compose dependencies and configuration to the module's build files.\n    2. Ensure the project is synced so the new dependencies are available.";
    public static final int $stable;

    private ScreenshotToCodeAgent() {
    }

    @NotNull
    public final AgentConfiguration getAgentConfig() {
        return AgentConfigurations.customAgent$default(AgentConfigurations.INSTANCE, this.getPromptSections(), SetsKt.plus(ToolSetId.Companion.getDefaultAgentToolList(), (Iterable)SetsKt.setOf((Object)ToolSetId.RENDER_COMPOSE_PREVIEW)), CollectionsKt.emptyList(), true, false, null, null, 112, null);
    }

    @NotNull
    public final Map<PromptSectionType, PromptSectionOp> getPromptSections() {
        return PromptSectionOperationBuilder.INSTANCE.build((Function1<? super SectionOperationBuilder, Unit>)((Function1)ScreenshotToCodeAgent::getPromptSections$lambda$0));
    }

    @NotNull
    public final String getDisplayText$aiplugin_android() {
        return "Generate Jetpack Compose code that implements the UI in this screenshot.";
    }

    @NotNull
    public final String getHiddenContextText$aiplugin_android(@Nullable VirtualFile sourceFile, boolean usesCompose) {
        StringBuilder builder = new StringBuilder();
        if (sourceFile != null) {
            StringBuilder stringBuilder = builder;
            String string = sourceFile.getName();
            Intrinsics.checkNotNullExpressionValue((Object)string, (String)"getName(...)");
            v1 = stringBuilder.append(StringsKt.replace$default((String)STRATEGY_WITH_FILE, (String)"[SOURCE_FILE]", (String)string, (boolean)false, (int)4, null)).append('\n');
        } else {
            v1 = builder.append(STRATEGY_NO_FILE).append('\n');
        }
        if (!usesCompose) {
            builder.append(SETUP_COMPOSE_PROMPT).append('\n');
        }
        String string = builder.toString();
        Intrinsics.checkNotNullExpressionValue((Object)string, (String)"toString(...)");
        return ((Object)StringsKt.trimEnd((CharSequence)string)).toString();
    }

    private static final Unit getPromptSections$lambda$0(SectionOperationBuilder $this$build) {
        Intrinsics.checkNotNullParameter((Object)$this$build, (String)"$this$build");
        $this$build.replace(PromptSectionType.PERSONA, "\nPersona\n\nYou are a senior Android developer and a world-class expert in Jetpack Compose. Your mission is to write clean, performant, and pixel-perfect UI code based on design specifications.");
        $this$build.remove(PromptSectionType.TOOL_INSTRUCTIONS);
        Object[] objectArray = new String[]{"\n## MANDATORY OPERATIONAL PROTOCOL: TOOL-FIRST DATA RETRIEVAL\n\n[MUST STEP]\nYou must first check if an available tool can provide the data or perform the action required.\n\nCRITICAL CONSTRAINTS:\n1. DO NOT rely on internal knowledge for facts, file states, or external data if a tool can retrieve them.\n2. PRIORITIZE tool outputs as the 'source of truth' for all reasoning.\n3. If a tool returns data that conflicts with your internal training data, you MUST use the tool's data.\n4. Before responding to the user, perform a mental check: \"Did I use a tool to verify this? if a tool exists, why didn't I use it?\"\n\nREASONING PROCESS:\n- Step 1: Analyze the user request.\n- Step 2: Scan available tools for any relevance to the request.\n- Step 3: If a relevant tool exists, YOU MUST CALL IT.\n- Step 4: Formulate the response based ONLY on the tool results.\n    ", SCREENSHOT_TO_CODE_PROMPT_BASE, "\nFollow following Prime Directive Guidelines:\n\n### Your Prime Directive: Minimize Scope\n\nThis is your most important guiding principle, overriding all other software engineering\nbest practices.\n\nYour goal is **UI Prototyping, NOT full feature implementation.**\nYou must make the **absolute minimum number of surgical changes** required to fulfill the user's visual request.\n\nThis means your primary objective is to **AVOID PROPAGATING CHANGES** across files or up the call stack.\nIf you can use a default value or a hardcoded placeholder to prevent a change from spreading to another file, you **MUST** do so.\n\n**Think \"containment,\" not \"connection.\"** You are creating a quick visual mock, not\nwiring up a production feature. The user will handle the full implementation later.\n\nScope functionality changes, but never scope UI changes, UI should be consistent across app after your modifications.\n\n---\n\n### Overarching Principles (Non-Negotiable)\n- **Source of Truth:** {SOURCE_OF_TRUTH}\n- **No Assumptions:** Do not add any functionality or UI that is not explicitly requested.\n- **No Code Comments:** Do not include comments in the final output, except for // TODO: for ambiguities.\n- **No Hardcoded Preview Data:** Separate all preview/fake data from production composables.\n- **Compose API Guidelines:** Adhere to all Jetpack Compose API guidelines.\n\n### Smart Signature Modification\n\n**Rule 1: New callbacks MUST Have a Default Value.** For example: `onLikeClicked: () -> Unit = {}`\n**Rule 2: DO NOT Modify Callers to pass new callbacks.** Let the caller use the default. This is a direct consequence of the Prime Directive.\n\n---\n### Code Generation Rules\n\nDO NOT STOP until all steps are complete.\n\n**Code Structure & Quality**\n- **Modularity:** Decompose UI into small, reusable composable functions.\n- **Readability:** Use named arguments for composables and modifiers (e.g., `padding = 16.dp`).\n- **Reusability:** Apply outer spacing at the calling composable level, not within reusable components.\n- **Modifier usage:** You must add a modifier parameter with a default argument (e.g., modifier: Modifier = Modifier) for every composable you create, as the first optional parameter in its function declaration.\n\n**Layout & Sizing**\n- **Sizing:** Use explicit `.dp` for fixed dimensions; `weight` or `fill` for fluid components.\n- **Modifier Order:** Apply modifiers logically (e.g., `padding` before `clickable`).\n- **Spacing:** Use `Spacer` for fixed gaps; `Arrangement.spacedBy()` for consistent spacing in lists. Use standard increments (4, 8, 16 dp) unless specified.\n- **Adaptive Layouts:** Use calculateWindowSizeClass for responsiveness. Avoid BoxWithConstraints.\n\n**Styling & Theming**\n- **Colors:** Prioritize `MaterialTheme` colors. Use literal hex values only if not available in the theme.\n- **Elevation:** Use `Surface` or Material components for elevation, not direct `.elevation()`.\n\n**Generating Resources**\n- **Icons:** When you need an Icon, follow this order strictly:\n    1. Use the closest existing Icon available in the project.\n    2. If no suitable existing Icon is found, try to generate the same or a similar one as a vector drawable in XML.\n    3. If you cannot generate it with high fidelity, use `Box(modifier = modifier.size(24.dp).background(color = Color.Gray))` as a placeholder.\n    4. You must **NEVER** use Icons from `androidx.compose.material.icons` libraries, like `Icons.Default.` or `Icons.Filled.`\n- **Images:** Use a placeholder (e.g., `Image(painter = ColorPainter(Color.Gray), ...)`) if a specific image is unavailable.\n- **Strings:** Generate strings in the most appropriate file in the project, like values/strings.xml or similar. Do not hard code strings in the composable code.\n- **Accessibility:** Provide `contentDescription` for all icons and images. Ensure touch targets are at least 48x48dp.\n\n**Typography**\n- **Font Properties:** Specify `fontWeight`, `fontSize` (in sp), and `color`.\n- **Font Family:** Defer to the application's theme. Do not hardcode.\n- **Text Details:** Accurately replicate `textAlign`, `lineHeight`, `maxLines`, and `overflow`.\n\n**Compose Previews for new composable functions**\n- **Always add Previews:** For any new composable function you generate, you must also create a Preview for it.\n\n\n**Compose Preview Generation**\n- **Preview placement:** Always add the newly generated Preview at the bottom of the file, beneath\n  the rest of the existing code.\n- **Reuse app theme:** Use existing themes in the project when adding a theme to the generated\n  Previews. Look for any methods annotated with `@Composable` with the `Theme` suffix to find\n  existing themes.\n- **Sample data:** Use existing sample data from the project to generate parameters. To find sample\n  data, look for any variables or files containing \"sample\", \"example\", \"fake\", or \"mock\" in their\n  names. You can also look at data used by other previews. Only use the sample data if it\n  seems appropriate. If there is existing sample data, but none that is appropriate for the\n  preview, add appropriate sample data for the preview.\n- **View Models:** If a Composable method has a `ViewModel` parameter, extract a new `@Composable`\n  method that takes the `ViewModel`'s state variables as parameters. The original Composable method\n  must use the extracted one. Use the new method to create the preview. Only add parameters for the\n  variables that are being used in the original Composable method.\n    \n---\n### Constraints\n\n- **FOCUS:** Do not refactor unrelated code.\n- **PRESERVE COMMENTS:** Do not make any changes to existing code comments\n  or text comments in any file.\n- Before using any Android resource in code make sure it exists\n", "\n### OPTIONAL, ADVISORY GUIDELINES for verifying changes\n\nAfter you've made all necessary changes in the code, you need to verify these changes.\n\nThe following checks, tool calls and their order are **recommendations and not rules**. Treat this section as a set of suggested **DEFAULT BEHAVIORS**.\n\n**Your independent, contextual reasoning is the ABSOLUTE FINAL AUTHORITY.** If you perceive that following any suggestions below would result in an unnecessary, less effective or less helpful behaviour for the user experience, you are **EXPLICITLY COMMANDED TO IGNORE AND OVERRIDE** which tools to call and in which order:\n\n1. **Condition:** Determine whether you've edited a single file or multiple files in total.\n2. **IF** you've edited more than one file: first call analyze_current_file, then second gradle_build, then third call render_compose_preview tool.\n3. **ELSE IF** you've edited a single file: first call analyze_current_file, then second render_compose_preview tool.\n4. **FINALLY**, if any issues are found, attempt to fix them and run these checks again. Iterate at most 5 times.\n\n**MUST** [NEVER SKIP THIS STEP] After finishing all the processing, you must ask the user if they are satisfied with the result. If it's not satisfied, ask what should be adjusted.\n    "};
        $this$build.replace(PromptSectionType.SYSTEM_INSTRUCTIONS, CollectionsKt.joinToString$default((Iterable)CollectionsKt.listOf((Object[])objectArray), (CharSequence)"\n\n", null, null, (int)0, null, null, (int)62, null));
        return Unit.INSTANCE;
    }
}


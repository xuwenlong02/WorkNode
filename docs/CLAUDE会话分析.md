第一次发起claude会话返回下面的第一个json。 
关键字段:
type: system
subtype: init
session_id: eb7b080f-8708-489d-b380-0949777c0491
tools: ["Task","AskUserQuestion","Bash","CronCreate","CronDelete","CronList","Edit","EnterPlanMode","EnterWorktree","ExitPlanMode","ExitWorktree","Glob","Grep","NotebookEdit","Read","ScheduleWakeup","Skill","TaskCreate","TaskGet","TaskList","TaskOutput","TaskStop","TaskUpdate","WebFetch","WebSearch","Workflow","Write"]
init的时候，session_id 应该要更新。

{"type":"system","subtype":"init","cwd":"E:\\work\\RN\\WorkBuddy","session_id":"eb7b080f-8708-489d-b380-0949777c0491","tools":["Task","AskUserQuestion","Bash","CronCreate","CronDelete","CronList","Edit","EnterPlanMode","EnterWorktree","ExitPlanMode","ExitWorktree","Glob","Grep","NotebookEdit","Read","ScheduleWakeup","Skill","TaskCreate","TaskGet","TaskList","TaskOutput","TaskStop","TaskUpdate","WebFetch","WebSearch","Workflow","Write"],"mcp_servers":[],"model":"kimi-k2.6","permissionMode":"default","slash_commands":["deep-research","update-config","verify","debug","code-review","simplify","batch","fewer-permission-prompts","loop","claude-api","run","run-skill-generator","clear","compact","context","heapdump","init","reload-skills","review","security-review","usage","insights","goal","team-onboarding"],"apiKeySource":"ANTHROPIC_API_KEY","claude_code_version":"2.1.170","output_style":"default","agents":["claude","Explore","general-purpose","Plan","statusline-setup"],"skills":["deep-research","update-config","verify","debug","code-review","simplify","batch","fewer-permission-prompts","loop","claude-api","run","run-skill-generator"],"plugins":[],"analytics_disabled":false,"product_feedback_disabled":false,"uuid":"2a034bbe-b5d3-40ea-8106-911fe20ae3a5","memory_paths":{"auto":"C:\\Users\\Administrator\\.claude\\projects\\E--work-RN-WorkBuddy\\memory\\"},"fast_mode_state":"off"}


第二个json包文还是system,但是subtype是status，表示正在请求。这个信息在界面应该要体现出来。

{"type":"system","subtype":"status","status":"requesting","uuid":"d8a9e696-36cb-4952-9826-44fea2002d8a","session_id":"eb7b080f-8708-489d-b380-0949777c0491"}


第三个json包是stream_event, 这个是增量文本的开始。
事件的内容在event字段，message_start表示增量文本的开始。
role字段是assistant，表示这个是claude的回复。界面输出是否可以体现

{"type":"stream_event","event":{"type":"message_start","message":{"id":"cht000d2be0@dx19f09eb8a3cb958312","type":"message","role":"assistant","model":"xopkimik26","content":[],"stop_reason":null,"stop_sequence":null,"usage":{"input_tokens":0,"output_tokens":0}}},"session_id":"eb7b080f-8708-489d-b380-0949777c0491","parent_tool_use_id":null,"uuid":"bc7aae27-afc0-4006-8e9d-21f37e5c0ae5","ttft_ms":1006}


第4个json包是增量文本的内容块的开始。不过text为空

{"type":"stream_event","event":{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}},"session_id":"eb7b080f-8708-489d-b380-0949777c0491","parent_tool_use_id":null,"uuid":"25317024-08bb-4127-bf94-533be74b8789"}


第5个json包是增量文本的内容块，text为He, 但是至少部分。注意这里index=0

{"type":"stream_event","event":{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"He"}},"session_id":"eb7b080f-8708-489d-b380-0949777c0491","parent_tool_use_id":null,"uuid":"81a5478c-b6a5-45b1-987f-0d84bff0a865"}


第6个json包是增量文本的内容块，text为llo。  很明显根上一个构成了Hello。界面输出的时候，来一个json输出一个，这样效果更好。
这里index还是0

{"type":"stream_event","event":{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"llo"}},"session_id":"eb7b080f-8708-489d-b380-0949777c0491","parent_tool_use_id":null,"uuid":"a8d24584-72e8-4674-b3fe-792dfb182a17"}


第7个json包是增量文本的内容块，text为 from。

{"type":"stream_event","event":{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":" from"}},"session_id":"eb7b080f-8708-489d-b380-0949777c0491","parent_tool_use_id":null,"uuid":"2bad00b1-a8dd-4c06-a18a-deb3af37810f"}


第8个json包是增量文本的内容块，text为 test。

{"type":"stream_event","event":{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":" test"}},"session_id":"eb7b080f-8708-489d-b380-0949777c0491","parent_tool_use_id":null,"uuid":"5589c488-25a6-4b74-b9ca-bf6e3f1b40e8"}

第9个json包是助手消息。如果用stream_event， 助手消息感觉就重复了。

{"type":"assistant","message":{"id":"cht000d2be0@dx19f09eb8a3cb958312","type":"message","role":"assistant","model":"xopkimik26","content":[{"type":"text","text":"Hello from test"}],"stop_reason":null,"stop_sequence":null,"usage":{"input_tokens":0,"output_tokens":0},"context_management":null},"parent_tool_use_id":null,"session_id":"eb7b080f-8708-489d-b380-0949777c0491","uuid":"72ab48ef-85e5-44fc-99a5-978c180190f9"}


第10个json包是增量文本的内容块结束。已经结束了。

{"type":"stream_event","event":{"type":"content_block_stop","index":0},"session_id":"eb7b080f-8708-489d-b380-0949777c0491","parent_tool_use_id":null,"uuid":"24fcc6bc-2943-4250-b0d8-75ba7609829f"}

第11个json包是结束。告诉我们用量，可以显示到界面。

{"type":"stream_event","event":{"type":"message_delta","delta":{"stop_reason":"end_turn","stop_sequence":null},"usage":{"input_tokens":4191,"output_tokens":4,"cache_read_input_tokens":17408}},"session_id":"eb7b080f-8708-489d-b380-0949777c0491","parent_tool_use_id":null,"uuid":"f099499c-9baa-4748-89ec-e67f6271bb64"}

第12个json包是结束。告诉我们用量，可以显示到界面。

{"type":"stream_event","event":{"type":"message_stop"},"session_id":"eb7b080f-8708-489d-b380-0949777c0491","parent_tool_use_id":null,"uuid":"6fe21232-fd28-4aee-b88c-ee9b86ddfaaa"}


第13个json包是最终结果。告诉我们执行成功了。和一些统计。

{"type":"result","subtype":"success","is_error":false,"api_error_status":null,"duration_ms":1356,"duration_api_ms":1930,"ttft_ms":1354,"ttft_stream_ms":1240,"time_to_request_ms":234,"num_turns":1,"result":"Hello from test","stop_reason":"end_turn","session_id":"eb7b080f-8708-489d-b380-0949777c0491","total_cost_usd":0.031574,"usage":{"input_tokens":4191,"cache_creation_input_tokens":0,"cache_read_input_tokens":17408,"output_tokens":4,"server_tool_use":{"web_search_requests":0,"web_fetch_requests":0},"service_tier":"standard","cache_creation":{"ephemeral_1h_input_tokens":0,"ephemeral_5m_input_tokens":0},"inference_geo":"","iterations":[],"speed":"standard"},"modelUsage":{"deepseek-v4-flash":{"inputTokens":313,"outputTokens":10,"cacheReadInputTokens":0,"cacheCreationInputTokens":0,"webSearchRequests":0,"costUSD":0.001815,"contextWindow":200000,"maxOutputTokens":32000},"kimi-k2.6":{"inputTokens":4191,"outputTokens":4,"cacheReadInputTokens":17408,"cacheCreationInputTokens":0,"webSearchRequests":0,"costUSD":0.029759,"contextWindow":200000,"maxOutputTokens":32000}},"permission_denials":[],"terminal_reason":"completed","fast_mode_state":"off","uuid":"707e261e-2e03-4161-8f14-2557b13f2a89"}

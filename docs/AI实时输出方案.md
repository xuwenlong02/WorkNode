先收到第一个json: 

[stdout raw] {"type":"assistant","message":{"id":"cht000df8b6@dx19f0bb993e6b828262","type":"message","role":"assistant","model":"xopkimik26","content":[{"type":"tool_use","id":"functions.Bash:2","name":"Bash","input":{"command":"git log --oneline -5","description":"Check recent commits"}}],"stop_reason":null,"stop_sequence":null,"usage":{"input_tokens":0,"output_tokens":0},"context_management":null},"parent_tool_use_id":null,"session_id":"c9f5afd7-347c-48d7-b034-e661f1a7190b","uuid":"d0507a23-c5fc-4a66-a30d-9069ecf529a2"}

提取id = functions.Bash:2

[stdout raw]  其它

再收到第二个json:

[stdout raw] {"type":"user","message":{"role":"user","content":[{"tool_use_id":"functions.Bash:2","type":"tool_result","content":"b7c1beb 初始项目\nc21c8da 需增加求\nbd95195 Initial commit","is_error":false}]},"parent_tool_use_id":null,"session_id":"c9f5afd7-347c-48d7-b034-e661f1a7190b","uuid":"1bd8eafd-fdc6-422f-9d27-a503990c456a","timestamp":"2026-06-28T00:55:41.866Z","tool_use_result":{"stdout":"b7c1beb 初始项目\nc21c8da 需增加求\nbd95195 Initial commit","stderr":"","interrupted":false,"isImage":false,"noOutputExpected":false}}

提取tool_use_id = functions.Bash:2

我们把这两个id 都称为tool_id

像上面这样的两个json, assist发请求，user 给一个请求的结果，这就是一个完整的过程。我们 可以这样设计。
在ui\markdown_preview.py 增加一个dict类型的成员变量：details: dict[str, dict[str, str]], 对应的key是tool_id, value如下：
```
{
    "summary": str,
    "content": str,
}
```

当接收到第一个json, 获取tool_id, tool的名称是name字段，输入命令是input的command字段，组合成一个summary:  f"{name}: {input}"， 然后加入到ui\markdown_preview.py的details 变量, {tool_id, summary}

当接收到第二个json, 提取tool_id,  content,  按照tool_id 从details提取dict, 再把content部分填上，  再完整的按折叠语句设置到markdown：

格式如下：
```
<details>
<summary>Bash: git log --oneline -5</summary>

b7c1beb 初始项目\nc21c8da 需增加求\nbd95195 Initial commit

</details>
```

处理完之后，从details 去掉。
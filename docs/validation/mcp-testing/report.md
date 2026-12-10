# MCP 接口测试报告

服务：QA\_fixture
发现接口：8；本轮记录：5。
通过 5

“通过”表示协议、Schema 和已配置断言通过；未配置业务断言时不代表业务结果已验证。

## 测试结果

| 接口 | 状态 | 耗时 ms | 说明 |
| --- | --- | ---: | --- |
| echo | 通过 | 7 | 调用完成；未配置业务断言 |
| add | 通过 | 5 | 协议与配置断言通过 |
| failure | 通过 | 2 | 协议与配置断言通过 |
| fixture://status | 通过 | 3 | 协议与配置断言通过 |
| greeting | 通过 | 3 | 协议与配置断言通过 |

## 最近调用详情

最多显示最近 20 条详情，大型结果截断显示；断言使用完整响应。

### echo · 通过

```json
{
  "name": "echo",
  "kind": "tool",
  "status": "通过",
  "arguments": {
    "message": "接口测试中文"
  },
  "timestamp": "2026-10-19T08:27:47+00:00",
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"message\": \"接口测试中文\",\n  \"fixture\": true\n}"
      }
    ],
    "structuredContent": {
      "message": "接口测试中文",
      "fixture": true
    },
    "isError": false
  },
  "message": "调用完成；未配置业务断言",
  "elapsed_ms": 7
}
```

### add · 通过

```json
{
  "name": "add",
  "kind": "tool",
  "status": "通过",
  "arguments": {
    "a": 5,
    "b": 7
  },
  "timestamp": "2026-10-19T08:27:47+00:00",
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\n  \"sum\": 12\n}"
      }
    ],
    "structuredContent": {
      "sum": 12
    },
    "isError": false
  },
  "message": "协议与配置断言通过",
  "elapsed_ms": 5
}
```

### failure · 通过

```json
{
  "name": "failure",
  "kind": "tool",
  "status": "通过",
  "arguments": {},
  "timestamp": "2026-10-19T08:27:47+00:00",
  "result": {
    "content": [
      {
        "type": "text",
        "text": "Error executing tool failure: intentional fixture error"
      }
    ],
    "isError": true
  },
  "message": "协议与配置断言通过",
  "elapsed_ms": 2
}
```

### fixture://status · 通过

```json
{
  "name": "fixture://status",
  "kind": "resource",
  "status": "通过",
  "arguments": {
    "uri": "fixture://status"
  },
  "timestamp": "2026-10-19T08:27:47+00:00",
  "result": {
    "contents": [
      {
        "uri": "fixture://status",
        "mimeType": "text/plain",
        "text": "fixture resource ready"
      }
    ]
  },
  "message": "协议与配置断言通过",
  "elapsed_ms": 3
}
```

### greeting · 通过

```json
{
  "name": "greeting",
  "kind": "prompt",
  "status": "通过",
  "arguments": {
    "name": "WorkNode"
  },
  "timestamp": "2026-10-19T08:27:47+00:00",
  "result": {
    "description": "",
    "messages": [
      {
        "role": "user",
        "content": {
          "type": "text",
          "text": "Hello WorkNode"
        }
      }
    ]
  },
  "message": "协议与配置断言通过",
  "elapsed_ms": 3
}
```


## 连接信息

```json
{
  "protocolVersion": "2025-11-25",
  "capabilities": {
    "experimental": {},
    "prompts": {
      "listChanged": false
    },
    "resources": {
      "subscribe": false,
      "listChanged": false
    },
    "tools": {
      "listChanged": false
    }
  },
  "serverInfo": {
    "name": "WorkNode MCP QA",
    "version": "1.29.0"
  }
}
```

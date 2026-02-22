# WebSocket 实时通信模块 (`backend/ws/`)

> 基于 FastAPI WebSocket 的实时双向通信，支持流式响应、工具调用通知和任务状态推送。

## 架构概览

```
前端浏览器
    │
    └── WebSocket /ws/chat
            │
            ▼
    ConnectionManager (连接管理)
            │
            ▼
    websocket_event_loop (事件循环)
            │
            ├── message → handle_message_event → AgentLoop → 流式响应
            ├── tool_execute → handle_tool_execution
            ├── ping → handle_ping_event
            ├── subscribe → handle_subscribe_event
            └── unsubscribe → handle_unsubscribe_event
```

---

## 连接管理 (`connection.py`)

### ConnectionManager

管理所有 WebSocket 连接的生命周期。

| 方法 | 功能 |
|------|------|
| `connect(websocket)` | 注册新连接 |
| `disconnect(websocket)` | 注销连接 |
| `bind_session(websocket, session_id)` | 绑定连接到会话 |
| `send_message(websocket, message)` | 发送消息到指定连接 |
| `send_to_session(session_id, message)` | 发送消息到会话的所有连接 |
| `broadcast(message)` | 广播到所有连接 |
| `get_connection_count()` | 获取活跃连接数 |

### 消息协议

**客户端 → 服务器**：
```json
{
    "type": "message",
    "sessionId": "session-uuid",
    "content": "你好"
}
```

**服务器 → 客户端**（消息类型）：

| type | 说明 | 数据 |
|------|------|------|
| `message_chunk` | 流式文本块 | `content` |
| `tool_call` | 工具调用通知 | `name`, `arguments` |
| `tool_result` | 工具执行结果 | `name`, `result` |
| `message_complete` | 消息完成 | — |
| `error` | 错误消息 | `message` |
| `task_created` | 任务创建 | `taskId`, `label` |
| `task_status` | 任务状态更新 | `taskId`, `status` |
| `task_progress` | 任务进度 | `taskId`, `progress` |
| `task_complete` | 任务完成 | `taskId`, `result` |
| `task_failed` | 任务失败 | `taskId`, `error` |
| `tool_start` | 工具开始执行 | `name` |
| `tool_progress` | 工具执行进度 | `name`, `progress` |
| `tool_complete` | 工具执行完成 | `name`, `result` |
| `tool_error` | 工具执行错误 | `name`, `error` |

### 取消机制

```python
# 获取/创建取消令牌
token = get_cancel_token(session_id)

# 取消会话处理
cancel_session(session_id)

# 清理
cleanup_cancel_token(session_id)
```

---

## 事件处理 (`events.py`)

### handle_message_event

处理用户发送的消息，核心流程：

```
1. 验证会话存在
2. 保存用户消息到数据库
3. 加载历史消息
4. AgentLoop.process() → 流式输出
    ├── 文本块 → send_message_chunk()
    ├── 工具调用 → send_tool_call()
    └── 工具结果 → send_tool_result()
5. 保存助手响应到数据库
6. 回填 message_id 到工具调用记录
7. send_message_complete()
```

### route_event

事件路由分发：

| 事件类型 | 处理器 |
|----------|--------|
| `message` | `handle_message_event()` |
| `tool_execute` | `handle_tool_execution()` |
| `ping` | `handle_ping_event()` |
| `subscribe` | `handle_subscribe_event()` |
| `unsubscribe` | `handle_unsubscribe_event()` |

### 错误友好化

将原始错误转换为用户可理解的提示：

```python
# 原始错误
"litellm.AuthenticationError: Invalid API key"

# 友好提示
"连接 AI 服务时出现问题，请检查 API 密钥配置"
```

---

## 流式响应 (`streaming.py`)

### StreamingResponseHandler

基础流式响应处理器。

| 方法 | 功能 |
|------|------|
| `stream_text(text)` | 流式推送文本 |
| `stream_iterator(iterator)` | 流式推送迭代器内容 |
| `get_stats()` | 获取统计信息 |

### BufferedStreamingHandler

带缓冲的流式响应处理器，减少 WebSocket 消息频率。

| 方法 | 功能 |
|------|------|
| `write(text)` | 写入缓冲区 |
| `flush()` | 刷新缓冲区，发送累积内容 |
| `stream_iterator(iterator)` | 带缓冲的流式推送 |

---

## 任务通知 (`task_notifications.py`)

实时推送子 Agent 任务状态变化。

### TaskNotificationHandler

每个任务一个 handler 实例，管理该任务的所有通知。

| 方法 | 功能 |
|------|------|
| `notify_created()` | 任务创建通知 |
| `notify_status(status)` | 状态更新通知 |
| `notify_progress(progress)` | 进度更新通知 |
| `notify_complete(result)` | 完成通知 |
| `notify_failed(error)` | 失败通知 |
| `log(message)` | 任务日志消息 |

### TaskNotificationManager

全局管理器，管理所有任务的通知 handler。

---

## 工具通知 (`tool_notifications.py`)

实时推送工具执行状态。

### execute_tool_with_notifications

封装工具执行过程，自动发送通知：

```
notify_start() → Tool.execute() → notify_complete() / notify_error()
```

### BatchToolNotificationHandler

管理多个工具的并发执行通知。

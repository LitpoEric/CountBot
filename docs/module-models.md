# 数据模型模块 (`backend/models/`)

> 基于 SQLAlchemy 2.0 的异步 ORM 模型定义，使用 `Mapped` 类型注解。

## 模型关系图

```
┌─────────────┐       ┌──────────────┐
│   Session   │ 1───* │   Message    │   级联删除
│             │       │              │
│  id (PK)    │◄──────│  session_id  │
│  name       │       │  role        │
│  summary    │       │  content     │
│  created_at │       │  created_at  │
│  updated_at │       └──────────────┘
│  last_summ… │
└─────────────┘
                      ┌──────────────────┐
                      │ ToolConversation │   弱关联（无外键约束）
                      │                  │
                      │  session_id  ──────→ Session.id
                      │  message_id  ──────→ Message.id
                      │  tool_name       │
                      │  arguments       │
                      │  result          │
                      │  duration_ms     │
                      └──────────────────┘

┌───────────┐   ┌──────────┐   ┌──────────┐
│  CronJob  │   │   Task   │   │ Setting  │   独立模型
└───────────┘   └──────────┘   └──────────┘
```

---

## Session（会话模型）

**表名**：`sessions`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | String (PK) | 会话唯一标识 |
| `name` | String (NOT NULL) | 会话名称 |
| `created_at` | DateTime | 创建时间（UTC 带时区） |
| `updated_at` | DateTime | 更新时间（自动更新） |
| `summary` | String(200) | 会话总结（20-200 字符） |
| `summary_updated_at` | DateTime | 总结更新时间 |
| `last_summarized_msg_id` | Integer | 已总结到的消息 ID（滚动窗口压缩用） |

**关系**：`messages` → 一对多关联 `Message`，级联删除。

**索引**：`idx_sessions_updated` — `updated_at`。

---

## Message（消息模型）

**表名**：`messages`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | Integer (PK, 自增) | 消息 ID |
| `session_id` | String (FK → sessions.id) | 所属会话 ID |
| `role` | String (NOT NULL) | 消息角色（`user` / `assistant`） |
| `content` | Text (NOT NULL) | 消息内容 |
| `created_at` | DateTime | 创建时间（UTC 带时区） |

**索引**：`idx_messages_session` — (`session_id`, `created_at`) 复合索引。

---

## CronJob（定时任务模型）

**表名**：`cron_jobs`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | String (PK) | 任务唯一标识 |
| `name` | String (NOT NULL) | 任务名称 |
| `schedule` | String (NOT NULL) | Cron 表达式 |
| `message` | Text (NOT NULL) | 任务消息内容 |
| `enabled` | Boolean | 是否启用（默认 True） |
| `channel` | String | 渠道类型（web/feishu/telegram 等） |
| `chat_id` | String | 群组 ID 或用户 ID |
| `deliver_response` | Boolean | 是否发送响应到渠道（默认 False） |
| `last_run` | DateTime | 上次执行时间 |
| `next_run` | DateTime | 下次执行时间 |
| `last_status` | String | 上次状态（ok / error） |
| `last_error` | Text | 上次错误信息 |
| `last_response` | Text | Agent 响应内容 |
| `run_count` | Integer | 执行次数（默认 0） |
| `error_count` | Integer | 错误次数（默认 0） |
| `created_at` | DateTime | 创建时间 |
| `updated_at` | DateTime | 更新时间 |

**索引**：
- `idx_cron_next_run` — `next_run`（仅 `enabled=True`）
- `idx_cron_channel` — (`channel`, `chat_id`) 复合索引

---

## Task（后台任务模型）

**表名**：`tasks`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | String (PK) | 任务唯一标识 |
| `label` | String (NOT NULL) | 任务标签/名称 |
| `status` | String (NOT NULL) | 任务状态（pending/running/completed/failed/cancelled） |
| `progress` | Integer | 进度 0-100（默认 0） |
| `result` | Text | 任务结果 |
| `created_at` | DateTime | 创建时间 |
| `completed_at` | DateTime | 完成时间 |

**索引**：`idx_tasks_status` — (`status`, `created_at`) 复合索引。

---

## Setting（设置模型）

**表名**：`settings`

| 字段 | 类型 | 说明 |
|------|------|------|
| `key` | String (PK) | 配置键（如 `config.model.temperature`） |
| `value` | Text (NOT NULL) | 配置值 |
| `updated_at` | DateTime | 更新时间 |

配置项以扁平化键值对存储，如 `config.providers.openai.api_key`。

---

## ToolConversation（工具调用历史模型）

**表名**：`tool_conversations`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | String (PK) | 记录唯一标识 |
| `session_id` | String (索引) | 所属会话 ID |
| `message_id` | Integer (索引) | 关联消息 ID |
| `timestamp` | String (索引) | 时间戳 |
| `tool_name` | String (索引) | 工具名称 |
| `arguments` | Text | 工具参数（JSON 字符串） |
| `user_message` | Text | 用户消息 |
| `result` | Text | 执行结果 |
| `error` | Text | 错误信息 |
| `duration_ms` | Integer | 执行耗时（毫秒） |
| `created_at` | DateTime | 创建时间 |

**关键方法**：`to_dict()` — 将模型转为字典，自动解析 `arguments` 的 JSON 字符串。

---

## 设计特点

1. **时区处理**：`Session` 和 `Message` 使用带时区的 UTC 时间；其他模型使用 `datetime.utcnow`
2. **索引优化**：为常用查询字段建立单列和复合索引
3. **上下文管理**：`Session.last_summarized_msg_id` 实现滚动窗口压缩
4. **弱关联设计**：`ToolConversation` 与 `Session`/`Message` 无外键约束，保持灵活性
5. **类型注解**：主要模型使用 SQLAlchemy 2.0 的 `Mapped` 类型注解

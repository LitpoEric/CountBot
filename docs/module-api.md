# API 路由模块 (`backend/api/`)

> REST API 层，基于 FastAPI 实现，提供前端和外部集成的 HTTP 接口。

## 模块概览

| 文件 | 路由前缀 | 功能 |
|------|---------|------|
| `auth.py` | `/api/auth` | 认证（转发到 `modules.auth.router`） |
| `chat.py` | `/api/chat` | 聊天会话管理、消息发送 |
| `settings.py` | `/api/settings` | 系统配置管理 |
| `channels.py` | `/api/channels` | 多渠道配置与状态 |
| `tools.py` | `/api/tools` | 工具管理与审计 |
| `memory.py` | `/api/memory` | 长期记忆管理 |
| `skills.py` | `/api/skills` | 技能管理 |
| `cron.py` | `/api/cron` | 定时任务管理 |
| `tasks.py` | `/api/tasks` | 子 Agent 任务管理 |
| `audio.py` | `/api/audio` | 音频转录 |
| `system.py` | `/api/system` | 系统集成（健康检查、托盘等） |
| `queue.py` | `/api/queue` | 消息队列状态 |

---

## 聊天 API (`chat.py`)

### `POST /api/chat/send`
发送消息到 Agent 并获取 SSE 流式响应。

| 参数 | 类型 | 说明 |
|------|------|------|
| `session_id` | string | 会话 ID |
| `message` | string | 用户消息内容 |
| `attachments` | list[string] | 附件路径列表（可选） |

返回：`text/event-stream` SSE 流。

**自动总结机制**：消息超过 30 条或 15000 字符时，后台自动触发记忆写入。

### `GET /api/chat/sessions`
获取所有会话列表。

| 参数 | 类型 | 说明 |
|------|------|------|
| `limit` | int | 返回数量限制（可选） |
| `offset` | int | 偏移量，默认 0 |

### `POST /api/chat/sessions`
创建新会话。

| 参数 | 类型 | 说明 |
|------|------|------|
| `name` | string | 会话名称 |

### `GET /api/chat/sessions/{session_id}`
获取会话详情（包含总结信息）。

### `PUT /api/chat/sessions/{session_id}`
更新会话名称。

### `DELETE /api/chat/sessions/{session_id}`
删除会话及其所有消息。

### `GET /api/chat/sessions/{session_id}/messages`
获取会话消息列表。

### `DELETE /api/chat/sessions/{session_id}/messages`
清空会话所有消息。

### `GET /api/chat/sessions/{session_id}/export`
导出完整上下文（系统提示词、工具定义、消息历史、工具调用历史）。

### `PUT /api/chat/sessions/{session_id}/summary`
手动更新会话总结（10-200 字符）。

### `DELETE /api/chat/sessions/{session_id}/summary`
删除会话总结。

### `POST /api/chat/sessions/{session_id}/summarize`
总结会话内容并保存到长期记忆。

---

## 设置 API (`settings.py`)

### `GET /api/settings/providers`
获取所有可用 LLM Provider 列表（含元数据）。

### `GET /api/settings`
获取完整设置（providers、model、workspace、security、persona）。

### `PUT /api/settings`
更新设置，支持部分更新和热重载。

| 参数 | 类型 | 说明 |
|------|------|------|
| `providers` | dict | Provider 配置（可选） |
| `model` | dict | 模型配置（可选） |
| `workspace` | dict | 工作空间配置（可选） |
| `security` | dict | 安全配置（可选） |
| `persona` | dict | 人设配置（可选） |

### `POST /api/settings/test-connection`
测试 Provider 连接。

| 参数 | 类型 | 说明 |
|------|------|------|
| `provider` | string | Provider 名称 |
| `api_key` | string | API 密钥 |
| `api_base` | string | API 基础 URL（可选） |
| `model` | string | 模型名称（可选） |

### `GET /api/settings/security/dangerous-patterns`
获取内置危险命令模式列表。

### `POST /api/settings/reload-oss`
热重载 OSS 配置。

---

## 渠道 API (`channels.py`)

### `GET /api/channels/list`
获取所有渠道及配置状态（Telegram、钉钉、飞书、QQ、微信）。

### `GET /api/channels/status`
获取所有渠道运行状态。

### `POST /api/channels/test`
测试渠道连接。

### `POST /api/channels/update`
更新渠道配置。

### `GET /api/channels/{channel}/config`
获取指定渠道的配置详情。

---

## 工具 API (`tools.py`)

### `POST /api/tools/execute`
执行工具（隐藏工具 `read_file`/`write_file`/`edit_file`/`list_dir`/`shell` 禁止直接调用）。

### `GET /api/tools/list`
获取所有可用工具列表（过滤隐藏工具）。

### `GET /api/tools/conversations`
获取工具调用对话历史，支持按会话/工具名/数量过滤。

### `GET /api/tools/conversations/stats`
获取工具调用统计（总数、按工具分类、成功率）。

### `DELETE /api/tools/conversations`
清空工具调用对话历史。

### `GET /api/tools/audit/history`
获取审计日志历史（文件存储）。

### `GET /api/tools/audit/stats`
获取审计统计信息。

### `DELETE /api/tools/audit/history`
清空审计日志。

### `POST /api/tools/audit/cleanup`
清理 30 天前的旧审计日志。

---

## 记忆 API (`memory.py`)

### `GET /api/memory/long-term`
获取全部长期记忆。

### `PUT /api/memory/long-term`
覆盖写入全部记忆。

### `GET /api/memory/stats`
获取记忆统计（条数、来源、日期范围）。

### `GET /api/memory/recent`
获取最近 N 条记忆（默认 10）。

### `POST /api/memory/search`
搜索记忆（关键词空格分隔，AND/OR 匹配）。

---

## 技能 API (`skills.py`)

### `GET /api/skills`
获取所有技能列表。

### `GET /api/skills/{name}`
获取技能详情。

### `POST /api/skills`
创建新技能。

### `PUT /api/skills/{name}`
更新技能（内置技能不可更新）。

### `DELETE /api/skills/{name}`
删除技能（内置技能不可删除）。

### `POST /api/skills/{name}/toggle`
切换技能启用/禁用状态（持久化到配置）。

---

## 定时任务 API (`cron.py`)

### `GET /api/cron/jobs`
获取所有 Cron 任务列表。

### `GET /api/cron/jobs/{job_id}`
获取任务详情（含完整响应和错误信息）。

### `POST /api/cron/jobs`
创建新 Cron 任务。

| 参数 | 类型 | 说明 |
|------|------|------|
| `name` | string | 任务名称 |
| `schedule` | string | Cron 表达式 |
| `message` | string | 执行消息 |
| `enabled` | bool | 是否启用 |
| `channel` | string | 渠道名称（可选） |
| `chat_id` | string | 聊天 ID（可选） |
| `deliver_response` | bool | 是否发送响应到渠道 |

### `PUT /api/cron/jobs/{job_id}`
更新任务（内置任务仅允许部分字段修改）。

### `DELETE /api/cron/jobs/{job_id}`
删除任务（内置任务不可删除）。

### `POST /api/cron/jobs/{job_id}/run`
手动触发任务执行（异步）。

### `POST /api/cron/validate`
验证 Cron 表达式并返回描述和下次运行时间。

---

## 任务 API (`tasks.py`)

### `GET /api/tasks/`
列出子 Agent 任务（支持状态和会话过滤）。

### `GET /api/tasks/stats`
获取任务统计。

### `GET /api/tasks/{task_id}`
获取任务详情。

### `DELETE /api/tasks/{task_id}`
取消任务。

### `POST /api/tasks/{task_id}/delete`
删除任务。

---

## 音频 API (`audio.py`)

### `POST /api/audio/transcribe`
转录音频文件（mp3/mp4/wav/webm/m4a，最大 25MB）。

### `GET /api/audio/status`
获取转录服务状态。

---

## 系统 API (`system.py`)

### `GET /api/system/health`
健康检查。

### `GET /api/system/info`
系统运行信息（版本、OS、架构、PID、启动时间）。

### `POST /api/system/notify`
发送系统通知。

### `GET /api/system/tray/status`
获取系统托盘状态。

### `POST /api/system/tray/minimize`
最小化到系统托盘。

### `POST /api/system/tray/restore`
从系统托盘恢复窗口。

### `GET /api/system/hotkeys`
获取已注册快捷键。

### `POST /api/system/hotkeys/register`
注册全局快捷键。

### `DELETE /api/system/hotkeys/{hotkey}`
注销快捷键。

### `GET /api/system/autostart`
获取自启动状态。

### `POST /api/system/autostart`
启用/禁用自启动。

---

## 队列 API (`queue.py`)

### `GET /api/queue/stats`
获取队列统计（入站/出站队列大小、活跃任务数、限流器状态）。

### `POST /api/queue/cancel`
取消正在处理的任务。

### `GET /api/queue/active-tasks`
列出所有活跃任务。

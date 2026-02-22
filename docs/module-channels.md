# 多渠道消息接入模块 (`backend/modules/channels/`)

> 统一的多平台消息总线架构，支持 Telegram、飞书、钉钉、QQ、微信等渠道。

## 架构概览

```
用户消息 (各平台)
    │
    ├── Telegram (长轮询)
    ├── 飞书 (WebSocket 独立子进程)
    ├── 钉钉 (WebSocket 长连接)
    ├── QQ (WebSocket)
    └── 微信 (占位)
    │
    ▼
BaseChannel.on_message()
    │
    ▼
EnterpriseMessageQueue (入站队列)
    │
    ▼
ChannelMessageHandler (消息处理)
    │
    ├── 命令分发 (/new, /list, /switch, /clear, /stop)
    │
    └── AgentLoop.process_direct() → 生成回复
    │
    ▼
EnterpriseMessageQueue (出站队列)
    │
    ▼
ChannelManager.send_message() → 各渠道 send()
```

---

## 核心类

### BaseChannel — 渠道抽象基类

所有渠道实现的基类，定义统一接口。

| 方法 | 说明 |
|------|------|
| `start()` | 启动渠道连接 |
| `stop()` | 停止渠道连接 |
| `send(message)` | 发送消息 |
| `test_connection()` | 测试连接 |
| `check_whitelist(user_id)` | 白名单权限校验 |

**消息数据结构**：

```python
@dataclass
class InboundMessage:
    channel: str          # 渠道名称
    chat_id: str          # 群组/用户 ID
    user_id: str          # 发送者 ID
    content: str          # 消息内容
    message_id: str       # 消息 ID
    reply_token: str      # 回复令牌（可选）

@dataclass
class OutboundMessage:
    channel: str          # 目标渠道
    chat_id: str          # 目标群组/用户 ID
    content: str          # 消息内容
    reply_to: str         # 回复目标（可选）
```

---

### ChannelManager — 渠道管理器

**职责**：
- 动态加载渠道实现
- 监督式启动（异常自动重连）
- 出站消息路由

**重连策略**：
指数退避，初始 5 秒，最大 300 秒（5 分钟）。

```
连接断开 → 等待 5s → 重连 → 失败 → 等待 10s → 重连 → 失败 → 等待 20s → ...
```

**渠道注册表** (`_CHANNEL_REGISTRY`)：
```python
{
    "telegram": TelegramChannel,
    "feishu": FeishuChannel,
    "dingtalk": DingTalkChannel,
    "qq": QQChannel,
    "wechat": WeChatChannel,
}
```

---

### ChannelMessageHandler — 消息处理器

消费入站消息并分发处理。

**内置命令**：

| 命令 | 功能 |
|------|------|
| `/new [名称]` | 创建新会话 |
| `/list` | 列出所有会话 |
| `/switch <ID>` | 切换会话 |
| `/clear` | 清空当前会话消息 |
| `/stop` | 停止当前处理 |

**处理流程**：
1. 从入站队列取消息
2. 查找或创建该渠道的会话
3. 命令消息 → 分发到对应命令处理器
4. 普通消息 → AgentLoop.process_direct() → 回复

---

## 渠道实现

### TelegramChannel

| 项目 | 说明 |
|------|------|
| 连接方式 | 长轮询（python-telegram-bot SDK 内置自动重连） |
| 配置项 | `bot_token`、`allowed_users`（白名单） |
| 特点 | Markdown v2 格式化，自动转义特殊字符 |

### FeishuChannel

| 项目 | 说明 |
|------|------|
| 连接方式 | WebSocket（独立子进程，`multiprocessing.Queue` 通信） |
| 配置项 | `app_id`、`app_secret`、`allowed_users` |
| 特点 | 卡片消息支持 Markdown + 表格，消息去重 |
| 独立进程 | `FeishuWebSocketWorker` 避免事件循环冲突 |

### DingTalkChannel

| 项目 | 说明 |
|------|------|
| 连接方式 | dingtalk-stream SDK WebSocket 长连接 |
| 配置项 | `app_key`、`app_secret`、`allowed_users` |
| 发送策略 | `sessionWebhook` 优先 → OpenAPI 降级 |
| 特点 | Markdown 卡片格式，自动去除 Markdown 图片 |

### QQChannel

| 项目 | 说明 |
|------|------|
| 连接方式 | qq-botpy SDK WebSocket |
| 配置项 | `app_id`、`app_secret`、`allowed_users` |
| 限制 | 5 分钟被动回复窗口 |
| 降级策略 | Markdown 失败 → 自动降级纯文本 |

### WeChatChannel

| 项目 | 说明 |
|------|------|
| 状态 | 占位实现，核心功能待接入 |

---

## 消息基础设施

### EnterpriseMessageQueue

四级优先级消息队列。

| 优先级 | 说明 |
|--------|------|
| URGENT | 紧急消息 |
| HIGH | 高优先级 |
| NORMAL | 普通消息（默认） |
| LOW | 低优先级 |

**特性**：
- MD5 消息去重（60 秒窗口）
- 死信队列（处理失败的消息）
- 可选磁盘持久化
- 自动重试（降级优先级）

### RateLimiter

令牌桶算法限流器。

- 每用户独立令牌桶
- 恒定速率补充令牌
- 支持突发流量处理

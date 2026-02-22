# 配置、认证与定时任务模块

---

## 配置管理模块 (`backend/modules/config/`)

> Pydantic 数据模型驱动的配置系统，数据库持久化，支持 API 密钥加密。

### 配置架构

```python
AppConfig
├── providers: dict[str, ProviderConfig]   # 22 种 LLM 提供商配置
├── model: ModelConfig                      # 模型参数
│   ├── name: str                          # 模型名称
│   ├── temperature: float                 # 温度 (0-2)
│   └── max_tokens: int                    # 最大 token 数
├── workspace: WorkspaceConfig             # 工作空间配置
│   ├── path: str                          # 工作目录路径
│   └── max_history: int                   # 最大历史消息数
├── security: SecurityConfig               # 安全配置
│   ├── dangerous_patterns: list[str]      # 危险命令正则
│   ├── command_whitelist: list[str]       # 命令白名单
│   ├── audit_enabled: bool                # 审计日志开关
│   └── command_timeout: int               # 命令超时（秒）
├── channels: ChannelsConfig               # 渠道配置
│   ├── telegram: TelegramConfig
│   ├── feishu: FeishuConfig
│   ├── dingtalk: DingTalkConfig
│   ├── qq: QQConfig
│   └── wechat: WeChatConfig
└── persona: PersonaConfig                 # AI 人设配置
    ├── name: str                          # AI 名字
    ├── user_name: str                     # 用户称呼
    ├── personality: str                   # 性格类型
    └── heartbeat: HeartbeatConfig         # 心跳问候配置
```

### ConfigLoader — 配置加载器

**加载流程**：
```
数据库 settings 表
    │
    ├── 读取所有键值对
    ├── 嵌套字典重建（"config.model.temperature" → {config: {model: {temperature: ...}}}）
    ├── Pydantic 验证
    └── API 密钥解密（可选）
```

**存储方式**：配置项扁平化存储在 `settings` 表中，如：

| key | value |
|-----|-------|
| `config.model.name` | `gpt-4` |
| `config.model.temperature` | `0.7` |
| `config.providers.openai.api_key` | `ENC:...`（加密） |

### SecurityManager — 安全管理器

基于 Fernet 的对称加密，用于保护 API 密钥。

- 自动生成/加载密钥文件（`data/.encryption_key`）
- 加密后的值以 `ENC:` 前缀标识
- 解密失败时安全回退原始值

---

## 认证模块 (`backend/modules/auth/`)

> 零配置安全设计：本地访问自动放行，远程访问需要密码认证。

### 安全模型

```
请求到达
    │
    ├── TCP 层检测 IP
    │   ├── 127.0.0.1 / ::1 → 本地请求
    │   └── 其他 IP → 远程请求
    │
    ├── 检测反向代理头
    │   └── 存在 X-Forwarded-For / X-Real-IP → 强制认证
    │
    ├── 白名单路径
    │   └── /api/auth/*, /api/system/health, 静态资源 → 放行
    │
    └── 认证检查
        ├── 有效 session token → 放行
        └── 无效 → 401 Unauthorized
```

### RemoteAuthMiddleware

Starlette 中间件，实现零配置安全。

**安全设计亮点**：
- 不信任任何 HTTP 头，只信任 TCP socket 层的 IP
- 有反向代理头（即使 socket IP 是 127.0.0.1）→ 强制认证
- 白名单机制放行公共路径

### 认证 API

| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/auth/login` | POST | 密码登录，返回 session token |
| `/api/auth/logout` | POST | 登出，销毁 session |
| `/api/auth/setup` | POST | 首次设置密码 |
| `/api/auth/change-password` | POST | 修改密码 |
| `/api/auth/status` | GET | 查询认证状态 |

### 密码存储

SHA-256 + salt 哈希，存储在数据库 `settings` 表中（避免 bcrypt 依赖）。

### Session 管理

内存式 session 管理，token 有效期 24 小时。

---

## 定时任务模块 (`backend/modules/cron/`)

> 智能 Cron 调度器，精确按需唤醒，支持并发控制和数据库持久化。

### 架构设计

```
CronScheduler (调度器)
    │
    ├── 查询数据库 → 找到最近到期的任务
    ├── asyncio.sleep(delay) → 精确等待到任务时间
    ├── 唤醒 → 执行到期任务
    └── 循环
    │
    ▼
CronExecutor (执行器)
    │
    ├── 普通任务 → AgentLoop.process_direct()
    ├── 心跳任务 → HeartbeatService
    └── 渠道投递 → ChannelManager.send_message()
    │
    ▼
CronService (CRUD 服务)
    │
    └── 数据库 cron_jobs 表
```

### CronScheduler — 智能调度器

**核心设计**：不使用轮询，而是精确 sleep 到下一个任务时间。

```python
while running:
    next_job = await get_next_due_job()
    if next_job:
        delay = next_job.next_run - now
        await asyncio.sleep(delay)
        await execute(next_job)
    else:
        await asyncio.sleep(60)  # 无任务时每 60 秒检查一次
```

**特性**：
- 并发控制：`asyncio.Semaphore(3)` 限制最多 3 个任务同时执行
- 防重复执行：`_active_jobs` 集合跟踪运行中的任务
- SQLite 并发锁重试：`_safe_commit` 最多重试 3 次
- 北京时间：所有时间计算基于 Asia/Shanghai 时区

### CronExecutor — 任务执行器

| 任务类型 | 处理方式 |
|----------|---------|
| 普通任务 | `AgentLoop.process_direct(message)` |
| 心跳任务 | `HeartbeatService.generate_greeting()` |
| 渠道投递 | 将响应通过 `ChannelManager` 发送到指定渠道 |

### CronService — 任务 CRUD

使用 `croniter` 解析 Cron 表达式，计算下次运行时间（北京时间）。

| 方法 | 功能 |
|------|------|
| `create_job()` | 创建任务，计算 next_run |
| `update_job()` | 更新任务，重新计算 next_run |
| `delete_job()` | 删除任务 |
| `get_all_jobs()` | 获取所有任务 |
| `get_due_jobs()` | 获取到期任务 |
| `mark_executed()` | 标记执行完成，更新统计 |

---

## 会话管理模块 (`backend/modules/session/`)

> 数据库级别的会话 CRUD 和消息管理。

### SessionManager

| 方法 | 功能 |
|------|------|
| `create_session(name)` | 创建新会话 |
| `get_session(id)` | 获取会话详情 |
| `list_sessions()` | 列出所有会话 |
| `update_session(id, name)` | 更新会话名称 |
| `delete_session(id)` | 删除会话（级联删除消息） |
| `add_message(session_id, role, content)` | 添加消息 |
| `get_messages(session_id, limit, offset)` | 获取消息列表 |
| `get_history_with_summary()` | 获取带总结的对话历史 |
| `summarize_overflow()` | 滚动窗口溢出总结 |

### 滚动窗口溢出总结

当消息数超过 `max_history` 时自动触发：

```
消息 1 ─┐
消息 2  │  旧消息
消息 3  │  ── LLM 总结 ──→ 写入 MEMORY.md
消息 4 ─┘
消息 5 ─┐
消息 6  │  保留消息
消息 7  │  （最近 N 条）
消息 8 ─┘
```

通过 `Session.last_summarized_msg_id` 避免重复总结。

# CountBot 项目架构总览

> 轻量级、可扩展的 AI Agent 框架，专为中文用户和国内大模型优化。

## 技术栈

| 层级 | 技术 |
|------|------|
| Web 框架 | FastAPI + Uvicorn |
| 数据库 | SQLAlchemy 2.0 (async) + SQLite (aiosqlite) / PostgreSQL (asyncpg) |
| LLM 接口 | LiteLLM（统一 22+ 提供商） |
| 前端 | Vue 3 + TypeScript + Pinia |
| 桌面端 | pywebview |
| 数据验证 | Pydantic v2 |
| 日志 | Loguru |
| 定时任务 | croniter + asyncio |

## 目录结构

```
CountBot/
├── backend/                  # 后端核心
│   ├── app.py               # FastAPI 应用入口 & 生命周期管理
│   ├── database.py           # 数据库连接与配置
│   ├── api/                  # REST API 路由层
│   ├── models/               # SQLAlchemy 数据模型
│   ├── modules/              # 核心业务模块
│   │   ├── agent/            # AI 智能体核心（ReAct 循环）
│   │   ├── auth/             # 远程访问认证
│   │   ├── channels/         # 多渠道消息接入
│   │   ├── config/           # 配置管理
│   │   ├── cron/             # 定时任务调度
│   │   ├── messaging/        # 企业级消息队列
│   │   ├── providers/        # LLM 提供商抽象
│   │   ├── session/          # 会话管理
│   │   ├── system/           # 桌面应用集成
│   │   └── tools/            # AI 工具注册表
│   ├── utils/                # 工具函数（日志/进程/SSL）
│   └── ws/                   # WebSocket 实时通信
├── frontend/                 # 前端（预编译 dist）
├── skills/                   # 技能插件系统
├── scripts/                  # 辅助脚本
├── start_app.py              # 生产模式启动
├── start_desktop.py          # 桌面版启动
├── start_dev.py              # 开发模式启动
└── requirements.txt          # Python 依赖
```

## 启动流程

```
启动脚本 (start_app/desktop/dev.py)
  │
  ├── 环境初始化（日志、SSL 兼容、进程管理）
  │
  └── uvicorn.run("backend.app:app")
        │
        └── app.py lifespan()
              ├── 1. init_db()             → 创建数据库表
              ├── 2. config_loader.load()   → 加载配置（解密 API Key）
              ├── 3. 创建共享组件           → LLM Provider / Memory / Skills / Context / Tools
              ├── 4. 创建消息基础设施       → MessageQueue + RateLimiter
              ├── 5. 创建渠道处理器         → ChannelMessageHandler + ChannelManager
              ├── 6. 启动后台任务           → 渠道连接 + 消息处理循环
              ├── 7. 初始化定时任务         → CronScheduler + CronExecutor
              ├── 8. 初始化心跳服务         → HeartbeatService
              └── 9. 注册路由 & 中间件     → REST API + WebSocket + CORS + Auth
```

## 数据流向

```
用户消息
  │
  ├── [Web] WebSocket ────────────────────────────────────┐
  │                                                       │
  └── [渠道] Telegram/飞书/钉钉/QQ ──→ EnterpriseMessageQueue
                                              │
                                     ChannelMessageHandler
                                              │
                                        AgentLoop (ReAct)
                                     ┌────────┴────────┐
                                     │                 │
                               ContextBuilder    ToolRegistry
                                     │                 │
                               LiteLLMProvider   Tool.execute()
                                     │                 │
                                     └────────┬────────┘
                                              │
                                        响应流式输出
                                              │
                              ┌───────────────┼───────────────┐
                              │               │               │
                         WebSocket       MessageQueue     数据库持久化
                              │               │
                           前端渲染      渠道回复消息
```

## 三种启动模式

| 模式 | 入口文件 | 特点 |
|------|---------|------|
| 生产模式 | `start_app.py` | 自动打开浏览器，`reload=False` |
| 开发模式 | `start_dev.py` | 热重载，监控 backend 目录，debug 日志 |
| 桌面模式 | `start_desktop.py` | pywebview 窗口，EdgeChromium 后端（Windows） |

## 核心设计模式

- **ReAct 循环**：AgentLoop 实现"思考→行动→观察"循环
- **消息总线**：渠道与处理器通过 EnterpriseMessageQueue 解耦
- **注册表模式**：工具、提供商、渠道均通过注册表动态管理
- **监督者模式**：渠道断连自动重连（指数退避 5s→300s）
- **分层记忆**：短期（对话历史 + 滚动窗口总结）→ 长期（MEMORY.md 行式存储）
- **零配置安全**：本地免认证，远程自动保护（TCP 层 IP 检测）

# 工具系统模块 (`backend/modules/tools/`)

> AI Agent 可调用的工具集合，采用统一抽象基类和注册表模式。

## 架构设计

```
AgentLoop
    │
    └── ToolRegistry.execute(tool_name, arguments)
            │
            ├── 参数验证（JSON Schema）
            ├── 审计日志记录
            └── Tool.execute(arguments)
                    │
            ┌───────┼───────┐───────┐
            │       │       │       │
         文件系统  Shell   Web   记忆  ...
```

---

## 核心基础设施

### Tool — 工具抽象基类

所有工具的基类，定义统一接口。

```python
class Tool(ABC):
    name: str               # 工具名称
    description: str        # 工具描述（给 LLM 看）
    parameters: dict        # JSON Schema 参数定义

    @abstractmethod
    async def execute(self, arguments: dict) -> str:
        """执行工具，返回文本结果"""
        ...
```

### ToolRegistry — 工具注册表

管理所有注册工具的生命周期和执行。

| 方法 | 功能 |
|------|------|
| `register(tool)` | 注册工具 |
| `unregister(name)` | 注销工具 |
| `get(name)` | 获取工具实例 |
| `list_tools()` | 列出所有工具 |
| `execute(name, args)` | 验证参数并执行工具 |

**审计集成**：每次工具执行自动记录到 `FileAuditLogger` 和 `ToolConversationHistory`。

### register_all_tools — 统一注册入口

按顺序注册所有内置工具：文件系统 → Shell → Web → Spawn → SendMedia → Screenshot → FileSearch → Memory → Cron。

---

## 内置工具列表

### 文件系统工具 (`filesystem.py`)

| 工具名 | 功能 | 隐藏 |
|--------|------|------|
| `read_file` | 读取文件内容（支持行号显示、行范围读取） | 是 |
| `write_file` | 写入/追加文件 | 是 |
| `edit_file` | 编辑文件（文本替换 / 按行编辑） | 是 |
| `list_dir` | 列出目录内容 | 是 |

**安全机制**：`WorkspaceValidator` 强制所有路径必须在工作空间目录内，防止路径遍历攻击。

### Shell 工具 (`shell.py`)

| 工具名 | 功能 | 隐藏 |
|--------|------|------|
| `shell` | 执行 Shell 命令 | 是 |

**安全机制**：
- 危险命令正则拦截（`rm -rf /`、`format`、`del /s` 等）
- 路径遍历检测
- 命令超时控制
- 跨平台编码检测（GBK / UTF-8）

### Web 工具 (`web.py`)

| 工具名 | 功能 |
|--------|------|
| `web_search` | Brave Search API 搜索 |
| `web_fetch` | URL 内容提取 |

**内容提取策略**：trafilatura 优先 → readability 降级 → strip_tags 最终回退。

支持 Markdown 输出和批量抓取。

### 记忆工具 (`memory_tool.py`)

| 工具名 | 功能 |
|--------|------|
| `memory_write` | 写入长期记忆 |
| `memory_search` | 搜索长期记忆 |
| `memory_read` | 读取长期记忆 |

桥接 `MemoryStore`，让 Agent 能主动管理用户记忆。

### 子代理工具 (`spawn.py`)

| 工具名 | 功能 |
|--------|------|
| `spawn` | 创建后台异步子任务 |

通过 `SubagentManager` 创建独立的 Agent 实例执行复杂任务。

### 截图工具 (`screenshot.py`)

| 工具名 | 功能 |
|--------|------|
| `screenshot` | 截取屏幕或网页 |

支持两种模式：
- 桌面截图（mss 库）
- 网页截图（Playwright）

### 文件搜索工具 (`file_search.py`)

| 工具名 | 功能 |
|--------|------|
| `file_search` | 在工作空间内搜索文件 |

支持通配符匹配、文件类型过滤、递归深度控制。

### 媒体发送工具 (`send_media.py`)

| 工具名 | 功能 |
|--------|------|
| `send_image` | 发送媒体文件到渠道 |

**发送流程**：
1. 解析当前会话 → 识别渠道
2. QQ 渠道 → 腾讯 COS 上传 → 发送 URL
3. 其他渠道 → 本地文件路径发送

### 定时任务工具 (`cron.py`)

| 工具名 | 功能 |
|--------|------|
| `cron` | Agent 创建/管理定时任务 |

允许 AI 代理自主创建/列出/删除/启用/禁用 Cron 任务。

---

## 辅助组件

### FileAuditLogger — 文件审计日志

按日期分割的 JSON 格式审计日志。

```
data/audit/
├── tool_audit_2024-01-15.jsonl
├── tool_audit_2024-01-16.jsonl
└── ...
```

**特性**：自动清理 30 天前的旧日志。

### ToolConversationHistory — 工具调用对话历史

双模式存储：
- **内存模式**：`collections.deque` 快速访问
- **数据库模式**：`ToolConversation` 模型持久化

支持 `message_id` 回填（工具调用发生时消息尚未保存到数据库）。

### TencentOSSUploader — 腾讯云 COS 上传

用于 QQ 渠道图片发送的 COS 上传器，HMAC-SHA1 签名认证。

---

## 工具分类

| 分类 | 工具 | 可见性 |
|------|------|--------|
| 文件操作 | read_file, write_file, edit_file, list_dir | 隐藏 |
| 系统操作 | shell | 隐藏 |
| 网络工具 | web_search, web_fetch | 可见 |
| 记忆管理 | memory_write, memory_search, memory_read | 可见 |
| 任务管理 | spawn, cron | 可见 |
| 媒体处理 | screenshot, send_image | 可见 |
| 文件搜索 | file_search | 可见 |

> **隐藏工具**：前端不展示，禁止通过 API 直接调用，仅由 Agent 内部使用。

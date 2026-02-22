# Agent 核心模块 (`backend/modules/agent/`)

> 系统的"大脑"，实现 ReAct（Reason + Act）对话循环、上下文构建、记忆管理、技能加载和子代理调度。

## 模块文件概览

| 文件 | 核心类/函数 | 功能 |
|------|------------|------|
| `loop.py` | `AgentLoop` | ReAct 对话循环 |
| `context.py` | `ContextBuilder` | 系统提示词和多模态消息构建 |
| `memory.py` | `MemoryStore` / `ConversationSummarizer` | 长期记忆存储与对话总结 |
| `analyzer.py` | `MessageAnalyzer` | 对话分析（过滤、判断、分割） |
| `compactor.py` | — | 上下文压缩 |
| `skills.py` | `SkillsLoader` / `Skill` | 技能加载管理 |
| `subagent.py` | `SubagentManager` | 子代理任务管理 |
| `heartbeat.py` | `HeartbeatService` | 主动问候服务 |
| `task_manager.py` | `CancellationToken` | 协作式任务取消 |
| `personalities.py` | `get_personality_prompt()` | 12 种性格提示词 |
| `prompts.py` | 模板常量 | LLM 提示词模板 |

---

## AgentLoop — 核心对话循环

`AgentLoop` 是整个系统最核心的组件，实现标准的 ReAct 循环：

```
用户消息 → 构建上下文 → 调用 LLM → 解析响应
                                        │
                           ┌────────────┤
                           │            │
                      有工具调用    无工具调用
                           │            │
                     执行工具       返回响应文本
                           │
                     结果作为观察
                           │
                     重新调用 LLM ← ─ ─ ─ ─ ─ ─ ┘
                     （最多 25 次迭代）
```

**关键特性**：
- **流式响应**：`AsyncIterator[StreamChunk]` 实时推送文本和工具调用
- **取消支持**：通过 `CancellationToken` 实现协作式取消
- **最大迭代**：默认 25 次工具调用迭代，防止无限循环
- **重试机制**：LLM 调用失败时自动重试
- **直接处理**：`process_direct()` 用于非交互场景（Cron 任务、渠道消息）

---

## ContextBuilder — 上下文构建器

负责构建发送给 LLM 的完整上下文。

**构建内容**：
1. **系统提示词**：AI 身份、名字、用户称呼
2. **性格指令**：根据配置的性格类型注入对应提示词
3. **技能上下文**：已加载技能的内容
4. **安全准则**：危险命令检测规则
5. **工作空间信息**：当前工作目录
6. **长期记忆**：从 MEMORY.md 加载的相关记忆

**多模态支持**：自动将图片附件编码为 Base64 Data URL 嵌入消息。

---

## MemoryStore — 长期记忆系统

基于单文件 `MEMORY.md` 的行式记忆存储。

**存储格式**：
```markdown
[2024-01-15 14:30:00] [对话总结] 用户喜欢Python编程，正在学习FastAPI
[2024-01-15 15:00:00] [用户偏好] 偏好暗色主题，使用VS Code
```

**核心操作**：
| 方法 | 功能 |
|------|------|
| `append(content, source)` | 追加记忆条目 |
| `search(keywords)` | 关键词搜索（支持 AND/OR） |
| `read(start, end)` | 按行号范围读取 |
| `delete(line_numbers)` | 按行号删除 |
| `get_all()` | 获取全部内容 |
| `get_stats()` | 统计信息（条数、来源、日期范围） |

---

## ConversationSummarizer — 对话总结器

使用 LLM 将历史对话压缩为简洁记忆条目。

**触发条件**：
- 消息超过 30 条或 15000 字符（自动总结）
- 滚动窗口溢出（`max_history` 限制）
- 手动触发

**流程**：
```
旧消息 → LLM 总结 → 记忆条目 → 写入 MEMORY.md
                              → 更新 Session.last_summarized_msg_id
```

---

## MessageAnalyzer — 对话分析器

智能分析对话内容，辅助记忆和总结决策。

| 方法 | 功能 |
|------|------|
| `filter_meaningful()` | 过滤无意义短消息 |
| `should_summarize()` | 判断是否需要总结 |
| `split_messages()` | 分割消息（保留最近 N 条） |

---

## SkillsLoader — 技能加载器

管理和加载 `skills/` 目录下的技能插件。

**技能结构**：
```
skills/
└── weather/
    ├── SKILL.md          # 技能定义（YAML frontmatter + Markdown 内容）
    └── scripts/
        └── weather.py    # 实现脚本
```

**加载策略**：
- **always-load**：始终加载到系统提示词
- **按需加载**：根据对话上下文决定是否注入
- **优先级**：工作空间技能 > 内置技能

**技能元数据**（YAML frontmatter）：
```yaml
---
name: weather
description: 天气查询
auto_load: true
requirements: []
---
```

---

## SubagentManager — 子代理管理器

为复杂任务创建独立的后台 Agent 实例。

**特性**：
- 每个子代理拥有独立的 `ToolRegistry`（会话隔离）
- 任务生命周期管理：创建 → 执行 → 完成/失败/取消
- 进度追踪和通知推送
- 自动清理过期任务

---

## HeartbeatService — 主动问候服务

在用户空闲时主动发起问候。

**决策流程**：
```
检查用户空闲时间
    │
    ├── 未超过阈值 → 跳过
    │
    └── 超过阈值
         │
         ├── 免打扰时段 → 跳过
         │
         └── 非免打扰
              │
              └── 随机概率通过 → LLM 生成问候语 → 推送
```

---

## CancellationToken — 取消令牌

协作式取消机制，支持注册回调。

```python
token = CancellationToken()
token.on_cancel(cleanup_callback)

# 在 AgentLoop 中检查
if token.is_cancelled:
    break

# 外部取消
token.cancel()  # 触发所有注册的回调
```

---

## 性格系统

12 种预设性格，通过配置选择：

| ID | 性格 | 风格 |
|----|------|------|
| `grumpy` | 暴躁老哥 | 毒舌但专业 |
| `gentle` | 温柔姐姐 | 亲切耐心 |
| `zen` | 佛系大师 | 淡定从容 |
| `scholar` | 学术大佬 | 严谨学术 |
| `funny` | 搞笑达人 | 幽默风趣 |
| `poet` | 文艺青年 | 诗意优雅 |
| `cold` | 高冷学霸 | 简洁高效 |
| `warm` | 暖心好友 | 温暖关怀 |
| `chuuni` | 中二少年 | 热血中二 |
| `pirate` | 海盗船长 | 豪放不羁 |
| `cat` | 猫娘 | 可爱卖萌 |
| `butler` | 管家 | 绅士专业 |

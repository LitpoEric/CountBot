# 工作区模板文档机制最小使用指南

本文是 CountBot 工作区模板机制的最小上手文档，目标是 5 分钟内可用。

## 1. 这套机制解决什么问题

- 让 Agent 有稳定的“自我认知”和“用户认知”
- 把一次性对话偏好沉淀到文件，避免会话重启后丢失
- 让心跳不只会问候，还能执行定期检查任务
- 让应用启动后自动做一次你定义的检查动作

## 2. 会自动生成哪些文件

首次启动后，工作区 `role/` 目录会自动种子以下文件：

- `role/AGENTS.md`：工作区主规则
- `role/SOUL.md`：行为准则
- `role/IDENTITY.md`：Agent 身份卡片
- `role/USER.md`：用户档案
- `role/TOOLS.md`：本地工具/环境笔记
- `role/HEARTBEAT.md`：心跳任务清单
- `role/BOOT.md`：启动检查清单
- `role/BOOTSTRAP.md`：首次引导脚本（完成引导后建议删除）
- `.countbot/workspace-state.json`：工作区状态跟踪
- `docs/workspace-templates/`：模板备份目录（只读参考）

## 3. 最小配置步骤（推荐顺序）

### 第一步：完成首次引导

1. 打开 `role/BOOTSTRAP.md`
2. 和 Agent 完成“我是谁、你是谁、风格是什么”的首次对话
3. 让 Agent 填充 `role/IDENTITY.md` 与 `role/USER.md`
4. 完成后删除 `role/BOOTSTRAP.md`

### 第二步：补充行为与工具上下文

- 在 `role/SOUL.md` 写清楚行为边界（例如：外发消息前必须确认）
- 在 `role/TOOLS.md` 写本地信息（服务地址、SSH 别名、设备昵称等）

### 第三步：设置启动检查和心跳任务

- 在 `role/BOOT.md` 写“启动后要做什么”
- 在 `role/HEARTBEAT.md` 写“周期性要检查什么”

## 4. BOOT.md 最小示例

`role/BOOT.md` 只读取非注释行（非 `#` 开头）。

示例：

```md
# 启动后执行一次
读取 memory/MEMORY.md 与最近上下文，给我一段不超过120字的今日状态摘要。
检查当前工作区是否有未提交改动，并告诉我是否需要处理。
```

## 5. HEARTBEAT.md 最小示例

`role/HEARTBEAT.md` 为空或只有注释时，系统回退到默认问候行为。

示例：

```md
# 每次心跳执行
检查最近记忆是否需要整理到 memory/MEMORY.md。
检查今天是否有未完成的关键事项；若没有则返回 HEARTBEAT_OK。
如果发现需要我立刻处理的事项，发一条不超过120字的提醒。
```

## 6. 字段优先级（重要）

当存在工作区文档时，身份信息优先级如下：

1. `role/IDENTITY.md` / `role/USER.md` 中显式字段
2. `config` 中 `persona` 默认值
3. 系统兜底默认值

这意味着你可以通过编辑文档即时改变 Agent 的“身份与称呼”，不必改配置文件。

## 7. 常见问题

### Q1：为什么我写了 role/HEARTBEAT.md 但没收到消息？

- 心跳仍受空闲时长、免打扰时段、每日上限控制
- 如果任务判断“无需触达”，会返回 `HEARTBEAT_OK` 并保持静默

### Q2：role/BOOT.md 会不会每条都发消息？

- 不一定。它会在启动阶段作为任务执行，是否发消息由任务结果决定

### Q3：是否会覆盖我手工改过的文档？

- 不会。模板种子只在文件不存在时创建，不覆盖现有内容

## 8. 最佳实践（最小版）

- `role/SOUL.md` 只写长期有效原则，不写短期任务
- `role/TOOLS.md` 只写环境事实，不写敏感密钥
- `role/HEARTBEAT.md` 保持短小，避免过长导致执行噪音
- 每周回顾一次 `role/IDENTITY.md` 与 `role/USER.md`，持续校准人设和称呼

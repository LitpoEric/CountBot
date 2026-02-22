# 技能插件系统 (`skills/`)

> 可扩展的技能插件架构，每个技能独立目录，通过 SKILL.md 定义元数据和使用说明。

## 技能架构

```
skills/
├── .gitkeep
├── weather/                    # 技能目录
│   ├── SKILL.md               # 技能定义（YAML frontmatter + 使用说明）
│   └── scripts/               # 实现脚本
│       └── weather.py
├── news/
│   ├── SKILL.md
│   └── scripts/
│       └── news.py
└── ...
```

### SKILL.md 格式

```markdown
---
name: weather
description: 天气查询
auto_load: true
requirements: []
---

# 使用说明

（Markdown 格式的技能说明，注入到 Agent 的系统提示词中）
```

### 加载机制

由 `SkillsLoader`（`backend/modules/agent/skills.py`）管理：

1. 扫描 `skills/` 目录下的所有子目录
2. 解析每个 `SKILL.md` 的 YAML frontmatter
3. `auto_load=true` 的技能始终注入系统提示词
4. 其他技能按需加载
5. 工作空间技能优先级高于内置技能

---

## 内置技能列表

### 1. weather — 天气查询

| 项目 | 说明 |
|------|------|
| 功能 | 全球城市天气查询和多日预报 |
| 外部服务 | wttr.in（免费，无需 API Key） |
| 配置 | 无需配置，开箱即用 |

**命令示例**：
```bash
python scripts/weather.py 北京           # 实时天气
python scripts/weather.py Beijing 3      # 3天预报
python scripts/weather.py 上海 --unit uscs  # 美制单位
```

**实现特点**：
- 纯 Python 标准库（urllib）
- 支持中文、英文、拼音城市名
- 预报只显示关键时段（6:00, 12:00, 18:00, 21:00）减少输出

---

### 2. news — 新闻查询

| 项目 | 说明 |
|------|------|
| 功能 | 中文新闻和全球 AI 技术资讯 |
| 外部服务 | RSS 源 + 网页抓取（免费，无需 API Key） |
| 配置 | 无需配置，开箱即用 |

**支持分类**：时政、财经、科技、社会、国际、体育、娱乐、AI 技术、AI 社区

**新闻源**：
- 中文：人民网、新华网、澎湃新闻、36氪、IT之家
- AI：MIT Tech Review、OpenAI Blog、Google AI Blog、DeepMind Blog

**命令示例**：
```bash
python scripts/news.py                    # 综合新闻
python scripts/news.py --category tech    # 科技新闻
python scripts/news.py --keyword AI       # 关键词过滤
python scripts/news.py --count 20         # 指定数量
```

**实现特点**：
- 并发请求（ThreadPoolExecutor）
- 自动去重（按标题）
- 多样性优化：交错展示不同来源

---

### 3. baidu-search — 百度 AI 搜索

| 项目 | 说明 |
|------|------|
| 功能 | 网页搜索、百度百科、秒懂百科、AI 智能生成 |
| 外部服务 | 百度千帆平台 API |
| 配置 | 需要 `api_key`（免费额度 100 次/天） |

**搜索类型**：
| 类型 | 说明 |
|------|------|
| `search` | 网页搜索（最长 72 字符） |
| `baike` | 百度百科词条 |
| `video` | 秒懂百科视频 |
| `ai` | AI 智能生成（ernie-4.5-turbo-32k） |

**命令示例**：
```bash
python scripts/search.py search "FastAPI教程"
python scripts/search.py baike "人工智能"
python scripts/search.py ai "解释量子计算的原理"
```

---

### 4. email — 邮件管理

| 项目 | 说明 |
|------|------|
| 功能 | 通过 QQ/163 邮箱发送和接收邮件 |
| 外部服务 | QQ IMAP/SMTP、163 POP3/SMTP |
| 配置 | 需要邮箱地址和授权码 |

**支持操作**：发送邮件、带附件邮件、接收邮件、检查新邮件、删除邮件

**命令示例**：
```bash
python scripts/mail.py send --to user@example.com --subject "测试" --body "内容"
python scripts/mail.py receive --count 5
python scripts/mail.py check
```

**实现特点**：
- QQ 邮箱删除默认移到"已删除"文件夹（可恢复）
- 自动处理多种邮件编码（UTF-8、GBK、GB2312）
- HTML 邮件自动转纯文本

---

### 5. image-analysis — 图片分析

| 项目 | 说明 |
|------|------|
| 功能 | 图片/视频分析与识别 |
| 外部服务 | 智谱 GLM-4V / 千问 Qwen-VL |
| 配置 | 需要对应平台的 API Key |

**支持输入**：本地图片、网络 URL、视频、文件

**命令示例**：
```bash
python scripts/vision.py analyze image.png "描述这张图片"
python scripts/vision.py analyze https://example.com/img.jpg "识别内容"
```

**实现特点**：
- 本地图片自动转 Base64 Data URL
- 智谱支持思考模式提升准确度
- 图片限制：5MB，6000x6000 像素

---

### 6. image-gen — 图片生成

| 项目 | 说明 |
|------|------|
| 功能 | 文本描述生成图片 |
| 外部服务 | ModelScope API |
| 配置 | 需要 ModelScope Access Token |

**命令示例**：
```bash
python scripts/generate.py "一只可爱的猫咪在花园里"
python scripts/generate.py "风景画" --size 1920x1080
python scripts/generate.py "动漫人物" --lora model_id:0.8
```

**实现特点**：
- 异步任务提交 + 自动轮询（超时 5 分钟）
- 支持 LoRA 风格叠加（最多 6 个）
- 自动下载生成图片到本地

---

### 7. map — 地图路线规划

| 项目 | 说明 |
|------|------|
| 功能 | 路线规划与 POI 搜索 |
| 外部服务 | 高德地图 API |
| 配置 | 需要高德地图 API Key |

**支持功能**：
| 功能 | 说明 |
|------|------|
| 驾车导航 | 路线规划 + 预计时间 |
| 步行导航 | 步行路线 |
| 骑行导航 | 骑行路线 |
| 公交查询 | 公交路线（需要城市编码） |
| 景点搜索 | 风景名胜 + 博物馆 |
| 餐厅搜索 | 中餐厅 + 外国餐厅 |

**命令示例**：
```bash
python scripts/map.py route "北京天安门" "北京故宫" --mode driving
python scripts/map.py search "西湖附近景点"
```

---

### 8. agent-browser — 浏览器自动化

| 项目 | 说明 |
|------|------|
| 功能 | 浏览器自动化（导航、表单、截图、数据提取） |
| 外部服务 | Playwright + agent-browser CLI |
| 配置 | 需要 Node.js |

**核心流程**：导航 → 快照（获取元素引用）→ 交互 → 重新快照

**支持特性**：
- 元素引用（@e1, @e2）和语义定位器
- 会话管理和状态持久化
- 并行会话支持

---

### 9. cron-manager — 定时任务管理

| 项目 | 说明 |
|------|------|
| 功能 | 定时任务 CRUD 和会话数据管理 |
| 外部服务 | CountBot 后端 REST API |
| 配置 | 需要后端服务运行 |

**支持操作**：创建/查看/修改/删除/启用/禁用任务、手动触发、会话消息管理

---

### 10. web-design — 网页设计与部署

| 项目 | 说明 |
|------|------|
| 功能 | 生成单页 HTML 并部署到 Cloudflare Pages |
| 外部服务 | Cloudflare Pages API |
| 配置 | 需要 Cloudflare API Token |

**技术栈**：Tailwind CSS + Chart.js + Font Awesome

**命令示例**：
```bash
python scripts/deploy.py page.html --name my-project
```

**实现特点**：
- 纯 Python + REST API，无需 Node.js 或 wrangler
- 自动创建项目和部署
- 文件上传分批处理（每批 ≤ 50MB）

---

## 技能开发指南

### 创建新技能

1. 在 `skills/` 下创建目录：
```
skills/my-skill/
├── SKILL.md
└── scripts/
    └── my_script.py
```

2. 编写 `SKILL.md`：
```markdown
---
name: my-skill
description: 技能描述
auto_load: false
requirements:
  - requests>=2.28.0
---

# 使用说明

通过以下命令使用此技能：
\`\`\`bash
python skills/my-skill/scripts/my_script.py <参数>
\`\`\`
```

3. 实现脚本，确保：
   - 支持命令行参数
   - 输出结构化结果（推荐 JSON）
   - 完善的错误处理

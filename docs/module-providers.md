# LLM 提供商模块 (`backend/modules/providers/`)

> 基于 LiteLLM 的统一 LLM 调用接口，支持 22+ 个提供商。

## 架构设计

```
AgentLoop
    │
    └── LLMProvider.chat_stream()
            │
            └── LiteLLMProvider
                    │
                    └── litellm.acompletion()
                            │
                    ┌───────┼───────┐───────┐
                    │       │       │       │
                 OpenAI  Claude  DeepSeek  Gemini  ...
```

---

## 核心类

### LLMProvider（抽象基类）

定义统一的流式调用接口。

```python
class LLMProvider(ABC):
    async def chat_stream(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncIterator[StreamChunk]:
        ...
```

**数据结构**：

```python
@dataclass
class StreamChunk:
    type: str          # "text" | "tool_call" | "reasoning"
    content: str       # 文本内容
    tool_call: ToolCall | None

@dataclass
class ToolCall:
    id: str            # 工具调用 ID
    name: str          # 工具名称
    arguments: str     # 参数 JSON 字符串
```

---

### LiteLLMProvider（实现类）

基于 LiteLLM 的具体实现，统一所有提供商的调用方式。

**关键特性**：

| 特性 | 说明 |
|------|------|
| 自动前缀 | 根据提供商自动添加 LiteLLM 模型前缀（如 `deepseek/deepseek-chat`） |
| 环境变量 | 自动配置 `OPENAI_API_KEY`、`ANTHROPIC_API_KEY` 等 |
| 流式累积 | 工具调用的参数通过流式 delta 累积解析 |
| 模型覆写 | 特定模型可覆盖参数（如 Kimi `temperature=1.0`） |
| 错误友好化 | API 错误码转换为中文用户提示 |
| 推理内容 | 支持 `reasoning_content`（思考过程）的流式输出 |

**错误处理示例**：
- `401 Unauthorized` → "API 密钥无效或已过期，请在设置中检查"
- `429 Too Many Requests` → "请求过于频繁，请稍后重试"
- `Connection Error` → "无法连接到 API 服务，请检查网络"

---

### ToolCallParser — 工具调用解析器

解析 LLM 返回的工具调用文本（适用于不支持原生工具调用的模型）。

**三种解析模式**：

| 模式 | 格式 | 示例 |
|------|------|------|
| JSON 格式 | `{"tool": "name", "arguments": {...}}` | 标准 JSON |
| 简单格式 | `tool_name(arg1, arg2)` | 类函数调用 |
| 纯 JSON | `{"name": "...", "args": {...}}` | 简化 JSON |

---

### TranscriptionProvider — 音频转文本

| Provider | 模型 | 端点 |
|----------|------|------|
| Groq | `whisper-large-v3-turbo` | `https://api.groq.com/openai/v1/audio/transcriptions` |
| OpenAI | `whisper-1` | `https://api.openai.com/v1/audio/transcriptions` |

---

## 支持的 Provider 列表

| Provider | 前缀 | 说明 |
|----------|------|------|
| OpenRouter | `openrouter/` | 聚合平台，支持多种模型 |
| Anthropic | `anthropic/` | Claude 系列 |
| OpenAI | — | GPT 系列 |
| DeepSeek | `deepseek/` | DeepSeek 系列 |
| Google Gemini | `gemini/` | Gemini 系列 |
| Moonshot (Kimi) | `openai/` | 国内大模型 |
| 智谱 (GLM) | `zhipu/` | GLM 系列 |
| Groq | `groq/` | 高速推理 |
| Mistral | `mistral/` | Mistral 系列 |
| Cohere | `cohere/` | Command 系列 |
| Together AI | `together_ai/` | 开源模型托管 |
| 通义千问 | `openai/` | 阿里云大模型 |
| 腾讯混元 | `openai/` | 腾讯大模型 |
| 百度千帆 | `openai/` | 百度大模型 |
| 字节豆包 | `openai/` | 字节大模型 |
| 零一万物 | `openai/` | Yi 系列 |
| 百川 | `openai/` | 百川系列 |
| MiniMax | `openai/` | MiniMax 系列 |
| vLLM | `openai/` | 本地部署 |
| Ollama | `ollama/` | 本地模型 |
| LM Studio | `openai/` | 本地模型 |
| 自定义 API | `openai/` | 兼容 OpenAI 格式的自定义端点 |

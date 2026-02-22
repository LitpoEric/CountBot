# 工具函数模块 (`backend/utils/`)

> 提供日志、进程管理和 SSL 兼容性处理等基础工具函数。

---

## 日志配置 (`logger.py`)

### setup_logger()

使用 Loguru 配置日志系统。

| 输出目标 | 级别 | 轮转 | 保留 | 压缩 |
|----------|------|------|------|------|
| 控制台 | INFO | — | — | — |
| `data/logs/app.log` | DEBUG | 每天 | 7 天 | zip |
| `data/logs/error.log` | ERROR | 每天 | 30 天 | — |

**日志目录**：`data/logs/`

---

## 进程管理 (`process_manager.py`)

### ProcessManager

管理进程生命周期，处理孤儿进程。

| 方法 | 功能 |
|------|------|
| `cleanup_orphaned_processes()` | 清理孤儿进程（主进程 + 飞书 WebSocket 工作进程） |
| `write_pid_file()` | 写入当前进程 PID 到文件 |
| `remove_pid_file()` | 删除 PID 文件 |

**孤儿进程清理**：
- 主进程：检查 `data/countbot.pid`，若进程已不存在则清理文件
- 飞书工作进程：检查 `data/feishu_ws_worker.pid`，终止并清理

**进程终止策略**：先 `SIGTERM` → 等待超时 → `SIGKILL`

### SignalHandler

优雅关闭信号处理器。

| 信号 | 处理 |
|------|------|
| `SIGTERM` | 清理 PID 文件并退出 |
| `SIGINT` | 清理 PID 文件并退出 |
| `SIGHUP` | 清理 PID 文件并退出（Unix） |

### 便捷函数

```python
cleanup_all_processes()     # 清理所有孤儿进程
setup_graceful_shutdown()   # 设置优雅关闭机制
```

---

## SSL 兼容性 (`ssl_compat.py`)

### ensure_ssl_certificates()

跨平台 SSL 证书兼容性处理，解决 API 调用时的证书验证问题。

| 平台 | 处理方式 |
|------|---------|
| macOS | 通过 certifi 库指定 CA 证书路径（`SSL_CERT_FILE` 环境变量） |
| Windows | 从系统证书库（CA/ROOT/MY）加载证书到 SSL 上下文 |
| Linux | 通常无需额外处理 |

**macOS 配置**：
```python
os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()
```

**Windows 配置**：
遍历系统证书库 `CA`、`ROOT`、`MY`，将 DER 编码的证书加载到默认 SSL 上下文。

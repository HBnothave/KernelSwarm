# Ascend C 源码工程规范检查工具 (ascend-c-source-lint-tools)

两个针对 Ascend C 源码文本的静态规则检查工具：队列 EnQue/DeQue 与同步原语核查、非对齐搬运与半精度等精度风险规则扫描。

## 文件组成

- `tools/queue_sync_check.py`：自包含 openJiuwen `Tool` 子类 `AscendCQueueSyncTool`（同时实现 `invoke` 与 `stream`）
- `tools/precision_rule_check.py`：自包含 openJiuwen `Tool` 子类 `AscendCPrecisionRuleTool`（同时实现 `invoke` 与 `stream`）
- `skills/source-lint-guide/SKILL.md`：使用指南
- `avatars/avatar.png`：图标
- `manifest.json`：插件清单

## 依赖

Python 3.9+，`openjiuwen` Python SDK（继承 `Tool`/`ToolCard`）；无网络与命令行执行依赖。

## 输入与输出

输入：各工具的 JSON Schema 定义参数（见 `manifest.json` 与 SKILL.md）。输出：统一 `{"success": bool, ...}` 字典。

## 使用示例

安装依赖后在 openJiuwen 中加载插件 `manifest.json` 即可直接调用两个工具；例如调用 `队列与同步原语核查`，参数：`{"source": "TQue<QuePosition::VECIN, 2> q; q.EnQue(x); q.DeQue(x); q.EnQue(y); SetFlag<HardEvent::MTE2_V>();"}`。

本地在项目 `openJiuwen` `.venv` 环境真实实例化 `AscendCQueueSyncTool` 并调用 `await tool.invoke(inputs)`（同时验证了 `stream` 输出一致）实测结果：

输入参数：

```json
{"source": "TQue<QuePosition::VECIN, 2> q; q.EnQue(x); q.DeQue(x); q.EnQue(y); SetFlag<HardEvent::MTE2_V>();"}
```

实测输出：

```json
{
  "success": true,
  "queues": [
    {
      "queue": "q",
      "EnQue": 2,
      "DeQue": 1,
      "balanced_in_static_count": false
    }
  ],
  "unbalanced_queues": [
    "q"
  ],
  "sync_primitive_lines": [
    {
      "line": 1,
      "text": "TQue<QuePosition::VECIN, 2> q; q.EnQue(x); q.DeQue(x); q.EnQue(y); SetFlag<HardEvent::MTE2_V>();"
    }
  ],
  "pipe_or_queue_declarations": 1,
  "note": "Static occurrence counts only; verify branches and cross-pipe handshakes manually."
}
```

## 适用边界与诚实声明

纯本地确定性计算/静态文本规则，输出不包含硬件上板实测数据承诺。

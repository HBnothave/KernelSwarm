---
name: source-lint-guide
description: 两个针对 Ascend C 源码文本的静态规则检查工具：队列 EnQue/DeQue 与同步原语核查、非对齐搬运与半精度等精度风险规则扫描。 包含 队列与同步原语核查 与 精度相关规则扫描 两个 openJiuwen 工具的使用规范、参数与边界。
---

# Ascend C 源码工程规范检查工具 使用指南

两个针对 Ascend C 源码文本的静态规则检查工具：队列 EnQue/DeQue 与同步原语核查、非对齐搬运与半精度等精度风险规则扫描。

## 包含工具

1. **队列与同步原语核查**（`ascendc_queue_sync_check`）：解析源码中每个队列变量的 EnQue/DeQue 出现次数以及 TQue 模板深度、SetFlag/WaitFlag/PipeBarrier 等同步调用位置，给出队列计数失衡与同步复核清单。
2. **精度相关规则扫描**（`ascendc_precision_rule_check`）：扫描源码中的非对齐 DataCopy、半精度转换、循环标量 SetValue、缺失 kernel_operator.h 等影响数值精度的工程模式，按严重度汇总并给出补测试建议。

## 使用示例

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

## 依赖

Python 3.9+，已安装 `openjiuwen` SDK（`openjiuwen.core.foundation.tool.Tool` 与 `ToolCard`）。工具内部计算仅使用 Python 标准库，不调用 shell、不访问网络、不需要 API Key。

## 边界

本插件提供静态算术、规则扫描或统计分析能力；所有返回结果都不替代真实 CANN 编译或 NPU 硬件测试报告。

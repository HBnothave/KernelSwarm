# Ascend C 算子源码审查专家 (ascend-c-kernel-reviewer)

针对 Ascend C kernel 与 host 源码的静态审查专家模板，结合可复跑规则扫描脚本输出分级问题清单、源码行号定位与人工复核优先级。

## 文件组成

- `manifest.json`：专家包清单（`package_type: agent_template`）
- `persona/ascend-c-kernel-reviewer.md`：专家角色定位、方法论与输出规范
- `scripts/source_audit.py`：配套量化分析脚本（纯标准库、可直接运行）
- `avatars/avatar.png`：头像
- `README.md`：说明与实测示例

## 依赖

Python 3.9+（仅标准库），导入 openJiuwen 生态的 Agent 运行时即可加载 `manifest.json`；脚本可脱离平台单独用 `python` 运行。

## 输入与输出

输入：自然语言问题描述，或脚本 CLI 参数（JSON 数组/CSV 列表）。输出：带 `result` 或 `error` 的结构化 JSON 与专家分析报告。

## 使用示例

1. 在 openJiuwen 中导入本专家包（`manifest.json`）。
2. 对话中输入示例：『请用Ascend C 算子源码审查专家分析这组数据』。
3. 或直接命令行运行脚本验证计算结果：`python scripts/source_audit.py --source #include "kernel_operator.h"
void k(){ DataCopy(a, b, 1001); SetFlag<HardEvent::V_MTE2>(); q.EnQue(x); }`。

本地实跑命令：`python scripts/scripts/source_audit.py --source #include "kernel_operator.h"
void k(){ DataCopy(a, b, 1001); SetFlag<HardEvent::V_MTE2>(); q.EnQue(x); }`

实测输出（退出码 0，`ok: true`）：

```json
{
  "ok": true,
  "result": {
    "origin": "inline",
    "review_score_static": 83,
    "lint": {
      "findings": [
        {
          "rule_id": "KS006",
          "severity": "info",
          "line": 2,
          "message": "包含同步/屏障原语，请人工复核配对与 TPipe 依赖关系，静态工具不验证时序正确性。"
        },
        {
          "rule_id": "KS002",
          "severity": "warning",
          "line": 0,
          "message": "队列 q 的 EnQue(1) 与 DeQue(0) 出现次数不一致（静态计数，需人工确认条件分支）。"
        }
      ],
      "finding_count": 2,
      "lines": 2,
      "disclaimer": "Heuristic static lint for Ascend C text; does not compile or guarantee hardware correctness."
    },
    "severity_summary": {
      "warning": 1,
      "info": 1
    },
    "manual_review_checklist": [
      {
        "topic": "TQue 生产者消费者配对",
        "required": false,
        "note": "确认 EnQue/DeQue 与 AllocTensor/FreeTensor 在分支两侧配对，无死等风险。"
      },
      {
        "topic": "多核切分边界",
        "required": false,
        "note": "核对 GetBlockIdx 偏移计算与尾核剩余元素边界，防越界访存。"
      },
      {
        "topic": "Tiling 参数一致性",
        "required": false,
        "note": "确认 host 侧 Tiling 下发字段与 kernel 侧读取字段类型/对齐一致。"
      }
    ]
  }
}
```

负向参数实测返回退出码 `2` 与 `{"ok": false, "error": ...}`。

## 适用边界与诚实声明

静态建模与统计辅助工具，所有上板性能与精度结论以真实 CANN/NPU 测试为准。

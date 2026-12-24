---
name: ascend-api-constraint-linter
version: 1.0.0
description: 对 Ascend C kernel 源码文本做快速静态规则体检：检查非对齐 DataCopy 调用、队列 EnQue/DeQue 次数不一致、循环内 SetValue 性能隐患、半精度类型转换风险、头文件缺失与同步屏障提示，输出带行号的 JSON 问题清单。
---

# Ascend C API 约束静态体检 Skill (ascend-api-constraint-linter)

对 Ascend C kernel 源码文本做快速静态规则体检：检查非对齐 DataCopy 调用、队列 EnQue/DeQue 次数不一致、循环内 SetValue 性能隐患、半精度类型转换风险、头文件缺失与同步屏障提示，输出带行号的 JSON 问题清单。

本 Skill 附带一个**零第三方依赖、纯 Python 标准库**的可执行命令行脚本 `api_lint.py`，所有输出均为结构化 JSON，便于直接接入 KernelSwarm 蜂群的规格、开发、验证与交付节点。

## 何时使用

- 设计或评审 Ascend C 向量算子时，需要客观数值/静态规则辅助判断，而不是凭感觉下结论。
- 需要一份可复算、可粘贴到评审记录里的 JSON 证据片段。

## 依赖

Python 3.9+（仅标准库 `argparse` / `json` / `math` / `re`），无需安装第三方包，无需昇腾硬件。

## 运行命令

```bash
python api_lint.py --source #include "kernel_operator.h"
void k(){ q.EnQue(t); q.DeQue(t); q.EnQue(u); x.DataCopy(t,u,128); }
```

## 输入说明

`--file <路径>` 读取本地源码文件（推荐），或 `--source <文本>` 直接传源码片段。二选一；同时给出时优先读 `--file`。`--file` 仅按 UTF-8 文本读取，不执行任何命令。

## 规则表

| 规则 | 级别 | 含义 |
|---|---|---|
| KS001 | warning | 使用 DataCopy 而非 DataCopyPad，非 32B 对齐规模可能越界 |
| KS002 | warning | 同名队列 EnQue 与 DeQue 出现次数不一致（需人工确认条件分支） |
| KS003 | info | 循环内 SetValue 单元素写标量性能低，建议 Vector API |
| KS004 | info | 出现 half/bfloat16 或显式类型转换，提示补精度用例 |
| KS005 | warning | 未包含 kernel_operator.h |
| KS006 | info | 含 SetFlag/WaitFlag/PipeBarrier/SyncAll，提示人工复核同步配对 |

## 输出字段

所有正常调用返回 `{"ok": true, "result": ...}`（退出码 0）；参数不合法时返回 `{"ok": false, "error": "..."}` 并以退出码 2 退出。

## 适用边界

基于正则与行文本的启发式静态规则，不理解 C++ 作用域或条件分支，可能产生误报/漏报；不能证明代码可编译，也不能证明 NPU 时序正确。

实际命令：

```bash
python api_lint.py --source "#include "kernel_operator.h"
void k(){ q.EnQue(t); q.DeQue(t); q.EnQue(u); x.DataCopy(t,u,128); }"
```

实测输出（退出码 0）：

```json
{
  "ok": true,
  "result": {
    "findings": [
      {
        "rule_id": "KS001",
        "severity": "warning",
        "line": 2,
        "message": "使用 DataCopy 而非 DataCopyPad；若元素数不满足 32B 对齐请改用 DataCopyPad 并处理尾块。"
      },
      {
        "rule_id": "KS002",
        "severity": "warning",
        "line": 0,
        "message": "队列 q 的 EnQue(2) 与 DeQue(1) 出现次数不一致（静态计数，需人工确认条件分支）。"
      }
    ],
    "finding_count": 2,
    "lines": 2,
    "disclaimer": "Heuristic static lint for Ascend C text; does not compile or guarantee hardware correctness."
  }
}
```

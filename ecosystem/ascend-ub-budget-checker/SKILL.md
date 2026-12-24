---
name: ascend-ub-budget-checker
version: 1.0.0
description: 在写 Ascend C kernel 前检查双缓冲/多队列下的 UB 容量是否溢出：输入 tile 元素数、数据类型字节数、张量数、缓冲份数与 UB 容量，输出对齐后字节数、占用率、剩余余量与容量上限建议 tile。
---

# 昇腾 UB 内存预算检查 Skill (ascend-ub-budget-checker)

在写 Ascend C kernel 前检查双缓冲/多队列下的 UB 容量是否溢出：输入 tile 元素数、数据类型字节数、张量数、缓冲份数与 UB 容量，输出对齐后字节数、占用率、剩余余量与容量上限建议 tile。

本 Skill 附带一个**零第三方依赖、纯 Python 标准库**的可执行命令行脚本 `ub_budget.py`，所有输出均为结构化 JSON，便于直接接入 KernelSwarm 蜂群的规格、开发、验证与交付节点。

## 何时使用

- 设计或评审 Ascend C 向量算子时，需要客观数值/静态规则辅助判断，而不是凭感觉下结论。
- 需要一份可复算、可粘贴到评审记录里的 JSON 证据片段。

## 依赖

Python 3.9+（仅标准库 `argparse` / `json` / `math` / `re`），无需安装第三方包，无需昇腾硬件。

## 运行命令

```bash
python ub_budget.py --tile 2048 --tensors 3 --ub-kb 192
```

## 参数说明

- `--tile`（必填语义）：单核单 tile 处理的元素数，正整数。
- `--dtype-bytes`：单个元素字节数（fp32=4，fp16=2），默认 4。
- `--tensors`：参与同时驻留 UB 的张量缓冲份数（如 x 输入、y 输出共 2 份，或含中间临时缓冲 3 份），默认 3。
- `--ub-kb`：可用 UB 容量（KB），默认 192（请按实际芯片型号与编译选项确认可用上限）。
- `--buffers`：缓冲倍数，双缓冲传 2，单缓冲传 1，支持 1–4。
- `--align`：字节对齐粒度，支持 32/64/128/256/512，默认 32。

## 输出字段

所有正常调用返回 `{"ok": true, "result": ...}`（退出码 0）；参数不合法时返回 `{"ok": false, "error": "..."}` 并以退出码 2 退出。

## 适用边界

只做静态字节容量算术（含对齐取整与缓冲倍数），不读取设备真实 UB 配置，也不替代编译期的 TPipe 实际分配报告；suggested_tile_max_under_ub 是容量上限参考而非性能最优 tile。

实际命令：

```bash
python ub_budget.py --tile 2048 --tensors 3 --ub-kb 192
```

实测输出（退出码 0）：

```json
{
  "ok": true,
  "result": {
    "tile_elements": 2048,
    "dtype_bytes": 4,
    "tensor_count": 3,
    "buffers": 2,
    "align_bytes": 32,
    "per_tensor_raw_bytes": 16384,
    "per_tensor_aligned_bytes": 16384,
    "total_ub_bytes": 49152,
    "ub_limit_bytes": 196608,
    "ub_limit_kb": 192.0,
    "usage_ratio": 0.25,
    "fits": true,
    "margin_bytes": 147456,
    "suggested_tile_max_under_ub": 8192,
    "scope": "Static UB capacity arithmetic only; real kernels also reserve queue metadata and extra buffers."
  }
}
```

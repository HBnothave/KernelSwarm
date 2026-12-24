# 昇腾 UB 内存预算检查 Skill

在写 Ascend C kernel 前检查双缓冲/多队列下的 UB 容量是否溢出：输入 tile 元素数、数据类型字节数、张量数、缓冲份数与 UB 容量，输出对齐后字节数、占用率、剩余余量与容量上限建议 tile。

## 文件组成

- `ub_budget.py`：自包含 CLI 与可导入函数
- `SKILL.md`：Agent 技能说明、参数与边界文档

## 依赖

Python 3.9+ 标准库（无第三方依赖、无硬件依赖）。

## 输入与输出

输入：命令行参数（见 SKILL.md）。输出：stdout 单行/多行 JSON，退出码 0 为成功、2 为参数错误。

## 使用示例

```bash
python ub_budget.py --tile 2048 --tensors 3 --ub-kb 192
```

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

## 适用边界与诚实声明

只做静态字节容量算术（含对齐取整与缓冲倍数），不读取设备真实 UB 配置，也不替代编译期的 TPipe 实际分配报告；suggested_tile_max_under_ub 是容量上限参考而非性能最优 tile。

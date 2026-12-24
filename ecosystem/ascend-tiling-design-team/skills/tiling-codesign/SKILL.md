---
name: tiling-codesign
description: 昇腾 Tiling 联合设计团专用协作技能：由 Tiling 负责人牵头，联合片上内存预算、多核切分策略与尾块对齐审计三位专家，为 Ascend C 向量算子制定兼顾 UB 容量与多核负载均衡的 Tiling 方案。
---

# tiling-codesign

## 何时使用

当用户的问题属于以下领域时使用本技能：由 Tiling 负责人牵头，联合片上内存预算、多核切分策略与尾块对齐审计三位专家，为 Ascend C 向量算子制定兼顾 UB 容量与多核负载均衡的 Tiling 方案。

## 协作分工

- **Tiling 方案负责人**（leader）：综合 UB 预算、多核切分与尾块对齐结论，输出候选 Tiling 决策矩阵与推荐参数
- **片上内存预算专家**（`ub_capacity_expert`）：精确核算多缓冲 UB 占用、32B 对齐字节数与驻留张量份数
- **多核切分规划师**（`split_strategy_planner`）：设计 block 划分、核间负载均衡与循环调度方案
- **尾块与对齐审计师**（`tail_alignment_auditor`）：审查非 32B 对齐形状、末核尾块与 DataCopyPad 边界风险

## 共享核验脚本

包根目录 `scripts/tiling_joint_eval.py` 为纯 Python 标准库 CLI，团队任意成员可运行它获取确定性计算结果：

```bash
python scripts/tiling_joint_eval.py 
```

团队共享核验脚本本地实跑：`python scripts/scripts/tiling_joint_eval.py `，真实输出：

```json
{
  "ok": true,
  "result": {
    "align_elements": 8,
    "plans": [
      {
        "tile": 256,
        "ub": {
          "tile_elements": 256,
          "dtype_bytes": 4,
          "tensor_count": 3,
          "buffers": 2,
          "align_bytes": 32,
          "per_tensor_raw_bytes": 2048,
          "per_tensor_aligned_bytes": 2048,
          "total_ub_bytes": 6144,
          "ub_limit_bytes": 196608,
          "ub_limit_kb": 192.0,
          "usage_ratio": 0.03125,
          "fits": true,
          "margin_bytes": 190464,
          "suggested_tile_max_under_ub": 8192,
          "scope": "Static UB capacity arithmetic only; real kernels also reserve queue metadata and extra buffers."
        },
        "core_split": {
          "total_chunks": 4096,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 253,
          "tail_ratio": 0.9883
        },
        "alignment_ok": true,
        "verdict": "ok"
      },
      {
        "tile": 512,
        "ub": {
          "tile_elements": 512,
          "dtype_bytes": 4,
          "tensor_count": 3,
          "buffers": 2,
          "align_bytes": 32,
          "per_tensor_raw_bytes": 4096,
          "per_tensor_aligned_bytes": 4096,
          "total_ub_bytes": 12288,
          "ub_limit_bytes": 196608,
          "ub_limit_kb": 192.0,
          "usage_ratio": 0.0625,
          "fits": true,
          "margin_bytes": 184320,
          "suggested_tile_max_under_ub": 8192,
          "scope": "Static UB capacity arithmetic only; real kernels also reserve queue metadata and extra buffers."
        },
        "core_split": {
          "total_chunks": 2048,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 509,
          "tail_ratio": 0.9941
        },
        "alignment_ok": true,
        "verdict": "ok"
      },
      {
        "tile": 1024,
        "ub": {
          "tile_elements": 1024,
          "dtype_bytes": 4,
          "tensor_count": 3,
          "buffers": 2,
          "align_bytes": 32,
          "per_tensor_raw_bytes": 8192,
          "per_tensor_aligned_bytes": 8192,
          "total_ub_bytes": 24576,
          "ub_limit_bytes": 196608,
          "ub_limit_kb": 192.0,
          "usage_ratio": 0.125,
          "fits": true,
          "margin_bytes": 172032,
          "suggested_tile_max_under_ub": 8192,
          "scope": "Static UB capacity arithmetic only; real kernels also reserve queue metadata and extra buffers."
        },
        "core_split": {
          "total_chunks": 1024,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 1021,
          "tail_ratio": 0.9971
        },
        "alignment_ok": true,
        "verdict": "ok"
      },
      {
        "tile": 2048,
        "ub": {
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
        },
        "core_split": {
          "total_chunks": 512,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 2045,
          "tail_ratio": 0.9985
        },
        "alignment_ok": true,
        "verdict": "ok"
      },
      {
        "tile": 4096,
        "ub": {
          "tile_elements": 4096,
          "dtype_bytes": 4,
          "tensor_count": 3,
          "buffers": 2,
          "align_bytes": 32,
          "per_tensor_raw_bytes": 32768,
          "per_tensor_aligned_bytes": 32768,
          "total_ub_bytes": 98304,
          "ub_limit_bytes": 196608,
          "ub_limit_kb": 192.0,
          "usage_ratio": 0.5,
          "fits": true,
          "margin_bytes": 98304,
          "suggested_tile_max_under_ub": 8192,
          "scope": "Static UB capacity arithmetic only; real kernels also reserve queue metadata and extra buffers."
        },
        "core_split": {
          "total_chunks": 256,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 4093,
          "tail_ratio": 0.9993
        },
        "alignment_ok": true,
        "verdict": "ok"
      },
      {
        "tile": 8192,
        "ub": {
          "tile_elements": 8192,
          "dtype_bytes": 4,
          "tensor_count": 3,
          "buffers": 2,
          "align_bytes": 32,
          "per_tensor_raw_bytes": 65536,
          "per_tensor_aligned_bytes": 65536,
          "total_ub_bytes": 196608,
          "ub_limit_bytes": 196608,
          "ub_limit_kb": 192.0,
          "usage_ratio": 1.0,
          "fits": true,
          "margin_bytes": 0,
          "suggested_tile_max_under_ub": 8192,
          "scope": "Static UB capacity arithmetic only; real kernels also reserve queue metadata and extra buffers."
        },
        "core_split": {
          "total_chunks": 128,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 8189,
          "tail_ratio": 0.9996
        },
        "alignment_ok": true,
        "verdict": "ok"
      },
      {
        "tile": 16384,
        "ub": {
          "tile_elements": 16384,
          "dtype_bytes": 4,
          "tensor_count": 3,
          "buffers": 2,
          "align_bytes": 32,
          "per_tensor_raw_bytes": 131072,
          "per_tensor_aligned_bytes": 131072,
          "total_ub_bytes": 393216,
          "ub_limit_bytes": 196608,
          "ub_limit_kb": 192.0,
          "usage_ratio": 2.0,
          "fits": false,
          "margin_bytes": -196608,
          "suggested_tile_max_under_ub": 8192,
          "scope": "Static UB capacity arithmetic only; real kernels also reserve queue metadata and extra buffers."
        },
        "core_split": {
          "total_chunks": 64,
          "active_cores": 20,
          "idle_cores": 0,
          "last_chunk_elements": 16381,
          "tail_ratio": 0.9998
        },
        "alignment_ok": true,
        "verdict": "ub_overflow"
      }
    ],
    "recommended": {
      "tile": 256,
      "ub": {
        "tile_elements": 256,
        "dtype_bytes": 4,
        "tensor_count": 3,
        "buffers": 2,
        "align_bytes": 32,
        "per_tensor_raw_bytes": 2048,
        "per_tensor_aligned_bytes": 2048,
        "total_ub_bytes": 6144,
        "ub_limit_bytes": 196608,
        "ub_limit_kb": 192.0,
        "usage_ratio": 0.03125,
        "fits": true,
        "margin_bytes": 190464,
        "suggested_tile_max_under_ub": 8192,
        "scope": "Static UB capacity arithmetic only; real kernels also reserve queue metadata and extra buffers."
      },
      "core_split": {
        "total_chunks": 4096,
        "active_cores": 20,
        "idle_cores": 0,
        "last_chunk_elements": 253,
        "tail_ratio": 0.9883
      },
      "alignment_ok": true,
      "verdict": "ok"
    },
    "ub_limit_tile_estimate": 8192
  }
}
```

（专家团对话决策由宿主模型按各成员 `persona.md`/`AGENT.md` 协同生成；此处展示包内共享核验脚本的真实运行输出。）

## 交付规范

- 每个结论标注证据来源（用户输入 / 脚本复算 / 经验假设）。
- 不执行 shell 拼接注入，不在未经用户授权时修改工程源码。
- 最终交付包含明确的负责人与最小验证动作。

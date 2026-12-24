# 昇腾 Tiling 联合设计团 (ascend-tiling-design-team)

由 Tiling 负责人牵头，联合片上内存预算、多核切分策略与尾块对齐审计三位专家，为 Ascend C 向量算子制定兼顾 UB 容量与多核负载均衡的 Tiling 方案。

## 文件组成

- `manifest.json`：专家团清单（`package_type: agent_group`，含 1 leader + 3 成员 + 1 协作技能）
- `agents/leader/AGENT.md` 与各成员 `persona.md`：角色人设与协作边界
- `skills/tiling-codesign/SKILL.md`：团队共享协作技能
- `scripts/tiling_joint_eval.py`：团队共享定量核验脚本（纯标准库、可独立运行）
- `avatars/avatar.png`：头像
- `README.md`：说明与实测示例

## 依赖

Python 3.9+（脚本零第三方依赖），兼容 openJiuwen `agent_group` 专家团加载机制。

## 输入与输出

输入：自然语言任务背景与参数数据。输出：多专家分角色评审意见 + Leader 综合决议与下一步验证清单。

## 使用示例

在 openJiuwen 中导入专家团后直接使用 `quick_inputs` 中的问题对话；也可本地验证脚本：`python scripts/tiling_joint_eval.py`。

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

## 适用边界与诚实声明

团队专家输出为工程决策辅助，不替代目标硬件上的真实测试验收。

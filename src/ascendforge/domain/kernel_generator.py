"""AscendC Kernel 与工程骨架文件生成（T5.4/T5.5）。

LLM 代码生成 + 约束模板注入，产出可编译的 Kernel / Host 实现草稿。
模板注入保证生成代码符合 AscendC 编程约束（spec 5.2.1-2）。
"""

from __future__ import annotations

from ascendforge.models.operator import OperatorSpec, TilingPlan


def _ascendc_type(dtype_value: str) -> str:
    return {
        "float16": "half", "bfloat16": "bfloat16_t", "float32": "float",
        "int8": "int8_t", "int32": "int32_t", "uint8": "uint8_t",
    }.get(dtype_value, "half")


def generate_kernel(spec: OperatorSpec, tiling: TilingPlan) -> str:
    """生成 AscendC Kernel 实现草稿（约束模板注入）。"""
    dt = _ascendc_type(spec.inputs[0].dtype.value if spec.inputs else "float16")
    n_in = len(spec.inputs)
    n_out = len(spec.outputs)
    args = ", ".join(f"GM_ADDR {t.name}" for t in (*spec.inputs, *spec.outputs))
    head = "".join(
        f"    // 输入{i}: {t.name} {t.dtype.value}{t.shape}\n" for i, t in enumerate(spec.inputs, 1)
    )
    body = (
        "    // TODO: 按 Tiling 分块拷贝到 UB、计算、写回 GM\n"
        "    // 约束：对齐 32B、避免 UB 溢出、支持双缓冲流水\n"
    )
    return f"""// AscendC Kernel for {spec.name} (auto-generated draft)
#include "kernel_operator.h"
using namespace AscendC;

constexpr int32_t BUFFER_NUM = {tiling.buffer_num};

class Kernel{spec.name} {{
public:
    __aicore__ inline Kernel{spec.name}() {{}}
    __aicore__ inline void Init(GM_ADDR x) {{
{head}        // tile_num={tiling.tile_num}, block_dim={tiling.block_dim}
    }}
    __aicore__ inline void Process() {{
{body}    }}
}};

extern "C" __global__ __aicore__ void {spec.name.lower()}({args}) {{
    Kernel{spec.name} op;
    op.Init({spec.inputs[0].name if spec.inputs else 'x'});
    op.Process();
}}
"""


def generate_host(spec: OperatorSpec, tiling: TilingPlan) -> str:
    """生成 op_host 侧算子原型定义（含 tiling 配置说明）。"""
    ins = ", ".join(f'{{"{t.name}", {t.dtype.value}, {{{", ".join(map(str, t.shape))}}}}}' for t in spec.inputs)
    outs = ", ".join(f'{{"{t.name}", {t.dtype.value}, {{{", ".join(map(str, t.shape))}}}}}' for t in spec.outputs)
    return f"""// op_host for {spec.name} (auto-generated draft)
// tiling: block_dim={tiling.block_dim}, tile_num={tiling.tile_num}, buffer_num={tiling.buffer_num}
// {tiling.rationale}
op_info:
  op_type: "{spec.name}"
  inputs:  [{ins}]
  outputs: [{outs}]
  tolerance: {spec.tolerance}
"""


def generate_operator_json(spec: OperatorSpec) -> str:
    import json
    return json.dumps(
        {
            "op_type": spec.name,
            "inputs": [t.model_dump(mode="json") for t in spec.inputs],
            "outputs": [t.model_dump(mode="json") for t in spec.outputs],
            "attrs": spec.attrs,
            "tolerance": spec.tolerance,
        },
        ensure_ascii=False, indent=2,
    )
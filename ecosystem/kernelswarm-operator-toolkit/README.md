# KernelSwarm 算子开发与精度门禁工具包

从 KernelSwarm（算子蜂群）项目沉淀的标准 openJiuwen Agent 插件（`package_type: plugin`）。

## 组成

- `tools/operator_spec.py` → `OperatorSpecValidator`：规格契约解析与拒绝越界语义
- `tools/precision_gate.py` → `PrecisionGateTool`：FP64 参考混合容差门禁 + 外部数组审核
- `tools/candidate_bench.py` → `CandidateBenchmarkTool`：精度门禁优先的分块候选基准
- `tools/ascendc_scaffold.py` → `AscendCScaffolderTool`：Ascend C 直调工程生成
- `skills/operator-dev-workflow/SKILL.md`：串联四工具的工作流技能

## 依赖与安装

依赖：`openjiuwen`（提供 `openjiuwen.core.foundation.tool.Tool/ToolCard`）、`numpy`、Python ≥ 3.10。
在 openJiuwen / JiuwenSwarm 中导入本插件目录或对应 Hub 资产即可注册 4 个工具与内置技能。

## 自测

```bash
python tests/test_tools.py
```

覆盖：4 个工具真实实例化、`invoke` 与 `stream`、广播/FP16 拒绝、精度违例下标定位、分块计时样本完整性、工程文件生成。

---
name: operator-dev-workflow
description: 算子开发与精度门禁工作流：先用 operator_spec_validator 固化契约，再用 precision_gate 跑混合容差校验，通过后用 candidate_benchmark 比较候选，最后用 ascendc_scaffolder 生成 Ascend C 工程。当用户要开发或验证逐元素算子时使用。
---

# 算子开发与精度门禁工作流

核心原则：**精度门禁先于一切性能结论**；未通过精度校验的候选绝不进入性能比较，CPU 计时绝不表述为 NPU 加速比。

## 输入

- 算子需求描述（算子名、形状、dtype、可选容差）或一组待审核的 `reference` / `actual` 数值数组
- 可选参数：候选分块 `chunks`、工程输出目录 `output_dir`

## 输出

- 通过校验的 `spec` JSON 或拒绝原因
- 精度门禁报告（`passed`、`max_abs_error`、违例统计）
- 候选基准报告（`median_us`、全部 `samples_us`、`scope` 边界声明）
- Ascend C 直调工程文件清单与在目标 NPU 机器上的构建/运行命令

## 步骤

### 1. 固化算子契约
调用 `operator_spec_validator`（参数 `goal`、`atol`、`rtol`）：
- `success: true` 时把返回的 `spec` 作为后续所有步骤的统一输入
- `success: false` 时向用户说明拒绝原因（如广播/融合/非 FP32），不要绕过校验强行继续

### 2. 精度门禁
- 内置候选自检：调用 `precision_gate`（`mode="simulate"`，`operator` 与 `spec.operator` 一致，`elements` 取 `spec.elements`）
- 外部结果审核：用户提供了参考值与被测值（例如 NPU 导出的 `z.bin` 解析后的数组）时，调用 `mode="arrays"` 并传入 `reference`、`actual`
- 只有 `passed=true` 才能进入第 3 步；否则输出 `first_violation_indices` 帮助定位问题

### 3. 分块候选比较
调用 `candidate_benchmark`（`operator`、`elements`、`chunks` 默认 `[256,1024,8192,0]`）：
- 向用户报告 `best_chunk`、`median_us`，并原样转达 `scope`（CPU NumPy 比较，不代表昇腾 NPU 加速比）
- 若需真实 NPU 性能结论，引导用户到目标设备运行第 4 步生成的 `run_npu.py`

### 4. 生成 Ascend C 工程
调用 `ascendc_scaffolder`（`output_dir`、`op` 取 `Add` 或 `ReLU`、`tile` 取推荐分块、`buffers` 默认 2）：
- 产物目录为返回的 `project_dir`，含 `kernel.asc`、`main.asc`、`CMakeLists.txt`、`run_npu.py`、`README.md`
- 提醒用户：本机未执行 NPU 编译或上板；须在安装 CANN 的昇腾机器上执行 `run_cmd` 完成实测

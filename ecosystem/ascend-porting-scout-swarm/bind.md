# 边界与异常处理：PyTorch/NumPy 算子迁移侦察蜂群

## Resource Constraints

| 约束项 | 值 |
|---|---|
| max_parallel_teammates | 3 |
| total_wall_clock_budget | 15 分钟 |
| total_token_budget | 30000 |

## Behavioral Constraints

- 专家之间独立评审，禁止在看到他人结论后修改自己的原始评分以迎合共识。
- 所有读写仅针对任务指定的工作目录，不修改用户原始源码文件。
- 禁止执行来源不明的第三方脚本或编译二进制文件。
- 引用性能或精度数字时必须来自输入材料原文，不得估算编造。

## Failure Handling

### 输入材料缺失或为空
- **策略**: 门禁长直接输出 `reject`，并在 `missing` 数组中列出缺失材料名称；其余角色不强行编造报告。
- **降级**: 若仅缺少非关键背景说明，可将相关判断放入 `open_questions`，但不得给出无条件通过结论。

### 角色超时或输出非合法 JSON
- **策略**: Leader 最多要求该角色重试 1 次（附上 JSON Schema 要求）；仍失败则将该项标记为 `fail`（原因：未完成评审）并进入门禁汇总。

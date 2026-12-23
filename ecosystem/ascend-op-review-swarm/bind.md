# 边界与异常处理

## Resource Constraints

| 约束项 | 值 |
|---|---|
| max_parallel_teammates | 3 |
| total_wall_clock_budget | 15 分钟 |
| total_token_budget | 20000 |

## Behavioral Constraints

- 评审员只读证据、只写自己的评审文件，不改原始证据
- 三位评审相互独立，不看到对方结论后再定稿
- 不得因为「看起来没问题」跳过数值引用
- 结论只覆盖所提交的证据，不构成设备可信认证

## Failure Handling

### 缺少 evidence 文件
- **策略**: 直接 reject，并在 missing 中列出缺哪个文件
- **降级**: 只评审可读到的部分，其余标为未评审

### 证据字段缺失或矛盾
- **策略**: 判 fail 并引用具体字段
- **输出**: 写入对应 review 文件的 issues

### 两位评审结论冲突
- **策略**: 任一 fail 则 reject
- **说明**: 不取多数票，宁可退回

### 输入过大
- **策略**: 先摘要关键字段（counts、数值），不全文粘贴

---
name: ascend-op-spec
description: 把一句算子需求（算子名、形状、dtype、容差）校验并固化为可执行的 spec JSON；对广播、融合、矩阵乘、非 FP32 等不支持语义明确拒绝。
---

# Ascend 算子规格校验 (ascend-op-spec)

把口语需求变成后续所有角色都遵守的 JSON 契约：算子、形状、dtype、元素数、atol/rtol 与随机种子。校验不通过就返回原因，不臆造“看起来还行”的规格。

## 何时使用

- 收到一条算子需求（如「实现一个 Add 算子，输入 [8,1024] fp32」），要落成可复算的规格
- 需要统一 atol / rtol / seed，保证后续精度复算一致
- 需要拒绝不支持的算子形式（广播、融合、归约、矩阵乘、FP16/BF16 等）

## 输入

自然语言需求文本（1–2000 字），包含算子名与张量形状；可选写 `atol=1e-5 rtol=1e-5`。

## 输出

```json
{"operator":"Add","shape":[8,1024],"dtype":"float32","elements":8192,
 "atol":1e-05,"rtol":1e-05,
 "semantics":"elementwise, equal shape, no broadcasting","seed":20261126}
```

校验失败时输出 `{"ok": false, "error": "..."}` 并以退出码 2 结束。

## 用法

```bash
python spec.py "实现一个 Add 算子，输入 [8,1024] fp32"
python spec.py "实现一个 ReLU 算子，输入 257"
```

## 校验规则

- 算子必须是单个 Add / ReLU / GELU
- 形状 1–6 维正整数，元素数 ≤ 4,194,304
- 只接受 FP32；出现 fp16/bf16/int 等直接拒绝
- 出现 broadcast/广播/融合/fuse/softmax/matmul/reduce/梯度/backward/mul/sub/div/sum/mean 等词直接拒绝
- atol / rtol 须在 0 到 0.1 之间

## 限制

- 只做规格校验，不做实现、不做数值计算
- 不解释算子语义的细微差别（如 GELU 近似方式）；GELU 固定记 tanh 近似

## 使用示例

```bash
python spec.py "实现一个 Add 算子，输入 [8,1024] fp32"
```

实测输出（退出码 0）：

```json
{
  "operator": "Add",
  "shape": [8, 1024],
  "dtype": "float32",
  "elements": 8192,
  "atol": 1e-05,
  "rtol": 1e-05,
  "semantics": "elementwise, equal shape, no broadcasting",
  "seed": 20261126
}
```

拒绝示例：`python spec.py "写一个 fp16 matmul 融合算子"` → 返回 `{"ok": false, "error": "..."}` 并以退出码 2 结束。

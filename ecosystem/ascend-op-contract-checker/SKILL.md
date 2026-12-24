---
name: ascend-op-contract-checker
version: 1.0.0
description: 内置 Add/Sub/Mul/Div/ReLU/GELU/Sigmoid/Tanh/Abs/Sqrt 十种常见逐元素向量算子的公开接口契约参考（输入元数、常用 dtype、广播语义、数值边界注意事项），快速核对一份算子需求是否与参考契约一致，并给出测试设计要点。
---

# 常见向量算子契约核对 Skill (ascend-op-contract-checker)

内置 Add/Sub/Mul/Div/ReLU/GELU/Sigmoid/Tanh/Abs/Sqrt 十种常见逐元素向量算子的公开接口契约参考（输入元数、常用 dtype、广播语义、数值边界注意事项），快速核对一份算子需求是否与参考契约一致，并给出测试设计要点。

本 Skill 附带一个**零第三方依赖、纯 Python 标准库**的可执行命令行脚本 `contract_check.py`，所有输出均为结构化 JSON，便于直接接入 KernelSwarm 蜂群的规格、开发、验证与交付节点。

## 何时使用

- 设计或评审 Ascend C 向量算子时，需要客观数值/静态规则辅助判断，而不是凭感觉下结论。
- 需要一份可复算、可粘贴到评审记录里的 JSON 证据片段。

## 依赖

Python 3.9+（仅标准库 `argparse` / `json` / `math` / `re`），无需安装第三方包，无需昇腾硬件。

## 运行命令

```bash
python contract_check.py --op gelu --dtype fp32
```

## 输入说明

`--op` 指定算子英文键名（大小写不敏感，支持 10 种常见向量算子）；`--dtype` 检查常用数据类型是否在参考契约内（如 fp32/fp16）；`--broadcast` 检查是否引入了广播需求（KernelSwarm 逐元素基线契约排除广播，工具会给出显式说明）；`--list` 仅列出所有支持的算子键。

## 输出字段

所有正常调用返回 `{"ok": true, "result": ...}`（退出码 0）；参数不合法时返回 `{"ok": false, "error": "..."}` 并以退出码 2 退出。

## 适用边界

内置契约是面向 Ascend C 开发的通用公开接口参考表，不是随特定 CANN 版本自动同步的官方 schema；特定芯片代际与 CANN 版本的精确算子支持列表，请以本机安装文档与 CANN 官方算子库说明为准。

实际命令：

```bash
python contract_check.py --op gelu --dtype fp32
```

实测输出（退出码 0）：

```json
{
  "ok": true,
  "result": {
    "operator": "GELU",
    "contract_consistent": true,
    "reasons": [],
    "contract": {
      "op": "GELU",
      "arity": 1,
      "dtypes": [
        "fp32",
        "fp16"
      ],
      "supports_broadcast": false,
      "notes": [
        "需先确认精确 erf 版还是 tanh 近似版语义，两者差异远大于 fp32 容差"
      ],
      "ref_hint": "CANN activation gelu",
      "key": "gelu"
    }
  }
}
```

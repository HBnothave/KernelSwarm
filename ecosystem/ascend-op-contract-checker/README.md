# 常见向量算子契约核对 Skill

内置 Add/Sub/Mul/Div/ReLU/GELU/Sigmoid/Tanh/Abs/Sqrt 十种常见逐元素向量算子的公开接口契约参考（输入元数、常用 dtype、广播语义、数值边界注意事项），快速核对一份算子需求是否与参考契约一致，并给出测试设计要点。

## 文件组成

- `contract_check.py`：自包含 CLI 与可导入函数
- `SKILL.md`：Agent 技能说明、参数与边界文档

## 依赖

Python 3.9+ 标准库（无第三方依赖、无硬件依赖）。

## 输入与输出

输入：命令行参数（见 SKILL.md）。输出：stdout 单行/多行 JSON，退出码 0 为成功、2 为参数错误。

## 使用示例

```bash
python contract_check.py --op gelu --dtype fp32
```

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

## 适用边界与诚实声明

内置契约是面向 Ascend C 开发的通用公开接口参考表，不是随特定 CANN 版本自动同步的官方 schema；特定芯片代际与 CANN 版本的精确算子支持列表，请以本机安装文档与 CANN 官方算子库说明为准。

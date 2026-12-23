---
name: ascend-c-scaffold
description: 为 Add / ReLU 生成 Ascend C 直调工程骨架（kernel.asc、main.asc、CMakeLists.txt、run_npu.py、README、spec.json），GELU 只给出能力边界说明而不伪造内核。
---

# Ascend C 工程脚手架 (ascend-c-scaffold)

从一条 spec 生成可编译的 Ascend C 直调工程目录，配套运行脚本会用 aclrtEvent 计时并记录设备身份。

## 何时使用

- 已经确定要上板验证的 Add / ReLU 算子，需要一个可编译的 Ascend C 工程骨架
- 想要一份会区分「可上板」和「仅 CPU」的能力边界说明（GELU 当前没有 NPU 内核）

## 输入

```json
{"operator":"Add","shape":[8,1024],"dtype":"float32","elements":8192}
```

## 输出

目录内文件：

```
npu_project/
├── kernel.asc        # Ascend C 内核
├── main.asc          # host 直调与 ACL 事件计时
├── CMakeLists.txt
├── run_npu.py        # 编译 + 运行 + 保存证据 JSON
├── README.md
└── spec.json
```

## 用法

```bash
python scaffold.py --spec ../ascend-op-spec/examples/add_spec.json --out ./npu_project
```

## 限制

- 生成的工程需在 Linux aarch64 + 910B/A3 + CANN 环境编译，普通 CPU 机器上只能查看文件
- GELU 会返回一份说明（无 NPU 内核），不会把 Add 内核改名冒充 GELU
- 生成的 README 会说明基线与计时口径：基线不是官方调优库

---
name: kernelswarm-manifest
description: 为交付目录生成逐文件 SHA-256 与字节数的 manifest.json，并可用它校验目录是否被改动或缺失。
---

# 交付清单与校验 (kernelswarm-manifest)

给一个目录生成 `manifest.json`：每个文件的相对路径、字节数、SHA-256；再用 verify 检查目录是否与清单一致。

## 何时使用

- 交付前需要留一份可复核的文件清单（谁改过、缺没缺）
- 收到别人给的清单，想校验内容是否一致

## 输入

一个目录（例如任务产物目录）。

## 输出

```json
{"schema":"kernelswarm-manifest-v1","algorithm":"sha256","file_count":6,
 "files":[{"path":"precision.json","bytes":1234,"sha256":"..."}]}
```

verify 输出 `{"ok": true, "modified": [], "missing": [], "extra": []}`；不一致返回退出码 1。

## 用法

```bash
python manifest.py gen ./deliverables
python manifest.py verify ./deliverables
```

## 说明

- 清单本身（`manifest.json`）不录入自己
- 相对路径统一用 `/`；按路径排序，输出稳定可 diff
- 只做完整性校验，不做签名或可信时间戳

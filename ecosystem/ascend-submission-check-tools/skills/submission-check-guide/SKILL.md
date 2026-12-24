---
name: submission-check-guide
description: 两个面向交付核验的工具：根据显式传入的文件内容计算相对路径与 SHA256 清单（含路径安全校验）；对多组候选计时样本按精度门禁优先规则汇总排序并标注 scope。 包含 文件内容 SHA256 清单生成 与 多候选计时汇总排序 两个 openJiuwen 工具的使用规范、参数与边界。
---

# 算子提交哈希清单与基准汇总工具 使用指南

两个面向交付核验的工具：根据显式传入的文件内容计算相对路径与 SHA256 清单（含路径安全校验）；对多组候选计时样本按精度门禁优先规则汇总排序并标注 scope。

## 包含工具

1. **文件内容 SHA256 清单生成**（`sha256_manifest_builder`）：输入一组 {path, content} 文件相对路径与文本内容，计算每个文件的 UTF-8 SHA-256 与字节大小，拒绝包含 .. 或绝对路径的非法路径，输出排序后的哈希清单。
2. **多候选计时汇总排序**（`bench_summary_tool`）：输入多个候选的名称、计时样本数组（ms）、精度通过标志与 scope，对每个候选跑统计门禁，仅对通过精度且样本合规的候选按 median_ms 排序给出推荐。

## 使用示例

本地在项目 `openJiuwen` `.venv` 环境真实实例化 `Sha256ManifestTool` 并调用 `await tool.invoke(inputs)`（同时验证了 `stream` 输出一致）实测结果：

输入参数：

```json
{"files": [{"path": "README.md", "content": "hello kernelswarm"}, {"path": "src/add.asc", "content": "// kernel"}]}
```

实测输出：

```json
{
  "success": true,
  "manifest": [
    {
      "path": "README.md",
      "sha256": "90674469bff9b0c3db313bc949dc917bdbbce836a80b0c547495be30c2f38b95",
      "size_bytes": 17
    },
    {
      "path": "src/add.asc",
      "sha256": "f44c8206680bc169125c707369499ef95feec5f5f4cfce9e787f66deee7255e3",
      "size_bytes": 9
    }
  ],
  "count": 2
}
```

## 依赖

Python 3.9+，已安装 `openjiuwen` SDK（`openjiuwen.core.foundation.tool.Tool` 与 `ToolCard`）。工具内部计算仅使用 Python 标准库，不调用 shell、不访问网络、不需要 API Key。

## 边界

本插件提供静态算术、规则扫描或统计分析能力；所有返回结果都不替代真实 CANN 编译或 NPU 硬件测试报告。

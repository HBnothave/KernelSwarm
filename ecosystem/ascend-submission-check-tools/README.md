# 算子提交哈希清单与基准汇总工具 (ascend-submission-check-tools)

两个面向交付核验的工具：根据显式传入的文件内容计算相对路径与 SHA256 清单（含路径安全校验）；对多组候选计时样本按精度门禁优先规则汇总排序并标注 scope。

## 文件组成

- `tools/sha256_manifest.py`：自包含 openJiuwen `Tool` 子类 `Sha256ManifestTool`（同时实现 `invoke` 与 `stream`）
- `tools/bench_summary_tool.py`：自包含 openJiuwen `Tool` 子类 `BenchSummaryTool`（同时实现 `invoke` 与 `stream`）
- `skills/submission-check-guide/SKILL.md`：使用指南
- `avatars/avatar.png`：图标
- `manifest.json`：插件清单

## 依赖

Python 3.9+，`openjiuwen` Python SDK（继承 `Tool`/`ToolCard`）；无网络与命令行执行依赖。

## 输入与输出

输入：各工具的 JSON Schema 定义参数（见 `manifest.json` 与 SKILL.md）。输出：统一 `{"success": bool, ...}` 字典。

## 使用示例

安装依赖后在 openJiuwen 中加载插件 `manifest.json` 即可直接调用两个工具；例如调用 `文件内容 SHA256 清单生成`，参数：`{"files": [{"path": "README.md", "content": "hello kernelswarm"}, {"path": "src/add.asc", "content": "// kernel"}]}`。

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

## 适用边界与诚实声明

纯本地确定性计算/静态文本规则，输出不包含硬件上板实测数据承诺。

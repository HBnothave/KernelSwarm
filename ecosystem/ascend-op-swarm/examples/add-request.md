# 示例请求

```text
实现一个 Add 算子，输入 [8,1024] fp32
```

期望流程：

1. spec 解析为 `operator=Add, shape=[8,1024], dtype=float32, elements=8192, atol=1e-5, rtol=1e-5`
2. prior 在固定 commit 的 CANN 仓库索引中检索 Add 路径
3. design 给出候选分块（256 / 1024 / 8192 / 整段）并等待人工确认
4. 确认后 implement 生成 FP64 参考、候选与工程骨架
5. verify 用 1…1025 边界用例做精度门禁
6. optimize 对通过精度者预热 3 次、采样 9 次
7. deliver 输出 `manifest.json`（逐文件 SHA-256）

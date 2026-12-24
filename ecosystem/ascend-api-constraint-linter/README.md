# Ascend C API 约束静态体检 Skill

对 Ascend C kernel 源码文本做快速静态规则体检：检查非对齐 DataCopy 调用、队列 EnQue/DeQue 次数不一致、循环内 SetValue 性能隐患、半精度类型转换风险、头文件缺失与同步屏障提示，输出带行号的 JSON 问题清单。

## 文件组成

- `api_lint.py`：自包含 CLI 与可导入函数
- `SKILL.md`：Agent 技能说明、参数与边界文档

## 依赖

Python 3.9+ 标准库（无第三方依赖、无硬件依赖）。

## 输入与输出

输入：命令行参数（见 SKILL.md）。输出：stdout 单行/多行 JSON，退出码 0 为成功、2 为参数错误。

## 使用示例

```bash
python api_lint.py --source #include "kernel_operator.h"
void k(){ q.EnQue(t); q.DeQue(t); q.EnQue(u); x.DataCopy(t,u,128); }
```

实际命令：

```bash
python api_lint.py --source "#include "kernel_operator.h"
void k(){ q.EnQue(t); q.DeQue(t); q.EnQue(u); x.DataCopy(t,u,128); }"
```

实测输出（退出码 0）：

```json
{
  "ok": true,
  "result": {
    "findings": [
      {
        "rule_id": "KS001",
        "severity": "warning",
        "line": 2,
        "message": "使用 DataCopy 而非 DataCopyPad；若元素数不满足 32B 对齐请改用 DataCopyPad 并处理尾块。"
      },
      {
        "rule_id": "KS002",
        "severity": "warning",
        "line": 0,
        "message": "队列 q 的 EnQue(2) 与 DeQue(1) 出现次数不一致（静态计数，需人工确认条件分支）。"
      }
    ],
    "finding_count": 2,
    "lines": 2,
    "disclaimer": "Heuristic static lint for Ascend C text; does not compile or guarantee hardware correctness."
  }
}
```

## 适用边界与诚实声明

基于正则与行文本的启发式静态规则，不理解 C++ 作用域或条件分支，可能产生误报/漏报；不能证明代码可编译，也不能证明 NPU 时序正确。

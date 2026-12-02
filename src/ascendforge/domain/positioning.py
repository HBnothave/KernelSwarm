"""作品定位与选题论证固化（T3.1–T3.4，spec 5.1）。

输出唯一主推选题 + 备选，CANN 结合点清单（≥3 项）与四角度理由，
并实现结合度自检（不达标时提示降级为备选）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

THEMES = ("办公", "Coding", "科研", "设备互联")
CANN_CONNECTION_THRESHOLD = 3


@dataclass
class TopicCandidate:
    name: str
    theme: str
    can_connections: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    applicable_when: str = ""


@dataclass
class CohesionCheck:
    passed: bool
    connections: int
    message: str
    risks: list[str] = field(default_factory=list)


@dataclass
class Positioning:
    primary: TopicCandidate
    alternatives: list[TopicCandidate] = field(default_factory=list)

    def check_cohesion(self) -> CohesionCheck:
        risks: list[str] = []
        if not self.primary.can_connections:
            risks.append("主推选题缺少 CANN 结合点，建议降级为备选")
        if not self.primary.theme in THEMES:
            risks.append(f"主题 {self.primary.theme} 不在四赛道枚举内")
        passed = (
            len(self.primary.can_connections) >= CANN_CONNECTION_THRESHOLD
            and self.primary.theme in THEMES
        )
        msg = (
            f"CANN 结合点 {len(self.primary.can_connections)} 项"
            f"（阈值 {CANN_CONNECTION_THRESHOLD}）——{'达标' if passed else '不达标'}"
        )
        return CohesionCheck(passed=passed, connections=len(self.primary.can_connections),
                             message=msg, risks=risks)

    def to_markdown(self) -> str:
        c = self.check_cohesion()
        lines = [
            "# AscendForge 选题论证",
            "",
            "## 一、主推选题",
            f"- **作品名称**：{self.primary.name}",
            f"- **所属主题**：{self.primary.theme}（跨·科研）",
            "- **CANN 结合点**：",
        ]
        lines += [f"  - {x}" for x in self.primary.can_connections]
        lines += ["- **选型理由（四角度）**："] + [f"  - {r}" for r in self.primary.reasons]
        lines += ["", "## 二、备选选题"]
        for i, alt in enumerate(self.alternatives, 1):
            lines += [f"### 备选{i}：{alt.name}",
                      f"- 主题：{alt.theme}",
                      f"- 适用条件：{alt.applicable_when}"]
            lines += [f"  - 结合点：{c2}" for c2 in alt.can_connections]
        lines += ["", "## 三、结合度自检", f"- 结论：{c.message}",
                  f"- 是否达标：{'是' if c.passed else '否'}"]
        lines += [f"- 风险：{r}" for r in c.risks]
        return "\n".join(lines) + "\n"


def default_positioning() -> Positioning:
    """固化的默认选题定位（spec 5.1.1）。"""
    primary = TopicCandidate(
        name="昇腾算子工坊（AscendForge）—— 面向 CANN 的 AscendC 算子开发与自动调优智能体",
        theme="Coding",
        can_connections=[
            "AscendC：面向昇腾的算子编程语言，Agent 生成/改写 Kernel 实现",
            "Tiling：UB 容量约束下的分块参数求解",
            "msopgen：按算子原型自动生成算子工程骨架",
            "msOpST：生成精度测试用例并比对容差",
            "msprof：采集耗时/搬运/流水指标定位瓶颈",
            "AOE 自动调优：预算内搜索最优 Tiling/实现配置",
            "ATC：算子接入后完成模型级转换验证",
        ],
        reasons=[
            "创新性：把'算子开发+自动调优'这一高门槛专家任务交给 Agent 端到端闭环",
            "实用性：CANN 算子开发是昇腾生态真实高频痛点，工具链天然可执行可验证",
            "技术可行性：msopgen/msOpST/msprof/AOE 均为官方工具，链路清晰可自动编排",
            "场景价值：降低 AscendC 算子开发门槛，加速国产异构算力模型迁移与落地",
        ],
    )
    alts = [
        TopicCandidate(
            name="昇腾模型迁移医生",
            theme="Coding",
            can_connections=["算子适配", "精度对齐", "性能调优", "atc 转换"],
            applicable_when="当团队更擅长模型级迁移而非单算子开发时选用",
        ),
        TopicCandidate(
            name="AscendC 算子代码审查与 Bug 医生",
            theme="Coding",
            can_connections=["AscendC 静态审查", "常见陷阱检测", "修复与测试"],
            applicable_when="当希望聚焦代码质量与审查能力、弱化性能调优时选用",
        ),
    ]
    return Positioning(primary=primary, alternatives=alts)


def write_positioning(materials_dir: str | Path) -> str:
    """生成 `materials/选题论证.md`（T3.1–T3.3）。"""
    out_dir = Path(materials_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "选题论证.md"
    path.write_text(default_positioning().to_markdown(), encoding="utf-8")
    return str(path)
"""瓶颈定位（T7.2，spec 5.4.1-2）。

分类搬运开销 / UB 受限 / 并行度不足，并绑定调优建议。
"""

from __future__ import annotations

from ascendforge.models.performance import BottleneckType, PerformanceReport


class BottleneckAnalyzer:
    def analyze(self, report: PerformanceReport) -> tuple[BottleneckType, str]:
        total = max(report.total_time_us, 1e-9)
        mte_ratio = report.mte_time_us / total
        aicore_ratio = report.aicore_time_us / total
        aiv_ratio = report.aiv_time_us / total

        if mte_ratio >= 0.5:
            return (BottleneckType.MEMORY_BOUND,
                    "搬运开销占主导：增大 tile 粒度提升数据复用、启用双缓冲流水")
        if report.metrics.get("ub_usage_ratio", 0.0) >= 0.9:
            return (BottleneckType.UB_LIMITED,
                    "UB 接近上限：减小 tile_num 或改用原地计算降低 UB 占用")
        if aicore_ratio + aiv_ratio < 0.4:
            return (BottleneckType.LOW_PARALLELISM,
                    "算力利用率偏低：提高 block_dim 增加并行度、均衡各核负载")
        return BottleneckType.UNKNOWN, "未发现显著瓶颈，可尝试多策略联合搜索"
# KernelSwarm Ascend C 直调工程

已验证环境：Linux aarch64、Ascend 910B、CANN 9.2.1、Python 3.11、NumPy、CMake。
同一 v2 工程已在 Ascend910_9362 / CANN 9.3.0 验证 Add 与 ReLU；其他环境仍需核对配套并重新编译回归。
执行前加载实际安装目录的 set_env.sh，确保 ASCEND_HOME_PATH 已设置。

```bash
python run_npu.py --operator Add --elements 1048576 --output Add-new.json
```

ReLU 使用 --operator ReLU，复用相同直调路径。GELU 仅提供本地 NumPy 验证。
成功条件：编译成功、候选精度通过、最佳候选 30 组边界回归通过。
运行时通过 aclrtGetSocName 记录当前逻辑设备身份；--device 指定逻辑设备，--expect-soc 可约束精确型号。
v2 固定每个规模的输入字节并保存 SHA-256，所有候选使用相同输入。--output 指定新文件，拒绝覆盖已有证据。
性能基线是 tile=1024、8 核、单缓冲的本项目实现，不是官方调优库。
另保留 tile=256、单核的慢速候选作为调优对照，不用于报告加速比。
计时为 ACL 设备事件在串行批次中的每次执行时长，排除主机内存分配与 H2D/D2H。
候选性能差异同时包含多核与分块差异，不将其归因于某一优化。
run_npu.py 保存原始 stdout/stderr、全部样本、环境及源文件 SHA-256。

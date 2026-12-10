# 部署说明

## 1. 项目简介

KernelSwarm 是一个本地运行的昇腾算子开发工作流 DEMO：输入 Add / ReLU / GELU 需求，完成规格、设计、人工确认、实现、精度验证、候选基准和工程交付。网页任务使用 NumPy 在本地 CPU 上真实计算；NPU 结果来自独立的 Ascend C 工程实机记录。

### 1.1 在线体验地址

公开实例：<https://kernelswarm.gediao.icu/>（HTTP 自动跳转 HTTPS；IP 直连 <http://121.196.162.178/> 同样可用）

由阿里云轻量应用服务器承载：Alibaba Cloud Linux 3、Python 3.11、systemd 常驻、nginx 反向代理到 `127.0.0.1:8765`。服务只监听回环地址，写操作要求同源 `Host` 在 `KERNELSWARM_ALLOWED_HOSTS` 白名单内，并携带 `X-KernelSwarm: 1` 请求头。评委可直接打开页面创建任务，无需本地环境。

公开实例已安装 `openjiuwen==0.1.21`，页头显示 `engine=openjiuwen`；任务回执 `workflow_receipts.json` 记录真实的 `workflow_id` 与 `COMPLETED` 状态，可下载核对。

TLS 使用 Let's Encrypt（ECC P-256），由 acme.sh 通过 HTTP-01 校验签发，证书位于 `/www/server/panel/vhost/cert/kernelswarm/`，cron 每日执行 `acme.sh --cron` 自动续期并在续期后 reload nginx。

## 2. 环境依赖与版本要求

| 组件 | 版本 / 要求 | 用途 |
|---|---|---|
| Python | 3.11 / 3.12 / 3.13 | 源码版运行 |
| NumPy | `requirements.txt` 锁定范围 | CPU 数值计算 |
| openJiuwen | 0.1.21（可选，安装后自动启用） | Workflow 编排 |
| pytest | 8.x（仅测试） | 运行测试 |
| 浏览器 | Chrome / Edge 近两年版本 | Web 界面 |
| Windows 免安装版 | Windows 10/11 x64 | 无需 Python |

NPU 复现额外要求：Linux aarch64、910B4 或 A3、CANN 9.2.1 / 9.3.0、CMake、Ascend C 编译环境。

## 3. 配置项

| 变量 | 默认 | 说明 |
|---|---|---|
| `KERNELSWARM_HOST` | `127.0.0.1` | 监听地址，默认仅本机 |
| `KERNELSWARM_PORT` | `8765` | 服务端口 |
| `KERNELSWARM_WORKSPACE` | `workspace/kernelswarm` | 任务目录 |
| `KERNELSWARM_EVIDENCE` | `evidence/npu` | NPU 证据目录 |
| `KERNELSWARM_ALLOWED_HOSTS` | 空 | 公网部署时填域名或公网 IP（逗号分隔）；留空则只有本机能提交写操作 |
| `KERNELSWARM_PROVIDER` | 空 | 可选模型实验，默认不使用 |
| `KERNELSWARM_MODEL` | 空 | 可选模型名 |
| `KERNELSWARM_API_BASE` | 空 | 可选模型服务地址 |
| `KERNELSWARM_API_KEY` | 空 | 仅在本地环境设置，不写入仓库 |

默认工作流不需要任何模型或 API Key。

### 3.1 公网部署（可选）

默认所有写操作只接受 `localhost` / `127.0.0.1` 的 Host。要在公网域名或公网 IP 下正常创建任务，必须显式放行：

```bash
KERNELSWARM_ALLOWED_HOSTS="demo.example.com,203.0.113.10" \
KERNELSWARM_HOST=127.0.0.1 \
python -m kernelswarm --port 8765
```

服务仍只监听 `127.0.0.1`，由反向代理（nginx 等）转发对外请求；写操作继续要求 `X-KernelSwarm: 1` 请求头与同源 Origin。不要在未加鉴权的情况下把端口直接暴露到公网。

## 4. 部署及启动步骤

### 4.1 获取源码

```bash
git clone https://github.com/HBnothave/KernelSwarm.git
cd KernelSwarm
```

### 4.2 安装 Python（源码版）

需要 Python 3.11–3.13。Windows 可使用官方安装包，Linux 使用发行版包管理器或 `uv`。

### 4.3 同步依赖

```bash
python -m venv .venv
# Windows
.venv\Scripts\python -m pip install -r requirements.txt
# Linux
.venv/bin/python -m pip install -r requirements.txt
```

### 4.4 配置环境变量（可选）

默认无需配置。若要修改端口或工作区：

```bash
# Windows PowerShell
$env:KERNELSWARM_PORT="8765"
$env:KERNELSWARM_WORKSPACE="workspace/kernelswarm"
```

### 4.5 启动后端服务

```bash
python tools/launch_demo.py
```

或直接调用模块（源码目录不在 `sys.path` 中，需要显式指定）：

```bash
# Linux / macOS
PYTHONPATH=src python -m kernelswarm --port 8765 --workspace workspace/kernelswarm
# Windows PowerShell
$env:PYTHONPATH="src"; python -m kernelswarm --port 8765 --workspace workspace/kernelswarm
```

也可以先执行 `pip install -e .` 安装为可编辑包，之后直接 `python -m kernelswarm` 或 `kernelswarm` 命令即可。

启动后终端输出 `KernelSwarm http://127.0.0.1:8765 engine=...`。

### 4.6 访问前端

浏览器打开 `http://127.0.0.1:8765`。默认仅本机访问，不要把端口直接暴露到公网。

### 4.7 Docker 部署（可选）

仓库根目录提供 `Dockerfile`：

```bash
docker build -t kernelswarm .
docker run --rm -p 18765:8765 -v "$PWD/workspace:/app/workspace" kernelswarm
```

国内网络可加 PyPI 镜像：`docker build --build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple -t kernelswarm .`

容器内绑定 `0.0.0.0:8765` 供端口映射；请勿在未加鉴权的情况下直接暴露公网。

2026-12-03 在 Ubuntu 24.04 / Docker 29.10.1 实测：镜像约 381MB，容器健康接口正常，Add [257] 任务完成并产出 16 个产物，工程下载 15,907 字节。记录见仓库 `evidence/validation/docker-v1.3.json`。

## 5. 核心功能使用说明

### 5.1 使用入口

打开首页即进入“算子工作台”。顶部导航可切换 NPU 实测证据、CANN 仓库检索、技能与经验。

### 5.2 体验流程

1. 在需求框输入 `实现一个 Add 算子，输入 [8,1024] fp32`，或点击“Add 逐元素相加”。
2. 选择搜索预算（1–4 个候选），点击“启动蜂群”。
3. 规格、先验、设计完成后，出现“设计已就绪，请确认执行”，点击“确认并执行”。
4. 观察实现、验证、优化、交付阶段；完成后查看指标、协作轨迹和工程产物。
5. 点击“下载工程与证据”获取 ZIP；可打开 `precision.json`、`benchmark.json` 查看原始结果。
6. 勾选“注入尾块错误”再运行一次，可观察验证阶段失败、优化与交付不执行。

### 5.3 预设示例输入

- `实现一个 Add 算子，输入 [8,1024] fp32`
- `实现一个 ReLU 算子，输入 [257] fp32`
- `实现一个 GELU 算子，输入 [1023] fp32`

### 5.4 主要 API

见 `docs/architecture.md` 第 6 节。所有写操作需要 `X-KernelSwarm: 1` 请求头，且 Origin 必须同源。

## 6. 示例数据

- `evidence/npu/*_v2.json`：910B4 与 A3 的 Add / ReLU 原始实测记录。
- `evidence/npu_source_v2/`：生成上述记录的四份 Ascend C 源文件，SHA-256 与记录一致。
- `src/kernelswarm/data/repositories.json`：8 个公开仓库的固定 commit 路径索引。
- `workspace/`：运行时自动生成的任务目录，不需要预置数据。

## 7. 稳定性与体验保障

- 服务为单进程多线程 HTTP，任务在独立线程执行；单任务只允许一个执行线程。
- 状态写入使用原子替换，异常退出后可从最近完成阶段恢复。
- 已用真实任务连续运行并验证创建、审批、取消、恢复、下载和历史切换。
- 建议评审在本地独占端口运行；核心功能可持续运行 30 分钟以上，支持多位评委轮流创建任务。
- 前端每阶段至少展示 1 秒，仅影响展示，不修改真实执行时间。
- 2026-12-03 完成 30 分钟连续任务循环：31 轮创建、审批、完成，0 失败，总耗时 1800 秒；日志见仓库 `evidence/validation/soak-v1.3.log`。
- Docker 29.10.1 构建与运行已实测通过，镜像约 381MB；记录见 `evidence/validation/docker-v1.3.json`。

## 8. 常见问题

**Q：页面显示“内置工作流 / SDK 未启用”？**
A：未安装 openJiuwen 时会回退到 builtin。执行 `python tools/launch_demo.py --sdk` 安装并启用 0.1.21；首次需要联网。

**Q：端口被占用？**
A：设置 `KERNELSWARM_PORT` 或执行 `python -m kernelswarm --port 8770`。

**Q：任务一直停在“等待确认”？**
A：这是设计门禁，需要点击“确认并执行”。拒绝后任务停止，不生成后续阶段。

**Q：NPU 证据页数字与当前任务不同？**
A：网页任务是本地 CPU 实测；NPU 页展示独立上板记录，二者不混用。

**Q：可以跨 910B 与 A3 比较加速比吗？**
A：当前两环境 CANN 版本与编译器不同，产品门禁拒绝直接比较；只展示各自相对本项目基线的结果。

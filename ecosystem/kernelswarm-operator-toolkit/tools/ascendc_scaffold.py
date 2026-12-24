"""生成自包含的 Ascend C 直调工程骨架（kernel.asc / main.asc / CMakeLists.txt / README.md）。"""
from __future__ import annotations

from pathlib import Path

from openjiuwen.core.foundation.tool import Tool, ToolCard

KERNEL = r'''#include "kernel_operator.h"
using namespace AscendC;

class KernelSwarmVector {
 public:
  __aicore__ inline void Init(GM_ADDR x, GM_ADDR y, GM_ADDR z, uint32_t n,
                              uint32_t tile, uint32_t buffers) {
    tile_ = tile;
    const uint32_t units = (n + 7) / 8;
    const uint32_t unitsPer = (units + GetBlockNum() - 1) / GetBlockNum();
    const uint32_t begin = GetBlockIdx() * unitsPer * 8;
    count_ = begin < n ? ((unitsPer * 8 < n - begin) ? unitsPer * 8 : n - begin) : 0;
    x_.SetGlobalBuffer((__gm__ float*)x + begin);
    y_.SetGlobalBuffer((__gm__ float*)y + begin);
    z_.SetGlobalBuffer((__gm__ float*)z + begin);
    pipe_.InitBuffer(qx_, buffers, tile * sizeof(float));
    pipe_.InitBuffer(qy_, buffers, tile * sizeof(float));
    pipe_.InitBuffer(qz_, buffers, tile * sizeof(float));
  }
  __aicore__ inline void Process() {
    for (uint32_t offset = 0; offset < count_; offset += tile_) {
      uint32_t c = ((tile_ < count_ - offset) ? tile_ : count_ - offset);
      auto x = qx_.AllocTensor<float>();
      auto y = qy_.AllocTensor<float>();
      DataCopyParams cp{1, static_cast<uint16_t>(c * sizeof(float)), 0, 0};
      DataCopyPadParams pad{false, 0, 0, 0};
      DataCopyPad(x, x_[offset], cp, pad);
      DataCopyPad(y, y_[offset], cp, pad);
      qx_.EnQue(x); qy_.EnQue(y);
      x = qx_.DeQue<float>(); y = qy_.DeQue<float>();
      auto z = qz_.AllocTensor<float>();
#if KS_RELU
      Relu(z, x, c);
#else
      Add(z, x, y, c);
#endif
      qz_.EnQue(z);
      qx_.FreeTensor(x); qy_.FreeTensor(y);
      z = qz_.DeQue<float>();
      DataCopyPad(z_[offset], z, cp);
      qz_.FreeTensor(z);
    }
  }
 private:
  TPipe pipe_;
  TQue<QuePosition::VECIN, 2> qx_, qy_;
  TQue<QuePosition::VECOUT, 2> qz_;
  GlobalTensor<float> x_, y_, z_;
  uint32_t count_ = 0, tile_ = 0;
};

extern "C" __global__ __aicore__ void kernelswarm_vector(
    GM_ADDR x, GM_ADDR y, GM_ADDR z, uint32_t n, uint32_t tile, uint32_t buffers) {
  KernelSwarmVector op;
  op.Init(x, y, z, n, tile, buffers);
  op.Process();
}
'''

HOST = r'''#include <acl/acl.h>
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
#include "kernel.asc"

static void Check(aclError rc) { if (rc != ACL_SUCCESS) throw std::runtime_error("ACL error " + std::to_string(rc)); }
static void Read(const char* path, std::vector<float>& v) {
  std::ifstream f(path, std::ios::binary);
  if (!f.read(reinterpret_cast<char*>(v.data()), v.size()*4)) throw std::runtime_error("Input file incomplete");
}
int main(int argc, char** argv) {
 try {
  if (argc != 6) throw std::runtime_error("Usage: ks_kernel N TILE CORES BUFFERS REPEATS");
  uint32_t n=std::stoul(argv[1]), tile=std::stoul(argv[2]), cores=std::stoul(argv[3]);
  uint32_t buffers=std::stoul(argv[4]), reps=std::stoul(argv[5]);
  if (!n || !cores || (buffers != 1 && buffers != 2) || !reps || tile < 8 || tile > 4096 || tile%8)
    throw std::runtime_error("Invalid tiling configuration");
  const char* devEnv = std::getenv("KS_DEVICE_ID");
  int device = devEnv ? std::stoi(devEnv) : 0;
  Check(aclInit(nullptr)); Check(aclrtSetDevice(device));
  const char* soc = aclrtGetSocName();
  if (!soc) throw std::runtime_error("Cannot identify current SoC");
  const char* expected = std::getenv("KS_EXPECT_SOC");
  if (expected && *expected && std::string(soc) != expected) throw std::runtime_error("Unexpected SoC: " + std::string(soc));
  aclrtStream stream=nullptr; Check(aclrtCreateStream(&stream));
  std::vector<float> x(n),y(n),z(n); Read("x.bin",x); Read("y.bin",y);
  void *dx=nullptr,*dy=nullptr,*dz=nullptr; size_t bytes=size_t(n)*4;
  Check(aclrtMalloc(&dx,bytes,ACL_MEM_MALLOC_HUGE_FIRST));
  Check(aclrtMalloc(&dy,bytes,ACL_MEM_MALLOC_HUGE_FIRST));
  Check(aclrtMalloc(&dz,bytes,ACL_MEM_MALLOC_HUGE_FIRST));
  Check(aclrtMemcpy(dx,bytes,x.data(),bytes,ACL_MEMCPY_HOST_TO_DEVICE));
  Check(aclrtMemcpy(dy,bytes,y.data(),bytes,ACL_MEMCPY_HOST_TO_DEVICE));
  auto launch=[&](){kernelswarm_vector<<<cores,nullptr,stream>>>((uint8_t*)dx,(uint8_t*)dy,(uint8_t*)dz,n,tile,buffers);};
  for(int i=0;i<5;i++) launch();
  Check(aclrtSynchronizeStream(stream));
  aclrtEvent begin,end; Check(aclrtCreateEvent(&begin)); Check(aclrtCreateEvent(&end));
  std::cout << "{\"soc_name\":\"" << soc << "\",\"device_id\":" << device << ",\"samples_us\":[";
  for(int s=0;s<9;s++) {
    Check(aclrtRecordEvent(begin,stream));
    for(uint32_t i=0;i<reps;i++) launch();
    Check(aclrtRecordEvent(end,stream)); Check(aclrtSynchronizeStream(stream));
    float ms=0; Check(aclrtEventElapsedTime(&ms,begin,end));
    if(s) std::cout << ","; std::cout << (ms*1000/reps);
  }
  std::cout << "],\"warmup\":5,\"launches_per_sample\":" << reps << "}" << std::endl;
  Check(aclrtMemcpy(z.data(),bytes,dz,bytes,ACL_MEMCPY_DEVICE_TO_HOST));
  std::ofstream out("z.bin",std::ios::binary); out.write(reinterpret_cast<char*>(z.data()),bytes); out.close();
  Check(aclrtDestroyEvent(begin)); Check(aclrtDestroyEvent(end));
  Check(aclrtFree(dx)); Check(aclrtFree(dy)); Check(aclrtFree(dz));
  Check(aclrtDestroyStream(stream)); Check(aclrtResetDevice(device)); Check(aclFinalize());
  return 0;
 } catch(const std::exception& e) { std::cerr<<e.what()<<std::endl; return 1; }
}
'''

CMAKE = '''cmake_minimum_required(VERSION 3.16)
find_package(ASC REQUIRED)
project(kernelswarm LANGUAGES ASC CXX)
set(CMAKE_CXX_STANDARD 17)
option(KS_RELU "Build ReLU instead of Add" OFF)
add_executable(ks_kernel main.asc)
target_compile_definitions(ks_kernel PRIVATE KS_RELU=$<BOOL:${KS_RELU}>)
target_compile_options(ks_kernel PRIVATE $<$<COMPILE_LANGUAGE:ASC>:--npu-arch=dav-2201>)
target_link_libraries(ks_kernel PRIVATE tiling_api register platform unified_dlog dl m graph_base)
'''

RUNNER = r'''"""在昇腾 NPU 上构建、校验并计时直调工程；原始输出与全部样本写入结果目录。"""
import argparse, hashlib, json, math, os, statistics, subprocess, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

def run(argv, timeout=600):
    r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout, r.stderr

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--elements", type=int, default=1048576)
    p.add_argument("--tile", type=int, default=1024)
    p.add_argument("--cores", type=int, default=40)
    p.add_argument("--buffers", type=int, choices=[1, 2], default=2)
    p.add_argument("--repeats", type=int, default=20)
    p.add_argument("--out", default="npu_run_result")
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    relu = bool(int(os.environ.get("KS_RELU", "0")))
    x = np.random.default_rng(20261126).uniform(-5, 5, a.elements).astype(np.float32)
    y = np.random.default_rng(20261127).uniform(-5, 5, a.elements).astype(np.float32)
    x.tofile("x.bin"); y.tofile("y.bin")
    rc_cfg, so1, se1 = run(["cmake", "-S", ".", "-B", "build", f"-DKS_RELU={'ON' if relu else 'OFF'}"], 900)
    if rc_cfg == 0:
        rc, so2, se2 = run(["cmake", "--build", "build", "-j"], 900)
        so, se = so1 + "\n" + so2, se1 + "\n" + se2
    else:
        rc, so, se = rc_cfg, so1, se1
    (out / "build.log").write_text(so + "\n" + se, encoding="utf-8")
    if rc != 0:
        (out / "summary.json").write_text(json.dumps({"ok": False, "stage": "build"}, indent=2), encoding="utf-8")
        print(json.dumps({"ok": False, "stage": "build"}))
        return 1
    binary = str(ROOT / "build" / "ks_kernel")
    rc, so, se = run([binary, str(a.elements), str(a.tile), str(a.cores), str(a.buffers), str(a.repeats)], 300)
    (out / "run.log").write_text(so + "\n" + se, encoding="utf-8")
    if rc != 0:
        (out / "summary.json").write_text(json.dumps({"ok": False, "stage": "run", "stderr": se}, indent=2), encoding="utf-8")
        print(json.dumps({"ok": False, "stage": "run"}))
        return 1
    metrics = json.loads(so.strip().splitlines()[-1])
    z = np.fromfile("z.bin", dtype=np.float32)
    exp = np.maximum(x.astype(np.float64), 0) if relu else (x.astype(np.float64) + y.astype(np.float64))
    delta = np.abs(z.astype(np.float64) - exp)
    ok = bool(np.all(np.isfinite(z)) and np.all(delta <= 1e-5 + 1e-5 * np.abs(exp)))
    summary = {**metrics, "ok": ok, "stage": "done", "max_abs_error": float(delta.max()),
               "median_us": statistics.median(metrics["samples_us"]), "finished_at": datetime.now(timezone.utc).isoformat()}
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if ok else 2

if __name__ == "__main__":
    raise SystemExit(main())
'''


class AscendCScaffolderTool(Tool):
    """生成 Add/ReLU 直调 Ascend C 工程（含 DataCopyPad 尾块处理与计时脚本）。"""

    def __init__(self) -> None:
        super().__init__(
            ToolCard(
                id="ascendc_scaffolder",
                name="ascendc_scaffolder",
                description=(
                    "生成可编译的 Ascend C 直调工程骨架：kernel.asc（含 DataCopyPad 尾块与双缓冲队列）、"
                    "main.asc（ACL 直调与事件计时）、CMakeLists.txt、run_npu.py（构建+精度校验+可配样本数计时）与 README。"
                    "生成后须在装有 CANN 的昇腾机器上编译运行，本工具不在本地伪造 NPU 编译或计时结果。"
                ),
                input_params={
                    "type": "object",
                    "properties": {
                        "output_dir": {"type": "string", "description": "产物输出目录绝对路径"},
                        "op": {"type": "string", "enum": ["Add", "ReLU"], "description": "算子类型，默认 Add"},
                        "tile": {"type": "integer", "description": "默认 tile（8–4096，8 的倍数），默认 1024"},
                        "buffers": {"type": "integer", "enum": [1, 2], "description": "队列缓冲深度，默认 2"},
                    },
                    "required": ["output_dir"],
                },
            )
        )

    async def stream(self, inputs, **kwargs):
        yield await self.invoke(inputs, **kwargs)

    async def invoke(self, inputs, **kwargs):
        out_dir = (inputs.get("output_dir") or "").strip()
        op = inputs.get("op", "Add")
        tile = int(inputs.get("tile", 1024))
        buffers = int(inputs.get("buffers", 2))
        if not out_dir:
            return {"success": False, "error": "缺少 output_dir（产物输出目录绝对路径）"}
        if op not in ("Add", "ReLU") or tile < 8 or tile > 4096 or tile % 8 or buffers not in (1, 2):
            return {"success": False, "error": "op 须为 Add/ReLU，tile 须为 8–4096 的 8 倍数，buffers 为 1 或 2"}
        base = Path(out_dir).expanduser().resolve() / f"kernelswarm_{op.lower()}_project"
        base.mkdir(parents=True, exist_ok=True)
        relu_flag = "ON" if op == "ReLU" else "OFF"
        (base / "kernel.asc").write_text(KERNEL, encoding="utf-8")
        (base / "main.asc").write_text(HOST, encoding="utf-8")
        (base / "CMakeLists.txt").write_text(CMAKE, encoding="utf-8")
        (base / "run_npu.py").write_text(RUNNER, encoding="utf-8")
        readme = (
            f"# KernelSwarm {op} Ascend C 直调工程\n\n"
            "本骨架生成于本地；必须在安装 CANN（含 ASC 编译器）的昇腾 910B 机器上构建与运行。\n\n"
            "## 构建与运行\n\n"
            "```bash\nsource /usr/local/Ascend/ascend-toolkit/set_env.sh\n"
            f"cmake -S . -B build -DKS_RELU={relu_flag}\ncmake --build build -j\n"
            f"python run_npu.py --elements 1048576 --tile {tile} --cores 40 --buffers {buffers}\n```\n\n"
            "## 输出\n\n"
            "`run_npu.py` 将构建日志、原始计时样本、max_abs_error 和 summary.json 写入 `--out` 目录。\n"
        )
        (base / "README.md").write_text(readme, encoding="utf-8")
        files = ["kernel.asc", "main.asc", "CMakeLists.txt", "run_npu.py", "README.md"]
        return {
            "success": True,
            "project_dir": str(base),
            "files": files,
            "build_cmd": f"cmake -S . -B build -DKS_RELU={relu_flag} && cmake --build build -j",
            "run_cmd": f"python run_npu.py --elements 1048576 --tile {tile} --cores 40 --buffers {buffers}",
            "note": "仅生成源码，未在本机编译或上板；请用 run_npu.py 在目标昇腾设备上实测。",
        }

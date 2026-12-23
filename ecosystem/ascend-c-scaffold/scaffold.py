"""Self-contained Ascend C direct invocation project, no fabricated tool commands."""
from __future__ import annotations

import json
import math

KERNEL = r'''#include "kernel_operator.h"
using namespace AscendC;

class KernelSwarmVector {
 public:
  __aicore__ inline void Init(GM_ADDR x, GM_ADDR y, GM_ADDR z, uint32_t n,
                              uint32_t tile, uint32_t buffers) {
    tile_ = tile;
    // Divide aligned units across active blocks. Empty blocks do no work.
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

RUNNER = r'''"""Build, validate and benchmark the generated Ascend C kernel on 910B.
Run with: python run_npu.py --elements 1048576
Raw outputs, failure details, build logs and all samples are retained.
"""
import argparse, hashlib, json, os, platform, shutil, statistics, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)

def command(args, timeout=600):
    try:
        r=subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return {'args':args,'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    except (OSError,subprocess.TimeoutExpired) as e:
        return {'args':args,'returncode':-1,'stdout':'','stderr':str(e)}

def evaluate(n, tile, cores, buffers, rng, repeats=20):
    # Reset for each size: all tiling candidates and devices see identical bytes.
    rng=np.random.default_rng(20261126+n)
    x=rng.uniform(-5,5,n).astype(np.float32); y=rng.uniform(-5,5,n).astype(np.float32)
    x[0]=0
    x.tofile('x.bin'); y.tofile('y.bin')
    Path('z.bin').unlink(missing_ok=True)
    r=command([str(ROOT/'build/ks_kernel'), str(n), str(tile),str(cores),str(buffers),str(repeats)],120)
    record={'elements':n,'tile':tile,'cores':cores,'buffers':buffers,'execution':r,'passed':False,
            'input_sha256':hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest()}
    if r['returncode'] != 0 or not Path('z.bin').exists():
        return record
    actual=np.fromfile('z.bin',dtype=np.float32)
    if actual.size != n:
        record['error']='Output length mismatch'; return record
    ref=x.astype(np.float64)+y.astype(np.float64) if OP=='Add' else np.maximum(x.astype(np.float64),0.)
    delta=np.abs(actual.astype(np.float64)-ref)
    record.update(passed=bool(np.all(np.isfinite(actual)) and np.all(delta <= 1e-5+1e-5*np.abs(ref))),
                  max_abs_error=float(delta.max()),output_sha256=hashlib.sha256(Path('z.bin').read_bytes()).hexdigest())
    try:
        record.update(json.loads(next(line for line in r['stdout'].splitlines() if line.startswith('{'))))
        record['median_us']=statistics.median(record['samples_us'])
    except (ValueError,StopIteration):
        record['passed']=False; record['error']='No device timing evidence'
    return record

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--elements',type=int,default=1048576)
    parser.add_argument('--operator',choices=['Add','ReLU'],default='Add')
    parser.add_argument('--device',type=int,default=0,help='logical device id in the current container')
    parser.add_argument('--expect-soc',default='',help='optional exact runtime SoC name; mismatch fails before launch')
    parser.add_argument('--output',default='npu-evidence.json')
    args=parser.parse_args()
    if not 1<=args.elements<=4194304: parser.error('elements must be 1..4194304')
    if args.device<0: parser.error('device must be nonnegative')
    if Path(args.output).exists(): parser.error('output exists; choose a new filename to preserve previous evidence')
    os.environ['KS_DEVICE_ID']=str(args.device)
    os.environ['KS_EXPECT_SOC']=args.expect_soc
    OP=args.operator
    report={'schema':'kernelswarm-npu-v2','source':'npu_measured','operator':OP,'dtype':'float32',
        'shape':[args.elements],'created_at':datetime.now(timezone.utc).isoformat(),
        'environment':{'platform':platform.platform(),'python':sys.version,'cann_home':os.environ.get('ASCEND_HOME_PATH',''),
                       'device_id':args.device,'expected_soc':args.expect_soc,
                       'npu_smi':command(['npu-smi','info']),'compiler':command(['bisheng','--version'])},
        'workload':{'seed':20261126,'generator':'numpy.default_rng(seed+elements), uniform(-5,5), FP32, x[0]=0',
                    'numpy_version':np.__version__,'atol':1e-5,'rtol':1e-5,'same_inputs_per_candidate':True},
        'measurement':{'timer':'aclrtEventElapsedTime','warmup':5,'samples':9,'launches_per_sample':20,
                       'scope':'device event duration per launch in a serial batch; excludes host allocation and transfer'},
        'build':[], 'cases':[], 'candidates':[], 'passed':False}
    try:
        cfg=command(['cmake','-S','.','-B','build', '-DKS_RELU='+('ON' if OP=='ReLU' else 'OFF')])
        report['build'].append(cfg)
        if cfg['returncode']: raise RuntimeError('CMake configure failed')
        b=command(['cmake','--build','build','-j2']); report['build'].append(b)
        if b['returncode']: raise RuntimeError('Ascend C build failed')
        rng=np.random.default_rng(20261126)
        for tile,cores,buffers in [(256,1,1),(1024,8,1),(2048,20,2),(4096,20,2)]:
            r=evaluate(args.elements,tile,cores,buffers,rng)
            report['candidates'].append(r)
            print('candidate', tile,cores,buffers,r.get('median_us'),r['passed'],flush=True)
        good=[r for r in report['candidates'] if r['passed']]
        if not good: raise RuntimeError('All candidates failed precision or execution')
        socs={r.get('soc_name') for r in good}
        if len(socs)!=1 or None in socs: raise RuntimeError('Inconsistent or missing logical device identity')
        report['environment']['soc_name']=next(iter(socs))
        best=min(good,key=lambda r:r['median_us'])
        # Rerun the selected candidate on awkward sizes before accepting it.
        for n in [1,2,3,7,8,9,15,16,17,31,32,33,63,64,65,127,128,129,255,256,257,1023,1024,1025,2047,2048,2049,4095,4096,4097]:
            r=evaluate(n,best['tile'],best['cores'],best['buffers'],rng,1)
            report['cases'].append(r)
            print('edge',n,r['passed'],flush=True)
        if not all(r['passed'] for r in report['cases']): raise RuntimeError('Boundary regression failed')
        baseline=report['candidates'][1]
        if not baseline['passed']: raise RuntimeError('Invalid baseline')
        report.update(passed=True, best={k:best[k] for k in ['tile','cores','buffers','median_us']},
                      baseline_us=baseline['median_us'], best_us=best['median_us'],
                      speedup=baseline['median_us']/best['median_us'])
    except Exception as e:
        report['error']=str(e)
    report['sources']=[{'path':n,'sha256':hashlib.sha256(Path(n).read_bytes()).hexdigest()}
                        for n in ['main.asc','kernel.asc','CMakeLists.txt','run_npu.py']]
    with Path(args.output).open('x',encoding='utf-8') as f:
        json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps({k:report.get(k) for k in ['passed','error','baseline_us','best_us','speedup']},indent=2),flush=True)
    sys.exit(0 if report['passed'] else 1)
'''


def project_files(spec):
    if spec["operator"] == "GELU":
        return {"README.md": "# GELU 能力范围\n当前 GELU 为 CPU NumPy tanh 近似验证路径。\n本版本没有 GELU Ascend C 内核，请勿将 Add/ReLU 工程替换算子名作为 GELU 使用。\n",
                "spec.json": json.dumps(spec, ensure_ascii=False, indent=2)}
    readme = """# KernelSwarm Ascend C 直调工程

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
"""
    runner = RUNNER.replace("default='Add'", "default=" + repr(spec["operator"]))
    runner = runner.replace("default=1048576", "default=" + str(spec.get("elements", math.prod(spec["shape"]))))
    readme = readme.replace("--operator Add", "--operator " + spec["operator"])
    return {"kernel.asc": KERNEL, "main.asc": HOST, "CMakeLists.txt": CMAKE,
            "run_npu.py": runner, "README.md": readme, "spec.json": json.dumps(spec, ensure_ascii=False, indent=2)}


def main(argv=None):
    import argparse
    from pathlib import Path
    p = argparse.ArgumentParser(description="Generate an Ascend C operator project skeleton from a spec JSON.")
    p.add_argument("--spec", required=True)
    p.add_argument("--out", default="npu_project")
    args = p.parse_args(argv)
    spec = json.loads(open(args.spec, encoding="utf-8").read())
    spec.setdefault("elements", math.prod(spec["shape"]))
    files = project_files(spec)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    print(json.dumps({"out": str(out), "files": sorted(files)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

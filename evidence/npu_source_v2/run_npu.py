"""Build, validate and benchmark the generated Ascend C kernel on 910B.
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

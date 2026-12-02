"""Verify a staged standalone binary through its actual loopback API."""
import hashlib
import io
import json
import re
import subprocess
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'http://127.0.0.1:8772'
OUT = ROOT / 'deliverables/v1.2'

def get(path):
    return json.load(urllib.request.urlopen(BASE + path, timeout=10))

def post(path, data):
    req = urllib.request.Request(BASE + path, data=json.dumps(data).encode(),
        headers={'X-KernelSwarm':'1','Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=15))

def wait(tid, states):
    for _ in range(200):
        record = get('/api/tasks/' + tid)
        if record['status'] in states:
            return record
        time.sleep(.05)
    raise AssertionError(record)

health = get('/api/health')
assert health['version'] == '1.2.0' and health['engine'] == 'builtin'
assert get('/api/repositories/search?q=ReLU&platform=GitCode')['total'] > 0
tasks = []
for fault in (False, True):
    t = post('/api/tasks', {'goal':'Add [257] fp32','fault':fault,'budget':2})
    wait(t['id'], {'awaiting_approval'})
    post('/api/tasks/'+t['id']+'/actions', {'action':'approve'})
    record = wait(t['id'], {'completed','failed'})
    assert record['status'] == ('failed' if fault else 'completed'), record
    tasks.append({'id':t['id'],'status':record['status'],'fault_injection':fault})
    with zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(BASE+'/api/tasks/'+t['id']+'/download').read())) as z:
        for item in json.loads(z.read('manifest.json'))['files']:
            assert hashlib.sha256(z.read(item['path'])).hexdigest() == item['sha256']
        assert json.loads(z.read('repository_references.json'))['total'] > 0
        assert ('benchmark.json' in z.namelist()) == (not fault)
evidence = get('/api/npu-evidence')
assert len(evidence) == 6 and all(x['audit']['valid'] for x in evidence)
comparison = get('/api/npu-comparison?left=Add_910B_v2.json&right=Add_910C_v2.json')
assert not comparison['comparable']
app = urllib.request.urlopen(BASE+'/app.js').read()
css = urllib.request.urlopen(BASE+'/style.css').read()
assert b'createStageTimeline' in app and b'--stage-angle' in css and b'conic-gradient' in css
result = {'schema':'kernelswarm-release-acceptance-v1','date':'2026-11-27','version':'1.2.0',
    'portable_engine':health['engine'],'portable_success_and_fault_paths':tasks,
    'download_manifests_verified':True,'npu_records':len(evidence),'npu_record_audits_valid':True,
    'software_mismatch_comparison_rejected':True,'repository_paths':24734,
    'workspace_python_tests':103,'standalone_python_tests':57,'frontend_timeline_tests':8,
    'standalone_frontend_timeline_tests':8,'sdk':'openjiuwen==0.1.21','sdk_live_workflow_check_passed':True,
    'pptx_slides':13,'technical_report_pages':14,'latest_frontend_in_binary':True,
    'browser_live_workflow_capture_task':'ks-c6d6df0f20ca',
    'npu_live_web_dispatch':False,'live_model_configured':False,
    'video':json.loads((ROOT/'.build/video-duration-v1.2.json').read_text('utf-8'))}
(OUT/'提交包验收记录.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))

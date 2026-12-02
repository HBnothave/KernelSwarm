"""Optional model experiment CLI; --fixture is explicitly a scripted test."""
import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from kernelswarm.agent_loop import AgentLoop, SDKModelDriver


class RepairFixture:
    mode='scripted_test_fixture'

    def __init__(self):self.step=0

    async def decide(self,messages,tools):
        # This deterministic fixture verifies feedback transport; it is not LLM evidence.
        self.step+=1
        steps=[('propose_candidate',{'expression':'x-y'}),('validate_candidate',{}),
               ('propose_candidate',{'expression':'x+y'}),('validate_candidate',{}),
               ('measure_candidate',{}),('finish',{})]
        name,args=steps[self.step-1]
        return {'content':'脚本测试夹具：验证错误反馈与修改后重验',
                'tool_calls':[{'id':str(self.step),'name':name,'arguments':json.dumps(args)}]}


def main():
    p=argparse.ArgumentParser(description='可选模型工具闭环；默认网页工作流不需要模型')
    p.add_argument('--goal',default='Add [8,1024] fp32')
    p.add_argument('--output',default='workspace/agent-experiment/checkpoint.json')
    p.add_argument('--budget',type=int,default=12)
    p.add_argument('--fixture',action='store_true',help='仅运行明确标注的 Add 修复测试夹具，不调用模型')
    a=p.parse_args()
    loop=AgentLoop(a.goal,a.output,a.budget)
    if a.fixture and loop.spec['operator']!='Add':p.error('测试夹具只适用于 Add')
    if Path(a.output).exists():p.error('输出文件已存在，请选择新的输出路径以保留证据')
    try:driver=RepairFixture() if a.fixture else SDKModelDriver()
    except (ValueError,ImportError) as exc:p.error(str(exc))
    result=asyncio.run(loop.run(driver))
    print(json.dumps({'status':result['status'],'mode':result['mode'],'tool_calls':result['calls'],'checkpoint':str(Path(a.output).resolve())},ensure_ascii=False,indent=2))
    return 0 if result['status']=='completed' else 1


if __name__=='__main__':raise SystemExit(main())

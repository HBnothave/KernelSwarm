import asyncio
import json
import importlib.util
from pathlib import Path

import numpy as np
import pytest

from kernelswarm.agent_loop import AgentLoop, Expression, SDKModelDriver, config_status


class Driver:
    mode='scripted_test_fixture'
    def __init__(self,steps):self.steps=iter(steps);self.observations=[]
    async def decide(self,messages,tools):
        self.observations.append(json.loads(messages[-1]['content']) if messages[-1]['role']=='tool' else None)
        name,args=next(self.steps)
        return {'tool_calls':[{'id':str(len(self.observations)),'name':name,'arguments':json.dumps(args)}]}


def test_feedback_repair_and_hash_gate(tmp_path):
    loop=AgentLoop('Add [33] fp32',tmp_path/'checkpoint.json')
    driver=Driver([('propose_candidate',{'expression':'x-y'}),('validate_candidate',{}),
                   ('measure_candidate',{}),('propose_candidate',{'expression':'x+y'}),
                   ('finish',{}),('validate_candidate',{}),('measure_candidate',{}),('finish',{})])
    result=asyncio.run(loop.run(driver))
    assert result['status']=='completed'
    events=result['events']
    assert not events[1]['observation']['passed']
    assert events[1]['observation']['cases'][0]['first_failure']['expected'] != events[1]['observation']['cases'][0]['first_failure']['actual']
    assert 'error' in events[2]['observation'] and 'error' in events[4]['observation']
    assert driver.observations[2]==events[1]['observation']  # Failure really reaches the next strategy invocation.
    assert result['candidate']['sha256']==result['validation']['candidate_sha256']==result['measurement']['candidate_sha256']
    assert len(result['measurement']['samples_us'])==9
    assert json.loads((tmp_path/'checkpoint.json').read_text('utf-8'))['status']=='completed'


@pytest.mark.parametrize('expression',["__import__('os')",'x.__class__','x[0]','[x for x in y]','x**999999','np.maximum(x,0)','maximum(x,0,1)','float("nan")'])
def test_disallowed_expressions(expression):
    with pytest.raises((ValueError,SyntaxError)):Expression(expression)


def test_expression_shapes_and_finite():
    x=np.array([-2,0,1],np.float32)
    assert np.array_equal(Expression('maximum(x,0)')(x,x),[0,0,1])
    with pytest.raises(ValueError):Expression('1')(x,x)
    with pytest.raises(ValueError):Expression('x/0')(x,x)


def test_budget_cancel_and_unknown_tools(tmp_path):
    loop=AgentLoop('Add [8] fp32',tmp_path/'limit.json',budget=1)
    result=asyncio.run(loop.run(Driver([('shell',{})])))
    assert result['status']=='budget_exhausted' and result['calls']==1
    assert result['events'][0]['observation']['error']=='未知工具'
    loop=AgentLoop('Add [8] fp32',tmp_path/'cancel.json')
    loop.cancel()
    assert asyncio.run(loop.run(Driver([])))['status']=='cancelled'


def test_candidate_changes_invalidate_results(tmp_path):
    loop=AgentLoop('Add [8] fp32',tmp_path/'changed.json')
    loop.execute('propose_candidate',{'expression':'x+y'})
    assert loop.execute('validate_candidate',{})['passed']
    loop.execute('measure_candidate',{})
    loop.execute('propose_candidate',{'expression':'x-y'})
    assert loop.state['validation'] is None and loop.state['measurement'] is None
    with pytest.raises(ValueError):loop.execute('finish',{})
    with pytest.raises(ValueError):loop.execute('propose_candidate',{'expression':'x+y','shell':'echo'})


def test_unconfigured_is_explicit(monkeypatch):
    for key in ('MODEL','API_BASE','API_KEY'):monkeypatch.delenv('KERNELSWARM_'+key,raising=False)
    assert not config_status()['configured']
    with pytest.raises(ValueError,match='尚未配置'):SDKModelDriver()


def test_sdk_adapter_constructs_without_network(monkeypatch):
    pytest.importorskip('openjiuwen')
    from openjiuwen.core.foundation import llm
    from openjiuwen.core.foundation.llm.schema.message import AssistantMessage
    from openjiuwen.core.foundation.llm.schema.tool_call import ToolCall
    calls=[]
    class MockTransport:
        def __init__(self,**kwargs):calls.append(kwargs)
        async def invoke(self,*args,**kwargs):
            return AssistantMessage(content='next',tool_calls=[ToolCall(id='1',type='function',name='validate_candidate',arguments='{}')])
    monkeypatch.setattr(llm,'Model',MockTransport)
    monkeypatch.setenv('KERNELSWARM_MODEL','example-model')
    monkeypatch.setenv('KERNELSWARM_API_BASE','https://example.invalid/v1')
    monkeypatch.setenv('KERNELSWARM_API_KEY','fixture-secret-never-saved')
    adapter=SDKModelDriver()
    result=asyncio.run(adapter.decide([],[]))
    assert result['tool_calls'][0]['name']=='validate_candidate'
    assert calls[0]['model_client_config'].verify_ssl is True
    assert 'fixture-secret' not in json.dumps(result)

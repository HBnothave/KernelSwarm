"""Verified openJiuwen 0.1.21 public Workflow / component / session API.

Two workflow segments meet at the application-level persisted approval gate.
No WorkSwarm, LLM, A2A or SDK memory capability is claimed by this adapter.
"""
from importlib.metadata import version


def check_runtime():
    from openjiuwen.core.workflow import Workflow, WorkflowComponent, Start, End, create_workflow_session
    return {"version": version("openjiuwen"), "components": ["Workflow", "WorkflowComponent", "Start", "End", "create_workflow_session"]}


async def run_graph(stage_ids, callback, task_id):
    from openjiuwen.core.workflow import (
        Workflow, WorkflowCard, WorkflowComponent, Start, End, create_workflow_session,
    )

    class RoleComponent(WorkflowComponent):
        def __init__(self, stage):
            super().__init__()
            self.stage = stage

        async def invoke(self, inputs, session, context):
            callback(self.stage)
            return {"stage": self.stage, "task_id": task_id, "executed": True}

    workflow = Workflow(card=WorkflowCard(id=task_id + "-" + stage_ids[0], name="KernelSwarm " + " / ".join(stage_ids)))
    workflow.set_start_comp("start", Start())
    previous = "start"
    for stage in stage_ids:
        workflow.add_workflow_comp(stage, RoleComponent(stage))
        workflow.add_connection(previous, stage)
        previous = stage
    workflow.set_end_comp("end", End(), inputs_schema={"stage": "${" + previous + ".stage}"})
    workflow.add_connection(previous, "end")
    result = await workflow.invoke({"task_id": task_id}, create_workflow_session())
    if result.state.value != "COMPLETED":
        raise RuntimeError("openJiuwen workflow did not complete: " + str(result.state))
    return {"workflow_id": workflow.card.id, "state": result.state.value, "nodes": list(stage_ids),
            "output": result.result}

"""对话式交互 `ChatUI`（T9.1/T9.4，spec 5.6.1-1/2/4）。

支持自然语言/公式/参考代码输入，确认点同步暂停；打通≤3分钟最短演示路径。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ascendforge.models.task import AgentTaskRecord, NodeStatus
from ascendforge.orchestration.orchestrator_agent import OrchestratorAgent


@dataclass
class ChatSession:
    input_text: str
    confirmed: bool = False
    task: AgentTaskRecord | None = None
    awaiting_confirmation: bool = False


@dataclass
class ChatUI:
    agent: OrchestratorAgent
    transcript: list[tuple[str, str]] = field(default_factory=list)

    def submit(self, text: str, auto_confirm: bool = False) -> ChatSession:
        """提交输入。auto_confirm=False 时在确认点暂停，等待用户确认。"""
        self.transcript.append(("user", text))
        if not auto_confirm:
            session = ChatSession(input_text=text, awaiting_confirmation=True)
            self.transcript.append(("agent", "已解析需求，等待确认（确认后开始生成工程）"))
            return session
        task = self.agent.run_operator_pipeline(text, confirm=True)
        session = ChatSession(input_text=text, confirmed=True, task=task)
        self.transcript.append(("agent", self._summarize(task)))
        return session

    def confirm(self, session: ChatSession) -> ChatSession:
        """用户在确认点确认后继续执行（T5.3 人工确认点）。"""
        task = self.agent.run_operator_pipeline(session.input_text, confirm=True)
        session.confirmed = True
        session.awaiting_confirmation = False
        session.task = task
        self.transcript.append(("agent", self._summarize(task)))
        return session

    @staticmethod
    def _summarize(task: AgentTaskRecord) -> str:
        done = task.completed_stages()
        failed = [s.name for s in task.stages if s.status == NodeStatus.FAILED]
        return f"流程完成: {done}" + (f"; 失败: {failed}" if failed else "")
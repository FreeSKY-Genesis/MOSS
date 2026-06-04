from __future__ import annotations

from typing import Dict, List, Optional, TypedDict

from moss.agent.planner import PlanDecision
from moss.agent.tools.base import ToolResult
from moss.evolve.policy_manager import PolicyTurnDecisions
from moss.evolve.reward_engine import RewardResult


class AgentGraphState(TypedDict, total=False):
    user_text: str
    history: List[Dict[str, str]]
    session_id: str
    turn_id: int
    start_time: float
    style_arm: str
    style_instruction: str
    policy_decisions: PolicyTurnDecisions
    memory_context: str
    decision: PlanDecision
    tool_result: Optional[ToolResult]
    llm_user_text: str
    reply: str
    error_type: Optional[str]
    update_policy: bool
    reward_result: Optional[RewardResult]

"""Deprecated module.

Tool policy decisions now live in `moss.evolve.policy_manager` and are applied
inside `AgentController._apply_tool_policy`. The previous standalone data class
had no runtime callers and is intentionally disabled.
"""

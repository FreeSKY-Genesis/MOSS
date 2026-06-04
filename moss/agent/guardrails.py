from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


DEFAULT_BLOCKED_KEYWORDS = (
    "api key",
    "api_key",
    "token",
    "password",
    "authorization",
    "私钥",
    "密码",
    "密钥",
    "令牌",
)

DEFAULT_CONFIRM_KEYWORDS = (
    "删除",
    "付款",
    "支付",
    "发送",
    "提交",
    "修改配置",
    "执行命令",
)


@dataclass(frozen=True)
class GuardrailResult:
    allowed: bool
    action: str
    reason: str = ""
    risk_level: str = "low"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "allowed": self.allowed,
            "action": self.action,
            "reason": self.reason,
            "risk_level": self.risk_level,
        }


class InputGuardrails:
    def __init__(self, config: Dict[str, Any] | None = None):
        cfg = (config or {}).get("agent", {}).get("guardrails", {})
        self.enabled = bool(cfg.get("enabled", True))
        self.blocked_keywords = tuple(cfg.get("blocked_keywords", DEFAULT_BLOCKED_KEYWORDS))
        self.confirm_keywords = tuple(cfg.get("confirm_keywords", DEFAULT_CONFIRM_KEYWORDS))

    def check(self, user_text: str) -> GuardrailResult:
        if not self.enabled:
            return GuardrailResult(True, "allow", "disabled")

        normalized = user_text.strip().lower()
        if any(keyword.lower() in normalized for keyword in self.blocked_keywords):
            return GuardrailResult(
                allowed=False,
                action="block",
                reason="sensitive_keyword",
                risk_level="high",
            )

        if any(keyword.lower() in normalized for keyword in self.confirm_keywords):
            return GuardrailResult(
                allowed=True,
                action="require_confirmation",
                reason="confirm_keyword",
                risk_level="high",
            )

        return GuardrailResult(True, "allow", "ok")

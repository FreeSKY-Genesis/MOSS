import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from moss.agent.controller import AgentController
from moss.eval.agent_eval import load_eval_cases, run_agent_eval
from moss.utils.config import load_project_config


class EvalLLM:
    def chat_messages(self, messages, temperature=None, max_tokens=None):
        return """
        {
          "decision_type": "direct_answer",
          "intent_type": "chat",
          "risk_level": "low",
          "tool_name": null,
          "tool_args": {},
          "clarification_question": null,
          "reason": "eval fake llm"
        }
        """

    def chat(self, user_text, history=None, policy_arm="default"):
        return "eval fake reply"


def main():
    cases_path = ROOT / "tests" / "fixtures" / "agent_eval_cases.jsonl"
    output_path = ROOT / "data" / "exports" / "eval" / "agent_eval_summary.json"

    config = load_project_config(ROOT / "configs")
    config["agent"]["agent"]["runtime"] = "legacy"
    config["agent"]["planner"]["provider"] = "rule"
    config["agent"]["memory"]["enabled"] = False
    config["rewards"]["rewards"]["enabled"] = False
    config["rewards"]["bandit"]["enabled"] = False
    config["rewards"]["policies"] = {}
    config["vision"]["vision"]["camera"]["backend"] = "fake"
    config["vision"]["vision"]["vlm"]["backend"] = "disabled"

    controller = AgentController(project_root=ROOT, config=config, llm=EvalLLM())
    summary = run_agent_eval(controller, load_eval_cases(cases_path), output_path=output_path)

    print(f"Agent eval: total={summary['total']}, passed={summary['passed']}, failed={summary['failed']}")
    print(f"已写入：{output_path}")
    if summary["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

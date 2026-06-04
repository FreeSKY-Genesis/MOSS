from moss.eval.agent_eval import AgentEvalCase, run_agent_eval


class FakeController:
    def handle_turn(self, user_text, session_id="eval", turn_id=0):
        class Decision:
            decision_type = "direct_answer"
            intent_type = "chat"
            tool_name = None
            reason = "fake"

        class Result:
            reply = "fake reply"
            decision = Decision()

        return Result()


def test_run_agent_eval_scores_cases(tmp_path):
    summary = run_agent_eval(
        FakeController(),
        [
            AgentEvalCase(
                name="chat",
                user_text="hello",
                expected_decision_type="direct_answer",
                expected_intent_type="chat",
                expected_reply_contains="fake",
            )
        ],
        output_path=tmp_path / "summary.json",
    )

    assert summary["total"] == 1
    assert summary["passed"] == 1
    assert (tmp_path / "summary.json").exists()

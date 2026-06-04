from moss.agent.langchain_tools import to_langchain_tools
from moss.agent.tools.base import Tool
from moss.agent.tools.registry import ToolRegistry


class EchoTool(Tool):
    name: str = "echo"
    description: str = "回显输入。"
    json_args_schema: dict = {
        "type": "object",
        "properties": {
            "text": {"type": "string"},
            "count": {"type": "integer"},
        },
        "required": ["text"],
    }

    def _execute(self, **kwargs):
        return kwargs


def test_langchain_tool_registry_returns_basetool():
    tools = to_langchain_tools(ToolRegistry([EchoTool()]))

    result = tools[0].invoke({"text": "hi", "count": 2})

    assert result == {"text": "hi", "count": 2}
    assert tools[0].get_name() == "echo"


def test_langchain_tool_validates_required_arguments():
    tools = to_langchain_tools(ToolRegistry([EchoTool()]))

    try:
        tools[0].invoke({"count": 2})
    except Exception as exc:
        assert type(exc).__name__ == "ValidationError"
    else:
        raise AssertionError("缺少必填参数时应由 LangChain/Pydantic 校验失败")

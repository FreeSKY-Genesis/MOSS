from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, ConfigDict, Field, create_model


_LANGCHAIN_RUN_KWARGS = {
    "verbose",
    "start_color",
    "color",
    "callbacks",
    "tags",
    "metadata",
    "run_name",
    "run_id",
    "config",
    "tool_call_id",
    "tool_input",
}


class _ToolArgsBase(BaseModel):
    model_config = ConfigDict(extra="forbid")


def build_args_model(tool_name: str, schema: Dict[str, Any] | None) -> Type[BaseModel]:
    schema = schema or {"type": "object", "properties": {}, "required": []}
    properties = schema.get("properties", {}) if isinstance(schema, dict) else {}
    required = set(schema.get("required", []) if isinstance(schema, dict) else [])
    fields: dict[str, tuple[Any, Any]] = {}

    for name, spec in properties.items():
        if not isinstance(spec, dict):
            continue

        field_type = json_schema_type_to_python(spec.get("type"))
        description = str(spec.get("description", ""))
        default = ... if name in required else None
        fields[name] = (
            field_type,
            Field(default, description=description) if description else default,
        )

    model_name = f"{tool_name.title().replace('_', '')}Args"
    return create_model(model_name, __base__=_ToolArgsBase, **fields)


def json_schema_type_to_python(value: Any) -> Any:
    if value == "integer":
        return int
    if value == "number":
        return float
    if value == "boolean":
        return bool
    if value == "array":
        return list
    if value == "object":
        return dict
    return str


class Tool(BaseTool):
    """
    MOSS 工具基类。

    工具本身使用 LangChain BaseTool 协议；MOSS 只额外保留确认、风险和
    timeout 元数据，供执行层做确定性 guard。
    """

    name: str = "base"
    description: str = ""
    args_schema: Optional[Type[BaseModel]] = None
    json_args_schema: Dict[str, Any] = {"type": "object", "properties": {}, "required": []}
    requires_confirmation: bool = False
    has_side_effects: bool = False
    timeout_sec: int = 10
    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True)

    def __init__(self, **data: Any):
        json_schema = data.pop("json_args_schema", None)
        if json_schema is None:
            json_schema = type(self).model_fields["json_args_schema"].default
        if data.get("args_schema") is None:
            data["args_schema"] = build_args_model(
                str(data.get("name") or type(self).model_fields["name"].default),
                json_schema,
            )
        super().__init__(json_args_schema=json_schema, **data)

    def _run(self, **kwargs: Any) -> Dict[str, Any]:
        return self._execute(**kwargs)

    def _execute(self, **kwargs: Any) -> Dict[str, Any]:
        raise NotImplementedError

    def run(self, *args: Any, **kwargs: Any) -> Any:
        if args or any(key in _LANGCHAIN_RUN_KWARGS for key in kwargs):
            return super().run(*args, **kwargs)

        return self._execute(**kwargs)

    def input_json_schema(self) -> Dict[str, Any]:
        schema = dict(self.get_input_jsonschema())
        schema["description"] = self.description
        return schema


@dataclass(frozen=True)
class ToolResult:
    success: bool
    tool_name: str
    result: Dict[str, Any] | None = None
    error_type: str | None = None
    error_message: str | None = None
    latency_ms: int = 0
    safe_to_retry: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

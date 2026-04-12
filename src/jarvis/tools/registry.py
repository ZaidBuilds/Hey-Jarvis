"""
Canonical registry for Jarvis tool definitions.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Callable


ValidatorFn = Callable[[dict[str, Any]], tuple[bool, str | None]]


@dataclass
class ToolDefinition:
    name: str
    description: str
    fn: Callable[..., Any] | None = None
    kind: str = "execution_tool"
    group: str = "smart_tools"
    permissions: tuple[str, ...] = ()
    capabilities: tuple[str, ...] = ()
    approval_policy: str = "auto"
    permission_behavior: str = "auto"
    aliases: list[str] = field(default_factory=list)
    is_read_only: bool = False
    is_destructive: bool = False
    is_concurrency_safe: bool = False
    interrupt_behavior: str = "block"
    max_result_chars: int = 5000
    validator: ValidatorFn | None = None
    input_schema: dict[str, Any] = field(default_factory=dict)
    output_schema: dict[str, Any] = field(default_factory=dict)
    offline_supported: bool = True
    risk_level: str = "low"
    requires_confirmation: bool = False

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload.pop("fn", None)
        payload.pop("validator", None)
        return payload


_TOOL_REGISTRY: dict[str, ToolDefinition] = {}
_ALIAS_REGISTRY: dict[str, str] = {}
_INITIALIZED = False


def register_tool(tool: ToolDefinition) -> ToolDefinition:
    canonical = str(tool.name or "").strip()
    if not canonical:
        raise ValueError("tool_name_required")

    tool.name = canonical
    _TOOL_REGISTRY[canonical] = tool
    for alias in tool.aliases:
        clean_alias = str(alias or "").strip()
        if clean_alias:
            _ALIAS_REGISTRY[clean_alias] = canonical
    return tool


def resolve_tool(name: str | None) -> ToolDefinition | None:
    clean = str(name or "").strip()
    if not clean:
        return None
    canonical = _ALIAS_REGISTRY.get(clean, clean)
    return _TOOL_REGISTRY.get(canonical)


def list_registered_tools() -> list[dict[str, Any]]:
    ensure_tool_registry()
    return [tool.as_dict() for tool in sorted(_TOOL_REGISTRY.values(), key=lambda item: item.name)]


def validate_schema_shape(payload: Any, schema: dict[str, Any] | None) -> tuple[bool, str | None]:
    schema = dict(schema or {})
    expected_type = str(schema.get("type") or "").strip()
    if not expected_type:
        return True, None

    if expected_type == "object":
        if not isinstance(payload, dict):
            return False, "expected_object_output"
        required = schema.get("required") if isinstance(schema.get("required"), list) else []
        for key in required:
            if key not in payload:
                return False, f"missing_output_key:{key}"
        return True, None

    if expected_type == "array" and not isinstance(payload, list):
        return False, "expected_array_output"
    if expected_type == "string" and not isinstance(payload, str):
        return False, "expected_string_output"
    if expected_type == "number" and not isinstance(payload, (int, float)):
        return False, "expected_number_output"
    if expected_type == "boolean" and not isinstance(payload, bool):
        return False, "expected_boolean_output"
    return True, None


def _validate_positive_number(field_name: str, allow_zero: bool = False) -> ValidatorFn:
    def _validator(params: dict[str, Any]) -> tuple[bool, str | None]:
        raw = params.get(field_name)
        try:
            value = float(raw)
        except (TypeError, ValueError):
            return False, f"invalid_{field_name}"
        if allow_zero:
            return (value >= 0, None if value >= 0 else f"invalid_{field_name}")
        return (value > 0, None if value > 0 else f"invalid_{field_name}")

    return _validator


def _register_core_tools() -> None:
    from jarvis.tools import smart_tools

    core_tools = [
        ToolDefinition(
            name="smart_read_file",
            description="Read a file with line numbers",
            fn=smart_tools.smart_file_read,
            aliases=["smart_file_read"],
            permissions=("filesystem",),
            capabilities=("filesystem.read",),
            is_read_only=True,
            is_concurrency_safe=True,
            max_result_chars=10000,
            permission_behavior="always_allow",
        ),
        ToolDefinition(
            name="file_edit",
            description="Edit a file by replacing an exact unique string",
            fn=smart_tools.smart_file_edit,
            aliases=["smart_file_edit"],
            permissions=("filesystem",),
            capabilities=("filesystem.write",),
            approval_policy="operator",
            permission_behavior="ask",
            is_destructive=True,
            max_result_chars=3000,
            input_schema={"type": "object", "required": ["file_path", "old_text", "new_text"]},
        ),
        ToolDefinition(
            name="smart_write_code",
            description="Generate and save code using AI",
            fn=smart_tools.smart_write_code,
            permissions=("filesystem",),
            capabilities=("code.generate", "filesystem.write"),
            approval_policy="operator",
            permission_behavior="ask",
            is_destructive=True,
            max_result_chars=5000,
        ),
        ToolDefinition(
            name="smart_build",
            description="Build a project using AI",
            fn=smart_tools.smart_build,
            permissions=("filesystem", "network"),
            capabilities=("code.plan", "code.generate", "filesystem.write"),
            approval_policy="operator",
            permission_behavior="ask",
            is_destructive=True,
            max_result_chars=5000,
            offline_supported=False,
        ),
        ToolDefinition(
            name="smart_web_search",
            description="Search the web via DuckDuckGo",
            fn=smart_tools.smart_web_search,
            permissions=("network",),
            capabilities=("web.search",),
            is_read_only=True,
            is_concurrency_safe=True,
            max_result_chars=5000,
            permission_behavior="always_allow",
            offline_supported=False,
        ),
        ToolDefinition(
            name="smart_web_fetch",
            description="Fetch a URL and extract text",
            fn=smart_tools.smart_web_fetch,
            permissions=("network",),
            capabilities=("web.fetch",),
            is_read_only=True,
            is_concurrency_safe=True,
            max_result_chars=5000,
            permission_behavior="always_allow",
            offline_supported=False,
        ),
        ToolDefinition(
            name="smart_run_command",
            description="Run a shell command",
            fn=smart_tools.smart_run_command,
            permissions=("filesystem", "process_control"),
            capabilities=("terminal.execute",),
            approval_policy="operator",
            permission_behavior="ask",
            is_destructive=True,
            max_result_chars=4000,
        ),
        ToolDefinition(
            name="smart_grep",
            description="Search files with a regex pattern",
            fn=smart_tools.smart_grep,
            permissions=("filesystem",),
            capabilities=("filesystem.search",),
            is_read_only=True,
            is_concurrency_safe=True,
            max_result_chars=6000,
            permission_behavior="always_allow",
        ),
        ToolDefinition(
            name="smart_find_files",
            description="Find files by glob pattern",
            fn=smart_tools.smart_find_files,
            permissions=("filesystem",),
            capabilities=("filesystem.search",),
            is_read_only=True,
            is_concurrency_safe=True,
            max_result_chars=6000,
            permission_behavior="always_allow",
        ),
        ToolDefinition(
            name="smart_todo",
            description="Manage the Jarvis task list",
            fn=smart_tools.smart_todo,
            permissions=("filesystem",),
            capabilities=("task.list", "task.update"),
            max_result_chars=4000,
        ),
        ToolDefinition(
            name="smart_summarize",
            description="Summarize text or a topic",
            fn=smart_tools.smart_summarize,
            capabilities=("text.summarize",),
            is_read_only=True,
            is_concurrency_safe=True,
            max_result_chars=4000,
            permission_behavior="always_allow",
        ),
        ToolDefinition(
            name="tool_search",
            description="Search the registered tool catalog",
            fn=smart_tools.tool_search,
            capabilities=("tool.discovery",),
            is_read_only=True,
            is_concurrency_safe=True,
            max_result_chars=4000,
            permission_behavior="always_allow",
        ),
        ToolDefinition(
            name="sleep",
            description="Pause execution for a short interval",
            fn=smart_tools.smart_sleep,
            aliases=["sleep_tool"],
            capabilities=("runtime.sleep",),
            max_result_chars=1000,
            validator=_validate_positive_number("seconds"),
            permission_behavior="always_allow",
        ),
        ToolDefinition(
            name="brief",
            description="Summarize the current Jarvis runtime state",
            fn=smart_tools.smart_brief,
            capabilities=("runtime.summary",),
            is_read_only=True,
            is_concurrency_safe=True,
            max_result_chars=4000,
            permission_behavior="always_allow",
        ),
        ToolDefinition(
            name="config",
            description="Read or update Jarvis user config",
            fn=smart_tools.smart_config,
            aliases=["config_tool"],
            permissions=("filesystem",),
            capabilities=("config.read", "config.write"),
            approval_policy="operator",
            permission_behavior="ask",
            is_destructive=True,
            max_result_chars=3000,
        ),
        ToolDefinition(
            name="synthetic_output",
            description="Produce schema-shaped JSON output",
            fn=smart_tools.synthetic_output,
            capabilities=("structured.output",),
            output_schema={"type": "object"},
            is_read_only=True,
            is_concurrency_safe=True,
            max_result_chars=2000,
            permission_behavior="always_allow",
        ),
    ]

    for tool in core_tools:
        register_tool(tool)


def _register_runtime_tools() -> None:
    def _task_list(limit: int = 10, status: str = ""):
        from jarvis.services.task_manager import list_tasks

        return list_tasks(limit=limit, status=status or None)

    def _task_get(task_id):
        from jarvis.services.task_manager import get_task

        return get_task(task_id) or {"ok": False, "message": "unknown_task"}

    def _task_output(task_id):
        from jarvis.services.task_manager import get_task_output

        return get_task_output(task_id)

    def _task_stop(task_id):
        from jarvis.services.task_manager import stop_task

        return stop_task(task_id) or {"ok": False, "message": "unknown_task"}

    def _task_update(task_id, summary: str = "", description: str = "", status: str = ""):
        from jarvis.services.task_manager import update_task

        return update_task(task_id, summary=summary or None, description=description or None, status=status or None) or {
            "ok": False,
            "message": "unknown_task",
        }

    def _enter_plan_mode(session_id: str):
        from jarvis.core.plan_mode import enter_plan_mode

        return enter_plan_mode(session_id) or {"ok": False, "message": "unknown_session"}

    def _exit_plan_mode(session_id: str):
        from jarvis.core.plan_mode import exit_plan_mode

        return exit_plan_mode(session_id) or {"ok": False, "message": "unknown_session"}

    def _ask_user_question(prompt: str, task_id=None, session_id=None, options=None):
        from jarvis.core.interactive import question_broker

        return question_broker.ask(prompt, task_id=task_id, session_id=session_id, options=options)

    def _spawn_agent(task: str, context: str = "", session_id: str = "", parent_task_id: str = ""):
        from jarvis.services.agent_spawner import spawn_agent

        return spawn_agent(task, context=context, session_id=session_id or None, parent_task_id=parent_task_id or None)

    def _create_team(name: str, members=None):
        from jarvis.services.agent_spawner import create_team

        return create_team(name, members=members)

    def _delete_team(team_id: str):
        from jarvis.services.agent_spawner import delete_team

        return delete_team(team_id) or {"ok": False, "message": "unknown_team"}

    def _send_message(target: str, message: str):
        from jarvis.services.agent_spawner import send_message

        return send_message(target, message)

    def _mcp_list(server_name: str = ""):
        from jarvis.services import mcp as mcp_runtime

        return mcp_runtime.list_resources(server_name=server_name or None)

    def _mcp_read(server_name: str, resource_name: str):
        from jarvis.services import mcp as mcp_runtime

        return mcp_runtime.read_resource(server_name, resource_name) or {"ok": False, "message": "unknown_resource"}

    def _mcp_auth(server_name: str, token: str):
        from jarvis.services import mcp as mcp_runtime

        return mcp_runtime.authenticate_server(server_name, token) or {"ok": False, "message": "unknown_server"}

    def _mcp_servers():
        from jarvis.services import mcp as mcp_runtime

        return mcp_runtime.list_servers()

    def _schedule_job(prompt: str, interval_seconds: int, recurring: bool = True, session_id: str = "", skill_name: str = ""):
        from jarvis.services.scheduler import schedule_job

        return schedule_job(prompt, interval_seconds, recurring=recurring, session_id=session_id or None, skill_name=skill_name or None)

    def _list_jobs():
        from jarvis.services.scheduler import list_jobs

        return list_jobs()

    runtime_tools = [
        ToolDefinition(name="task_list", description="List managed Jarvis tasks", fn=_task_list, capabilities=("task.list",), is_read_only=True, is_concurrency_safe=True, permission_behavior="always_allow"),
        ToolDefinition(name="task_get", description="Get a managed Jarvis task by id", fn=_task_get, capabilities=("task.read",), is_read_only=True, is_concurrency_safe=True, permission_behavior="always_allow"),
        ToolDefinition(name="task_output", description="Read task output and artifacts", fn=_task_output, capabilities=("task.output",), is_read_only=True, is_concurrency_safe=True, permission_behavior="always_allow"),
        ToolDefinition(name="task_stop", description="Stop a managed Jarvis task", fn=_task_stop, capabilities=("task.stop",), approval_policy="operator", permission_behavior="ask", is_destructive=True),
        ToolDefinition(name="task_update", description="Update task metadata", fn=_task_update, capabilities=("task.update",), approval_policy="operator", permission_behavior="ask", is_destructive=True),
        ToolDefinition(name="enter_plan_mode", description="Enter plan mode for a session", fn=_enter_plan_mode, capabilities=("session.plan",), permission_behavior="always_allow"),
        ToolDefinition(name="exit_plan_mode", description="Exit plan mode for a session", fn=_exit_plan_mode, capabilities=("session.plan",), permission_behavior="always_allow"),
        ToolDefinition(name="ask_user_question", description="Create a blocking question for a session or task", fn=_ask_user_question, capabilities=("session.ask",), permission_behavior="always_allow"),
        ToolDefinition(name="agent", description="Spawn a managed in-process agent task", fn=_spawn_agent, capabilities=("agent.spawn",), approval_policy="operator", permission_behavior="ask"),
        ToolDefinition(name="team_create", description="Create a named team of agents", fn=_create_team, capabilities=("agent.team.create",), approval_policy="operator", permission_behavior="ask"),
        ToolDefinition(name="team_delete", description="Delete an agent team", fn=_delete_team, capabilities=("agent.team.delete",), approval_policy="operator", permission_behavior="ask", is_destructive=True),
        ToolDefinition(name="send_message", description="Send a message to a target agent or team", fn=_send_message, capabilities=("agent.message",), permission_behavior="always_allow"),
        ToolDefinition(name="mcp", description="List configured MCP servers", fn=_mcp_servers, capabilities=("mcp.list",), is_read_only=True, is_concurrency_safe=True, permission_behavior="always_allow"),
        ToolDefinition(name="list_mcp_resources", description="List MCP resources", fn=_mcp_list, capabilities=("mcp.resources.list",), is_read_only=True, is_concurrency_safe=True, permission_behavior="always_allow"),
        ToolDefinition(name="read_mcp_resource", description="Read an MCP resource", fn=_mcp_read, capabilities=("mcp.resources.read",), is_read_only=True, is_concurrency_safe=True, permission_behavior="always_allow"),
        ToolDefinition(name="mcp_auth", description="Authenticate an MCP server", fn=_mcp_auth, capabilities=("mcp.auth",), approval_policy="operator", permission_behavior="ask", is_destructive=True),
        ToolDefinition(name="schedule_job", description="Create a scheduled Jarvis job", fn=_schedule_job, capabilities=("schedule.create",), approval_policy="operator", permission_behavior="ask"),
        ToolDefinition(name="list_scheduled_jobs", description="List scheduler jobs", fn=_list_jobs, capabilities=("schedule.list",), is_read_only=True, is_concurrency_safe=True, permission_behavior="always_allow"),
    ]

    for tool in runtime_tools:
        register_tool(tool)


def ensure_tool_registry() -> None:
    global _INITIALIZED
    if _INITIALIZED:
        return
    _register_core_tools()
    _register_runtime_tools()
    _INITIALIZED = True


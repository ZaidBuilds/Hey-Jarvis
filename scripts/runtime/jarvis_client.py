"""
Authenticated client for the Jarvis local API.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request


DEFAULT_API_URL = os.getenv("JARVIS_API_URL", "").strip() or "http://127.0.0.1:8123"
DEFAULT_API_TOKEN = os.getenv("JARVIS_LOCAL_API_TOKEN", "").strip()
DEFAULT_CLIENT_ID = os.getenv("JARVIS_CLIENT_ID", "").strip() or "jarvis-cli"
DEFAULT_CLIENT_LABEL = os.getenv("JARVIS_CLIENT_LABEL", "").strip() or "Jarvis CLI"
DEFAULT_CLIENT_TYPE = os.getenv("JARVIS_CLIENT_TYPE", "").strip() or "cli"
DEFAULT_CLIENT_PLATFORM = os.getenv("JARVIS_CLIENT_PLATFORM", "").strip() or sys.platform


def _build_parser():
    parser = argparse.ArgumentParser(description="Jarvis local API client")
    parser.add_argument("--url", default=DEFAULT_API_URL, help="base URL for the Jarvis local API")
    parser.add_argument("--token", default=DEFAULT_API_TOKEN, help="API token for authenticated requests")
    parser.add_argument("--client-id", default=DEFAULT_CLIENT_ID, help="client identity to include in audit logs")
    parser.add_argument("--client-label", default=DEFAULT_CLIENT_LABEL, help="human label for this companion")
    parser.add_argument("--client-type", default=DEFAULT_CLIENT_TYPE, help="companion type, for example cli or desktop")
    parser.add_argument("--client-platform", default=DEFAULT_CLIENT_PLATFORM, help="platform name to send with requests")
    subparsers = parser.add_subparsers(dest="command_name", required=True)

    subparsers.add_parser("health", help="check API health and auth status")
    subparsers.add_parser("auth-status", help="check auth requirements")
    subparsers.add_parser("runtime", help="fetch runtime status")
    subparsers.add_parser("snapshot", help="fetch the unified runtime snapshot")
    subparsers.add_parser("tools", help="fetch tool metadata")
    subparsers.add_parser("planner", help="fetch planner snapshot")
    subparsers.add_parser("proactive", help="fetch proactive assistant snapshot")
    subparsers.add_parser("platform", help="fetch the platform snapshot")
    subparsers.add_parser("integrations", help="fetch integration provider metadata")

    tasks_parser = subparsers.add_parser("tasks", help="fetch recent operator tasks")
    tasks_parser.add_argument("--limit", type=int, default=8, help="number of tasks to fetch")
    tasks_parser.add_argument("--status", help="optional task status filter")

    task_get_parser = subparsers.add_parser("task-get", help="fetch a task by public or internal id")
    task_get_parser.add_argument("task_id", help="task id, for example j_p00000001")

    task_output_parser = subparsers.add_parser("task-output", help="fetch task outputs and artifacts")
    task_output_parser.add_argument("task_id", help="task id, for example j_a00000001")

    task_stop_parser = subparsers.add_parser("task-stop", help="stop a task")
    task_stop_parser.add_argument("task_id", help="task id, for example j_a00000001")

    approvals_parser = subparsers.add_parser("approvals", help="fetch pending or recent approvals")
    approvals_parser.add_argument("--limit", type=int, default=8, help="number of approvals to fetch")
    approvals_parser.add_argument("--status", help="optional approval status filter")

    sessions_parser = subparsers.add_parser("sessions", help="fetch resumable conversation sessions")
    sessions_parser.add_argument("--limit", type=int, default=8, help="number of sessions to fetch")

    resume_parser = subparsers.add_parser("resume-session", help="resume a session")
    resume_parser.add_argument("session_id", help="session id to resume")

    subparsers.add_parser("skills", help="fetch installed skills")

    invoke_skill_parser = subparsers.add_parser("invoke-skill", help="run a skill through the managed task runtime")
    invoke_skill_parser.add_argument("skill_name", help="skill name")
    invoke_skill_parser.add_argument("--args", default="", help="optional arguments passed to the skill")
    invoke_skill_parser.add_argument("--session-id", help="attach the skill to an existing session")
    invoke_skill_parser.add_argument("--wait", type=int, choices=(0, 1), default=0, help="wait for completion when supported")

    subparsers.add_parser("scheduler", help="fetch scheduler jobs")

    schedule_job_parser = subparsers.add_parser("schedule-job", help="create a scheduler job")
    schedule_job_parser.add_argument("prompt", help="prompt or task goal to run")
    schedule_job_parser.add_argument("interval_seconds", type=int, help="job interval in seconds")
    schedule_job_parser.add_argument("--recurring", type=int, choices=(0, 1), default=1, help="repeat the job by default")
    schedule_job_parser.add_argument("--session-id", help="attach the job to a session")
    schedule_job_parser.add_argument("--task-type", default="schedule", help="task type to create")
    schedule_job_parser.add_argument("--skill-name", help="invoke a skill on each run instead of a raw task")

    cancel_job_parser = subparsers.add_parser("cancel-job", help="cancel a scheduler job")
    cancel_job_parser.add_argument("job_id", help="job id to cancel")

    subparsers.add_parser("mcp", help="fetch MCP servers and resources")

    mcp_register_parser = subparsers.add_parser("mcp-register", help="register an MCP server")
    mcp_register_parser.add_argument("name", help="server name")
    mcp_register_parser.add_argument("server_url", help="server URL")

    mcp_auth_parser = subparsers.add_parser("mcp-auth", help="authenticate an MCP server")
    mcp_auth_parser.add_argument("name", help="server name")
    mcp_auth_parser.add_argument("token", help="server token")

    mcp_read_parser = subparsers.add_parser("mcp-read", help="read an MCP resource")
    mcp_read_parser.add_argument("server_name", help="server name")
    mcp_read_parser.add_argument("resource_name", help="resource name")

    subparsers.add_parser("questions", help="fetch pending interactive questions")

    answer_question_parser = subparsers.add_parser("answer-question", help="answer a pending interactive question")
    answer_question_parser.add_argument("question_id", help="question id")
    answer_question_parser.add_argument("response", help="answer text")

    workflows_parser = subparsers.add_parser("workflows", help="fetch workflow templates and recent runs")
    workflows_parser.add_argument("--run-limit", type=int, default=6, help="number of recent workflow runs to fetch")

    events_parser = subparsers.add_parser("events", help="fetch recent platform events")
    events_parser.add_argument("--limit", type=int, default=12, help="number of events to fetch")
    events_parser.add_argument("--hours", type=int, default=24, help="lookback window for event summary")

    run_workflow_parser = subparsers.add_parser("run-workflow", help="run a platform workflow")
    run_workflow_parser.add_argument("workflow", help="workflow key or alias to run")
    run_workflow_parser.add_argument("--topic", help="optional topic or focus for the workflow")
    run_workflow_parser.add_argument("--dry-run", type=int, choices=(0, 1), default=1, help="run without side effects by default")

    clients_parser = subparsers.add_parser("clients", help="fetch the companion registry snapshot")
    clients_parser.add_argument("--limit", type=int, default=8, help="number of companions to fetch")

    subparsers.add_parser("register-client", help="register or refresh this client profile")

    policy_parser = subparsers.add_parser("set-client-policy", help="update a registered client policy")
    policy_parser.add_argument("target_client_id", help="client id to update")
    policy_parser.add_argument("--allow-commands", type=int, choices=(0, 1))
    policy_parser.add_argument("--allow-desktop", type=int, choices=(0, 1))
    policy_parser.add_argument("--allow-sensitive", type=int, choices=(0, 1))
    policy_parser.add_argument("--allow-runtime", type=int, choices=(0, 1))
    policy_parser.add_argument("--blocked", type=int, choices=(0, 1))
    policy_parser.add_argument("--label", help="override the display label for the target client")
    policy_parser.add_argument("--companion-type", help="override the target client type")
    policy_parser.add_argument("--platform", help="override the target platform")
    policy_parser.add_argument("--notes", help="optional operator note")

    history_parser = subparsers.add_parser("history", help="fetch recent command history")
    history_parser.add_argument("--limit", type=int, default=12, help="number of entries to fetch")

    metrics_parser = subparsers.add_parser("metrics", help="fetch command metrics")
    metrics_parser.add_argument("--hours", type=int, default=24, help="lookback window in hours")

    command_parser = subparsers.add_parser("command", help="send a Jarvis command")
    command_parser.add_argument("text", help="command text to send")

    model_parser = subparsers.add_parser("set-model", help="set the active Ollama model")
    model_parser.add_argument("model", help="model name to apply")
    return parser


def _request(
    base_url,
    method,
    path,
    token="",
    payload=None,
    client_id="",
    client_label="",
    client_type="",
    client_platform="",
):
    url = base_url.rstrip("/") + path
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
        headers["X-Jarvis-Token"] = token
    if client_id:
        headers["X-Jarvis-Client-Id"] = client_id
    if client_label:
        headers["X-Jarvis-Client-Label"] = client_label
    if client_type:
        headers["X-Jarvis-Client-Type"] = client_type
    if client_platform:
        headers["X-Jarvis-Client-Platform"] = client_platform

    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=10) as response:
        body = response.read().decode("utf-8")
        if not body:
            return {}
        return json.loads(body)


def _print_json(payload):
    print(json.dumps(payload, indent=2, sort_keys=True))


def main(argv=None):
    args = _build_parser().parse_args(argv)
    request_kwargs = {
        "token": args.token,
        "client_id": args.client_id,
        "client_label": args.client_label,
        "client_type": args.client_type,
        "client_platform": args.client_platform,
    }
    try:
        if args.command_name == "health":
            _print_json(_request(args.url, "GET", "/health", **request_kwargs))
            return 0
        if args.command_name == "auth-status":
            _print_json(_request(args.url, "GET", "/auth/status", **request_kwargs))
            return 0
        if args.command_name == "runtime":
            _print_json(_request(args.url, "GET", "/runtime", **request_kwargs))
            return 0
        if args.command_name == "snapshot":
            _print_json(_request(args.url, "GET", "/runtime", **request_kwargs))
            return 0
        if args.command_name == "tools":
            _print_json(_request(args.url, "GET", "/tools", **request_kwargs))
            return 0
        if args.command_name == "planner":
            _print_json(_request(args.url, "GET", "/planner", **request_kwargs))
            return 0
        if args.command_name == "proactive":
            _print_json(_request(args.url, "GET", "/proactive", **request_kwargs))
            return 0
        if args.command_name == "platform":
            _print_json(_request(args.url, "GET", "/platform", **request_kwargs))
            return 0
        if args.command_name == "integrations":
            _print_json(_request(args.url, "GET", "/platform/integrations", **request_kwargs))
            return 0
        if args.command_name == "workflows":
            _print_json(
                _request(
                    args.url,
                    "GET",
                    f"/platform/workflows?run_limit={max(1, min(args.run_limit, 50))}",
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "events":
            _print_json(
                _request(
                    args.url,
                    "GET",
                    f"/platform/events?limit={max(1, min(args.limit, 100))}&hours={max(1, min(args.hours, 168))}",
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "run-workflow":
            _print_json(
                _request(
                    args.url,
                    "POST",
                    "/platform/workflows/run",
                    payload={
                        "workflow": args.workflow,
                        "params": {"topic": args.topic} if args.topic else {},
                        "dry_run": bool(args.dry_run),
                    },
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "clients":
            _print_json(
                _request(
                    args.url,
                    "GET",
                    f"/clients?limit={max(1, min(args.limit, 50))}",
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "tasks":
            _print_json(
                _request(
                    args.url,
                    "GET",
                    f"/tasks?limit={max(1, min(args.limit, 50))}" + (f"&status={args.status}" if getattr(args, "status", None) else ""),
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "task-get":
            _print_json(_request(args.url, "GET", f"/tasks/{args.task_id}", **request_kwargs))
            return 0
        if args.command_name == "task-output":
            _print_json(_request(args.url, "GET", f"/tasks/{args.task_id}/output", **request_kwargs))
            return 0
        if args.command_name == "task-stop":
            _print_json(_request(args.url, "POST", f"/tasks/{args.task_id}/kill", payload={}, **request_kwargs))
            return 0
        if args.command_name == "approvals":
            _print_json(
                _request(
                    args.url,
                    "GET",
                    f"/approvals?limit={max(1, min(args.limit, 50))}" + (f"&status={args.status}" if getattr(args, "status", None) else ""),
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "sessions":
            _print_json(_request(args.url, "GET", f"/sessions?limit={max(1, min(args.limit, 50))}", **request_kwargs))
            return 0
        if args.command_name == "resume-session":
            _print_json(_request(args.url, "POST", f"/sessions/{args.session_id}/resume", payload={}, **request_kwargs))
            return 0
        if args.command_name == "skills":
            _print_json(_request(args.url, "GET", "/skills", **request_kwargs))
            return 0
        if args.command_name == "invoke-skill":
            _print_json(
                _request(
                    args.url,
                    "POST",
                    "/skills/invoke",
                    payload={
                        "skill_name": args.skill_name,
                        "args": args.args,
                        "session_id": args.session_id,
                        "wait": bool(args.wait),
                    },
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "scheduler":
            _print_json(_request(args.url, "GET", "/scheduler", **request_kwargs))
            return 0
        if args.command_name == "schedule-job":
            _print_json(
                _request(
                    args.url,
                    "POST",
                    "/scheduler/jobs",
                    payload={
                        "prompt": args.prompt,
                        "interval_seconds": args.interval_seconds,
                        "recurring": bool(args.recurring),
                        "session_id": args.session_id,
                        "task_type": args.task_type,
                        "skill_name": args.skill_name,
                    },
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "cancel-job":
            _print_json(_request(args.url, "POST", f"/scheduler/jobs/{args.job_id}/cancel", payload={}, **request_kwargs))
            return 0
        if args.command_name == "mcp":
            _print_json(_request(args.url, "GET", "/mcp", **request_kwargs))
            return 0
        if args.command_name == "mcp-register":
            _print_json(_request(args.url, "POST", "/mcp/servers", payload={"name": args.name, "url": args.server_url}, **request_kwargs))
            return 0
        if args.command_name == "mcp-auth":
            _print_json(_request(args.url, "POST", f"/mcp/servers/{args.name}/auth", payload={"token": args.token}, **request_kwargs))
            return 0
        if args.command_name == "mcp-read":
            _print_json(_request(args.url, "POST", "/mcp/resources/read", payload={"server_name": args.server_name, "resource_name": args.resource_name}, **request_kwargs))
            return 0
        if args.command_name == "questions":
            _print_json(_request(args.url, "GET", "/questions", **request_kwargs))
            return 0
        if args.command_name == "answer-question":
            _print_json(_request(args.url, "POST", f"/questions/{args.question_id}/answer", payload={"response": args.response}, **request_kwargs))
            return 0
        if args.command_name == "register-client":
            _print_json(
                _request(
                    args.url,
                    "POST",
                    "/clients/register",
                    payload={
                        "client_id": args.client_id,
                        "label": args.client_label,
                        "companion_type": args.client_type,
                        "platform": args.client_platform,
                    },
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "set-client-policy":
            _print_json(
                _request(
                    args.url,
                    "POST",
                    "/clients/policy",
                    payload={
                        "client_id": args.target_client_id,
                        "allow_commands": args.allow_commands,
                        "allow_desktop": args.allow_desktop,
                        "allow_sensitive": args.allow_sensitive,
                        "allow_runtime_control": args.allow_runtime,
                        "blocked": args.blocked,
                        "label": args.label,
                        "companion_type": args.companion_type,
                        "platform": args.platform,
                        "notes": args.notes,
                    },
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "history":
            _print_json(
                _request(
                    args.url,
                    "GET",
                    f"/observability/history?limit={max(1, min(args.limit, 100))}",
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "metrics":
            _print_json(
                _request(
                    args.url,
                    "GET",
                    f"/observability/metrics?hours={max(1, min(args.hours, 168))}",
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "command":
            _print_json(
                _request(
                    args.url,
                    "POST",
                    "/command",
                    payload={"text": args.text},
                    **request_kwargs,
                )
            )
            return 0
        if args.command_name == "set-model":
            _print_json(
                _request(
                    args.url,
                    "POST",
                    "/runtime/model",
                    payload={"model": args.model},
                    **request_kwargs,
                )
            )
            return 0
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        if body:
            print(body, file=sys.stderr)
        else:
            print(f"HTTP {e.code}: {e.reason}", file=sys.stderr)
        return 1
    except urllib.error.URLError as e:
        print(f"Connection failed: {e}", file=sys.stderr)
        return 1

    print("Unknown command", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

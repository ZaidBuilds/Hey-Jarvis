import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from jarvis.services.boundary import api_auth_required, classify_api_source, get_api_configuration, validate_api_configuration
from jarvis.config import LOCAL_API_HOST, LOCAL_API_PORT, LOCAL_API_TOKEN
from jarvis.core.command import process_command
from jarvis.core.interactive import question_broker
from jarvis.core.logger import logger
from jarvis.core.tool_catalog import get_tool_catalog
from jarvis.brain.manifests import get_agent_catalog
from jarvis.brain.runtime import (
    get_operator_runtime_snapshot,
    get_operator_runtime_status,
    list_task_approvals,
    run_legacy_command_task,
)
from jarvis.services.clients import get_client_registry_snapshot, register_client, resolve_client_context, update_client_policy
from jarvis.services.events import get_event_snapshot
from jarvis.services.integrations import get_integration_catalog
from jarvis.services import mcp as mcp_runtime
from jarvis.services.observability import get_command_history, get_observability_metrics
from jarvis.services.platform import get_platform_snapshot, run_platform_workflow
from jarvis.services.planner import get_planner_snapshot
from jarvis.services.proactivity import get_proactive_snapshot
from jarvis.services.scheduler import cancel_job, list_jobs, schedule_job
from jarvis.services.snapshot import get_runtime_snapshot
from jarvis.services.status import get_runtime_status, set_runtime_ollama_model
from jarvis.services.task_manager import (
    create_task,
    get_session_catalog,
    get_task,
    get_task_output,
    list_approvals,
    list_tasks,
    resolve_approval,
    resume_conversation_session,
    stop_task,
    update_task,
)
from jarvis.services.workflows import get_workflow_snapshot, get_workflow_template
from jarvis.skills.invoker import invoke_skill
from jarvis.skills.loader import list_skills


class JarvisLocalAPIServer(ThreadingHTTPServer):
    def __init__(self, server_address, handler_cls):
        super().__init__(server_address, handler_cls)
        self.api_config = get_api_configuration(host=server_address[0], port=server_address[1])


def _is_protected_path(path: str) -> bool:
    protected_prefixes = (
        "/runtime",
        "/tools",
        "/planner",
        "/proactive",
        "/clients",
        "/platform",
        "/observability",
        "/agents",
        "/tasks",
        "/approvals",
        "/sessions",
        "/skills",
        "/scheduler",
        "/mcp",
        "/questions",
    )
    return any(path == prefix or path.startswith(prefix + "/") for prefix in protected_prefixes)


def _artifact_refs(snapshot, limit: int = 4):
    task = ((snapshot or {}).get("task") or {})
    items = (
        ((snapshot or {}).get("artifacts") or [])
        or task.get("artifact_refs")
        or []
    )[: max(1, min(int(limit or 4), 10))]
    refs = []
    for item in items:
        refs.append(
            {
                "id": item.get("id"),
                "type": item.get("artifact_type") or item.get("type"),
                "label": item.get("label"),
                "path": item.get("path"),
            }
        )
    return refs


def _context_payload(client_context, snapshot=None):
    task = ((snapshot or {}).get("task") or {})
    result_payload = task.get("result_payload") or {}
    legacy_result = result_payload.get("legacy_result") or {}
    if task.get("task_id"):
        session_id = task.get("session_id")
        turn_id = result_payload.get("turn_id")
        task_id = task.get("task_id")
        approval_state = task.get("approval_state") or "not_required"
    else:
        session_id = legacy_result.get("session_id") or result_payload.get("session_id")
        turn_id = legacy_result.get("turn_id") or result_payload.get("turn_id")
        task_id = legacy_result.get("task_id") or result_payload.get("task_id") or task.get("id")
        approval_state = (
            legacy_result.get("approval_status")
            or result_payload.get("approval_status")
            or ("required" if task.get("status") == "awaiting_approval" else "not_required")
        )
    return {
        "client_id": getattr(client_context, "client_id", None),
        "session_id": session_id,
        "turn_id": turn_id,
        "task_id": task_id,
        "approval_state": approval_state,
        "artifact_refs": _artifact_refs(snapshot),
    }


class _Handler(BaseHTTPRequestHandler):
    server_version = "JarvisLocalAPI/0.1"

    def _request_source(self):
        return classify_api_source(self.client_address[0] if self.client_address else None)

    def _client_id(self):
        return (
            (self.headers.get("X-Jarvis-Client-Id") or "").strip()
            or (self.headers.get("X-Client-Id") or "").strip()
            or None
        )

    def _client_label(self):
        return (self.headers.get("X-Jarvis-Client-Label") or "").strip() or None

    def _client_type(self):
        return (self.headers.get("X-Jarvis-Client-Type") or "").strip() or None

    def _client_platform(self):
        return (self.headers.get("X-Jarvis-Client-Platform") or "").strip() or None

    def _client_host(self):
        return self.client_address[0] if self.client_address else None

    def _parse_auth_token(self):
        auth_header = (self.headers.get("Authorization") or "").strip()
        if auth_header.lower().startswith("bearer "):
            return auth_header[7:].strip()
        return (self.headers.get("X-Jarvis-Token") or "").strip()

    def _auth_required(self):
        host = getattr(self.server, "api_config", {}).get("host", LOCAL_API_HOST)
        return api_auth_required(host=host)

    def _authorize(self):
        if not self._auth_required():
            return True
        token = self._parse_auth_token()
        return bool(token and token == LOCAL_API_TOKEN)

    def _client_context(self, auto_register=False):
        client_id = self._client_id()
        return resolve_client_context(
            client_id=client_id,
            source=self._request_source(),
            client_host=self._client_host(),
            label=self._client_label(),
            companion_type=self._client_type(),
            platform=self._client_platform(),
            auto_register=bool(auto_register and client_id),
        )

    def _json(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(raw.decode("utf-8") or "{}"), None
        except Exception:
            return None, "invalid_json"

    def _parse_int_param(self, query_params, key, default, minimum, maximum):
        raw_value = (query_params.get(key) or [str(default)])[0] or str(default)
        try:
            value = int(raw_value)
        except (TypeError, ValueError):
            return None
        return max(minimum, min(value, maximum))

    def _require_named_companion(self, request_source):
        if request_source in {"api_trusted", "api_remote"} and not self._client_id():
            self._json(400, {"ok": False, "error": "missing_client_id"})
            return False
        return True

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query_params = parse_qs(parsed.query)
        request_source = self._request_source()
        client_context = self._client_context(auto_register=path not in {"/health", "/auth/status"})

        if path == "/health":
            config = getattr(self.server, "api_config", get_api_configuration())
            return self._json(
                200,
                {
                    "ok": True,
                    "service": "jarvis-local-api",
                    "request_source": request_source,
                    "auth_required": config["auth_required"],
                    "token_configured": config["token_configured"],
                    "base_url": config["base_url"],
                    "trusted_networks_enabled": config["trusted_networks_enabled"],
                    "client": client_context.as_dict(),
                },
            )

        if path == "/status":
            return self._json(
                200,
                {
                    "ok": True,
                    "service": "jarvis-local-api",
                    "runtime": get_runtime_status(),
                    "operator": get_operator_runtime_status(),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/auth/status":
            config = getattr(self.server, "api_config", get_api_configuration())
            return self._json(
                200,
                {
                    "ok": True,
                    "auth_required": config["auth_required"],
                    "token_configured": config["token_configured"],
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if _is_protected_path(path) and not self._authorize():
            return self._json(401, {"ok": False, "error": "unauthorized"})

        if path == "/agents":
            return self._json(
                200,
                {
                    "ok": True,
                    "agents": get_agent_catalog(),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/runtime/capabilities":
            return self._json(
                200,
                {
                    "ok": True,
                    "runtime": get_operator_runtime_status(),
                    "operator": get_operator_runtime_snapshot(limit_tasks=6, limit_approvals=6),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        task_artifact_match = re.fullmatch(r"/tasks/([^/]+)/artifacts", path)
        if task_artifact_match:
            try:
                output = get_task_output(task_artifact_match.group(1))
            except ValueError:
                return self._json(404, {"ok": False, "error": "unknown_task"})
            return self._json(
                200,
                {
                    "ok": True,
                    "task": output["task"],
                    "artifacts": output["artifacts"],
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        task_output_match = re.fullmatch(r"/tasks/([^/]+)/output", path)
        if task_output_match:
            try:
                output = get_task_output(task_output_match.group(1))
            except ValueError:
                return self._json(404, {"ok": False, "error": "unknown_task"})
            return self._json(200, {"ok": True, **output, "request_source": request_source, "client": client_context.as_dict()})

        task_match = re.fullmatch(r"/tasks/([^/]+)", path)
        if task_match:
            snapshot = get_task(task_match.group(1))
            if snapshot is None:
                return self._json(404, {"ok": False, "error": "unknown_task"})
            return self._json(
                200,
                {
                    "ok": True,
                    "task": snapshot,
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/tasks":
            limit = self._parse_int_param(query_params, "limit", 10, 1, 100)
            status = (query_params.get("status") or [""])[0].strip() or None
            if limit is None:
                return self._json(400, {"ok": False, "error": "invalid_limit"})
            return self._json(
                200,
                {
                    "ok": True,
                    "tasks": list_tasks(limit=limit, status=status),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/approvals":
            limit = self._parse_int_param(query_params, "limit", 20, 1, 200)
            status = (query_params.get("status") or [""])[0].strip() or None
            if limit is None:
                return self._json(400, {"ok": False, "error": "invalid_limit"})
            return self._json(
                200,
                {
                    "ok": True,
                    "approvals": list_approvals(status=status, limit=limit),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/sessions":
            limit = self._parse_int_param(query_params, "limit", 12, 1, 100)
            if limit is None:
                return self._json(400, {"ok": False, "error": "invalid_limit"})
            return self._json(200, {"ok": True, "sessions": get_session_catalog(limit=limit), "request_source": request_source, "client": client_context.as_dict()})

        if path == "/skills":
            skills = list_skills()
            return self._json(
                200,
                {
                    "ok": True,
                    "skills": {"summary": {"skill_count": len(skills)}, "items": skills},
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/scheduler":
            return self._json(200, {"ok": True, "scheduler": list_jobs(), "request_source": request_source, "client": client_context.as_dict()})

        if path == "/mcp":
            servers = mcp_runtime.list_servers()
            resources = mcp_runtime.list_resources()
            return self._json(
                200,
                {
                    "ok": True,
                    "mcp": {
                        "summary": {
                            "server_count": servers["summary"]["server_count"],
                            "resource_count": resources["summary"]["resource_count"],
                        },
                        "servers": servers["servers"],
                        "resources": resources["resources"],
                    },
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/questions":
            pending = question_broker.list_pending()
            return self._json(
                200,
                {
                    "ok": True,
                    "questions": {"summary": {"pending_count": len(pending)}, "pending": pending},
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/runtime":
            snapshot = get_runtime_snapshot()
            return self._json(
                200,
                {
                    "ok": True,
                    "runtime": snapshot["runtime"],
                    "realtime": snapshot["realtime"],
                    "operator": snapshot["operator"],
                    "tasks": snapshot["tasks"],
                    "approvals": snapshot["approvals"],
                    "sessions": snapshot["sessions"],
                    "questions": snapshot["questions"],
                    "skills": snapshot["skills"],
                    "scheduler": snapshot["scheduler"],
                    "mcp": snapshot["mcp"],
                    "planner": snapshot["planner"],
                    "proactive": snapshot["proactive"],
                    "clients": snapshot["clients"],
                    "platform": snapshot["platform"],
                    "observability": snapshot["observability"],
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                    "context": _context_payload(client_context),
                },
            )

        if path == "/tools":
            return self._json(
                200,
                {
                    "ok": True,
                    "tools": get_tool_catalog(),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/planner":
            return self._json(
                200,
                {
                    "ok": True,
                    "planner": get_planner_snapshot(),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/proactive":
            return self._json(
                200,
                {
                    "ok": True,
                    "proactive": get_proactive_snapshot(),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/clients":
            limit = self._parse_int_param(query_params, "limit", 8, 1, 50)
            if limit is None:
                return self._json(400, {"ok": False, "error": "invalid_limit"})
            return self._json(
                200,
                {
                    "ok": True,
                    "clients": get_client_registry_snapshot(limit=limit),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/platform":
            event_limit = self._parse_int_param(query_params, "event_limit", 8, 1, 50)
            run_limit = self._parse_int_param(query_params, "run_limit", 6, 1, 50)
            if event_limit is None or run_limit is None:
                return self._json(400, {"ok": False, "error": "invalid_platform_limit"})
            return self._json(
                200,
                {
                    "ok": True,
                    "platform": get_platform_snapshot(event_limit=event_limit, run_limit=run_limit),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/platform/integrations":
            return self._json(
                200,
                {
                    "ok": True,
                    "integrations": get_integration_catalog(),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/platform/workflows":
            run_limit = self._parse_int_param(query_params, "run_limit", 6, 1, 50)
            if run_limit is None:
                return self._json(400, {"ok": False, "error": "invalid_run_limit"})
            return self._json(
                200,
                {
                    "ok": True,
                    "workflows": get_workflow_snapshot(limit_runs=run_limit),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/platform/events":
            limit = self._parse_int_param(query_params, "limit", 12, 1, 100)
            hours = self._parse_int_param(query_params, "hours", 24, 1, 168)
            if limit is None or hours is None:
                return self._json(400, {"ok": False, "error": "invalid_event_params"})
            return self._json(
                200,
                {
                    "ok": True,
                    "events": get_event_snapshot(limit=limit, window_hours=hours),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/observability/history":
            limit = self._parse_int_param(query_params, "limit", 12, 1, 100)
            if limit is None:
                return self._json(400, {"ok": False, "error": "invalid_limit"})
            return self._json(
                200,
                {
                    "ok": True,
                    "history": get_command_history(limit=limit),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        if path == "/observability/metrics":
            hours = self._parse_int_param(query_params, "hours", 24, 1, 168)
            if hours is None:
                return self._json(400, {"ok": False, "error": "invalid_hours"})
            return self._json(
                200,
                {
                    "ok": True,
                    "metrics": get_observability_metrics(window_hours=hours),
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                },
            )

        return self._json(404, {"ok": False, "error": "not_found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        task_cancel_match = re.fullmatch(r"/tasks/([^/]+)/(?:cancel|kill)", path)
        approval_match = re.fullmatch(r"/approvals/(\d+)/decision", path)
        session_resume_match = re.fullmatch(r"/sessions/([^/]+)/resume", path)
        scheduler_cancel_match = re.fullmatch(r"/scheduler/jobs/([^/]+)/cancel", path)
        mcp_auth_match = re.fullmatch(r"/mcp/servers/([^/]+)/auth", path)
        question_answer_match = re.fullmatch(r"/questions/([^/]+)/answer", path)
        if path not in (
            "/command",
            "/runtime/model",
            "/clients/register",
            "/clients/policy",
            "/platform/workflows/run",
            "/tasks",
            "/skills/invoke",
            "/scheduler/jobs",
            "/mcp/servers",
            "/mcp/resources/read",
        ) and not task_cancel_match and not approval_match and not session_resume_match and not scheduler_cancel_match and not mcp_auth_match and not question_answer_match:
            return self._json(404, {"ok": False, "error": "not_found"})

        if not self._authorize():
            return self._json(401, {"ok": False, "error": "unauthorized"})

        data, error = self._read_json()
        if error:
            return self._json(400, {"ok": False, "error": error})

        request_source = self._request_source()
        if path in {"/command", "/runtime/model", "/clients/register", "/platform/workflows/run", "/tasks", "/skills/invoke", "/scheduler/jobs", "/mcp/servers", "/mcp/resources/read"} and not self._require_named_companion(request_source):
            return

        client_context = self._client_context(auto_register=True)
        audit_context = {
            "client_id": self._client_id(),
            "client_host": self._client_host(),
        }

        if path == "/clients/register":
            try:
                profile = register_client(
                    client_id=str(data.get("client_id") or self._client_id() or "").strip(),
                    source=request_source,
                    client_host=self._client_host(),
                    label=str(data.get("label") or self._client_label() or "").strip() or None,
                    companion_type=str(data.get("companion_type") or self._client_type() or "").strip() or None,
                    platform=str(data.get("platform") or self._client_platform() or "").strip() or None,
                )
                return self._json(200, {"ok": True, "client": profile, "request_source": request_source})
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)})
            except Exception as e:
                logger.error(f"API client registration failed: {e}")
                return self._json(500, {"ok": False, "error": "client_registration_failed"})

        if path == "/clients/policy":
            if request_source != "api_local":
                return self._json(403, {"ok": False, "error": "local_admin_required"})
            target_client_id = str(data.get("client_id") or "").strip()
            if not target_client_id:
                return self._json(400, {"ok": False, "error": "missing_client_id"})
            try:
                profile = update_client_policy(
                    client_id=target_client_id,
                    allow_commands=data.get("allow_commands"),
                    allow_desktop=data.get("allow_desktop"),
                    allow_sensitive=data.get("allow_sensitive"),
                    allow_runtime_control=data.get("allow_runtime_control"),
                    blocked=data.get("blocked"),
                    label=data.get("label"),
                    companion_type=data.get("companion_type"),
                    platform=data.get("platform"),
                    notes=data.get("notes"),
                )
                return self._json(200, {"ok": True, "client": profile, "request_source": request_source})
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)})
            except Exception as e:
                logger.error(f"API client policy update failed: {e}")
                return self._json(500, {"ok": False, "error": "client_policy_update_failed"})

        if path == "/runtime/model":
            if not client_context.allow_runtime_control:
                return self._json(403, {"ok": False, "error": "runtime_control_denied", "client": client_context.as_dict()})
            model_name = str(data.get("model") or "").strip()
            try:
                runtime = set_runtime_ollama_model(model_name)
                return self._json(
                    200,
                    {
                        "ok": True,
                        "runtime": runtime,
                        "request_source": request_source,
                        "client": client_context.as_dict(),
                    },
                )
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)})
            except Exception as e:
                logger.error(f"API runtime model update failed: {e}")
                return self._json(500, {"ok": False, "error": "runtime_model_update_failed"})

        if path == "/platform/workflows/run":
            if not client_context.allow_commands:
                return self._json(403, {"ok": False, "error": "companion_command_denied", "client": client_context.as_dict()})
            workflow_name = str(data.get("workflow") or data.get("workflow_name") or "").strip()
            if not workflow_name:
                return self._json(400, {"ok": False, "error": "missing_workflow_name"})
            template = get_workflow_template(workflow_name)
            if template is None:
                return self._json(404, {"ok": False, "error": "unknown_workflow"})
            if template["risk_level"] in {"high", "critical"} and request_source != "api_local":
                return self._json(403, {"ok": False, "error": "workflow_risk_denied", "client": client_context.as_dict()})
            params = data.get("params") if isinstance(data.get("params"), dict) else {}
            dry_run = bool(data.get("dry_run", True))
            try:
                result = run_platform_workflow(workflow_name, params=params, source=request_source, dry_run=dry_run)
                return self._json(
                    200,
                    {
                        "ok": bool(result.get("ok")),
                        "workflow": result,
                        "request_source": request_source,
                        "client": client_context.as_dict(),
                    },
                )
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)})
            except Exception as e:
                logger.error(f"API workflow run failed: {e}")
                return self._json(500, {"ok": False, "error": "workflow_run_failed"})

        if path == "/tasks":
            if not client_context.allow_commands:
                return self._json(403, {"ok": False, "error": "companion_command_denied", "client": client_context.as_dict()})
            goal = str(data.get("goal") or data.get("text") or "").strip()
            if not goal:
                return self._json(400, {"ok": False, "error": "missing_goal"})
            payload = data.get("payload") if isinstance(data.get("payload"), dict) else {}
            if isinstance(data.get("tool_request"), dict):
                payload["tool_request"] = data["tool_request"]
            if data.get("specialist"):
                payload["specialist"] = data.get("specialist")
            if "dry_run" in data:
                payload["dry_run"] = bool(data.get("dry_run"))
            if isinstance(data.get("budget"), dict):
                payload["budget"] = data.get("budget")
            wait = bool(data.get("wait", False))
            task_type = str(data.get("task_type") or data.get("execution_mode") or "agent").strip().lower() or "agent"
            session_id = str(data.get("session_id") or payload.get("session_id") or "").strip() or None
            try:
                snapshot = create_task(
                    goal,
                    task_type=task_type,
                    source=request_source,
                    payload=payload,
                    session_id=session_id,
                    client_context=client_context,
                    client_id=audit_context["client_id"],
                    client_host=audit_context["client_host"],
                    wait=wait,
                )
                return self._json(
                    200,
                    {
                        "ok": True,
                        "task": snapshot,
                        "request_source": request_source,
                        "client": client_context.as_dict(),
                        "context": _context_payload(client_context, snapshot),
                    },
                )
            except TimeoutError:
                pending_snapshot = list_tasks(limit=1)
                return self._json(
                    202,
                    {
                        "ok": True,
                        "task": pending_snapshot,
                        "request_source": request_source,
                        "client": client_context.as_dict(),
                        "context": _context_payload(client_context),
                    },
                )
            except Exception as e:
                logger.error(f"API task submit failed: {e}")
                return self._json(500, {"ok": False, "error": "task_submit_failed"})

        if path == "/skills/invoke":
            if not client_context.allow_commands:
                return self._json(403, {"ok": False, "error": "companion_command_denied", "client": client_context.as_dict()})
            skill_name = str(data.get("skill_name") or data.get("name") or "").strip()
            if not skill_name:
                return self._json(400, {"ok": False, "error": "missing_skill_name"})
            result = invoke_skill(
                skill_name,
                args=str(data.get("args") or data.get("prompt") or "").strip(),
                session_id=str(data.get("session_id") or "").strip() or None,
                source=request_source,
                wait=bool(data.get("wait", False)),
            )
            status_code = 404 if isinstance(result, dict) and result.get("error", "").startswith("unknown_skill:") else 200
            return self._json(status_code, {"ok": status_code == 200, "task": result, "request_source": request_source, "client": client_context.as_dict(), "context": _context_payload(client_context, result if status_code == 200 else None)})

        if path == "/scheduler/jobs":
            if not client_context.allow_commands:
                return self._json(403, {"ok": False, "error": "companion_command_denied", "client": client_context.as_dict()})
            prompt = str(data.get("prompt") or data.get("goal") or "").strip()
            interval_seconds = data.get("interval_seconds")
            if not prompt or interval_seconds is None:
                return self._json(400, {"ok": False, "error": "missing_scheduler_params"})
            job = schedule_job(
                prompt,
                int(interval_seconds),
                recurring=bool(data.get("recurring", True)),
                session_id=str(data.get("session_id") or "").strip() or None,
                task_type=str(data.get("task_type") or "schedule").strip() or "schedule",
                skill_name=str(data.get("skill_name") or "").strip() or None,
                payload=data.get("payload") if isinstance(data.get("payload"), dict) else {},
            )
            return self._json(200, {"ok": True, "job": job, "request_source": request_source, "client": client_context.as_dict()})

        if path == "/mcp/servers":
            if not client_context.allow_commands:
                return self._json(403, {"ok": False, "error": "companion_command_denied", "client": client_context.as_dict()})
            name = str(data.get("name") or data.get("server_name") or "").strip()
            url = str(data.get("url") or "").strip()
            if not name or not url:
                return self._json(400, {"ok": False, "error": "missing_mcp_server_params"})
            server = mcp_runtime.register_server(name, url, resources=data.get("resources"))
            return self._json(200, {"ok": True, "server": server, "request_source": request_source, "client": client_context.as_dict()})

        if path == "/mcp/resources/read":
            if not client_context.allow_commands:
                return self._json(403, {"ok": False, "error": "companion_command_denied", "client": client_context.as_dict()})
            server_name = str(data.get("server_name") or "").strip()
            resource_name = str(data.get("resource_name") or "").strip()
            if not server_name or not resource_name:
                return self._json(400, {"ok": False, "error": "missing_mcp_resource_params"})
            resource = mcp_runtime.read_resource(server_name, resource_name)
            if resource is None:
                return self._json(404, {"ok": False, "error": "unknown_mcp_resource"})
            return self._json(200, {"ok": True, "resource": resource, "request_source": request_source, "client": client_context.as_dict()})

        if task_cancel_match:
            if not client_context.allow_commands:
                return self._json(403, {"ok": False, "error": "companion_command_denied", "client": client_context.as_dict()})
            snapshot = stop_task(task_cancel_match.group(1))
            if snapshot is None:
                return self._json(404, {"ok": False, "error": "unknown_task"})
            return self._json(200, {"ok": True, "task": snapshot, "request_source": request_source, "client": client_context.as_dict(), "context": _context_payload(client_context, snapshot)})

        if approval_match:
            if request_source != "api_local":
                return self._json(403, {"ok": False, "error": "local_admin_required"})
            decision = str(data.get("decision") or "").strip().lower()
            if decision not in {"approve", "approved", "reject", "rejected"}:
                return self._json(400, {"ok": False, "error": "invalid_decision"})
            normalized_decision = "approved" if decision.startswith("approve") else "rejected"
            try:
                snapshot = resolve_approval(
                    int(approval_match.group(1)),
                    decision=normalized_decision,
                    decided_by=self._client_id() or "api_local",
                    note=data.get("note"),
                )
                return self._json(200, {"ok": True, "task": snapshot, "request_source": request_source, "client": client_context.as_dict(), "context": _context_payload(client_context, snapshot)})
            except ValueError as e:
                return self._json(400, {"ok": False, "error": str(e)})
            except Exception as e:
                logger.error(f"API approval resolution failed: {e}")
                return self._json(500, {"ok": False, "error": "approval_resolution_failed"})

        if session_resume_match:
            session = resume_conversation_session(session_resume_match.group(1))
            if session is None:
                return self._json(404, {"ok": False, "error": "unknown_session"})
            return self._json(200, {"ok": True, "session": session, "request_source": request_source, "client": client_context.as_dict()})

        if scheduler_cancel_match:
            job = cancel_job(scheduler_cancel_match.group(1))
            if job is None:
                return self._json(404, {"ok": False, "error": "unknown_job"})
            return self._json(200, {"ok": True, "job": job, "request_source": request_source, "client": client_context.as_dict()})

        if mcp_auth_match:
            server = mcp_runtime.authenticate_server(mcp_auth_match.group(1), str(data.get("token") or "").strip())
            if server is None:
                return self._json(404, {"ok": False, "error": "unknown_mcp_server"})
            return self._json(200, {"ok": True, "server": server, "request_source": request_source, "client": client_context.as_dict()})

        if question_answer_match:
            answer = question_broker.answer(question_answer_match.group(1), str(data.get("response") or data.get("answer") or "").strip())
            if answer is None:
                return self._json(404, {"ok": False, "error": "unknown_question"})
            return self._json(200, {"ok": True, "question": answer, "request_source": request_source, "client": client_context.as_dict()})

        if not client_context.allow_commands:
            return self._json(403, {"ok": False, "error": "companion_command_denied", "client": client_context.as_dict()})

        text = str(data.get("text") or "").strip()
        if not text:
            return self._json(400, {"ok": False, "error": "missing_text"})

        try:
            task_snapshot = run_legacy_command_task(
                text,
                source=request_source,
                client_context=client_context,
                client_id=audit_context["client_id"],
                client_host=audit_context["client_host"],
                wait=bool(data.get("wait", True)),
            )
            legacy = ((task_snapshot or {}).get("task") or {}).get("result_payload", {}).get("legacy_result", {})
            return self._json(
                200,
                {
                    "ok": bool(legacy.get("success")),
                    "handled": bool(legacy.get("handled")),
                    "action": legacy.get("action"),
                    "query": text,
                    "source": request_source,
                    "error": legacy.get("error"),
                    "approval_required": bool(legacy.get("approval_required")),
                    "approval_status": legacy.get("approval_status") or "not_required",
                    "client_id": audit_context["client_id"],
                    "client_host": audit_context["client_host"],
                    "task": task_snapshot,
                    "request_source": request_source,
                    "client": client_context.as_dict(),
                    "context": _context_payload(client_context, task_snapshot),
                },
            )
        except Exception as e:
            logger.error(f"API command failed: {e}")
            return self._json(500, {"ok": False, "error": "command_failed"})

    def log_message(self, fmt, *args):
        logger.debug("LocalAPI: " + (fmt % args))


def start_local_api(host=LOCAL_API_HOST, port=LOCAL_API_PORT):
    config = validate_api_configuration(host=host, port=port)
    httpd = JarvisLocalAPIServer((config["host"], int(config["port"])), _Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True, name="JarvisLocalAPI")
    thread.start()
    logger.info(
        f"Local API listening on {config['base_url']} "
        f"(auth_required={config['auth_required']}, remote_clients={config['remote_clients_enabled']}, "
        f"trusted_networks={len(config['trusted_networks'])})"
    )
    return httpd



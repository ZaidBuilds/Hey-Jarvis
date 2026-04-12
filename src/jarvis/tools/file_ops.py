"""
Filesystem adapter for the operator runtime.
"""

from __future__ import annotations

from pathlib import Path


WRITE_ACTIONS = {"write_text", "append_text"}


def review_filesystem_action(action: str):
    clean_action = str(action or "").strip().lower()
    return {
        "action": clean_action,
        "requires_approval": clean_action in WRITE_ACTIONS,
        "risk_level": "medium" if clean_action in WRITE_ACTIONS else "low",
    }


def execute_filesystem_action(action: str, params: dict | None = None, approved=False, dry_run=False):
    params = dict(params or {})
    review = review_filesystem_action(action)
    if review["requires_approval"] and not approved and not dry_run:
        return {
            "ok": False,
            "approval_required": True,
            "message": f"Filesystem action '{review['action']}' requires approval.",
            "data": review,
        }

    path = Path(str(params.get("path") or ".")).expanduser()
    if review["action"] == "list_dir":
        if not path.exists():
            return {"ok": False, "message": f"Path not found: {path}", "data": {"path": str(path)}}
        items = sorted(entry.name for entry in path.iterdir())[: int(params.get("limit") or 50)]
        return {"ok": True, "message": f"Listed {len(items)} item(s) in {path}.", "data": {"path": str(path), "items": items}}

    if review["action"] == "read_text":
        if not path.exists() or not path.is_file():
            return {"ok": False, "message": f"File not found: {path}", "data": {"path": str(path)}}
        text = path.read_text(encoding="utf-8", errors="replace")
        max_chars = max(1, min(int(params.get("max_chars") or 4000), 20000))
        return {
            "ok": True,
            "message": f"Read {min(len(text), max_chars)} characters from {path.name}.",
            "data": {"path": str(path), "content": text[:max_chars]},
        }

    if review["action"] in WRITE_ACTIONS:
        content = str(params.get("content") or "")
        if dry_run:
            return {
                "ok": True,
                "message": f"Dry run: {review['action']} would write to {path}.",
                "data": {"path": str(path), "content_preview": content[:500]},
            }
        path.parent.mkdir(parents=True, exist_ok=True)
        if review["action"] == "write_text":
            path.write_text(content, encoding="utf-8")
        else:
            with path.open("a", encoding="utf-8") as handle:
                handle.write(content)
        return {"ok": True, "message": f"Wrote content to {path}.", "data": {"path": str(path), "bytes": len(content.encode('utf-8'))}}

    return {"ok": False, "message": f"Unsupported filesystem action: {action}", "data": {"action": action}}

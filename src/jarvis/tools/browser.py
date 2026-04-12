"""
Browser adapter for the operator runtime.
"""

from __future__ import annotations

from pathlib import Path

from jarvis.config import OPERATOR_BROWSER_HEADLESS, OPERATOR_BROWSER_PROFILE_DIR
from jarvis.brain.capabilities import get_operator_capabilities


READ_ONLY_ACTIONS = {"navigate", "snapshot", "inspect", "extract_text", "wait_for"}


def review_browser_action(action: str):
    clean = str(action or "").strip().lower()
    return {
        "action": clean,
        "requires_approval": clean not in READ_ONLY_ACTIONS,
        "risk_level": "medium" if clean in {"click", "type", "download"} else "low",
    }


def execute_browser_action(task_id: int, action: str, params: dict | None = None, approved=False, dry_run=False):
    params = dict(params or {})
    review = review_browser_action(action)
    if review["requires_approval"] and not approved and not dry_run:
        return {
            "ok": False,
            "approval_required": True,
            "message": f"Browser action '{review['action']}' requires approval.",
            "data": {**review, "params": params, "task_id": int(task_id)},
        }

    capabilities = get_operator_capabilities()["capabilities"]["browser"]
    if dry_run:
        return {
            "ok": True,
            "message": f"Dry run: browser action '{review['action']}' planned.",
            "data": {
                "action": review["action"],
                "params": params,
                "managed_profile_dir": capabilities["managed_profile_dir"],
                "headless": capabilities["headless"],
            },
        }

    if not capabilities["available"]:
        return {
            "ok": False,
            "message": "Browser automation is unavailable because Playwright is not installed.",
            "data": {"reason": capabilities["reason"], "action": review["action"], "params": params},
        }

    from playwright.sync_api import sync_playwright

    profile_dir = Path(OPERATOR_BROWSER_PROFILE_DIR)
    profile_dir.mkdir(parents=True, exist_ok=True)
    target_url = str(params.get("url") or "about:blank").strip() or "about:blank"
    selector = str(params.get("selector") or "").strip()
    text = str(params.get("text") or "")
    timeout_ms = max(1000, min(int(params.get("timeout_ms") or 10000), 120000))

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            str(profile_dir),
            headless=bool(OPERATOR_BROWSER_HEADLESS),
        )
        page = context.pages[0] if context.pages else context.new_page()
        if review["action"] == "navigate":
            page.goto(target_url, wait_until="domcontentloaded", timeout=timeout_ms)
            title = page.title()
            data = {"url": page.url, "title": title}
            message = f"Navigated to {page.url}."
        elif review["action"] == "snapshot":
            page.goto(target_url, wait_until="domcontentloaded", timeout=timeout_ms)
            data = {"url": page.url, "content": page.content()[:10000]}
            message = f"Captured page snapshot for {page.url}."
        elif review["action"] == "extract_text":
            page.goto(target_url, wait_until="domcontentloaded", timeout=timeout_ms)
            data = {"url": page.url, "text": page.locator("body").inner_text(timeout=timeout_ms)[:10000]}
            message = f"Extracted text from {page.url}."
        elif review["action"] == "inspect":
            page.goto(target_url, wait_until="domcontentloaded", timeout=timeout_ms)
            data = {"url": page.url, "links": page.locator("a").count(), "forms": page.locator("form").count()}
            message = f"Inspected page structure for {page.url}."
        elif review["action"] == "wait_for":
            if target_url != "about:blank":
                page.goto(target_url, wait_until="domcontentloaded", timeout=timeout_ms)
            page.wait_for_selector(selector, timeout=timeout_ms)
            data = {"url": page.url, "selector": selector}
            message = f"Selector became available: {selector}."
        elif review["action"] == "click":
            page.goto(target_url, wait_until="domcontentloaded", timeout=timeout_ms)
            page.locator(selector).click(timeout=timeout_ms)
            data = {"url": page.url, "selector": selector}
            message = f"Clicked {selector} on {page.url}."
        elif review["action"] == "type":
            page.goto(target_url, wait_until="domcontentloaded", timeout=timeout_ms)
            page.locator(selector).fill(text, timeout=timeout_ms)
            data = {"url": page.url, "selector": selector, "text_length": len(text)}
            message = f"Filled {selector} on {page.url}."
        else:
            context.close()
            return {"ok": False, "message": f"Unsupported browser action: {action}", "data": {"action": action}}
        context.close()
        return {"ok": True, "message": message, "data": data}

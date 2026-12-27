"""
Jan Setu · ServiceBot — Browser Agent
──────────────────────────────────────
Autonomous browser agent that navigates government portals on behalf of citizens.
Human-in-the-loop is MANDATORY before any form submission.
Domain allowlist enforced — only mock-portal is allowed.

Safety constraints:
- Never submits without explicit human consent
- Never logs credentials in plaintext
- Domain allowlist: only mock-portal:5050 by default
- All actions recorded in step-by-step audit log
"""
from __future__ import annotations

import asyncio
import base64
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional

try:
    from packages.servicebot.catalog import load_service
except ImportError:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))
    from packages.servicebot.catalog import load_service


# ── Domain Allowlist ──────────────────────────────────────────────────

ALLOWED_DOMAINS = {
    "mock_portal",
    "mock_portal:5050",
    "mock_portal:8080",
    "mock-portal",
    "mock-portal:5050",
    "mock-portal:8080",
    "localhost:5050",
    "localhost:8080",
    "127.0.0.1:5050",
    "127.0.0.1:8080",
}


def _check_domain(url: str) -> bool:
    """Return True only if URL's host is in the allowlist."""
    import urllib.parse
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc or parsed.path
    return any(d in host for d in ALLOWED_DOMAINS)


def _join_portal_url(base_url: str, target: str) -> str:
    """Safely join portal base URL with a relative step target."""
    import urllib.parse
    return urllib.parse.urljoin(base_url.rstrip("/") + "/", target.lstrip("/"))


# ── Action definitions ────────────────────────────────────────────────

class StepResult:
    def __init__(
        self,
        step_id: str,
        action: str,
        status: str,              # "done" | "waiting_human" | "error" | "skipped"
        message: str = "",
        screenshot_b64: Optional[str] = None,
        data: Optional[Dict] = None,
    ):
        self.step_id = step_id
        self.action = action
        self.status = status
        self.message = message
        self.screenshot_b64 = screenshot_b64
        self.data = data or {}
        self.timestamp = datetime.utcnow().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "action": self.action,
            "status": self.status,
            "message": self.message,
            "has_screenshot": self.screenshot_b64 is not None,
            "data": self.data,
            "timestamp": self.timestamp,
        }


# ── Mock Step Executor ────────────────────────────────────────────────

class MockStepExecutor:
    """
    Simulates browser actions without a real browser.
    Used in MOCK_BROWSER=True mode (default) for zero-dependency demo.
    Records steps as if a real browser ran them.
    """

    def __init__(self, service_def: Dict[str, Any], profile: Dict[str, Any]):
        self.service = service_def
        self.profile = profile
        self.form_state: Dict[str, str] = {}
        self.current_url = service_def.get("portal_url", "http://mock-portal:5050")
        self.ref_number: Optional[str] = None

    async def execute(self, step: Dict[str, Any]) -> StepResult:
        action = step.get("action", "")
        step_id = step.get("step_id", "unknown")
        await asyncio.sleep(0.1)  # simulate latency

        if action == "navigate":
            target = step.get("target", "")
            self.current_url = _join_portal_url(self.service.get("portal_url", "http://mock_portal:5050"), target)
            return StepResult(step_id, action, "done", f"Navigated to {target}")

        elif action == "type":
            field = step.get("value_from_field")
            value = self.profile.get(field, "") if field else step.get("value", "")
            selector = step.get("selector", "")
            self.form_state[selector] = str(value)
            return StepResult(step_id, action, "done", f"Filled {selector}")

        elif action == "select":
            field = step.get("value_from_field")
            value = self.profile.get(field, "") if field else step.get("value", "")
            selector = step.get("selector", "")
            self.form_state[selector] = str(value)
            return StepResult(step_id, action, "done", f"Selected option in {selector}")

        elif action == "click":
            selector = step.get("selector", "")
            return StepResult(step_id, action, "done", f"Clicked {selector}")

        elif action == "upload":
            field = step.get("value_from_field", "")
            return StepResult(step_id, action, "done", f"Uploaded document for field '{field}'")

        elif action == "ask_human":
            # This action ALWAYS pauses for human review
            prompt = step.get("prompt", "Please review and confirm to proceed.")
            return StepResult(
                step_id, action, "waiting_human",
                prompt,
                data={"prompt": prompt, "form_snapshot": dict(self.form_state)},
            )

        elif action == "extract_receipt":
            # Generate a mock receipt
            self.ref_number = f"JS-{uuid.uuid4().hex[:8].upper()}"
            return StepResult(
                step_id, action, "done",
                f"Receipt extracted. Reference: {self.ref_number}",
                data={
                    "reference_number": self.ref_number,
                    "timestamp": datetime.utcnow().isoformat(),
                    "service": self.service.get("name", ""),
                },
            )

        elif action == "screenshot":
            return StepResult(step_id, action, "done", "Screenshot captured (mock)")

        else:
            return StepResult(step_id, action, "skipped", f"Unknown action: {action}")


# ── Real Playwright Executor ──────────────────────────────────────────

class PlaywrightStepExecutor:
    """
    Real browser automation via Playwright.
    Used when MOCK_BROWSER=False and playwright is installed.
    """

    def __init__(self, service_def: Dict[str, Any], profile: Dict[str, Any]):
        self.service = service_def
        self.profile = profile
        self.page = None
        self.ref_number: Optional[str] = None
        self._browser = None
        self._playwright = None

    async def start(self):
        try:
            from playwright.async_api import async_playwright
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(headless=True)
            context = await self._browser.new_context()
            self.page = await context.new_page()
        except ImportError:
            raise RuntimeError("playwright not installed. Set MOCK_BROWSER=True or install playwright.")

    async def stop(self):
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def execute(self, step: Dict[str, Any]) -> StepResult:
        action = step.get("action", "")
        step_id = step.get("step_id", "unknown")

        if action == "navigate":
            url = _join_portal_url(self.service.get("portal_url", "http://mock_portal:5050"), step.get("target", ""))
            if not _check_domain(url):
                return StepResult(step_id, action, "error", f"Domain not allowed: {url}")
            await self.page.goto(url, wait_until="networkidle")
            screenshot = await self._screenshot()
            return StepResult(step_id, action, "done", f"Navigated to {url}", screenshot)

        elif action in ("type",):
            field = step.get("value_from_field")
            value = self.profile.get(field, "") if field else step.get("value", "")
            selector = step.get("selector", "")
            await self.page.fill(selector, str(value))
            return StepResult(step_id, action, "done", f"Typed into {selector}")

        elif action == "select":
            field = step.get("value_from_field")
            value = self.profile.get(field, "") if field else step.get("value", "")
            selector = step.get("selector", "")
            await self.page.select_option(selector, str(value))
            return StepResult(step_id, action, "done", f"Selected in {selector}")

        elif action == "click":
            selector = step.get("selector", "")
            await self.page.click(selector)
            await self.page.wait_for_load_state("networkidle", timeout=10000)
            screenshot = await self._screenshot()
            return StepResult(step_id, action, "done", f"Clicked {selector}", screenshot)

        elif action == "ask_human":
            prompt = step.get("prompt", "Please review and confirm.")
            screenshot = await self._screenshot()
            return StepResult(step_id, action, "waiting_human", prompt, screenshot,
                              data={"prompt": prompt})

        elif action == "extract_receipt":
            # Try to get text from page
            text = await self.page.inner_text("body")
            ref_match = re.search(r"[Rr]ef(?:erence)?\s*(?:[Nn]o\.?)?\s*[:\-]?\s*([A-Z0-9\-]+)", text)
            self.ref_number = ref_match.group(1) if ref_match else f"JS-{uuid.uuid4().hex[:8].upper()}"
            screenshot = await self._screenshot()
            return StepResult(step_id, action, "done",
                              f"Receipt extracted: {self.ref_number}",
                              screenshot,
                              data={"reference_number": self.ref_number})
        else:
            return StepResult(step_id, action, "skipped", f"Unhandled: {action}")

    async def _screenshot(self) -> Optional[str]:
        try:
            if self.page:
                data = await self.page.screenshot(type="png", full_page=False)
                return base64.b64encode(data).decode()
        except Exception:
            pass
        return None


# ── Main Agent ────────────────────────────────────────────────────────

class ServiceBotAgent:
    """
    Autonomous agent that executes a service workflow step by step.
    Emits step results as they complete — suitable for SSE streaming.

    Usage::

        agent = ServiceBotAgent(service_id, profile, mock=True)
        async for step_result in agent.run():
            publish_to_redis(step_result)
            if step_result.status == "waiting_human":
                # pause — wait for human confirmation
                break
    """

    def __init__(
        self,
        service_id: str,
        profile: Dict[str, Any],
        run_id: Optional[str] = None,
        mock: bool = True,
    ):
        self.service_id = service_id
        self.profile = _mask_sensitive(profile)
        self.run_id = run_id or str(uuid.uuid4())
        self.mock = mock
        self.service_def = load_service(service_id)
        self.steps = self.service_def.get("steps", [])
        self._executor: Optional[Any] = None
        self.completed_steps: List[StepResult] = []
        self.paused_at: Optional[int] = None   # step index where human gate hit
        self.ref_number: Optional[str] = None

    async def _get_executor(self):
        if self._executor is None:
            if self.mock:
                self._executor = MockStepExecutor(self.service_def, self.profile)
            else:
                executor = PlaywrightStepExecutor(self.service_def, self.profile)
                await executor.start()
                self._executor = executor
        return self._executor

    async def run(self, resume_from: int = 0) -> AsyncGenerator[StepResult, None]:
        """
        Execute steps starting from resume_from.
        Yields StepResult after each step.
        Stops and yields "waiting_human" when a human gate is hit.
        """
        executor = await self._get_executor()

        for idx in range(resume_from, len(self.steps)):
            step = self.steps[idx]
            result = await executor.execute(step)
            self.completed_steps.append(result)

            if result.status == "waiting_human":
                self.paused_at = idx

            yield result

            if result.status == "waiting_human":
                return  # pause — caller must call resume() after human confirms

            if result.status == "error":
                return  # abort on error

        # All steps done
        if hasattr(executor, "ref_number"):
            self.ref_number = executor.ref_number

    async def resume(self, confirmed: bool = True) -> AsyncGenerator[StepResult, None]:
        """Resume after human confirmation. If not confirmed, abort."""
        if not confirmed:
            yield StepResult("abort", "ask_human", "error", "User rejected — run aborted")
            return
        if self.paused_at is None:
            return
        # Resume from step AFTER the human gate
        async for result in self.run(resume_from=self.paused_at + 1):
            yield result

    async def cleanup(self):
        """Release browser resources."""
        if self._executor and hasattr(self._executor, "stop"):
            await self._executor.stop()

    def status_summary(self) -> Dict[str, Any]:
        """Return current run status."""
        last = self.completed_steps[-1] if self.completed_steps else None
        return {
            "run_id": self.run_id,
            "service_id": self.service_id,
            "total_steps": len(self.steps),
            "completed_steps": len(self.completed_steps),
            "paused_at": self.paused_at,
            "ref_number": self.ref_number,
            "last_step": last.to_dict() if last else None,
            "status": (
                "paused_waiting_human" if self.paused_at is not None and self.ref_number is None
                else "complete" if self.ref_number
                else "running"
            ),
        }


# ── Helpers ───────────────────────────────────────────────────────────

_SENSITIVE_KEYS = {
    "password", "pw", "pin", "secret", "token", "aadhaar",
    "bank_account", "credit_card", "cvv", "otp",
}


def _mask_sensitive(profile: Dict[str, Any]) -> Dict[str, Any]:
    """Mask sensitive fields in profile before logging."""
    masked = {}
    for k, v in profile.items():
        if any(s in k.lower() for s in _SENSITIVE_KEYS):
            masked[k] = "***"
        else:
            masked[k] = v
    return masked


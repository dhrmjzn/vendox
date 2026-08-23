"""Browser-test fixtures: a real server, a real browser, artefacts only on failure.

Everything the backend suite already covers is deliberately not repeated here.
These tests exist for the one layer a TestClient cannot reach: whether the
modules load, the router resolves, and the rendered page actually says what the
API returned.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]
ARTIFACTS = BACKEND / "tests" / "e2e" / "artifacts"

pytest.importorskip(
    "playwright.sync_api",
    reason="pip install playwright && python -m playwright install chromium",
)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def base_url() -> str:
    """The application under test.

    Starts a server on a free port so the suite never collides with a running
    dev server, and never quietly tests one either. Point SAMVADZONE_BASE_URL at
    an existing instance to override.
    """
    external = os.environ.get("SAMVADZONE_BASE_URL")
    if external:
        yield external.rstrip("/")
        return

    import urllib.error
    import urllib.request

    port = _free_port()
    url = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app",
         "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
        cwd=BACKEND,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    deadline = time.time() + 45
    while time.time() < deadline:
        if proc.poll() is not None:
            output = (proc.stdout.read() or b"").decode(errors="replace")
            raise RuntimeError(f"server exited before becoming ready:\n{output}")
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=1) as resp:
                if resp.status == 200:
                    break
        except (urllib.error.URLError, ConnectionError, socket.timeout):
            time.sleep(0.25)
    else:
        proc.terminate()
        raise RuntimeError(f"server at {url} did not become ready within 45s")

    try:
        yield url
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.fixture(scope="session")
def browser():
    """Chromium, from wherever this machine actually has one.

    Playwright's bundled build is preferred because it pins a known version, but
    it is a ~150 MB download that a restricted network can refuse. Rather than
    let that turn the browser suite into something nobody can run, fall back to
    an installed Chrome or Edge - both are Chromium, and this suite asserts on
    rendered content, not on engine minutiae. Set SAMVADZONE_BROWSER_CHANNEL to
    force a particular one.
    """
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright

    forced = os.environ.get("SAMVADZONE_BROWSER_CHANNEL")
    channels = [forced] if forced else [None, "chrome", "msedge"]

    with sync_playwright() as pw:
        instance = None
        failures = []
        for channel in channels:
            try:
                instance = pw.chromium.launch(channel=channel)
                break
            except PlaywrightError as exc:
                failures.append(f"{channel or 'bundled chromium'}: {str(exc).splitlines()[0]}")
        if instance is None:
            pytest.skip(
                "no Chromium available. Run `python -m playwright install chromium`, "
                "or install Chrome/Edge. Tried - " + "; ".join(failures)
            )
        try:
            yield instance
        finally:
            instance.close()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    setattr(item, f"rep_{call.when}", outcome.get_result())


@pytest.fixture
def page(browser, base_url, request):
    """A fresh page per test, with a screenshot kept only when something breaks.

    Passing runs leave nothing behind: a directory of near-identical screenshots
    from green runs is noise that makes the one useful artefact harder to find.
    """
    context = browser.new_context(
        base_url=base_url,
        viewport={"width": 1280, "height": 900},
    )
    page = context.new_page()
    console: list[str] = []
    page.on("console", lambda m: console.append(f"{m.type}: {m.text}"))
    page.on("pageerror", lambda e: console.append(f"pageerror: {e}"))

    yield page

    failed = getattr(request.node, "rep_call", None)
    if failed is not None and failed.failed:
        ARTIFACTS.mkdir(parents=True, exist_ok=True)
        stem = request.node.name.replace("/", "_")[:80]
        shot = ARTIFACTS / f"{stem}.png"
        try:
            page.screenshot(path=str(shot), full_page=True)
            print(f"\nscreenshot: {shot}")
        except Exception as exc:  # a broken page can still refuse to render
            print(f"\nscreenshot failed: {exc}")
        errors = [line for line in console if not line.startswith("log:")]
        if errors:
            print("browser console:\n  " + "\n  ".join(errors[-15:]))

    context.close()


@pytest.fixture
def committee_page(page):
    """Signed in as the committee, on the dashboard."""
    _sign_in(page, "committee")
    return page


def _sign_in(page, username: str, password: str = "demo1234"):
    page.goto("/")
    # Always start from signed-out. A test may switch roles on the same page,
    # and silently reusing the previous session would let it pass while
    # asserting nothing about the account it named.
    page.evaluate("() => { try { sessionStorage.clear(); } catch {} }")
    page.goto("/#/")
    page.reload()
    page.wait_for_selector("#login-form", timeout=15000)
    page.fill("#username", username)
    page.fill("#password", password)
    page.click("#login-submit")
    page.wait_for_selector(".app-shell", timeout=15000)


sign_in = _sign_in


@pytest.fixture(scope="session")
def with_published_plan(base_url):
    """Guarantee a vendor has an allocation to look at.

    Driven through the API rather than the UI because these are layout tests,
    not workflow tests - and because a test that only exercises the interesting
    state when some other file happened to run first is not a test. The two
    genuinely small tap targets on the portal only appeared once there was a map
    and a proposed pitch on screen.
    """
    import json
    import urllib.request

    def call(method, path, token=None, body=None):
        req = urllib.request.Request(
            f"{base_url}{path}", method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={
                "Content-Type": "application/json",
                **({"Authorization": f"Bearer {token}"} if token else {}),
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read() or b"null")

    token = call("POST", "/api/auth/login",
                 body={"username": "committee", "password": "demo1234"})["access_token"]

    scenario = "scn-commercial-road-closure"
    plans = [p for p in call("GET", f"/api/plans?scenario_id={scenario}", token)
             if p["is_feasible"]]
    if not plans:
        plans = [p for p in call("POST", f"/api/scenarios/{scenario}/run-optimization", token)
                 if p["is_feasible"]]

    if not any(p["status"] in ("proposed", "approved") for p in plans):
        call("POST", f"/api/plans/{plans[0]['id']}/publish", token)
    return True

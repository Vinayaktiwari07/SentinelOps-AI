"""Optional live browser smoke test with an isolated database."""

from playwright.sync_api import sync_playwright
import os, sys, subprocess, tempfile, secrets, time, shutil

with tempfile.TemporaryDirectory() as d, sync_playwright() as p:
    pw = secrets.token_urlsafe()
    proc = subprocess.Popen(
        [sys.executable, "app.py"],
        env={
            **os.environ,
            "ADMIN_PASSWORD": pw,
            "DATA": d,
            "PORT": "18222",
            "SHOP_PORT": "19140",
            "INTERVAL": ".4",
        },
    )
    try:
        b = p.chromium.launch(
            executable_path=os.getenv("CHROME") or shutil.which("chromium")
        )
        page = b.new_page(viewport={"width": 1440, "height": 960})
        page.on("pageerror", lambda e: print("UI error", e))
        for i in range(60):
            try:
                page.goto("http://127.0.0.1:18222")
                break
            except Exception:
                time.sleep(0.5)
        page.fill("input", pw)
        click = lambda x: page.get_by_role("button", name=x, exact=True).click()
        click("Sign in")
        page.get_by_text("5 / 5").wait_for()
        time.sleep(8)
        click("Run simulation")
        click("Return 503")
        click("Approve reset")
        page.get_by_text("Resolved", exact=True).first.wait_for()
        page.screenshot(path="docs/incident.png", full_page=True)
        click("Overview")
        time.sleep(2)
        page.screenshot(path="docs/dashboard.png")
        print("UI passed")
    finally:
        proc.terminate()
        proc.wait()

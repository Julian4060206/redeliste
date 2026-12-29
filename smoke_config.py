"""Prüft Startwerte und Anmeldung mit einer isolierten Kopie und synthetischen Daten."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import build_opener, ProxyHandler

from playwright.sync_api import sync_playwright


def check(browser, app, config, previous):
    """Startet einen echten Uvicorn-Prozess und prüft alle drei Ansichten."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    env = {**os.environ, "REDELISTE_CONFIG": str(app / "config.json")}
    python = os.environ.get("APP_PYTHON", sys.executable)
    proc = subprocess.Popen([
        python, "-m", "uvicorn", "main:app", "--app-dir", str(app), "--port", str(port),
        "--no-access-log", "--log-level", "warning",
    ], cwd=app.parent, env=env)
    context = browser.new_context()
    try:
        opener = build_opener(ProxyHandler({}))
        for _ in range(100):
            assert proc.poll() is None
            try:
                with opener.open(origin, timeout=1):
                    break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError("Testinstanz nicht erreichbar")
        for role, path in (("user","/"), ("admin","/admin"), (None,"/beamer")):
            page = context.new_page()
            page.set_default_timeout(5000)
            page.goto(origin+path)
            assert config["title"] in page.title()
            if role:
                key = role+"_password"
                page.fill("#pwInput", previous.get(key,role))
                page.click("button[onclick='login()']")
                page.get_by_text("Falsches Passwort!",exact=True).wait_for()
                page.fill("#pwInput",config[key])
                page.click("button[onclick='login()']")
            page.get_by_text("● Live").wait_for()
            assert config["title"] in page.locator("h1").inner_text()
            if role:
                page.reload()
                page.get_by_text("● Live").wait_for()
                assert not page.evaluate("secret => JSON.stringify(sessionStorage).includes(secret)", config[key])
            if role == "admin":
                admin = page
                page.click("#openSettings")
                assert page.input_value('[name=title]') == config["title"]
                assert int(page.input_value('[name=speech_seconds]')) == config.get("speech_seconds",180)
                page.click("#cancelSettings")
        # Den laufenden Titel ändern, ohne die nächste Startkonfiguration zu beeinflussen.
        admin.click("#openSettings")
        admin.fill("[name=title]", "Nur im Arbeitsspeicher")
        admin.click("#applySettings")
        page.locator("h1",has_text="Nur im Arbeitsspeicher").wait_for()
    finally:
        context.close()
        proc.terminate()
        proc.wait(10)


def run():
    root = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        app = Path(folder) / "app"
        app.mkdir()
        for name in ("main.py", "live.py", "settings.py", "sessions.py", "runtime.py"):
            shutil.copyfile(root/name, app/name)
        for name in ("static","templates"):
            shutil.copytree(root/name, app/name)
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        previous = {}
        for i in range(2):
            config = dict(title=f"Prüfung {i} – Öffentliche Sitzung",user_password=f"  Test ü & {i}  ",
                          admin_password=f"Test 🗳 漢 + #{i}",flame_cooldown_seconds=3)
            if i:
                config.update(speech_seconds=92,agenda_enabled=True)
            path = app / "config.json"
            original = json.dumps(config,ensure_ascii=False).encode("utf-8-sig" if i else "utf-8")
            path.write_bytes(original)
            check(browser,app,config,previous)
            assert path.read_bytes() == original
            previous = config
        browser.close()
        print("Beide Starts, Titel, Rollen, F5 und Dateiinhalte geprüft.")


if __name__ == "__main__":
    run()

"""Prüft alle drei Ansichten in Chromium auf einer leeren lokalen Testinstanz."""
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=__import__("os").getenv("CHROMIUM"))
    errors = []
    context = browser.new_context()
    # Zum Testen der Neuverbindung nur die WebSocket-Verbindung schließen.
    context.add_init_script("""
        window.WebSocket = class extends WebSocket {
            constructor(...args) {
                super(...args);
                window.testSocket = this;
            }
        };
    """)
    user, admin, screen = [context.new_page() for _ in range(3)]
    for page, path, password in [(user,"/","user"),(admin,"/admin","admin"),(screen,"/beamer",None)]:
        page.set_default_timeout(4000)
        page.on("pageerror", lambda error: (errors.append(error),print(error)))
        page.goto("http://127.0.0.1:5005"+path)
        if password:
            page.fill("#pwInput",password)
            page.click("button[onclick='login()']")
        page.get_by_text("● Live").wait_for()
    # Ein unabhängig geöffneter Tab im selben Browser benötigt eine eigene Anmeldung.
    other = user.context.new_page()
    other.set_default_timeout(4000)
    other.goto(user.url)
    other.locator("#pwInput").wait_for()
    other.close()
    # --- Teilnahme auf einem schmalen Bildschirm ---
    user.set_viewport_size({"width":390, "height":844})
    user.fill("#nameInput","Test <A>")
    user.click("#btnNormal")
    screen.get_by_text("Test <A>").wait_for()
    user.click("#btnGO")
    user.locator("#leaveGoBtn").wait_for()
    # Nach F5 müssen beide Rollen ihre Sitzung und die Teilnahme beide Meldungen behalten.
    for page, role in [(user, "user"), (admin, "admin")]:
        assert page.locator("#logout, button:has-text('Abmelden')").count() == 0
        assert page.evaluate("localStorage.length === 0 && sessionStorage.length === 1")
        assert page.evaluate("role => sessionStorage.getItem('redeliste.session').startsWith(role + ':')", role)
        page.reload()
        page.get_by_text("● Live").wait_for()
        assert page.locator("#logout, button:has-text('Abmelden')").count() == 0
    user.locator("#leaveNormalBtn").wait_for()
    user.locator("#leaveGoBtn").wait_for()
    assert admin.locator("#adminList li").count() == 2
    user.locator("button[onclick^='toggleMyTopic']").first.click()
    screen.get_by_text("Zum Thema").first.wait_for()
    user.click("#leaveGoBtn")
    user.locator("#btnGO").wait_for()
    admin.get_by_text("Nächste Meldung").click()
    admin.get_by_text("Start",exact=True).click()
    screen.get_by_text("Redezeit",exact=False).wait_for()
    user.click("#flameBtn")
    screen.locator("#beamerFlameCount",has_text="1").wait_for()
    # --- Einstellungen auf einem schmalen Bildschirm und in allen Ansichten ---
    admin.set_viewport_size({"width":390, "height":700})
    button = admin.get_by_role("button", name="Einstellungen", exact=True)
    dialog = admin.get_by_role("dialog", name="Einstellungen")
    initial = user.locator("h1").inner_text()
    button.click()
    dialog.wait_for()
    assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth")
    assert dialog.locator("input[name=title]").evaluate("el => el === document.activeElement")
    dialog.locator("input[name=title]").fill("Abbruch")
    admin.click("#cancelSettings")
    assert user.locator("h1").inner_text() == initial
    button.click()
    assert dialog.locator("input[name=title]").input_value() == initial
    admin.keyboard.press("Escape")
    dialog.wait_for(state="hidden")
    button.click()
    dialog.locator("input[name=participant_url]").fill("https://test.invalid/?x=1")
    admin.click("#applySettings")
    admin.locator("#settingsError",has_text="HTTP").wait_for()
    for field,value in dict(title="Testversammlung",speech_seconds=201,go_seconds=42,
                            warning_seconds=20,flame_cooldown_seconds=3,
                            participant_url="https://test.invalid/").items():
        dialog.locator(f"input[name={field}]").fill(str(value))
    for field in ("timer_enabled","flames_enabled","agenda_enabled"):
        dialog.locator(f"input[name={field}]").click()
    admin.click("#applySettings")
    admin.locator("#settingsResult",has_text="übernommen").wait_for()
    for page in (admin,user,screen):
        page.locator("h1",has_text="Testversammlung").wait_for()
        assert not page.locator("#clock").inner_text()
        assert page.evaluate("liveSettings.go_seconds === 42 && liveSettings.speech_seconds === 201")
        assert page.evaluate("liveSettings.warning_seconds === 20 && liveSettings.flame_cooldown_seconds === 3")
    assert user.locator("#flameBtn").is_hidden()
    screen.wait_for_function("document.getElementById('participantQr').naturalWidth > 0")
    admin.locator("#agendaButton").wait_for()
    screen.evaluate("window.beforeReconnect = window.testSocket; window.testSocket.close()")
    screen.wait_for_function("window.testSocket !== window.beforeReconnect && online")
    assert screen.locator("h1").inner_text() == "Testversammlung"
    user.reload()
    user.get_by_text("● Live").wait_for()
    user.locator("#leaveNormalBtn").wait_for()
    assert user.locator("#flameBtn").is_hidden()
    assert user.locator("h1").inner_text() == "Testversammlung"
    button.click()
    admin.once("dialog",lambda prompt: prompt.accept())
    admin.click("#resetSettings")
    admin.locator("#settingsResult",has_text="wiederhergestellt").wait_for()
    user.locator("#flameBtn").wait_for()
    assert admin.locator("#agendaButton").is_hidden()
    for page in (admin,user,screen):
        page.locator("h1",has_text=initial).wait_for()
        page.locator("#clock",has_text="Pause").wait_for()
    assert screen.locator("#participantQr").is_hidden()
    user.click("#leaveNormalBtn")
    screen.get_by_text("Aktuell keine Wortmeldungen").wait_for()
    # --- Rollenwechsel und ungültiger Sitzungstoken ---
    admin.goto("http://127.0.0.1:5005/")
    admin.locator("#pwInput").wait_for()
    assert admin.evaluate("sessionStorage.length === 0")
    admin.goto("http://127.0.0.1:5005/admin")
    admin.locator("#pwInput").wait_for()
    admin.evaluate("sessionStorage.setItem('redeliste.session','admin:' + 'x'.repeat(43))")
    admin.reload()
    admin.get_by_text("Sitzung beendet.",exact=False).wait_for()
    assert admin.evaluate("sessionStorage.length === 0")
    assert not errors
    browser.close()
    print("Chromium OK")

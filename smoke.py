"""Prüft alle drei Ansichten in Chromium auf einer leeren lokalen Testinstanz."""
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=__import__("os").getenv("CHROMIUM"))
    errors = []
    context = browser.new_context()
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

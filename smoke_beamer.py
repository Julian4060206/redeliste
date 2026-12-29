"""Prüft das native Beamerfenster in Chromium auf einer frischen lokalen Testinstanz."""
import os
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5005"
ADMIN = {"X-Admin-Token": "admin"}
USER = {"X-User-Token": "user"}


def open_overlay(page):
    """Ein echter Klick erteilt dem Browser die erforderliche Nutzeraktivierung."""
    page.click("#beamerOverlay")
    page.wait_for_function("documentPictureInPicture.window && !documentPictureInPicture.window.closed")
    page.evaluate("""() => {
        window.overlay = documentPictureInPicture.window;
        window.projection = () => overlay.document.querySelector('iframe')?.contentDocument;
    }""")
    page.wait_for_function("projection()?.getElementById('live')?.textContent === '● Live'")
    assert page.evaluate("""() => {
        const doc = projection();
        return doc.getElementById('beamerControls').hidden &&
            doc.defaultView.getComputedStyle(doc.body).display === 'flex';
    }""")


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"),
                                     headless=os.getenv("HEADED") != "1")
        context = browser.new_context(no_viewport=True)
        context.set_default_timeout(6000)
        errors = []
        chair = context.new_page()
        chair.goto(BASE + "/admin")
        assert chair.evaluate("typeof window.documentPictureInPicture?.requestWindow === 'function'"), (
            "Für diesen Test ist ein Browser mit Document Picture-in-Picture erforderlich.")
        chair.fill("#pwInput","admin")
        chair.click("button[onclick='login()']")
        chair.get_by_text("● Live").wait_for()
        context.on("page", lambda page: page.on("pageerror", lambda exc: errors.append(str(exc))))
        with context.expect_page() as opened:
            open_overlay(chair)
        pip = opened.value

        # Anderen Tab aktivieren, während das Beamerfenster weiter Daten empfängt.
        other = context.new_page()
        other.goto(BASE + "/")
        other.bring_to_front()
        # Headless Chromium behandelt beide Tabs als sichtbar. Für diesen Fall
        # zusätzlich die Ausführung im öffnenden Tab über das Testprotokoll anhalten.
        lifecycle = None
        if not chair.evaluate("document.hidden"):
            lifecycle = context.new_cdp_session(chair)
            lifecycle.send("Page.setWebLifecycleState", {"state":"frozen"})
        assert not pip.is_closed()
        pip.evaluate("window.projection = () => document.querySelector('iframe').contentDocument")
        api = context.request
        assert api.patch(BASE+"/api/admin/settings",headers=ADMIN,data={
            "agenda_enabled":True, "title":"Projektion 1", "participant_url":BASE+"/"
        }).ok
        assert api.post(BASE+"/api/admin/action?action=agenda",headers=ADMIN,data={"name":"Testpunkt"}).ok
        assert api.post(BASE+"/api/join",headers=USER,data={"name":"Testbeitrag"}).ok
        for action in ("next","start"):
            assert api.post(BASE+"/api/admin/action?action="+action,headers=ADMIN).ok
        assert api.post(BASE+"/api/reaction/flame",headers=USER).ok
        pip.wait_for_function("""() => {
            const doc = projection();
            return document.title === 'Projektion 1' &&
                doc.querySelector('h1').textContent === 'Projektion 1' &&
                doc.querySelector('#agenda').textContent === 'Testpunkt' &&
                doc.querySelector('#participantQr').naturalWidth > 0 &&
                doc.querySelector('#beamerList').innerText.includes('Testbeitrag') &&
                doc.querySelector('#beamerFlameCount').textContent === '1' &&
                doc.querySelector('#clock').textContent.startsWith('Redezeit');
        }""")
        clock = pip.evaluate("projection().getElementById('clock').textContent")
        pip.wait_for_function("t => projection().getElementById('clock').textContent !== t",arg=clock)
        if lifecycle:
            lifecycle.send("Page.setWebLifecycleState", {"state":"active"})
        chair.bring_to_front()
        chair.evaluate("overlay.resizeTo(440,380)")
        chair.wait_for_function("""() => overlay.innerHeight < 500 &&
            projection().defaultView.innerWidth === overlay.innerWidth &&
            projection().defaultView.innerHeight === overlay.innerHeight &&
            projection().getElementById('beamerList').clientHeight > 0""")
        chair.evaluate("overlay.close()")
        chair.wait_for_function("document.getElementById('beamerOverlay').ariaPressed === 'false'")

        # Auch die Teilnahme und der direkt aufgerufene Beamer können ein Overlay öffnen.
        other.fill("#pwInput","user")
        other.click("button[onclick='login()']")
        other.get_by_text("● Live").wait_for()
        open_overlay(other)
        other.click("#beamerOverlay")
        other.wait_for_function("overlay.closed")
        with context.expect_page() as popup:
            other.click("#beamerNormal")
        normal = popup.value
        normal.wait_for_url(BASE+"/beamer")
        normal.get_by_text("● Live").wait_for()
        open_overlay(normal)
        normal.click("#beamerOverlay")
        normal.wait_for_function("overlay.closed")
        normal.get_by_text("Testbeitrag",exact=True).wait_for()
        assert normal.url == BASE+"/beamer"

        # Ohne API wird kein normales Fenster als Vordergrundfenster ausgegeben.
        fallback = context.new_page()
        fallback.add_init_script("Object.defineProperty(window,'documentPictureInPicture',{value:undefined})")
        fallback.goto(BASE+"/beamer")
        assert fallback.locator("#beamerOverlay").is_disabled()
        assert "unterstützt" in fallback.locator("#beamerNotice").inner_text()
        assert not errors, errors
        print("Chromium", browser.version, "– Bild-in-Bild, Tabwechsel, Live-Daten und Rückkehr geprüft.")
        browser.close()


if __name__ == "__main__":
    run()

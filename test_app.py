import importlib
import pytest
from fastapi.testclient import TestClient
import main

# --- Testzugänge und Hilfsfunktionen ---
U = {"X-User-Token": "user"}
A = {"X-Admin-Token": "admin"}


@pytest.fixture
def client(monkeypatch):
    """Verwendet Testpasswörter und trennt den Zustand aufeinanderfolgender Tests."""
    monkeypatch.setattr(main, "config", {"title":"Test","user_password":"user","admin_password":"admin"})
    with TestClient(main.app) as c:
        yield c
    importlib.reload(main)


def admin(c, action, **params):
    return c.post("/api/admin/action", params=dict(action=action, **params), headers=A)


def join(c, go=False):
    return c.post("/api/join", json=dict(name="Test", is_go=go), headers=U)


def snapshot(c):
    """Liest den ersten Listenstand über eine neue WebSocket-Verbindung."""
    with c.websocket_connect("/ws") as ws:
        return ws.receive_json()


# --- Redeliste und Reaktionen ---
def test_queue(client):
    """Prüft Reihenfolge, GO-Vorrang, Sperre und Berechtigung zum Themenwechsel."""
    c = client
    assert not snapshot(c)["list"]
    assert c.post("/api/admin/action?action=clear").status_code == 401
    first = join(c).json()
    join(c)
    admin(c,"activate",target_id=1)
    admin(c,"toggle_freeze")
    assert join(c).status_code == 403
    join(c,True)
    join(c,True)
    rows = snapshot(c)["list"]
    assert [r["id"] for r in rows] == [1,3,4,2]
    assert rows[0]["active"] and "owner_token" not in rows[0]
    assert c.post("/api/toggle_topic",json={"id":1},headers=U).status_code == 403
    assert c.post("/api/toggle_topic",json={"id":1},headers={**U,"X-Owner-Token":first["owner_token"]}).json()["on_topic"]
    admin(c,"clear")
    assert not snapshot(c)["list"]


def test_reaction(client, monkeypatch):
    """Prüft die Live-Reaktion und die Sperre für eine unmittelbar folgende Flamme."""
    monkeypatch.setattr(main,"FLAME_COOLDOWN_SECONDS",5)
    with client.websocket_connect("/ws") as ws:
        assert ws.receive_json()["flames_60s"] == 0
        assert client.post("/api/reaction/flame",headers=U).is_success
        assert ws.receive_json()["flame_pulse"]
        assert client.post("/api/reaction/flame",headers=U).status_code == 429


def test_restart(client):
    """Prüft, ob ein neu geladenes Modul mit leerer Liste beginnt."""
    join(client)
    importlib.reload(main)
    assert not main.public_list_state()


def test_long_cooldown(client, monkeypatch):
    """Prüft die Sperrfrist nach Ablauf des 60-Sekunden-Anzeigefensters."""
    from types import SimpleNamespace
    now = 0
    monkeypatch.setattr(main,"time",SimpleNamespace(monotonic=lambda: now))
    monkeypatch.setattr(main,"FLAME_COOLDOWN_SECONDS",90)
    def react():
        return client.post("/api/reaction/flame",headers=U).status_code
    assert react() == 200
    # Die Anzeige ist bereits leer, die Sperre von 90 Sekunden läuft noch.
    now = 61
    assert snapshot(client)["flames_60s"] == 0 and react() == 429
    now = 90
    assert react() == 200


# --- Moderation und optionale Funktionen ---
def test_moderation(client):
    """Prüft Aufrufen, Zurückstellen, Umbenennen und den Wechsel zum nächsten Beitrag."""
    join(client)
    join(client)
    admin(client,"next")
    admin(client,"skip")
    admin(client,"rename",target_id=2,new_name="Test2")
    first = snapshot(client)["list"][0]
    assert first["active"] and first["name"] == "Test2"
    admin(client,"next")
    assert snapshot(client)["list"][0]["id"] == 1


def test_timer():
    """Prüft GO-Zeit, Überziehung, Pause, Verlängerung und Zurücksetzen ohne Wartezeit."""
    from runtime import Timer
    timer = Timer()
    queue = [dict(id=1, active=True, is_go=True)]
    def at(t, cmd=None):
        return timer.sync(queue, {}, t, cmd)["seconds"]
    assert at(0,"start") == 60
    assert at(61,"pause") == -1
    assert at(100,"extend") == 29
    assert at(101,"reset") == 60


def test_options(client):
    """Prüft die optionalen Funktionen mit unterschiedlichen Einstellungen."""
    assert client.get("/participant.svg").status_code == 404
    main.config.update(participant_url="https://example.invalid/",agenda_enabled=True,
                       timer_enabled=False, flames_enabled=False)
    assert b"<svg" in client.get("/participant.svg").content
    assert client.post("/api/reaction/flame",headers=U).status_code == 403
    client.post("/api/admin/action?action=agenda",headers=A,json={"name":"Testpunkt"})
    assert snapshot(client)["agenda"] == "Testpunkt"
    join(client)
    admin(client,"next")
    assert snapshot(client)["timer"] is None
    admin(client,"clear")
    assert not snapshot(client)["agenda"]


# --- Neustart und Sitzungen ---
def test_process_restart(tmp_path):
    """Startet zwei getrennte Prozesse im selben Ordner und prüft den leeren Anfangszustand."""
    import subprocess
    import sys
    import os
    from pathlib import Path
    script = """
import main
from fastapi.testclient import TestClient
with TestClient(main.app) as c:
    with c.websocket_connect('/ws?compact=1') as ws:
        state = ws.receive_json()
        assert state['list'] == [] and state['flames_60s'] == 0
        assert not state['is_frozen'] and not state['agenda'] and not state['timer']
        headers = {'X-User-Token':'user'}
        assert c.post('/api/join',json={'name':'Test'},headers=headers).is_success
        assert ws.receive_json()['list']
        assert c.post('/api/reaction/flame',headers=headers).is_success
        assert 'list' not in ws.receive_json()
        assert c.post('/api/admin/action?action=toggle_freeze',headers={'X-Admin-Token':'admin'}).is_success
"""
    root = Path(__file__).resolve().parent
    (tmp_path/"static").symlink_to(root/"static", target_is_directory=True)
    path = tmp_path / "config.json"
    path.write_text('{"admin_password":"admin","user_password":"user"}')
    for _ in range(2):
        subprocess.run([sys.executable,"-c",script],cwd=tmp_path,check=True,
                       env={**os.environ,"PYTHONPATH":str(root),"REDELISTE_CONFIG":str(path)},timeout=10)
    assert {p.name for p in tmp_path.iterdir()} == {"static", "config.json"}


def test_sessions(client):
    """Prüft die Trennung der Rollen und die Zuordnung beider Meldungsarten."""
    c = client
    assert c.post("/api/session/user", headers={"X-Password":"wrong"}).status_code == 401
    def login(role):
        return c.post("/api/session/"+role,headers={"X-Password":role}).json()["token"]
    user, admin_key = login("user"), login("admin")
    assert user != login("user")
    headers = {"X-Session":user}
    auth = {"X-User-Token":user}
    assert c.get("/api/session/admin", headers=headers).status_code == 401
    assert c.post("/api/admin/action?action=clear",headers={"X-Admin-Token":user}).status_code == 401
    assert c.post("/api/admin/action?action=ping",headers={"X-Admin-Token":admin_key}).is_success
    assert c.post("/api/user/ping",headers={"X-User-Token":admin_key}).status_code == 401
    for go in (False,True):
        body = {"name":"Test","is_go":go}
        assert c.post("/api/join",headers=auth,json=body).is_success
        assert c.post("/api/join",headers=auth,json=body).status_code == 409
    own = c.get("/api/session/user",headers=headers).json()["owned"]
    assert len(own) == 2 and "name" not in own[0]
    assert c.get("/api/session/user",headers={"X-Session":login("user")}).json()["owned"] == []
    assert c.post("/api/toggle_topic",headers={**auth,"X-Owner-Token":own[0]["owner_token"]},
                  json={"id":own[0]["id"]}).is_success
    assert user not in str(snapshot(c))
    admin(c,"clear")
    assert not c.get("/api/session/user",headers=headers).json()["owned"]
    c.delete("/api/session/user",headers=headers)
    assert c.get("/api/session/user",headers=headers).status_code == 401
    assert c.post("/api/user/ping",headers=auth).status_code == 401


def test_session_expiry_restart(client):
    """Prüft, dass abgelaufene Sitzungen und alte Token nach einem Neustart ungültig sind."""
    def start():
        return client.post("/api/session/admin",headers={"X-Password":"admin"}).json()["token"]
    key = start()
    main.room.sessions[key].expires = 0
    assert client.get("/api/session/admin",headers={"X-Session":key}).status_code == 401
    main.sessions.expire(main.room)
    assert not main.room.sessions
    key = start()
    importlib.reload(main)
    assert client.get("/api/session/admin",headers={"X-Session":key}).status_code == 401


# --- Öffentliche Einstellungen und Rechte der Leitung ---
SETTINGS = "/api/admin/settings"


def test_settings_access(client):
    """Weder fremde Rollen noch fehlerhafte Anfragen dürfen Geheimnisse offenlegen."""
    main.config.update(admin_password="privat-A", user_password="privat-U", extra="privat-X")
    for role, password in [("user", "privat-U"), ("admin", "privat-A")]:
        key = client.post("/api/session/"+role, headers={"X-Password": password}).json()["token"]
        headers = {"X-Admin-Token": key}
        for method, suffix, body in [("GET", "", None), ("PATCH", "", {"title":"Test"}),
                                     ("POST", "/reset", None)]:
            res = client.request(method, SETTINGS+suffix, headers=headers, json=body)
            assert res.status_code == (200 if role == "admin" else 401)
            assert "privat-" not in res.text and "password" not in res.text
    for field in ("admin_password","user_password","extra"):
        res = client.patch(SETTINGS, headers=headers, json={field:"privat-X"})
        assert res.status_code == 422 and "privat-" not in res.text
    assert client.patch(SETTINGS,json={"title":"X"}).status_code == 401
    assert "privat-" not in str(snapshot(client))
    for path in ("/", "/admin", "/beamer"):
        assert "privat-" not in client.get(path).text


def test_settings_validation(client):
    before = snapshot(client)
    for invalid in ({"timer_enabled":1}, {"go_seconds":True}, {"go_seconds":1.5},
                    {"speech_seconds":"10"}, {"warning_seconds":-1}, {"speech_seconds":0},
                    {"flame_cooldown_seconds":86401}, {"agenda_enabled":"false"},
                    {"title":"  "}, {"title":"a"*121}, {"unknown":False}):
        response = client.patch(SETTINGS,headers=A,json={"title":"Neu",**invalid})
        assert response.status_code == 422
    for url in ("javascript:x","https://","https://a:b@host","http://x:99999","https://a b",
                "https://x/?key=1","https://x/#test","https://-foo.org","https://x\\evil"):
        assert client.patch(SETTINGS,headers=A,json={"participant_url":url}).status_code == 422
    assert snapshot(client) == before
    assert client.patch(SETTINGS,headers={**A,"If-Match":"1"},json={"title":"X"}).status_code == 409


def test_live_settings(client):
    """Ein vollständiger Stand enthält neue Werte und die unveränderte Warteschlange."""
    join(client)
    admin(client,"next")
    admin(client,"start")
    client.post("/api/reaction/flame",headers=U)
    with client.websocket_connect("/ws?compact=1") as ws:
        first = ws.receive_json()
        data = dict(title="Test 2", speech_seconds=25, go_seconds=12, warning_seconds=7,
                    flame_cooldown_seconds=1.5, participant_url="https://example.org/",
                    agenda_enabled=True, flames_enabled=False, timer_enabled=False)
        assert client.patch(SETTINGS,headers=A,json=data).is_success
        changed = ws.receive_json()
        assert changed["list"] == first["list"] and changed["settings"] == data
        assert changed["timer"] is None and not changed["flames_60s"]
    assert client.get("/participant.svg").is_success
    client.post("/api/admin/action?action=agenda",headers=A,json={"name":"Testpunkt"})
    client.patch(SETTINGS,headers=A,json={"agenda_enabled":False,"timer_enabled":True})
    state = snapshot(client)
    assert not state["agenda"] and not state["timer"]["running"]
    assert state["timer"]["seconds"] > 170 and state["timer"]["warning"] == 7
    admin(client,"reset")
    assert snapshot(client)["timer"]["seconds"] == 180
    client.patch(SETTINGS,headers=A,json={"agenda_enabled":True,"flames_enabled":True})
    assert snapshot(client)["agenda"] == "Testpunkt"
    join(client,True)
    admin(client,"next")
    assert snapshot(client)["timer"]["seconds"] == 12
    join(client)
    admin(client,"next")
    assert snapshot(client)["timer"]["seconds"] == 25


def test_settings_process(tmp_path):
    """Echte Neustarts lesen nur die unveränderte Datei, auch mit älterer Konfiguration."""
    import os
    from pathlib import Path
    import subprocess
    import sys
    root = Path(__file__).resolve().parent
    (tmp_path/"static").symlink_to(root/"static", target_is_directory=True)
    path = tmp_path/"config.json"
    original = b'{"title":"Start","admin_password":"test-secret","speech_seconds":93}'
    path.write_bytes(original)
    script = """
from fastapi.testclient import TestClient
import main
with TestClient(main.app, headers={"X-Admin-Token":"test-secret"}) as c:
    url = "/api/admin/settings"
    initial = c.get(url).json()["settings"]
    assert initial["title"] == "Start" and initial["speech_seconds"] == 93
    assert initial["go_seconds"] == 60
    assert c.patch(url,json={"title":"Test"}).is_success
    assert c.post(url+"/reset").json()["settings"] == initial
    assert c.patch(url,json={"title":"Nur im RAM"}).is_success
"""
    for _ in range(2):
        subprocess.run([sys.executable,"-c",script],cwd=tmp_path,check=True,timeout=15,
                       env={**os.environ,"PYTHONPATH":str(root),"REDELISTE_CONFIG":str(path),"PYTHONDONTWRITEBYTECODE":"1"})
        assert path.read_bytes() == original
        assert {p.name for p in tmp_path.iterdir()} == {"static","config.json"}


def test_running_clock_and_conflicts(client):
    """Konkurrierende Änderungen dürfen den laufenden Beitrag nicht neu starten."""
    join(client)
    admin(client,"next")
    admin(client,"start")
    start = main.room.timer.started
    previous = client.get(SETTINGS,headers=A).json()
    headers = {**A, "If-Match": str(previous["revision"])}
    response = client.patch(SETTINGS,headers=headers,json={"speech_seconds":1,"warning_seconds":30})
    assert response.is_success
    assert main.room.timer.started == start
    current = snapshot(client)
    assert current["timer"]["running"] and current["timer"]["seconds"] > 170
    assert current["timer"]["warning"] == 30
    assert client.post(SETTINGS+"/reset",headers=headers).status_code == 409
    assert client.patch(SETTINGS,headers=headers,json={"title":"Veraltet"}).status_code == 409
    assert client.get(SETTINGS,headers=A).json() == response.json()


def test_cooldown_update(client):
    def react():
        return client.post("/api/reaction/flame",headers=U).status_code
    assert react() == 200 and react() == 429
    assert client.patch(SETTINGS,headers=A,json={"flame_cooldown_seconds":0}).is_success
    assert react() == react() == 200
    assert client.patch(SETTINGS,headers=A,json={"flames_enabled":False}).is_success
    assert react() == 403
    assert client.patch(SETTINGS,headers=A,json={"flames_enabled":True}).is_success
    assert snapshot(client)["flames_60s"] == 0


def test_required_config(tmp_path,monkeypatch):
    """Ein fehlerhafter Mount darf niemals zum Start mit Testpasswörtern führen."""
    path = tmp_path / "config.json"
    monkeypatch.setenv("REDELISTE_CONFIG",str(path))
    monkeypatch.setattr(main,"CONFIG_FILE",path)
    with pytest.raises(RuntimeError):
        main.load_config()
    path.mkdir()
    with pytest.raises(RuntimeError):
        main.load_config()
    path.rmdir()
    for raw in ('{"admin_password":"test-intern",', '["test-intern"]',
                '{"admin_password":"test-intern","user_password":42}'):
        path.write_text(raw)
        with pytest.raises(RuntimeError) as exc:
            main.load_config()
        assert "test-intern" not in str(exc.value)
    path.write_text('{"admin_password":"test-intern","title":"Änderung"}',encoding="utf-8-sig")
    assert main.load_config()["title"] == "Änderung"


@pytest.mark.parametrize("secret", ["ÄÖüß", "Prüfung 🗳 漢", "  Leerzeichen  ", "A&%+#:=!$"])
def test_utf8_login(client, secret):
    """Die Anmeldung muss das vollständige Passwort unverändert vergleichen."""
    for role in ("admin","user"):
        main.config[role+"_password"] = secret
        url = "/api/session/"+role
        response = client.post(url,json={"password":secret})
        assert response.is_success and secret not in response.text
        assert client.post(url,json={"password":secret[:-1]}).status_code == 401
        for invalid in ({"password":[secret]}, {"password":secret,"extra":0}):
            failure = client.post(url,json=invalid)
            assert failure.status_code == 400 and secret not in failure.text
        assert client.post(url,headers={"X-Password":"x"},json={"password":secret}).status_code == 400

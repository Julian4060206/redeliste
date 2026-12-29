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
    for _ in range(2):
        subprocess.run([sys.executable,"-c",script],cwd=tmp_path,check=True,
                       env={**os.environ,"PYTHONPATH":str(root)},timeout=10)
    assert list(tmp_path.iterdir()) == [tmp_path/"static"]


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

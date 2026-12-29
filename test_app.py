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

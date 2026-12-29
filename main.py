import asyncio
import json
import os
import secrets
import time
from collections import deque
from contextlib import asynccontextmanager
from typing import Dict, List, Optional

from fastapi import FastAPI, Header, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

# --- Konfiguration ---
CONFIG_FILE = "config.json"


def load_config():
    """Liest die Konfiguration beim Start und verwendet ohne Datei die lokalen Testwerte."""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return {
        "title": "Redeliste",
        "admin_password": "admin",
        "user_password": "user",
        "flame_cooldown_seconds": 5,
    }


def get_flame_cooldown_seconds(cfg: Dict) -> float:
    """Liest die Sperrfrist in Sekunden und begrenzt sie nach unten auf null."""
    raw_value = cfg.get("flame_cooldown_seconds", 5)
    try:
        value = float(raw_value)
    except (TypeError, ValueError):
        return 5.0
    return max(0.0, value)


config = load_config()

# --- Veranstaltungsdaten im Arbeitsspeicher ---
state: List[Dict] = []
client_counter = 1
is_frozen = False

# Rollierendes 60-Sekunden-Fenster für Flammen-Reactions & konfigurierbarer Cooldown pro Client
FLAME_WINDOW_SECONDS = 60.0
FLAME_COOLDOWN_SECONDS = get_flame_cooldown_seconds(config)
flame_timestamps: deque[float] = deque()
last_flame_by_client: Dict[str, float] = {}
last_flame_count = 0


def prune_and_count_flames(now: Optional[float] = None) -> int:
    """Entfernt Zeitstempel älter als 60 Sekunden und gibt die aktuelle Anzahl zurück."""
    if now is None:
        now = time.monotonic()
    cutoff = now - FLAME_WINDOW_SECONDS
    while flame_timestamps and flame_timestamps[0] <= cutoff:
        flame_timestamps.popleft()
    return len(flame_timestamps)


def public_list_state() -> List[Dict]:
    """Entfernt interne Besitz-Tokens vor dem Broadcast an alle verbundenen Clients."""
    return [{k: v for k, v in entry.items() if k != "owner_token"} for entry in state]


# --- WebSockets ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        current_flames = prune_and_count_flames()
        await websocket.send_json({
            "list": public_list_state(),
            "is_frozen": is_frozen,
            "flames_60s": current_flames,
            "flame_pulse": False,
        })

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, flame_pulse: bool = False):
        global last_flame_count
        current_flames = prune_and_count_flames()
        last_flame_count = current_flames
        payload = {
            "list": public_list_state(),
            "is_frozen": is_frozen,
            "flames_60s": current_flames,
            "flame_pulse": flame_pulse,
        }
        stale_connections: List[WebSocket] = []
        for connection in self.active_connections:
            try:
                await connection.send_json(payload)
            except Exception:
                stale_connections.append(connection)
        for conn in stale_connections:
            self.disconnect(conn)


manager = ConnectionManager()


async def flame_decay_loop():
    """Aktualisiert den 60s-Zähler im Hintergrund, sobald alte Flammen ablaufen."""
    global last_flame_count
    while True:
        await asyncio.sleep(1)
        current_flames = prune_and_count_flames()
        if current_flames != last_flame_count:
            await manager.broadcast(flame_pulse=False)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startet die regelmäßige Aktualisierung und beendet sie mit der Anwendung."""
    decay_task = asyncio.create_task(flame_decay_loop())
    try:
        yield
    finally:
        decay_task.cancel()
        try:
            await decay_task
        except asyncio.CancelledError:
            pass


app = FastAPI(lifespan=lifespan)
from fastapi.staticfiles import StaticFiles
app.mount("/static", StaticFiles(directory="static"))
templates = Jinja2Templates(directory="templates")


def require_user_token(x_user_token: Optional[str]):
    if x_user_token != config.get("user_password", "user"):
        raise HTTPException(status_code=401, detail="Falsches Passwort")


def require_admin_token(x_admin_token: Optional[str]):
    if x_admin_token != config["admin_password"]:
        raise HTTPException(status_code=401, detail="Falsches Passwort")


# --- Seiten für Teilnahme, Leitung und Beamer ---
@app.get("/")
async def get_public(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "request": request,
            "title": config["title"],
            "flame_cooldown_seconds": FLAME_COOLDOWN_SECONDS,
        },
    )


@app.get("/admin")
async def get_admin(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={"request": request, "title": config["title"]},
    )


@app.get("/beamer")
async def get_beamer(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="beamer.html",
        context={"request": request, "title": "Beamer-Ansicht"},
    )


# --- Datenmodelle für die API ---
class JoinRequest(BaseModel):
    name: str
    is_go: bool = False
    on_topic: bool = False


class LeaveRequest(BaseModel):
    id: int


class ToggleTopicRequest(BaseModel):
    id: int
    on_topic: Optional[bool] = None


# --- Aktionen der Teilnehmer und der Leitung ---
@app.post("/api/user/ping")
async def verify_user(x_user_token: Optional[str] = Header(None)):
    require_user_token(x_user_token)
    return {"status": "ok"}


@app.post("/api/join")
async def join_list(req: JoinRequest, x_user_token: Optional[str] = Header(None)):
    # Sortiert normale Meldungen nach Eingang und GO-Anträge mit Vorrang ein.
    global client_counter, state, is_frozen
    require_user_token(x_user_token)

    if is_frozen and not req.is_go:
        raise HTTPException(status_code=403, detail="Die Liste ist gesperrt.")

    new_id = client_counter
    owner_token = secrets.token_urlsafe(16)
    new_entry = {
        "id": new_id,
        "name": req.name,
        "active": False,
        "is_go": req.is_go,
        "on_topic": req.on_topic,
        "owner_token": owner_token,
    }

    if req.is_go:
        # Aktiven Beitrag und bereits wartende GO-Anträge an der Spitze belassen.
        insert_idx = 0
        for i, p in enumerate(state):
            if p.get("active") or p.get("is_go"):
                insert_idx = i + 1
            else:
                break
        state.insert(insert_idx, new_entry)
    else:
        state.append(new_entry)

    client_counter += 1
    await manager.broadcast()
    return {"status": "ok", "id": new_id, "owner_token": owner_token}


@app.post("/api/leave")
async def leave_list(req: LeaveRequest, x_user_token: Optional[str] = Header(None)):
    # Entfernt die angegebene Meldung und verteilt die aktualisierte Liste.
    global state
    require_user_token(x_user_token)

    state = [p for p in state if p["id"] != req.id]
    await manager.broadcast()
    return {"status": "ok"}


@app.post("/api/toggle_topic")
async def toggle_topic(
    req: ToggleTopicRequest,
    x_user_token: Optional[str] = Header(None),
    x_owner_token: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
):
    """Erlaubt dem Eigentümer des Eintrags oder dem Admin das Umschalten von 'on_topic'."""
    is_admin = bool(x_admin_token and x_admin_token == config["admin_password"])
    is_user = bool(x_user_token and x_user_token == config.get("user_password", "user"))

    if not is_admin and not is_user:
        raise HTTPException(status_code=401, detail="Nicht autorisiert")

    for p in state:
        if p["id"] == req.id:
            owns_entry = bool(x_owner_token and p.get("owner_token") == x_owner_token)
            if not is_admin and not owns_entry:
                raise HTTPException(
                    status_code=403,
                    detail="Nur der eigene Beitrag oder der Admin kann das Thema ändern.",
                )

            if req.on_topic is None:
                p["on_topic"] = not p.get("on_topic", False)
            else:
                p["on_topic"] = req.on_topic
            await manager.broadcast()
            return {"status": "ok", "id": req.id, "on_topic": p["on_topic"]}

    raise HTTPException(status_code=404, detail="Eintrag nicht gefunden")


@app.post("/api/reaction/flame")
async def trigger_flame(
    x_user_token: Optional[str] = Header(None),
    x_client_id: Optional[str] = Header(None),
):
    """Registriert eine Flammen-Reaction mit konfigurierbarem Cooldown pro Client."""
    require_user_token(x_user_token)

    now = time.monotonic()
    client_key = (x_client_id or "anonymous").strip() or "anonymous"

    stale_clients = [
        cid for cid, ts in last_flame_by_client.items() if now - ts >= FLAME_COOLDOWN_SECONDS
    ]
    for cid in stale_clients:
        del last_flame_by_client[cid]

    last_ts = last_flame_by_client.get(client_key)
    if FLAME_COOLDOWN_SECONDS > 0 and last_ts is not None and (now - last_ts) < FLAME_COOLDOWN_SECONDS:
        remaining = round(FLAME_COOLDOWN_SECONDS - (now - last_ts), 1)
        raise HTTPException(
            status_code=429,
            detail=f"Cooldown aktiv. Bitte {remaining}s warten.",
            headers={"Retry-After": str(max(1, int(remaining) + 1))},
        )

    last_flame_by_client[client_key] = now
    flame_timestamps.append(now)
    current_flames = prune_and_count_flames(now)
    await manager.broadcast(flame_pulse=True)
    return {"status": "ok", "flames_60s": current_flames}


@app.post("/api/admin/action")
async def admin_action(
    request: Request,
    action: str,
    target_id: Optional[int] = None,
    new_name: Optional[str] = None,
    x_admin_token: Optional[str] = Header(None),
):
    # Prüft die Berechtigung der Leitung vor jeder Änderung.
    global state, client_counter, is_frozen
    require_admin_token(x_admin_token)

    if action == "ping":
        return {"status": "ok"}

    elif action == "toggle_freeze":
        is_frozen = not is_frozen

    elif action == "clear":
        state.clear()
        client_counter = 1

    elif action == "activate":
        for p in state:
            p["active"] = (p["id"] == target_id)

    elif action == "toggle_topic":
        for p in state:
            if p["id"] == target_id:
                p["on_topic"] = not p.get("on_topic", False)
                break

    elif action == "remove":
        state = [p for p in state if p["id"] != target_id]

    elif action == "reorder":
        try:
            new_order = await request.json()
            if isinstance(new_order, list):
                state.sort(key=lambda x: new_order.index(x["id"]) if x["id"] in new_order else 999)
        except Exception:
            pass

    elif action == "add" and new_name:
        state.append({
            "id": client_counter,
            "name": new_name,
            "active": False,
            "is_go": False,
            "on_topic": False,
        })
        client_counter += 1

    await manager.broadcast()
    return {"status": "ok"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    # Hält die Verbindung offen und entfernt sie auch bei einem Abbruch.
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
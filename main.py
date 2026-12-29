import asyncio
import json
import os
from pathlib import Path
import secrets
import sessions
from settings import Settings, public_values
from pydantic import ValidationError
import time
from collections import deque
from contextlib import asynccontextmanager
from typing import Dict, List, Optional

from fastapi import FastAPI, Header, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

# --- Konfiguration ---
APP_DIR = Path(__file__).resolve().parent
# Im Container ist die eingebundene Datei Pflicht. Lokale Tests dürfen ohne Datei starten.
CONFIG_FILE = Path(os.environ.get("REDELISTE_CONFIG", APP_DIR / "config.json"))


def load_config():
    """Liest die Startdatei einmalig, auch bei UTF-8-Dateien mit Byte Order Mark."""
    try:
        with CONFIG_FILE.open(encoding="utf-8-sig") as source:
            values = json.load(source)
    except FileNotFoundError:
        if "REDELISTE_CONFIG" in os.environ or CONFIG_FILE.is_symlink():
            raise RuntimeError("Konfigurationsdatei fehlt. Bitte den Dateimount prüfen.") from None
    except (OSError, ValueError, RecursionError):
        raise RuntimeError("Konfiguration nicht lesbar. Datei, Rechte und UTF-8-JSON prüfen.") from None
    else:
        if not isinstance(values, dict) or not all(
            isinstance(values.get(key), str) and values[key] and
            not any(c in values[key] for c in "\r\n")
            for key in ("admin_password", "user_password") if key in values or key == "admin_password"
        ):
            raise RuntimeError("Konfiguration prüfen. Passwörter müssen nichtleere, einzeilige JSON-Zeichenketten sein.")
        return values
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
from runtime import AppState
room = AppState()
INSTANCE = secrets.token_hex(12)
FLAME_WINDOW_SECONDS = 60.0
FLAME_COOLDOWN_SECONDS = get_flame_cooldown_seconds(config)
# Die Startwerte bleiben von allen späteren Änderungen getrennt.
config["flame_cooldown_seconds"] = FLAME_COOLDOWN_SECONDS
try:
    START_SETTINGS = Settings(**public_values(config))
except ValidationError:
    raise RuntimeError("Öffentliche Startkonfiguration ungültig. Bitte config.json prüfen.") from None
config.update(START_SETTINGS.model_dump())


def prune_and_count_flames(now: Optional[float] = None) -> int:
    """Entfernt Zeitstempel älter als 60 Sekunden und gibt die aktuelle Anzahl zurück."""
    if now is None:
        now = time.monotonic()
    cutoff = now - FLAME_WINDOW_SECONDS
    while room.flame_timestamps and room.flame_timestamps[0] <= cutoff:
        room.flame_timestamps.popleft()
    return len(room.flame_timestamps)


def public_list_state() -> List[Dict]:
    """Entfernt interne Besitz-Tokens vor dem Broadcast an alle verbundenen Clients."""
    return [{k: v for k, v in entry.items() if k != "owner_token"} for entry in room.queue]


# --- WebSockets ---
from live import ConnectionManager


def snapshot(flame_pulse=False, reaction=False):
    """Erstellt den öffentlichen Listenstand oder nur die Daten für eine Flammenreaktion."""
    if reaction:
        return dict(flames_60s=prune_and_count_flames(), flame_pulse=flame_pulse)
    timer = room.timer.sync(room.queue, config, time.monotonic())
    return dict(instance=INSTANCE, settings=public_values(config), revision=room.settings_revision,
                agenda=room.agenda if config.get("agenda_enabled") else "",
                timer=timer, list=public_list_state(), is_frozen=room.is_frozen,
                flames_60s=prune_and_count_flames(), flame_pulse=flame_pulse)


manager = ConnectionManager(snapshot)
async def flame_decay_loop():
    """Aktualisiert den 60s-Zähler im Hintergrund, sobald alte Flammen ablaufen."""
    heartbeat = 0
    while True:
        await asyncio.sleep(1)
        if time.monotonic() >= heartbeat:
            sessions.expire(room)
            heartbeat = time.monotonic() + 6
            await manager.heartbeat(room.timer.sync(room.queue, config, time.monotonic()))
        # Die Sperrfrist kann länger sein als die Anzeige einer Flamme.
        cutoff = time.monotonic() - FLAME_COOLDOWN_SECONDS
        room.last_flame_by_client = {
            key: stamp for key, stamp in room.last_flame_by_client.items() if stamp > cutoff
        }
        current_flames = prune_and_count_flames()
        if current_flames != room.last_flame_count:
            room.last_flame_count = current_flames
            await manager.broadcast(reaction=True, flame_pulse=False)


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
app.mount("/static", StaticFiles(directory=APP_DIR / "static"))
templates = Jinja2Templates(directory=APP_DIR / "templates")


@app.get("/participant.svg")
async def participant_qr():
    # Erzeugt den QR-Code direkt aus der konfigurierten Teilnahmeadresse.
    import qrcode
    from qrcode.image.svg import SvgPathImage
    from fastapi.responses import Response
    url = config.get("participant_url", "")
    if not url.startswith(("https://", "http://")):
        raise HTTPException(404)
    image = qrcode.make(url, image_factory=SvgPathImage)
    return Response(image.to_string(), media_type="image/svg+xml")



# --- Anmeldung und Sitzungen ---
def password_matches(role, credential):
    """Prüft das Passwort für die angegebene Rolle."""
    return bool(credential and role in ("admin", "user") and
                credential == config.get(role + "_password", "user" if role == "user" else None))


def authorize(role, credential):
    """Akzeptiert eine gültige Sitzung oder das bisherige Passwort im Rollen-Header."""
    session = sessions.lookup(room, credential, role)
    if not session and not password_matches(role, credential):
        raise HTTPException(401, "Anmeldung erforderlich")
    return session


def require_user_token(x_user_token):
    return authorize("user", x_user_token)


def require_admin_token(x_admin_token):
    return authorize("admin", x_admin_token)


@app.post("/api/session/{role}")
async def login(role: str, request: Request, x_password: Optional[str] = Header(None)):
    # Erstellt nach erfolgreicher Passwortprüfung eine zeitlich begrenzte Sitzung.
    # Browser kürzen Leerzeichen in Headern und unterstützen dort nicht alle Zeichen.
    # Alte Clients dürfen weiterhin den bisherigen Header ohne JSON-Body verwenden.
    if request.headers.get("content-type", "").split(";")[0].strip().lower() == "application/json":
        try:
            data = await request.json()
        except (ValueError, RecursionError):
            raise HTTPException(400, "Ungültige Anmeldeanfrage") from None
        if (x_password is not None or not isinstance(data, dict) or set(data) != {"password"}
                or not isinstance(data["password"], str)):
            raise HTTPException(400, "Ungültige Anmeldeanfrage")
        x_password = data["password"]
    if not password_matches(role, x_password):
        raise HTTPException(401, "Falsches Passwort")
    return sessions.create(room, role)


@app.get("/api/session/{role}")
async def resume(role: str, x_session: Optional[str] = Header(None)):
    # Liefert die offenen Meldungen der Sitzung, ohne deren Laufzeit zu verlängern.
    return sessions.describe(room, x_session, role)


@app.delete("/api/session/{role}")
async def logout(role: str, x_session: Optional[str] = Header(None)):
    # Widerruft beim Rollenwechsel nur die angegebene Sitzung.
    if sessions.lookup(room, x_session, role):
        room.sessions.pop(x_session, None)
    return {"status": "ok"}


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
        context={"request": request, "title": config["title"]},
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
    session = require_user_token(x_user_token)

    if room.is_frozen and not req.is_go:
        raise HTTPException(status_code=403, detail="Die Liste ist gesperrt.")

    new_id = room.client_counter
    if session:
        owner_token = session.go if req.is_go else session.normal
        # Je Sitzung darf eine normale Meldung und ein GO-Antrag offen sein.
        if any(row.get("owner_token") == owner_token for row in room.queue):
            raise HTTPException(409, "Bereits gemeldet")
    else:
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
        for i, p in enumerate(room.queue):
            if p.get("active") or p.get("is_go"):
                insert_idx = i + 1
            else:
                break
        room.queue.insert(insert_idx, new_entry)
    else:
        room.queue.append(new_entry)

    room.client_counter += 1
    await manager.broadcast()
    return {"status": "ok", "id": new_id, "owner_token": owner_token}


@app.post("/api/leave")
async def leave_list(req: LeaveRequest, x_user_token: Optional[str] = Header(None)):
    # Entfernt die angegebene Meldung und verteilt die aktualisierte Liste.
    require_user_token(x_user_token)

    room.queue = [p for p in room.queue if p["id"] != req.id]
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
    is_admin = sessions.lookup(room, x_admin_token, "admin") or password_matches("admin", x_admin_token)
    is_user = sessions.lookup(room, x_user_token, "user") or password_matches("user", x_user_token)

    if not is_admin and not is_user:
        raise HTTPException(status_code=401, detail="Nicht autorisiert")

    for p in room.queue:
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

    if not config.get("flames_enabled", True):
        raise HTTPException(403)
    now = time.monotonic()
    session = sessions.lookup(room, x_user_token, "user")
    # Nach dem Neuladen gilt für dieselbe Sitzung weiterhin die bisherige Sperrfrist.
    client_key = session.client if session else (x_client_id or "anonymous").strip() or "anonymous"

    last_ts = room.last_flame_by_client.get(client_key)
    if FLAME_COOLDOWN_SECONDS > 0 and last_ts is not None and (now - last_ts) < FLAME_COOLDOWN_SECONDS:
        remaining = round(FLAME_COOLDOWN_SECONDS - (now - last_ts), 1)
        raise HTTPException(
            status_code=429,
            detail=f"Cooldown aktiv. Bitte {remaining}s warten.",
            headers={"Retry-After": str(max(1, int(remaining) + 1))},
        )

    if FLAME_COOLDOWN_SECONDS:
        room.last_flame_by_client[client_key] = now
    room.flame_timestamps.append(now)
    current_flames = prune_and_count_flames(now)
    room.last_flame_count = current_flames
    await manager.broadcast(reaction=True, flame_pulse=True)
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
    require_admin_token(x_admin_token)

    if action in ("add", "rename") and not new_name:
        new_name = (await request.json()).get("name") if await request.body() else None
    if action in ("add", "rename") and (not isinstance(new_name, str) or not new_name.strip()):
        raise HTTPException(422, "Name fehlt")
    if action == "ping":
        return {"status": "ok"}

    elif action in ("start", "pause", "reset", "extend"):
        if not room.timer.sync(room.queue, config, time.monotonic(), action):
            raise HTTPException(409, "Kein aktiver Beitrag")

    elif action == "agenda":
        if not config.get("agenda_enabled"):
            raise HTTPException(409, "Tagesordnung ist deaktiviert")
        title = (await request.json()).get("name")
        if not isinstance(title, str) or len(title) > 160:
            raise HTTPException(422)
        if not config.get("agenda_enabled"):
            raise HTTPException(409, "Tagesordnung ist deaktiviert")
        room.agenda = title.strip()

    elif action == "toggle_freeze":
        room.is_frozen = not room.is_frozen

    elif action == "clear":
        room.queue.clear()
        room.agenda = ""

    elif action == "rename":
        for row in room.queue:
            if row["id"] == target_id:
                row["name"] = new_name.strip()
                break
        else:
            raise HTTPException(404, "Eintrag fehlt")

    # --- Nächsten Beitrag aufrufen oder aktuellen Beitrag zurückstellen ---
    elif action in ("next", "skip") and room.queue:
        active = next((p for p in room.queue if p["active"]), None)
        if active or action == "skip":
            # Ohne aktiven Beitrag bezieht sich das Zurückstellen auf den ersten Eintrag.
            previous = active or room.queue[0]
            room.queue.remove(previous)
            if action == "skip":
                previous["active"] = False
                room.queue.append(previous)
        if room.queue:
            room.queue[0]["active"] = True

    elif action == "activate":
        for p in room.queue:
            p["active"] = (p["id"] == target_id)

    elif action == "toggle_topic":
        for p in room.queue:
            if p["id"] == target_id:
                p["on_topic"] = not p.get("on_topic", False)
                break

    elif action == "remove":
        room.queue = [p for p in room.queue if p["id"] != target_id]

    elif action == "reorder":
        try:
            new_order = await request.json()
            if isinstance(new_order, list):
                room.queue.sort(key=lambda x: new_order.index(x["id"]) if x["id"] in new_order else 999)
        except Exception:
            pass

    elif action == "add" and new_name:
        room.queue.append({
            "id": room.client_counter,
            "name": new_name,
            "active": False,
            "is_go": False,
            "on_topic": False,
        })
        room.client_counter += 1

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
        pass
    finally:
        manager.disconnect(websocket)

@app.middleware("http")
async def privacy_headers(request, call_next):
    # Verhindert das Zwischenspeichern und die Weitergabe der aufgerufenen Adresse.
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


# --- Einstellungen der laufenden Veranstaltung ---
@app.get("/api/admin/settings")
async def get_settings(x_admin_token: Optional[str] = Header(None)):
    require_admin_token(x_admin_token)
    return {"settings": public_values(config), "revision": room.settings_revision}


@app.patch("/api/admin/settings")
@app.post("/api/admin/settings/reset")
async def edit_settings(request: Request, x_admin_token: Optional[str] = Header(None),
                        if_match: Optional[str] = Header(None)):
    """Prüft den gesamten Entwurf vor der ersten Änderung. Keine Eingabewerte in Fehlern."""
    global FLAME_COOLDOWN_SECONDS
    require_admin_token(x_admin_token)
    raw = await request.body()
    require_admin_token(x_admin_token)
    if if_match is not None and if_match != str(room.settings_revision):
        raise HTTPException(409, "Einstellungen wurden geändert. Bitte erneut öffnen.")
    if request.method == "POST":
        if raw:
            raise HTTPException(422, "Zurücksetzen erwartet keine Eingaben.")
        candidate = START_SETTINGS
    else:
        try:
            changes = json.loads(raw)
        except (ValueError, RecursionError):
            raise HTTPException(422, "Ungültiges JSON.") from None
        if not isinstance(changes, dict) or not changes or not changes.keys() <= Settings.model_fields.keys():
            raise HTTPException(422, "Unbekannte oder fehlende Einstellungen.")
        try:
            candidate = Settings(**(public_values(config) | changes))
        except ValidationError as error:
            field = error.errors(include_input=False)[0]["loc"][0]
            detail = {
                "title": "Titel mit 1 bis 120 druckbaren Zeichen eingeben.",
                "participant_url": "Vollständige HTTP(S)-Adresse ohne Zugangsdaten, Parameter oder Fragment eingeben.",
                "speech_seconds": "Reguläre Redezeit von 1 bis 86400 Sekunden eingeben.",
                "go_seconds": "GO-Zeit von 1 bis 86400 Sekunden eingeben.",
                "warning_seconds": "Warnschwelle von 0 bis 86400 Sekunden eingeben.",
                "flame_cooldown_seconds": "Sperrfrist von 0 bis 86400 Sekunden eingeben.",
            }.get(field, "Schalter müssen wahr oder falsch sein.")
            raise HTTPException(422, detail) from None

    # Bis zum Versand liegt kein await zwischen Prüfung und Übernahme.
    if not candidate.flames_enabled:
        room.flame_timestamps.clear()
        room.last_flame_count = 0
    if not candidate.flames_enabled or candidate.flame_cooldown_seconds != FLAME_COOLDOWN_SECONDS:
        room.last_flame_by_client.clear()
    FLAME_COOLDOWN_SECONDS = candidate.flame_cooldown_seconds
    config.update(candidate.model_dump())
    room.timer.sync(room.queue, config, time.monotonic())
    room.settings_revision += 1
    revision = room.settings_revision
    await manager.broadcast()
    return {"settings": candidate.model_dump(), "revision": revision}
